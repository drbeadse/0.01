"""7.3: backup, restore, the export file for Claude, the order ledger, forecast quality, expected range, and child jobs that die with the engine."""
import os, sys, io, json, time, zipfile, tempfile, shutil, subprocess, signal
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import tools as TL
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:240]); (None if c else fails.append(n))

KEY, SECRET, TGT = 'AKEY1234567890', 'SECRETabcdef123456', 'TG:token-987654321'
def make_home(tag, live_mode='live', tg=True):
    h = tempfile.mkdtemp(prefix=f'bot_{tag}_')
    for d in ('state/live', 'data/collect/options', 'learn', 'secrets', 'data/historical', 'app'): os.makedirs(f'{h}/{d}', exist_ok=True)
    json.dump(dict(port=8765, exchange='binance', telegram_token=TGT if tg else '', telegram_chat_id='4242' if tg else ''), open(f'{h}/config.json', 'w'))
    json.dump(dict(key=KEY, secret=SECRET, account_id='sub-abc'), open(f'{h}/secrets/cex_keys.json', 'w'))
    json.dump(dict(mode=live_mode, orders={'blco1': dict(sleeve='core', side='buy', type='Limit', tif='GTC', qty=.0003, price=74000., placed=time.time() - 600, status='filled',
                                                        filled=.0003, avg=73990., fee=.055, final=True, mid=74010., first_fill_at=time.time() - 300)}, events=[]), open(f'{h}/state/live/state.json', 'w'))
    open(f'{h}/state/ledger_v7.csv', 'w').write('time,track,side,price,btc,maker,usd\n2026-11-12 00:05:00+00:00,CORE,BUY,75476.34,0.0033,0,249.07\n2026-11-12 10:00:00+00:00,BID,BUY,74000,0.001,1,74\n')
    open(f'{h}/state/{tag}_only.txt', 'w').write(tag)
    open(f'{h}/state/engine.log', 'w').write(f'line with {SECRET} and {TGT}\n' * 3)
    open(f'{h}/data/collect/funding_binance.csv', 'w').write('t,rate\n' + ''.join(f'{i},0.0001\n' for i in range(1000)))
    open(f'{h}/data/collect/options/skew.csv', 'w').write('t,skew\n1,2\n')
    open(f'{h}/data/live_1min.csv', 'w').write('timestamp,open,high,low,close,volume\n1,2,3,1,2,5\n')
    open(f'{h}/learn/model.json', 'w').write('{"w":[1,2]}')
    open(f'{h}/data/historical/big.csv.gz', 'wb').write(b'x' * 5000)
    return h

# 1. backup without keys: no secrets, Telegram blanked, history candles left out
A = make_home('A'); b, man = TL.make_backup(A, '7.3', include_keys=False); z = zipfile.ZipFile(io.BytesIO(b)); names = z.namelist()
check('backup has state, collect, learn, live minutes, config', all(x in names for x in ('state/live/state.json', 'state/ledger_v7.csv', 'data/collect/funding_binance.csv', 'data/collect/options/skew.csv', 'learn/model.json', 'data/live_1min.csv', 'config.json', 'backup_manifest.json')), names)
check('backup without keys has no secrets file', 'secrets/cex_keys.json' not in names)
check('backup without keys blanks the Telegram token', TGT not in z.read('config.json').decode())
check('history candles are not in the backup', not any('historical' in n for n in names))
b2, _ = TL.make_backup(A, '7.3', include_keys=True); z2 = zipfile.ZipFile(io.BytesIO(b2))
check('backup with keys has the keys and token', 'secrets/cex_keys.json' in z2.namelist() and TGT in z2.read('config.json').decode())

# 2. validation
check('rejects a non-zip', not TL.check_backup(b'hello')[0])
buf = io.BytesIO(); zz = zipfile.ZipFile(buf, 'w'); zz.writestr('state/x.json', '{}'); zz.close(); check('rejects a zip without manifest', not TL.check_backup(buf.getvalue())[0])
buf = io.BytesIO(); zz = zipfile.ZipFile(buf, 'w'); zz.writestr('backup_manifest.json', json.dumps(dict(bot='BTC_Bot_Live', kind='backup'))); zz.writestr('../evil.txt', 'x'); zz.close()
check('rejects path traversal', not TL.check_backup(buf.getvalue())[0], TL.check_backup(buf.getvalue())[1])
buf = io.BytesIO(); zz = zipfile.ZipFile(buf, 'w'); zz.writestr('backup_manifest.json', json.dumps(dict(bot='BTC_Bot_Live', kind='backup'))); zz.writestr('app/engine.py', 'x'); zz.close()
check('rejects code files in a backup', not TL.check_backup(buf.getvalue())[0])
ok, info = TL.check_backup(b); check('accepts the real backup', ok and info['has_live'] and not info['has_keys'], info)

# 3. restore into another install: replaces state, live off, keeps this computer's Telegram, saves the old state first
B = make_home('B', live_mode='live', tg=True)
json.dump(dict(port=8765, exchange='binance', telegram_token='TG:other-B-token', telegram_chat_id='777'), open(f'{B}/config.json', 'w'))
r = TL.stage_restore(B, b); check('restore staged', r['ok'] and os.path.isfile(f'{B}/restore/pending.zip'), r)
r = TL.apply_pending_restore(B, '7.3', log=lambda *a: None)
check('restore applied', r and r['ok'], r)
check('state from the backup is in place', os.path.isfile(f'{B}/state/A_only.txt') and open(f'{B}/state/ledger_v7.csv').read() == open(f'{A}/state/ledger_v7.csv').read())
check('old state files are gone (not mixed)', not os.path.exists(f'{B}/state/B_only.txt'))
st = json.load(open(f'{B}/state/live/state.json'))
check('real trading is off after restore', st['mode'] == 'off' and st['events'][-1]['kind'] == 'restore', st['mode'])
check('restore event time is text like the bot\'s own events', isinstance(st['events'][-1]['t'], str) and len(st['events'][-1]['t']) == 19, st['events'][-1]['t'])
check('this computer keeps its Telegram (backup had none)', json.load(open(f'{B}/config.json'))['telegram_token'] == 'TG:other-B-token')
check('keys on this computer untouched', json.load(open(f'{B}/secrets/cex_keys.json'))['key'] == KEY)
rr = json.load(open(f'{B}/state/restored.json'))
check('restore record written', rr['live_was'] == 'live' and rr['saved_before'].startswith('backups/before_restore_'), rr)
pre = zipfile.ZipFile(f'{B}/{rr["saved_before"]}')
check('state before the restore was saved (with keys, local only)', 'state/B_only.txt' in pre.namelist() and 'secrets/cex_keys.json' in pre.namelist())
check('pending file moved to applied', not os.path.exists(f'{B}/restore/pending.zip') and any(f.startswith('applied_') for f in os.listdir(f'{B}/restore')))
check('second start does nothing', TL.apply_pending_restore(B, '7.3', log=lambda *a: None) is None)
# a rejected file does not touch anything
open(f'{B}/restore/pending.zip', 'wb').write(b'not a zip'); r = TL.apply_pending_restore(B, '7.3', log=lambda *a: None)
check('bad pending file is rejected and the state stays', r and not r['ok'] and os.path.isfile(f'{B}/state/A_only.txt'), r)

# 4. daily automatic backup, once a day, kept 14
for i in range(20): open(f'{B}/backups/auto_2020-01-{i+1:02d}.zip', 'wb').write(b'x')
r1 = TL.auto_backup(B, '7.3'); r2 = TL.auto_backup(B, '7.3'); autos = sorted(f for f in os.listdir(f'{B}/backups') if f.startswith('auto_'))
check('auto backup made once a day', r1 and r2 is None, (r1, r2))
check('auto backups pruned to 14', len(autos) == 14 and autos[-1].startswith('auto_' + time.strftime('%Y')), autos[-2:])
check('auto backup has no keys', 'secrets/cex_keys.json' not in zipfile.ZipFile(f'{B}/backups/{autos[-1]}').namelist())
lb = TL.list_backups(B); check('list of backups', len(lb['backups']) >= 15 and lb['restored'], len(lb['backups']))
check('saved backup readable by name only', TL.read_backup_file(B, autos[-1]) and TL.read_backup_file(B, '../config.json') is None)

# 5. export for Claude: everything, secrets removed
def scrub(t):
    for v in (KEY, SECRET, TGT, '4242'): t = t.replace(v, '***')
    return t
import gzip as _gz
for st_, nm_ in (('bitstamp', '2026-01-01_trades1s.csv.gz'), ('bitstamp', '2026-01-02_trades1s.csv.gz'), ('binance', '2026-01-02_book10s.csv.gz'), ('liq', '2025-12-30_liq.csv.gz')):
    os.makedirs(f'{A}/data/record/{st_}', exist_ok=True)
    with _gz.open(f'{A}/data/record/{st_}/{nm_}', 'wt') as g_: g_.write('t,o\n1,2\n')
ex, m = TL.export_for_claude(A, '7.3', scrub, dict(perf=dict(x=1), live=dict(note=f'key {KEY}')))
ze = zipfile.ZipFile(io.BytesIO(ex)); en = ze.namelist(); allt = b''.join(ze.read(n) for n in en)
check('export has README, views, files, code fingerprints', all(x in en for x in ('README_FOR_CLAUDE.json', 'views/perf.json', 'views/live.json', 'files_listing.json', 'code_sha256.json', 'files/state/ledger_v7.csv', 'files/config.json')), en[:12])
check('export has no key, secret or token anywhere', not any(x.encode() in allt for x in (KEY, SECRET, TGT)))
check('export has no secrets file', not any(n.startswith('files/secrets') for n in en))
check('export is not a backup', not TL.check_backup(ex)[0])
check('7.6: export carries the recording of the last two days only, as gzip', all(f'record_sample/{x}' in en for x in ('bitstamp/2026-01-01_trades1s.csv.gz', 'bitstamp/2026-01-02_trades1s.csv.gz', 'binance/2026-01-02_book10s.csv.gz')) and 'record_sample/liq/2025-12-30_liq.csv.gz' not in en and _gz.decompress(ze.read('record_sample/binance/2026-01-02_book10s.csv.gz')) == b't,o\n1,2\n', [x for x in en if 'record' in x])
bk_, bm_ = TL.make_backup(A, '7.6'); check('7.6: the recording is not in a backup (size)', not any('data/record' in n for n in zipfile.ZipFile(io.BytesIO(bk_)).namelist()))

# 6. order ledger
L = TL.orders_ledger(A, {'v7': f'{A}/state/ledger_v7.csv'}, json.load(open(f'{A}/state/live/state.json')), dict(fm=.001, ft=.001), 'binance')
pap = [x for x in L if x['src'] == 'נייר']; real = [x for x in L if x['src'] == 'אמיתי']
check('ledger has paper and real rows', len(pap) == 2 and len(real) == 1, (len(pap), len(real)))
check('paper fee estimated (taker/maker)', abs(pap[0]['fee'] - pap[0]['usd'] * .001) < 1e-6 and pap[0]['fee_est'])
check('real row has the exchange fee and status', real[0]['fee'] == .055 and real[0]['status'] == 'בוצעה' and real[0]['part'] == 'ליבה', real[0])
check('sorted newest first', L[0]['t'] >= L[-1]['t'])

# 7. execution quality and prediction quality
E = TL.execution_quality(json.load(open(f'{A}/state/live/state.json')))
check('execution: slippage vs mid at send (buy below mid is negative)', E['fills'] == 1 and E['slip_bp_mean'] < 0 and E['mins_median'] == 5.0, E)
pp = f'{A}/state/predictions.csv'
open(pp, 'w').write('key,kind,made,due,h,rule,set,side,prob,p,lo,hi,level,ref,y,outcome\n' + ''.join(f'k{i},range,2026-01-01,2026-01-02,,1d,frozen,low,30.0,,,,1,1,,{1 if i % 10 < 3 else 0}\n' for i in range(100)))
Q = TL.prediction_quality(pp)
check('prediction quality: said 30%, happened 30%', Q and Q[0]['n'] == 100 and Q[0]['happened_pct'] == 30.0 and Q[0]['said_pct'] == 30.0, Q[:1])

# 8. expected range
a, m_, z_ = TL.expect_at(0), TL.expect_at(91), TL.expect_at(400)
check('expected range: 100 at day 0, table at 91, capped at a year', a['p50'] == 100. and m_['p50'] == 105.9 and z_['p90'] == 211.6, (a, m_, z_))
mid = TL.expect_at(45); check('expected range between horizons is between them', 100 < mid['p50'] < 105.9 and mid['p10'] < 100 < mid['p90'], mid)

# 9. a heavy child dies with its parent (Linux here; on Windows a Job Object does the same)
if os.path.exists('/proc'):
    code = f"import sys,time; sys.path.insert(0, {os.path.join(here, '..', 'app')!r}); import tools as TL; TL.run([sys.executable, '-c', 'import time; time.sleep(120)'], timeout=300)"
    p = subprocess.Popen([sys.executable, '-c', code]); time.sleep(2)
    kids = subprocess.run(['pgrep', '-P', str(p.pid)], capture_output=True, text=True).stdout.split()
    os.kill(p.pid, signal.SIGKILL); p.wait(); time.sleep(1)
    alive = [k for k in kids if os.path.exists(f'/proc/{k}') and open(f'/proc/{k}/stat').read().split()[2] != 'Z']
    check('child job ends when the engine is killed', kids and not alive, (kids, alive))
r = TL.run([sys.executable, '-c', 'print(42)'], timeout=30); check('run returns output like subprocess.run', r.returncode == 0 and r.stdout.strip() == '42')
try: TL.run([sys.executable, '-c', 'import time; time.sleep(30)'], timeout=1); check('timeout raises', False)
except subprocess.TimeoutExpired: check('timeout raises and kills the child', True)

for h in (A, B): shutil.rmtree(h, ignore_errors=True)
print('RESULT', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}')
