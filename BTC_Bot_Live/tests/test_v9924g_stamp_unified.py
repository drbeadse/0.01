"""9.9.24: the Unified System Snapshot (app/unified.py) and the stamp on orders as the snapshot sees it.
Held here: the completeness check fails LOUDLY. A page whose view is not in the snapshot, a view that failed when it was collected,
a page the engine serves without a file, a page file the engine does not serve, a GET route that is neither collected nor left out
for a written reason, a lesson without its source, and an order of the last 30 days without a stamp and without a reason: each one
alone turns ok to False and is named. And the real package: every page the engine serves has its file, the six new pages are in the
menu of every page, and the chart's 7 old keys were not touched.
A throwaway folder and the package's own files: no internet, no keys, no engine."""
import os, sys, re, io, json, time, zipfile, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.join(here, '..'); APP = os.path.join(PKG, 'app'); sys.path.insert(0, APP)
import unified as U, stamp as SP, tf28 as TF
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:400]); (None if c else fails.append(n))
NOW = 1_800_000_000.
def near_ok(a, b, tol=1e-9): return a is not None and abs(a - b) <= tol

# ---------------------------------------------------------------- a small system that is whole
ENG = """
EXPORT_SKIP=('/api/tools',)
class H:
    def do_GET(self):
        for k in ('monitor','alpha','beta'):
            if self.path=='/'+k: return 1
        if self.path.startswith('/api/tools/export'): return 2
        if self.path.startswith('/api/candles'): return 3
        for a,fn in (('/api/one',1),('/api/two',2),('/api/perf',3)):
            pass
    def do_POST(self):
        if self.path=='/api/secret/post': return 9
"""
def home(pages=None, drop=()):
    h = tempfile.mkdtemp(prefix='u24_'); a = os.path.join(h, 'app'); os.makedirs(a)
    P = dict(monitor="<script>fetch('/api/one').then(1);fetch( \"/api/perf?days=3\" );fetch('/api/tools/export')</script>", alpha="<script>fetch(`/api/two`);fetch('/api/candles?tf=1h')</script>", beta='<p>no views</p>', index="<script>fetch('/api/one')</script>")
    P.update(pages or {})
    for k, v in P.items():
        if k not in drop: open(os.path.join(a, k + '.html'), 'w', encoding='utf-8').write(v)
    open(os.path.join(a, 'mod.py'), 'w').write('x = 1\n')
    json.dump({'test_a.py': {'pass': 5, 'fail': 0}, '_total': 5, '_failed': 0, '_made': 'x'}, open(os.path.join(a, 'test_results.json'), 'w'))
    json.dump(dict(n=3, caught=3, missed=0, rows=[], made='x'), open(os.path.join(a, 'mutation_report.json'), 'w'))
    for d in ('state/measure', 'learn/x', 'data/hist', 'data/live'): os.makedirs(os.path.join(h, *d.split('/')))
    open(os.path.join(h, 'state', 'measure', 'summary.json'), 'w').write('{"ok": true}'); open(os.path.join(h, 'data', 'hist', 'btc.sqlite'), 'w').write('x' * 100)
    return h, a
VIEWS = dict(api_one=dict(a=1), api_two=[1, 2], perf=dict(p=1))
LV = dict(lessons=[dict(id='L1', src='gap', key='gap:rule_a1_core0', status='shadow', n_samples=40), dict(id='L2', src='errors', key='errors:late:core', status='proposed')])
STP = SP.for_order(SP.for_plan(None, now=NOW), 'core', 37.)
ORD = [dict(acct='live', cid='c1', placed=NOW - 3600, sleeve='core', stamp=STP), dict(acct='live', cid='c0', placed=NOW - 40 * 86400, sleeve='core')]
PG = ['monitor', 'alpha', 'beta']
def comp(h, a, views=VIEWS, pages=PG, eng=ENG, lv=LV, orders=ORD, since=NOW - 7200, on=True, off=()): return U.completeness(h, a, views, pages, eng, lv, orders, since, on, off, now=NOW)
h, a = home(); C = comp(h, a)
check('1a. a whole system: ok, nothing missing', C['ok'] is True and C['missing'] == [] and C['n_missing'] == 0, C['missing'])
check('1b. every page is listed with every view it reads; a view with a query string is found under its own name', [(p['page'], [(v['view'], v['state']) for v in p.get('views', [])]) for p in C['pages']]
      == [('monitor', [('api_one', 'ok'), ('perf', 'ok'), ('api_tools_export', 'skipped')]), ('alpha', [('api_candles', 'skipped'), ('api_two', 'ok')]), ('beta', [])], C['pages'])
check('1c. every GET route of the engine is in the snapshot or has a written reason; POST routes are not GET routes', {r['url']: r['state'] for r in C['routes']} == {'/api/one': 'ok', '/api/two': 'ok', '/api/perf': 'ok', '/api/tools/export': 'skipped', '/api/candles': 'skipped'}
      and all(r['why'] for r in C['routes'] if r['state'] == 'skipped'), C['routes'])
check('1d. modules with sha256, test results, mutation report, folders, lessons and orders are all in the check', {m['file'] for m in C['modules']} >= {'mod.py', 'monitor.html'} and all(len(m['sha256']) == 64 for m in C['modules'])
      and C['tests']['tests'] == dict(total=5, n_failed=0, files=1, failed={}, made='x') and C['tests']['mutation'] == dict(total=3, caught=3, missed=0, made='x')
      and {f['path'] for f in C['folders']} >= {'state/measure', 'learn/x', 'data/hist'} and len(C['lessons']) == 2 and len(C['orders']) == 1, (C['tests'], C['folders']))
f_h = next(f for f in C['folders'] if f['path'] == 'data/hist')
check('1e. the history store is listed with its size and not copied, with the reason; an order older than 30 days is outside the check', f_h['bytes'] == 100 and f_h['copied'] is False and f_h['why_not_copied'] and [o['cid'] for o in C['orders']] == ['c1'] and C['orders'][0]['stamped'] is True and C['orders'][0]['grade'] == 'D')
check('1f. the counts', C['counts']['pages'] == 3 and C['counts']['page_views'] == 5 and C['counts']['routes'] == 5 and C['counts']['routes_in'] == 3 and C['counts']['routes_skipped'] == 2 and C['counts']['orders_stamped'] == 1 and C['counts']['lessons'] == 2, C['counts'])

# ---------------------------------------------------------------- each thing taken away is caught and named
def miss(c, *words): return (c['ok'] is False) and any(all(w in m for w in words) for m in c['missing'])
c = comp(h, a, views={k: v for k, v in VIEWS.items() if k != 'api_one'}); check('2a. a view a page reads is not in the snapshot: not ok, the page and the view are named (and the route)', miss(c, 'page:monitor', '/api/one') and miss(c, 'route:/api/one'), c['missing'])
c = comp(h, a, views=dict(VIEWS, api_two=dict(error='boom'))); check('2b. a view that failed when it was collected ({error}) is not "there"', miss(c, 'page:alpha', '/api/two', 'נכשלה') and len(c['missing']) == 1, c['missing'])
c = comp(h, a, views=dict(VIEWS, api_two=dict(error='x', rows=[]))); check('2c. a view that has an error field among its own fields is a view', c['ok'] is True)
h5, a5 = home(pages=dict(beta="<script>fetch('/api/do', {method:'POST', body:'{}'});fetch('/api/two');fetch('/api/one',{cache:'no-store'})</script>")); c = comp(h5, a5); pb = next(p for p in c['pages'] if p['page'] == 'beta')
check('2c2. a fetch sent with method POST is an action: listed for its page, never asked for as a view', c['ok'] is True and pb['actions'] == ['/api/do'] and [v['url'] for v in pb['views']] == ['/api/one', '/api/two'] and U.page_actions(a5)['beta'] == ['/api/do'], pb)
c = comp(h, a, pages=PG + ['gamma']); check('2d. a page the engine serves without a file', miss(c, 'page:gamma', 'אין קובץ'), c['missing'])
h2, a2 = home(pages=dict(delta='<p>x</p>')); c = comp(h2, a2); check('2e. a page file the engine does not serve (index is the engine\'s own root page and is not counted)', miss(c, 'page:delta', 'לא מגיש') and len(c['missing']) == 1, c['missing'])
c = comp(h, a, eng=ENG.replace("('/api/perf',3)", "('/api/perf',3),('/api/newthing',4)")); check('2f. a new GET route nobody collected and nobody explained', miss(c, 'route:/api/newthing', 'סיבת דילוג') and len(c['missing']) == 1, c['missing'])
c = comp(h, a, eng='nothing here'); check('2g. an engine source without routes is not "whole"', miss(c, 'routes:'), c['missing'])
c = comp(h, a, lv=dict(lessons=LV['lessons'] + [dict(id='L3', key='k'), dict(id='L4', src='gap')])); check('2h. a lesson without the kind of its source or without its signature', miss(c, 'lesson:L3') and miss(c, 'lesson:L4') and len(c['missing']) == 2, c['missing'])
o2 = ORD + [dict(acct='live', cid='c2', placed=NOW - 600, sleeve='bid')]
c = comp(h, a, orders=o2); check('2i. an order of the last 30 days without a stamp and without a reason', miss(c, 'order:c2') and len(c['missing']) == 1, c['missing'])
c1 = comp(h, a, orders=o2, since=NOW - 60); c2 = comp(h, a, orders=o2, on=False); c3 = comp(h, a, orders=o2, since=None)
check('2j. the reasons an order may have no stamp: it was sent before the engine began to stamp, or the switch is off', c1['ok'] and c2['ok'] and c3['ok'] and 'לפני' in c1['orders'][1]['why'] and 'כבוי' in c2['orders'][1]['why'] and 'לפני' in c3['orders'][1]['why'], (c1['orders'], c2['orders']))
os.remove(os.path.join(a, 'mutation_report.json')); c = comp(h, a); check('2k. no mutation report on this computer', miss(c, 'tests:mutation_report.json'), c['missing'])
shutil.rmtree(os.path.join(h, 'learn')); c = comp(h, a); check('2l. a folder the bot writes is gone', miss(c, 'state:learn'), c['missing'])
open(os.path.join(h, 'state', 'measure', 'summary.json'), 'w').write('{broken'); c = comp(h, a); check('2m. a part of 9.9.24 whose file cannot be read', miss(c, 'part:measure'), c['missing'])
prt = {p['part']: p for p in comp(h2, a2, off=('gap',))['parts']}
check('2n. a part that did not run yet is reported as not written (not as an error); a part switched off says so', prt['measure'].get('at') and prt['measure']['ok'] is True and prt['hist28']['missing'] is True and prt['gap']['off'] is True and len(prt) == len(U.PARTS) == 8, prt)

# ---------------------------------------------------------------- the rules of the reasons
check('3a. the longest reason wins; "/api/" is only the bare root, never a reason for everything', U.skip_why('/api/hist28/candles') == dict(U.SKIP_WHY)['/api/hist28/candles'] and U.skip_why('/api/measure/frame?tf=h1') == dict(U.SKIP_WHY)['/api/measure/frame']
      and U.skip_why('/api/') and U.skip_why('/api/one') is None and U.skip_why('/api/measure') is None and U.skip_why('/api/hist28') is None and U.skip_why('/api/lessons') is None and U.skip_why('/api/gap') is None and U.skip_why('/api/unified') is None and U.skip_why('/api/stamp') is None)
check('3b. the name of a view: the engine\'s own name where it has one', U.view_name('/api/perf?x=1') == 'perf' and U.view_name('/api/lessons') == 'api_lessons' and U.view_name('/api/measure/frame') == 'api_measure_frame')
check('3c. pages_of reads the tuple of the GET handler; routes_of reads only the GET handler', U.pages_of(ENG) == PG and '/api/secret/post' not in U.routes_of(ENG) and U.pages_of('x') == [])

# ---------------------------------------------------------------- the snapshot on disk and the ZIP
h3, a3 = home(); scrub = lambda s: s.replace('SECRETKEY', '***')
S = U.build(h3, '9.9.24', dict(VIEWS, api_one=dict(a='SECRETKEY')), PG, ENG, scrub=scrub, lessons_view=LV, orders=ORD, stamp_since=NOW - 7200, now=NOW)
sm = json.load(open(os.path.join(h3, 'state', 'unified', 'summary.json'), encoding='utf-8')); lt = open(os.path.join(h3, 'state', 'unified', 'latest.json'), encoding='utf-8').read()
check('4a. build writes the check (what the page reads, without the views) and the whole snapshot; the three steps of the order are in it', S['ok'] and sm['ok'] is True and 'views' not in sm and sm['version'] == '9.9.24' and sm['n_views'] == 3 and len(sm['order']) == 3
      and 'ברוטו' in sm['order'][0] and 'נטו' in sm['order'][1] and 'בר-מימוש' in sm['order'][2] and '"views"' in lt and U.view(h3)['ok'] is True)
check('4b. secrets are removed by the engine\'s scrub before anything is written', 'SECRETKEY' not in lt and '***' in lt)
z = zipfile.ZipFile(io.BytesIO(U.zip_bytes(h3, S, scrub))); nm = z.namelist(); top = json.loads(z.read('UNIFIED_SNAPSHOT.json'))
check('4c. the ZIP: the check first, a file for every view, the parts of 9.9.24, scrubbed', nm[0] == 'UNIFIED_SNAPSHOT.json' and {'views/api_one.json', 'views/api_two.json', 'views/perf.json', 'parts/state/measure/summary.json'} <= set(nm) and 'views' not in top
      and top['completeness']['ok'] is True and b'SECRETKEY' not in z.read('views/api_one.json'), nm)
S2 = U.build(h3, '9.9.24', {}, PG, ENG, now=NOW, save=False); v0 = U.view(tempfile.mkdtemp())
check('4d. a snapshot with nothing in it says how many things are missing; before the first build the page is told so', S2['ok'] is False and 'חסרים' in S2['headline'] and v0['ok'] is False and v0['never'] is True and U.digest(v0) and U.digest(sm))
src_u = open(os.path.join(APP, 'unified.py'), encoding='utf-8').read()
check('4e. ok is computed from the list of what is missing, in one place', src_u.count('ok=not missing') == 1 and "ok=comp['ok']" in src_u and re.search(r'(?<!exist_)ok=True', src_u) is None)

# ---------------------------------------------------------------- the real package
eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(); pages = U.pages_of(eng); NEW = ['hist28', 'candlex', 'measure', 'gap', 'lessons', 'unified']
check('5a. the engine serves 44 pages, the six new ones last, and every one has its file (V0.03: + the control page, last; V0.11 stage 1 P58: + the rules page after it)', ((len(pages) == 44 and pages[-6:] == NEW) or (len(pages) == 45 and pages[-7:-1] == NEW and pages[-1] == 'control') or (len(pages) == 46 and pages[-8:-2] == NEW and pages[-2:] == ['control', 'rules'])) and all(os.path.exists(os.path.join(APP, p + '.html')) for p in pages), (len(pages), pages[-8:]))
files = sorted(f[:-5] for f in os.listdir(APP) if f.endswith('.html'))
check('5b. no page file the engine does not serve', sorted(pages + ['index']) == files, set(files) ^ set(pages + ['index']))
navs = {}
for f in files:
    s = open(os.path.join(APP, f + '.html'), encoding='utf-8').read(); navs[f] = s[s.index('<!--NAV-->'):s.index('<!--/NAV-->')]
check('5c. the menu is the same in all 45 pages, and it links to the six new pages (lessons also in the top row)', len(set(navs.values())) == 1 and all(f'href="/{p}"' in navs['index'] for p in NEW) and '<a class="top" href="/lessons"' in navs['index'] and ('id="ui-ver">9.9.24<' in navs['index'] or 'id="ui-ver">V0.01<' in navs['index'] or 'id="ui-ver">V0.02<' in navs['index'] or 'id="ui-ver">V0.03<' in navs['index'] or 'id="ui-ver">V0.04<' in navs['index'] or 'id="ui-ver">V0.05<' in navs['index'] or 'id="ui-ver">V0.06<' in navs['index'] or 'id="ui-ver">V0.07<' in navs['index'] or 'id="ui-ver">V0.08<' in navs['index'] or 'id="ui-ver">V0.09<' in navs['index'] or 'id="ui-ver">V0.10<' in navs['index'] or 'id="ui-ver">V0.11<' in navs['index']))
routes = U.routes_of(eng)
check('5d. the new GET routes exist, and every one is collected or has a reason', {'/api/hist28', '/api/hist28/candles', '/api/candlex', '/api/measure', '/api/measure/frame', '/api/gap', '/api/lessons', '/api/stamp', '/api/unified', '/api/tools/unified'} <= set(routes), [r for r in routes if '28' in r or 'uni' in r])
pf = U.page_fetches(APP)
check('5e. every view a page reads is a route of the engine', all(any(u == r or u.startswith(r.rstrip('/') + '/') or r.startswith(u) for r in routes) for us in pf.values() for u in us), [(k, u) for k, us in pf.items() for u in us if not any(u == r or u.startswith(r.rstrip('/') + '/') or r.startswith(u) for r in routes)])
check('5f. the six new pages read their own saved views', all(f'/api/{p}' in pf[p] for p in ('hist28', 'measure', 'gap', 'lessons', 'unified')) and '/api/stamp' in pf['unified'], {p: pf[p] for p in NEW})
ids_ok = []
for p in NEW:
    s = open(os.path.join(APP, p + '.html'), encoding='utf-8').read(); ids = set(re.findall(r'id="([^"]+)"', s)); used = set(re.findall(r"\$\('([a-zA-Z0-9_]+)'\)", s)); ids_ok.append((p, sorted(used - ids)))
check('5g. in the six new pages every element the script fills exists', all(not m for _, m in ids_ok), ids_ok)
check('5h. the chart: the 7 old keys are exactly as they were; the 21 new frames go to the full-history store by their safe ids', "TF={'1m':('1min',3*1440),'5m':('5min',30*288),'15m':('15min',90*96),'1h':('1h',2*365*24),'4h':('4h',6*365*6),'1d':('1D',20000),'1w':('7D',3000)}" in eng
      and 'r28_=x28_chart(tf,t0,t1)' in eng)
js = open(os.path.join(APP, 'charts.js'), encoding='utf-8').read(); x28 = re.findall(r"\['([a-z]+[0-9]+)', '[^']+', [0-9]+\]", js)
check('5i. charts.js offers exactly the 21 frames the 7 buttons do not have, and each is one of the 28', len(x28) == 21 and len(set(x28)) == 21 and {TF.name_of(x) for x in x28} == set(TF.NAMES) - {'1m', '5m', '15m', '1h', '4h', '1d', '1w'}
      and "var tfs = o.tfs || ['1m', '5m', '15m', '1h', '4h', '1d', '1w']" in js, x28)
check('5j. the stamp an order carries counts as a stamp in the check; an order of an unknown sleeve still gets a record with the reason', U.orders_check([dict(cid='a', placed=NOW, stamp=SP.for_order(None, 'zzz', 5))], now=NOW)[0][0]['stamped'] is True and 'אין חותמת' in SP.for_order(None, 'zzz', 5)['basis'])
# ---------------------------------------------------------------- the card of 9.9.24 in every page of 9.9.23
import subprocess, requirements as RQ
KINDS = dict(overview='index monitor perf scorecard accounts', live='live', ai='ai', plan='plan future targets steps scenarios', orders='orders', risk='portfolio risk safety', errors='errors opps missed loop learning',
             ready='factory ready requirements registry audit', frames='timeframes history data timemachine swings analog forecasts engine9 lab playbook', system='machine tools help')
want = {nm: k for k, names in KINDS.items() for nm in names.split()}; got = {}
for f in files:
    s = open(os.path.join(APP, f + '.html'), encoding='utf-8').read(); m = re.findall(r'<section id="x28card" data-x28="([a-z]+)"></section><script src="/x28.js" defer></script>', s)
    if m: got[f] = m
    if f in want: b0 = s.index('<!--/NAV-->'); check(f'6a. {f}: the card stands after the page\'s own content and before its scripts', len(m) == 1 and s.index('<!--X28-->') < s.index('<script', s.index('<!--/X28-->')) and '<script' not in s[b0:s.index('<!--X28-->')], m) if not (len(m) == 1 and '<script' not in s[b0:s.index('<!--X28-->')]) else None
check('6a. each of the 39 pages of 9.9.23 carries the card of 9.9.24 once, with the role of the page; the six new pages are the full views and carry none', {k: v[0] for k, v in got.items()} == want and len(want) == 39 and not (set(got) & set(NEW)), set(want) ^ set(got))
xjs = open(os.path.join(APP, 'x28.js'), encoding='utf-8').read(); blocks = set(re.findall(r"\n  B\.([a-z]+) = function", xjs)); kinds_js = re.search(r"var KINDS = \{(.*?)\n  \};", xjs, flags=re.S).group(1)
used = set(re.findall(r"'([a-z]+)'", re.sub(r"\{[^{}]*\}", '', kinds_js))); kn = set(re.findall(r"(\w+): \[", kinds_js))
check('6b. x28.js has a role for every kind a page asks for, and every block a role names exists', kn == set(KINDS) and used <= blocks and len(blocks) >= 16, (kn ^ set(KINDS), used - blocks))
node = shutil.which('node')
if node: r = subprocess.run([node, '--check', os.path.join(APP, 'x28.js')], capture_output=True, text=True); check('6c. x28.js parses (node --check)', r.returncode == 0, r.stderr[-300:])
check('6d. the card reads one saved view and its only action is the a / c switch, sent with the page\'s token and no phrase', xjs.count("fetch('/api/") == 2 and "fetch('/api/x28'" in xjs and "fetch('/api/lessons/mode', { method: 'POST'" in xjs and 'X-Bot-Token' in xjs and 'confirm' not in xjs
      and "'/x28.js'" in eng and "('/api/x28',x28_view)" in eng)
check('6e. the three steps of the order are named in the card of every role that shows a percent, and "no realizable percent" is shown as an answer', "B.order = function" in xjs and all("'order'" in ln for ln in kinds_js.split('\n') if any(k + ':' in ln for k in ('plan', 'errors', 'frames', 'risk'))) and "'אין'" in xjs)
ids = [r_[0] for r_ in RQ.R]; RS = RQ.status(dict(version='x'), home=PKG); st = {r_['id']: r_ for r_ in RS['rows']}
check('6f. the requirements page: rows 113 to 125 for 9.9.24, each with its proof and its test file, and a state even before anything ran', all(f'ח{i}' in ids for i in range(113, 126)) and len(ids) == len(set(ids)) == 125 and all(st[f'ח{i}']['state'] not in ('—', '') and st[f'ח{i}']['detail'] and st[f'ח{i}']['tests'] for i in range(113, 126)),
      [(i, st[f'ח{i}']['state']) for i in range(113, 126)])
RS2 = RQ.status(dict(version='x', x24=dict(hist=dict(ok=True, minutes=8_000_000, days=5500, last='x', file_mb=600., verify=True, frames=28), measure=dict(ok=True, frames=28, alive=[], bar=3.9), lessons=dict(on=True, mode='a', mode_he='a', n=4, in_force=2, repeats=1), stamp=dict(on=False), unified=dict(ok=False, headline='חסרים 2'))), home=PKG); s2 = {r_['id']: r_ for r_ in RS2['rows']}
check('6g. their state follows the parts: no realizable percent is said as an answer, mode a is "working", a stamp switched off says so, an incomplete snapshot is a warning', 'תשובה חוקית' in s2['ח113']['detail'] and s2['ח116']['state'] == 'עובד' and s2['ח120']['state'] == 'עובד' and 'חזרות על טעות שיש לה לקח בתוקף: 1' in s2['ח120']['detail']
      and s2['ח121']['state'] == 'כבוי בהגדרה' and s2['ח124']['state'] == 'אזהרה', {k: (s2[k]['state'], s2[k]['detail'][:60]) for k in ('ח113', 'ח120', 'ח121', 'ח124')})
hc = open(os.path.join(PKG, 'HISTORY.cmd'), 'rb').read()
check('6h. HISTORY.cmd: the store by hand (build, update, verify, stats, export, basis, fetch), Windows line ends, the bot\'s own Python', all(w.encode() in hc for w in ('build', 'update', 'verify', 'stats', 'export', 'basis', 'fetch', 'app\\histstore.py', 'runtime\\python\\python.exe')) and b'\r\n' in hc and b'\n' not in hc.replace(b'\r\n', b''))
import missed as MS
check('6i. the missed report keeps its fixed 0.51% and fixed rule exactly, and gets the measured rule only when a measurement is given', MS.NEED == 2 * .0025 + .0001 and 'measured=None' in open(os.path.join(APP, 'missed.py'), encoding='utf-8').read() and near_ok(MS.measured_rule([100., 100.], [100., 101.2], [100., 100.5], .01, .0055, .006), (.01 - .0055) * 100)
      and near_ok(MS.measured_rule([100., 100.], [101.5, 100.4], [100., 100.2], .01, .0055, .006), (100.2 / 100 - 1 - .006) * 100))
for d in (h, h2, h3, h5): shutil.rmtree(d, ignore_errors=True)
print(f'\nFAILED {len(fails)}: {fails}' if fails else '\nALL PASS'); sys.exit(1 if fails else 0)
