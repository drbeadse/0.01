"""V0.03: one history from every earlier folder, backup and export (lineage.py). Each version installed in a new folder started from
nothing; now the days and records of the older folders are added (never overwriting a newer one), the paper series are joined at the
seam with a day of zero return for every family and for V7 alike, the real account is joined by time, order id and cid, lessons by their
key, and a source is merged once. Pickles, keys, settings, tokens and paths that leave their folder are never read."""
import os, sys, io, json, zipfile, tempfile, shutil, csv
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import lineage as LN, loop as LP
fails = []; TMP = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))
def W(root, rel, data):
    p = os.path.join(root, *rel.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb' if isinstance(data, bytes) else 'w', **({} if isinstance(data, bytes) else dict(encoding='utf-8'))).write(data)
def R(root, rel): return open(os.path.join(root, *rel.split('/')), encoding='utf-8').read()
def J(root, rel): return json.loads(R(root, rel))


def folder(days, start_value, version, live_rows, extra=None, source_only=False):
    """a bot folder whose paper accounts start at 1000 on its first day (as every fresh install did)"""
    f = tempfile.mkdtemp(); TMP.append(f)
    W(f, 'app/engine.py', f"PKG='BTC_Bot_Live_v{version}.zip'\n")
    led = dict(v7=[[d, round(start_value * (1 + .01 * i), 6), 50.] for i, d in enumerate(days)], fam=[[d, round(start_value * (1 + .02 * i), 6)] for i, d in enumerate(days)])
    W(f, 'state/loop.json', json.dumps(dict(ledger=led, decisions=[dict(t=days[0] + ' 00:00', family='fam', action='x')])))
    W(f, 'state/run.json', '{}')
    W(f, 'state/history_v7.csv', 't,v7,v6,px\n' + ''.join(f'{d} 12:00:00+00:00,{start_value * (1 + .01 * i)},{start_value},{50000 + i}\n' for i, d in enumerate(days)))
    W(f, 'state/live/journal.csv', 't,mode,kind,sleeve,side,qty,price,usd,fee,cid,note,cycle\n' + ''.join(f'{t},live,fill,harvest,buy,0.0003,48000,14.4,0,{c},,\n' for t, c in live_rows))
    W(f, 'state/live/equity.csv', 't,equity,usd,btc,price,start_equity\n' + ''.join(f'{1796000000 + 86400 * i},{56 + i},{56 + i},0,48000,56\n' for i, _ in enumerate(days)))
    W(f, 'state/live/exchange_history.json', json.dumps(dict(rows={c: dict(oid=c, cid=c) for _, c in live_rows}, n=len(live_rows), upto=0)))
    W(f, 'state/live/state.json', json.dumps(dict(mode='live', costs=[dict(t=t, cid=c, mode='live', fee=0., fee_rate=0., rest=True) for t, c in live_rows])))
    W(f, 'state/predictions.csv', 'key,kind,made\n' + ''.join(f'k_{d},range,{d}\n' for d in days))
    W(f, 'state/events.csv', ''.join(f'{d} 01:00:00\t0\tevent {d}\n' for d in days))
    W(f, 'state/consensus.jsonl', ''.join(json.dumps(dict(day=d, rows=[])) + '\n' for d in days))
    W(f, 'state/decisions/2026-12.jsonl', ''.join(json.dumps(dict(cycle_id=f'c{d}', bar=d)) + '\n' for d in days))
    W(f, 'state/lessons/lessons.json', json.dumps(dict(mode='c', seq=1, lessons={'L1': dict(id='L1', key=f'k-{version}', status='promoted')})))
    if source_only:
        import datetime as dt_
        W(f, 'data/record/2025-11-01_book10s.csv.gz', b'old'); W(f, f"data/record/{(dt_.date.today() - dt_.timedelta(days=2)).isoformat()}_book10s.csv.gz", b'new')
        W(f, 'data/forward/f4.jsonl', '{"x":1}\n')
        W(f, 'state/secret.pkl', b'never read'); W(f, 'learn/oos.pkl', b'never read'); W(f, 'data/forward/model.pkl', b'never read'); W(f, 'secrets/cex_keys.json', '{"key":"k"}'); W(f, 'config.json', '{"telegram_token":"t"}'); W(f, 'state/token.txt', 'theirs')
    for k, v in (extra or {}).items(): W(f, k, v)
    return f


# the current folder: 9.9.24 from 9.12; an older one: 9.9.23 from 7.12 to 9.12 (one overlapping day)
# V0.11 (S0-24, continuity.live_strict): the real account's files come only from a folder of the same main account, so this folder holds the
# same key as the older one (1g-1i check the merge by that key; a folder with no keys takes them only from the folder it continued)
cur = folder(['2026-12-09', '2026-12-10', '2026-12-11'], 1000., '9.9.24', [('2026-12-10 08:11:38', 'blha1'), ('2026-12-11 03:00:46', 'blha2')], extra={'secrets/cex_keys.json': '{"key":"k"}'})
old = folder(['2026-12-07', '2026-12-08', '2026-12-09'], 1000., '9.9.23', [('2026-12-08 10:00:00', 'blx9'), ('2026-12-10 08:11:38', 'blha1')], source_only=True)
v7_before = J(cur, 'state/loop.json')['ledger']['v7']
run = LN.merge_all(cur, log=lambda *a: None, srcs=[('folder', old)])
L = J(cur, 'state/loop.json'); v7 = L['ledger']['v7']; fam = L['ledger']['fam']
check('1a. the loop: each family gets the days before its first day here (7.12 and 8.12), not the overlapping 9.12', [r[0] for r in v7] == ['2026-12-07', '2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11'], v7)
check('1b. nothing here changed: the current days are exactly as they were', v7[2:] == v7_before, (v7[2:], v7_before))
check('1c. the older piece is scaled so it meets the first day here: the seam day is a zero return for the family and for V7 alike',
      abs(v7[1][1] - v7[2][1]) < 1e-6 and abs(fam[1][1] - fam[2][1]) < 1e-6 and abs(v7[0][1] / v7[1][1] - 1000. / 1010.) < 1e-9, (v7[:3], fam[:3]))
check('1d. the exposure travels with the day; where each day came from is kept beside the ledger (not inside it)', v7[0][2] == 50. and L['lineage']['v7']['days_from'] == {'9.9.23': 2} and L['lineage']['v7']['seams'] == ['2026-12-09'])
check('1e. the weekly decisions are joined', len(L['decisions']) == 2)
h = list(csv.reader(io.StringIO(R(cur, 'state/history_v7.csv'))))
check('1f. the paper history: older rows in front, value columns scaled at the seam, the price column not', [r[0][:10] for r in h[1:]] == ['2026-12-07', '2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11']
      and abs(float(h[2][1]) - 1000.) < 1e-6 and h[1][3] == '50000', h[:4])
j = list(csv.reader(io.StringIO(R(cur, 'state/live/journal.csv'))))
check('1g. the real account\'s journal: the older fill is added once, the fill both folders hold is not doubled, by time', [r[9] for r in j[1:]] == ['blx9', 'blha1', 'blha2'], [r[9] for r in j[1:]])
st = J(cur, 'state/live/state.json')
check('1h. the fills\' costs (the measured fee reads them): the older live fill joins by cid, without a double', sorted(c['cid'] for c in st['costs']) == ['blha1', 'blha2', 'blx9'] and st['mode'] == 'live')
check('1i. the exchange\'s order history joins by order id', sorted(J(cur, 'state/live/exchange_history.json')['rows']) == ['blha1', 'blha2', 'blx9'])
import glob as _gl
_imp = _gl.glob(os.path.join(cur, 'state', 'decisions', 'imported', '*', '2026-12.jsonl'))
# V0.11 (S0-25, continuity.safe_chains): the decision record is a hash chain, so the older folder's lines are kept as they are beside it
# (state/decisions/imported/<folder>/), not interleaved into this folder's chain
check('1j. append-only records (forecasts, events, the board) get the older rows, sorted by time; the decision record keeps its own lines and the older one is imported beside it',
      R(cur, 'state/predictions.csv').count('\n') == 6 and R(cur, 'state/events.csv').splitlines()[0].startswith('2026-12-07') and R(cur, 'state/consensus.jsonl').count('\n') == 5
      and R(cur, 'state/decisions/2026-12.jsonl').count('\n') == 3 and len(_imp) == 1 and open(_imp[0], encoding='utf-8').read().count('\n') == 3, (R(cur, 'state/decisions/2026-12.jsonl').count('\n'), _imp))
ls = J(cur, 'state/lessons/lessons.json')['lessons']
check('1k. lessons join by their key with a new id; one the user promoted in the old folder comes back "ready" (promoting is a click)',
      len(ls) == 2 and any(x.get('key') == 'k-9.9.23' and x['status'] == 'ready' and x['id'] == 'L2' and x.get('imported') for x in ls.values()), ls)
check('1l. result folders and recent recordings that are not here are copied (a recording older than 14 days is not)', os.path.exists(os.path.join(cur, 'data', 'forward', 'f4.jsonl')) and not os.path.exists(os.path.join(cur, 'data', 'record', '2025-11-01_book10s.csv.gz'))
      and len(os.listdir(os.path.join(cur, 'data', 'record'))) == 1, os.listdir(os.path.join(cur, 'data')))
check('1m. never read: pickles (also inside folders that are copied: learn/, data/), keys, settings, the page token', not os.path.exists(os.path.join(cur, 'state', 'secret.pkl')) and not os.path.exists(os.path.join(cur, 'learn', 'oos.pkl')) and not os.path.exists(os.path.join(cur, 'data', 'forward', 'model.pkl')) and os.listdir(os.path.join(cur, 'secrets')) == ['cex_keys.json'] and R(cur, 'secrets/cex_keys.json') == '{"key":"k"}' and not os.path.exists(os.path.join(cur, 'config.json')) and not os.path.exists(os.path.join(cur, 'state', 'token.txt')))
src = run['sources'][0]
check('1n. the run says what each source added, with its version', src['version'] == '9.9.23' and src['total'] > 0 and src['added'].get('state/loop.json') == 5 and not src['added'].get('_errors'), src)      # 2 days x 2 families + 1 decision

snap = {p: R(cur, p) for p in ('state/loop.json', 'state/live/journal.csv', 'state/predictions.csv', 'state/events.csv')}
r2 = LN.merge_all(cur, log=lambda *a: None, srcs=[('folder', old)]); r3 = LN.merge_all(cur, log=lambda *a: None, srcs=[('folder', old)], force=True)
check('2a. a source is merged once; forcing it again adds nothing', r2['sources'] == [] and r3['sources'][0]['total'] == 0 and all(R(cur, p) == v for p, v in snap.items()))

# ---- 3. zips: a backup (state/... at the root) and an export for Claude (files/state/...)
def zipof(f, pre='', evil=False):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w')
    for root, _, files in os.walk(f):
        for x in files:
            rel = os.path.relpath(os.path.join(root, x), f).replace(os.sep, '/')
            if not rel.startswith('app/'): z.write(os.path.join(root, x), pre + rel)
    if evil: z.writestr(pre + '../evil.txt', 'x')
    z.close(); return b.getvalue()
older = folder(['2026-12-05', '2026-12-06'], 1000., '9.9.22', [('2026-12-05 09:00:00', 'blz1')])
c2 = folder(['2026-12-09', '2026-12-10'], 1000., '0.03', [])
zp = os.path.join(tempfile.mkdtemp(), 'export.zip'); TMP.append(os.path.dirname(zp)); open(zp, 'wb').write(zipof(older, 'files/', evil=True))
r = LN.merge_all(c2, log=lambda *a: None, srcs=[('zip', zp)]); v7z = J(c2, 'state/loop.json')['ledger']['v7']
check('3a. an export zip (files/state/...) is read: its days come in front', [x[0] for x in v7z][:2] == ['2026-12-05', '2026-12-06'] and r['sources'][0]['total'] > 0, v7z)
check('3b. a path that leaves its folder (../) is never written', not os.path.exists(os.path.join(os.path.dirname(c2), 'evil.txt')) and not os.path.exists(os.path.join(c2, '..', 'evil.txt')))
bad = LN.stage_zip(c2, b'not a zip'); bad2 = LN.stage_zip(c2, zipof(tempfile.mkdtemp())); bad3 = LN.stage_zip(c2, zipof(older, evil=True))
good = LN.stage_zip(c2, zipof(older))
check('3c. the page\'s import: not a zip, a zip without state, or one with a path that leaves its folder, is refused; a backup is kept for the next start', not bad['ok'] and not bad2['ok'] and not bad3['ok'] and good['ok']
      and os.path.exists(os.path.join(c2, 'restore', 'lineage', good['name'])) and ('zip', os.path.join(c2, 'restore', 'lineage', good['name'])) in LN.sources(c2, folders=False))

# ---- 4. a family whose rule changed takes no day from before the change
c3 = folder(['2026-12-09'], 1000., '0.03', []); o3 = folder(['2026-12-07', '2026-12-08'], 1000., '9.9.23', [])
LN.merge_all(c3, log=lambda *a: None, srcs=[('folder', o3)], since={'fam': '9.9.24'}); L3 = J(c3, 'state/loop.json')
check('4a. FAM_SINCE: a family whose rule changed in 9.9.24 takes no day from 9.9.23 (and says why); the others do', len(L3['ledger']['fam']) == 1 and len(L3['ledger']['v7']) == 3
      and L3['lineage']['fam']['refused'][0]['version'] == '9.9.23', L3.get('lineage'))
check('4b. the table exists in loop.py and names only real families', isinstance(LP.FAM_SINCE, dict) and all(k in LP.FAM for k in LP.FAM_SINCE))

# ---- 5. where the sources come from
b0 = tempfile.mkdtemp(); TMP.append(b0); os.makedirs(os.path.join(b0, 'baseline', '2026-12-11', 'state'))
check('5a. the package\'s baseline folder is a source; earlier folders only when asked (the tests never read a neighbour)', LN.sources(b0, folders=False) == [('baseline', os.path.join(b0, 'baseline', '2026-12-11'))])
eng = open(os.path.join(here, '..', 'app', 'engine.py'), encoding='utf-8').read()
# V0.08: the call adds foreign=... (continuity.lineage_foreign), so its start is what is checked
check('5b. the engine merges at start, after the continuation and before anything reads state, with the families\' table',
      eng.index("LINEAGE=LIN.merge_all(HOME,print,since=LP.FAM_SINCE,srcs=LIN.sources(HOME,folders=UPG.continue_on(HOME)") < eng.index('SUP=HLT.Supervisor(') and "('/api/lineage',lineage_view)" in eng and "self.path.startswith('/api/lineage/import')" in eng)
for t in TMP: shutil.rmtree(t, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
