"""V0.02: the full backup (backup.full). Until V0.01 a backup carried state, data/collect and learn only: the forward tests, the factory,
the scenario engine, the portfolio loop, the ranges, the horizons, the point-in-time record (all under data/) and the recordings and
the time machine were lost on a restore. Now every folder the bot made goes in; public data that is downloaded again stays out and
the manifest says so; the recordings and the time machine go in by day and are merged on restore. Switch off = V0.01."""
import os, sys, io, json, zipfile, tempfile, shutil, datetime as dt
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import tools as TL
fails = []; HOMES = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))

today = dt.date.today(); D = lambda k: (today - dt.timedelta(days=k)).isoformat()
RESULTS = ('forward/f4.jsonl', 'factory/results.jsonl', 'scen/decisions.jsonl', 'portfolio/loop.jsonl', 'ranges/log.jsonl', 'horizons/bands.jsonl', 'pit/x.json', 'tfsim/latest.json', 'newfolder/later.json')


def make_home(tag):
    h = tempfile.mkdtemp(prefix=f't002b_{tag}_'); HOMES.append(h)
    for d in ('state/live', 'state/snapshots', 'learn', 'secrets', 'data/collect', 'data/record/cex', 'data/historical', 'data/hist', 'data/coins'): os.makedirs(f'{h}/{d}', exist_ok=True)
    json.dump(dict(port=8765, telegram_token='TG:secret', telegram_chat_id='1'), open(f'{h}/config.json', 'w'))
    json.dump(dict(key='K', secret='S'), open(f'{h}/secrets/cex_keys.json', 'w'))
    json.dump(dict(mode='live', orders={}), open(f'{h}/state/live/state.json', 'w')); open(f'{h}/learn/m.json', 'w').write('{}')
    open(f'{h}/data/collect/fng.csv', 'w').write('t\n1\n'); open(f'{h}/data/live_1min.csv', 'w').write('t\n')
    for r in RESULTS:
        os.makedirs(os.path.dirname(f'{h}/data/{r}'), exist_ok=True); open(f'{h}/data/{r}', 'w').write(tag)
    for k in (0, 1, 5, 13, 20, 60):
        open(f'{h}/data/record/cex/{D(k)}_book10s.csv.gz', 'wb').write(b'r' * 100); open(f'{h}/state/snapshots/{D(k)}.jsonl.gz', 'wb').write(b's' * 50)
    open(f'{h}/data/historical/big.csv.gz', 'wb').write(b'x' * 5000); open(f'{h}/data/hist/btc.sqlite', 'wb').write(b'q' * 3000); open(f'{h}/data/coins/BTC.csv.gz', 'wb').write(b'c' * 10)
    return h


A = make_home('A'); TL.BACKUP_CFG.update(full=True, record_days=14, auto_record_days=2, snapshot_days=14)
b, man = TL.make_backup(A, '0.02'); z = zipfile.ZipFile(io.BytesIO(b)); N = set(z.namelist())

# ---- 1. what goes in
check('1a. every result folder under data/ is in (forward tests, factory, scenarios, portfolio, ranges, horizons, pit, tfsim)', all(f'data/{r}' in N for r in RESULTS[:-1]), sorted(N))
check('1b. a folder a later version adds goes in by itself', 'data/newfolder/later.json' in N)
check('1c. state, learn, data/collect, the live minutes and config are in, as before', all(x in N for x in ('state/live/state.json', 'learn/m.json', 'data/collect/fng.csv', 'data/live_1min.csv', 'config.json')))
rec = sorted(n for n in N if n.startswith('data/record/')); snp = sorted(n for n in N if n.startswith('state/snapshots/'))
check('1d. the recordings of the last 14 days only (days 0, 1, 5, 13 in; 20 and 60 out)', rec == sorted(f'data/record/cex/{D(k)}_book10s.csv.gz' for k in (0, 1, 5, 13)), rec)
check('1e. the time machine of the last 14 days only', snp == sorted(f'state/snapshots/{D(k)}.jsonl.gz' for k in (0, 1, 5, 13)), snp)
check('1f. public data and the rebuilt store stay out', not any(n.startswith(('data/historical', 'data/hist/', 'data/coins')) for n in N))
check('1g. no keys, and the Telegram token blanked, without include_keys', 'secrets/cex_keys.json' not in N and 'TG:secret' not in z.read('config.json').decode())
L = man.get('left_out') or {}
check('1h. the manifest says what is out and why: public folders with their size, older days of recordings and time machine', man.get('full') is True and set(L.get('public') or {}) == {'data/historical', 'data/hist', 'data/coins'}
      and (L.get('older_days') or {}).get('data/record', {}).get('files') == 2 and (L.get('older_days') or {}).get('state/snapshots', {}).get('files') == 2 and 'data/forward' in man.get('folders', []), L)
ba, _ = TL.make_backup(A, '0.02', record_days=2); ra = sorted(n for n in zipfile.ZipFile(io.BytesIO(ba)).namelist() if n.startswith('data/record/'))
check('1i. the daily automatic backup keeps 2 days of recordings (14 of them do not fill the disk)', ra == sorted(f'data/record/cex/{D(k)}_book10s.csv.gz' for k in (0, 1)), ra)
r_ = TL.auto_backup(A, '0.02'); za = zipfile.ZipFile(os.path.join(A, r_['path']))
check('1j. auto_backup itself uses those 2 days', sorted(n for n in za.namelist() if n.startswith('data/record/')) == ra)

# ---- 2. restore: check, merge of the day folders, replace of the rest
ok, info = TL.check_backup(b)
check('2a. the full backup passes the restore check', ok, info)
B = make_home('B'); open(f'{B}/data/record/cex/2020-01-01_book10s.csv.gz', 'wb').write(b'old'); open(f'{B}/state/snapshots/2020-01-01.jsonl.gz', 'wb').write(b'old')
open(f'{B}/data/forward/B_only.jsonl', 'w').write('B')
TL.stage_restore(B, b); r = TL.apply_pending_restore(B, '0.02', log=lambda *a: None)
check('2b. restored', r and r.get('ok'), r)
check('2c. this computer\'s older recordings and time machine days stay (merged, not replaced)', os.path.exists(f'{B}/data/record/cex/2020-01-01_book10s.csv.gz') and os.path.exists(f'{B}/state/snapshots/2020-01-01.jsonl.gz'))
check('2d. the backup\'s days are there', all(os.path.exists(f'{B}/data/record/cex/{D(k)}_book10s.csv.gz') for k in (0, 13)))
check('2e. the other folders are replaced as a whole (nothing from the old state mixed in)', not os.path.exists(f'{B}/data/forward/B_only.jsonl') and open(f'{B}/data/forward/f4.jsonl').read() == 'A')
check('2f. real trading is off after a restore, as always', json.load(open(f'{B}/state/live/state.json'))['mode'] == 'off')
bad = io.BytesIO()
with zipfile.ZipFile(bad, 'w') as zb:
    zb.writestr('backup_manifest.json', json.dumps(dict(bot=TL.BOT, kind='backup'))); zb.writestr('data/historical/x.csv', 'x')
check('2g. a backup that writes into a public folder is refused', not TL.check_backup(bad.getvalue())[0])
bad = io.BytesIO()
with zipfile.ZipFile(bad, 'w') as zb:
    zb.writestr('backup_manifest.json', json.dumps(dict(bot=TL.BOT, kind='backup'))); zb.writestr('data/../app/engine.py', 'x')
check('2h. a path out of the folder is refused', not TL.check_backup(bad.getvalue())[0])

# ---- 3. switch off = V0.01
TL.BACKUP_CFG['full'] = False; b0, m0 = TL.make_backup(A, '0.02'); N0 = set(zipfile.ZipFile(io.BytesIO(b0)).namelist())
check('3a. backup.full off: state, data/collect and learn only, no recordings, no time machine (V0.01)', not any(n.startswith(('data/forward', 'data/record', 'state/snapshots')) for n in N0)
      and 'data/collect/fng.csv' in N0 and m0.get('full') is False, sorted(N0)[:20])
TL.BACKUP_CFG['full'] = True
eng = open(os.path.join(here, '..', 'app', 'engine.py'), encoding='utf-8').read()
check('3b. the engine reads config.json "backup"', "TL.BACKUP_CFG.update({k_:v_ for k_,v_ in (conf.get('backup') or {}).items() if k_ in TL.BACKUP_CFG})" in eng)
for h in HOMES: shutil.rmtree(h, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
