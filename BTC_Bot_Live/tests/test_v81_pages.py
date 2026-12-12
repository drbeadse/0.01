"""8.1: the memory gate on a 4 GB computer, the design system and charts on every page, the orders archive and the exchange history
rows, and the new requirements rows. Inline scripts of every page are syntax-checked with node when it is installed."""
import os, sys, json, re, time, tempfile, subprocess, shutil
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = os.path.join(H, 'app'); sys.path.insert(0, A)
import health as HLT, tools as TL, requirements as RQ
R = []; fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:240]); R.append(dict(name=n, ok=bool(c))); (None if c else fails.append(n))
# ---- 1. memory gate (8.0 postponed every heavy job all day on the user's 4 GB PC: 350-1050 MB free, 6 GB commit free)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state')
J = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=657, commit_free_mb=5981, total_mb=4007))
ok, why, mode = J.allow('brain', 400.); check('user PC numbers (657 MB free, 5981 MB commit): the daily brain runs, part from the page file', ok and mode == 'paged', (ok, why, mode))
ok, why, mode = J.allow('learner', 1200.); check('the learning layer too (1200 MB estimate)', ok and mode == 'paged', (ok, mode))
J2 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=200, commit_free_mb=5981))
ok, why, mode = J2.allow('brain', 400.); check('8.2: below 250 MB physical free it still runs, at the minimal size, with the reason', ok and mode == 'tight' and J2._scale == .25 and 'מינימלי' in why, why)
J3 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=657, commit_free_mb=900))
ok, why, mode = J3.allow('brain', 400.); check('8.2: commit almost exhausted: runs at half size (and a MemoryError is retried smaller)', ok and mode == 'lite' and J3._scale == .5, (why, mode))
J4 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=3000, commit_free_mb=5000)); check('plenty of RAM: runs in RAM', J4.allow('brain', 400.)[2] == 'ram')
J5 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=200, commit_free_mb=1100)); J5.jobs['swing'] = dict(waiting_since=time.time() - 4 * 3600)
ok, why, mode = J5.allow('swing', 400.); check('8.2: nothing waits any more: with 200 MB free it runs at the minimal size', ok and mode == 'tight', (ok, mode))
ran = []; J6 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=657, commit_free_mb=5981)); J6.run('opps', lambda: ran.append(1), tries=0)
check('Heavy.run actually runs it and records the mode', ran == [1] and J6.jobs['opps'].get('last_mode') == 'paged', J6.jobs.get('opps'))
os.environ['BOT_TEST_COMMIT_MB'] = '777'; m = HLT.memory(); os.environ.pop('BOT_TEST_COMMIT_MB')
check('memory(): commit headroom reported (test override)', m.get('commit_free_mb') == 777, m)
# ---- 2. design system and charts on every page
pages = sorted(f for f in os.listdir(A) if f.endswith('.html'))
for f in ('ui.css', 'ui.js', 'charts.js', 'vendor/lightweight-charts.js', 'vendor/LICENSE-lightweight-charts.txt', 'vendor/NOTICE.txt'):
    check(f'file {f} is in the package', os.path.isfile(os.path.join(A, f)) and os.path.getsize(os.path.join(A, f)) > 100, f)
check('lightweight-charts is the real library (> 100 KB)', os.path.getsize(os.path.join(A, 'vendor', 'lightweight-charts.js')) > 100000)
bad = [p for p in pages if open(os.path.join(A, p), encoding='utf-8').read().count('id="appbar"') != 1]
check(f'every page ({len(pages)}) has one top bar', not bad, bad)
bad = [p for p in pages if not all(x in open(os.path.join(A, p), encoding='utf-8').read() for x in ('/ui.css', '/ui.js', '/charts.js', '/help.js'))]
check('every page loads ui.css, ui.js, charts.js and help.js', not bad, bad)
need = {'orders.html': ('id="chips"', 'id="ochart"', 'id="sumb"', 'f_nc', 'extras(F)'), 'history.html': ('id="ha_chart"', 'haLoad', '/api/history_all'),
        'live.html': ('id="harvest"', 'hvSet', 'hv_lots', 'hv_shadow' if False else 'hv_sh_lots', 'live_chart', 'eq_chart', '/api/live/harvest'), 'index.html': ('ix_chart', 'ix_real')}
for p, keys in need.items():
    s = open(os.path.join(A, p), encoding='utf-8').read(); miss = [k for k in keys if k not in s]
    check(f'{p}: the 8.1 blocks are there', not miss, miss)
node = shutil.which('node')
if node:
    errs = {}
    for p in pages + ['ui.js', 'charts.js']:
        s = open(os.path.join(A, p), encoding='utf-8').read()
        scripts = re.findall(r'<script(?![^>]*src=)[^>]*>(.*?)</script>', s, flags=re.S) if p.endswith('.html') else [s]
        for i, sc in enumerate(scripts):
            fn = os.path.join(home, f'chk_{p}_{i}.js'); open(fn, 'w', encoding='utf-8').write(sc)
            r = subprocess.run([node, '--check', fn], capture_output=True, text=True)
            if r.returncode != 0: errs[f'{p}#{i}'] = r.stderr[-300:]
    check('every inline script and the shared scripts parse (node --check)', not errs, errs)
else: check('node is not installed here: script syntax not checked (the browser check covers it)', True)
# ---- 3. the orders archive and the exchange history across all pairs
d = tempfile.mkdtemp()
open(f'{d}/orders_archive.jsonl', 'w', encoding='utf-8').write(json.dumps(dict(cid='blha1', sleeve='harvest', side='buy', type='Limit', tif='GTC', qty=.0002, price=65000., filled=.0002, avg=65000., fee=.0325, status='filled', placed=1794665000.)) + '\n')
json.dump(dict(rows={'1': dict(oid='1', cid='blha1', pair='BTC-USD', side='buy', status='filled', qty=.0002, filled=.0002, avg=65000., t=1794665000000, mine=True, sleeve='harvest'),
                     '2': dict(oid='3687034', cid='1788006070419', pair='JASMY-USD', side='buy', status='open', qty=3045., filled=0, price=.0029, t=1788006070419, mine=False, open=True)}), open(f'{d}/exchange_history.json', 'w'))
rows = TL.live_extra_rows(d, [])
check('archive: the archived harvest order is listed once', sum(1 for r in rows if r['id'] == 'blha1') == 1 and any(r['part'] == 'קציר טווח' for r in rows), [(r['id'], r['part']) for r in rows])
j = [r for r in rows if r.get('pair') == 'JASMY-USD']
check('exchange history: the JASMY-USD order made on the site is listed, open, from the site', len(j) == 1 and j[0]['status'] == 'פתוחה' and 'אתר' in j[0]['part'], j)
rows2 = TL.live_extra_rows(d, ['blha1']); check('an order already listed is not repeated', not any(r['id'] == 'blha1' for r in rows2))
# ---- 4. requirements
st = RQ.status(dict(version='8.1', live=dict(harvest=dict(mode='shadow', shadow=dict(stats=dict(closed=2), lots=[]))), health=dict(memory=dict(ok=True, free_mb=600, total_mb=4007, commit_free_mb=5900), jobs={})), home=H)
ids = [r['id'] for r in st['rows']]
check('requirements: ח31-ח38 are in the registry', all(f'ח{i}' in ids for i in range(31, 39)), [i for i in ids if i >= 'ח3'])
r31 = next(r for r in st['rows'] if r['id'] == 'ח31'); check('ח31 shows the harvest shadow state', r31['state'] == 'בצל', r31)
json.dump(R, open(os.path.join(H, 'tests', 'last_v81_pages.json'), 'w'), ensure_ascii=False, indent=1)
print('passed', len(R) - len(fails), 'of', len(R)); sys.exit(1 if fails else 0)
