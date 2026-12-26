"""9.9.9: the liveness watch of the learning jobs, the complete export, and the last open fixes of the 9.9.8 audit.
No internet, no keys, no real orders."""
import os, sys, time, json, tempfile, zipfile, io, re
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import liveness as LIV, tools as TL
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()

# ---------------------------------------------------------------- 1. is every learning job alive
h = tempfile.mkdtemp(); os.makedirs(f'{h}/state'); os.makedirs(f'{h}/data/ranges'); now = 1_800_000_000.
def touch(rel, age):
    p = os.path.join(h, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('x'); os.utime(p, (now - age, now - age))
touch('state/loop.json', 3600); touch('state/path9.json', 5 * 3600); touch('data/ranges/log.jsonl', 600)
rows = {r['name']: r for r in LIV.check(h, now - 10 * 86400, now)}
check('1a. a part that wrote inside its period is alive; one that did not write for more than 3 periods is stale; one that never wrote is "never"',
      rows['loop']['state'] == 'alive' and rows['path9']['state'] == 'stale' and rows['ranges']['state'] == 'alive' and rows['factory']['state'] == 'never', {k: v['state'] for k, v in rows.items()})
rows0 = {r['name']: r for r in LIV.check(h, now - 300, now)}
check('1b. right after a start nothing is called stale or never (a part gets 2 periods, at least 20 minutes)', all(r['state'] in ('alive', 'starting') for r in rows0.values()), {k: v['state'] for k, v in rows0.items()})
check('1c. a part switched off in the settings is not reported', 'scen' not in {r['name'] for r in LIV.check(h, now - 10 * 86400, now, off=['scen'])})
sent = []; W = LIV.Watch(h, notify=sent.append); W.step(now - 10 * 86400, now); n1 = len(sent); W.step(now - 10 * 86400, now + 60); n2 = len(sent)
touch('state/path9.json', 0); W.step(now - 10 * 86400, now + 120); back = [m for m in sent if 'חזר' in m]
W2 = LIV.Watch(h, notify=sent.append); n3 = len(sent); W2.step(now - 10 * 86400, now + 180)
check('1d. one message when a part stops, none while it stays stopped, one when it is back; a restart does not repeat what was told',
      n1 >= 2 and n2 == n1 and len(back) == 1 and len(sent) == n3 and any('path9' in m or 'מנוע הניבוי' in m for m in sent[:n1]), (n1, n2, len(back), len(sent) - n3))
v = W.view(); check('1e. the view: every row with its state, last write, period and what stops; one sentence on top', v['rows'] and not v['ok'] and v['bad'] >= 1 and 'לא עובדות' in v['text'], v['text'])
check('1f. every stamp is a place a module of the bot really writes', all(any(os.path.basename(rel.rstrip('/')).split('.')[0] in src(f) for f in os.listdir(APP) if f.endswith('.py') and f != 'liveness.py') for _, _, rel, _, _ in LIV.PARTS),
      [rel for _, _, rel, _, _ in LIV.PARTS if not any(os.path.basename(rel.rstrip('/')).split('.')[0] in src(f) for f in os.listdir(APP) if f.endswith('.py') and f != 'liveness.py')])
es = src('engine.py')
# V0.11 (S0-27, engine_safety.ops_isolated): the same call, run by ops_call in a thread of its own with a limit
check('1g. the engine checks every minute (its own switch), serves /api/liveness, and the learning page shows the table',
      ("if ES('liveness_watch'): LVW.step(STARTED,off=liveness_off())" in es or "if ES('liveness_watch'): ops_call('liveness',lambda: LVW.step(STARTED,off=liveness_off()))" in es)
      and "('/api/liveness',lambda: LVW.view())" in es
      and "ex['liveness']=LVW.view()" in es and 'id="livetb"' in src('learning.html'))

# ---------------------------------------------------------------- 2. the export holds everything
for rel, txt in (('state/loop.json', '{"a":1}'), ('data/scen/decisions.jsonl', '{"d":1}\n'), ('data/factory/state.json', '{}'), ('data/learning/debrief.jsonl', '{}\n'), ('data/horizons/bands.jsonl', '{}\n'),
                 ('data/forward/f4.jsonl', '{}\n'), ('data/newthing/x.csv', 'a,b\n'), ('data/historical/big.csv', 'x' * 1000), ('data/record/s/2026-12-01_t.csv.gz', 'zz'), ('state/lab/live.pkl', 'bin'),
                 ('app/test_results.json', '{"ok":true}'), ('KNOWN_LIMITS.txt', 'limits'), ('state/secret.json', '{"api_key":"SECRETKEY123"}')):
    p = os.path.join(h, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(txt)
scrub = lambda s: s.replace('SECRETKEY123', '***')
b, man = TL.export_for_claude(h, 'vTEST', scrub, dict(live=dict(explain=dict(text='x')), api_loop=dict(ok=1), liveness=dict(ok=True)))
z = zipfile.ZipFile(io.BytesIO(b)); names = set(z.namelist())
need = ('files/data/scen/decisions.jsonl', 'files/data/factory/state.json', 'files/data/learning/debrief.jsonl', 'files/data/horizons/bands.jsonl', 'files/data/forward/f4.jsonl', 'files/data/newthing/x.csv',
        'files/app/test_results.json', 'files/KNOWN_LIMITS.txt', 'views/api_loop.json', 'views/liveness.json', 'PROMPT_FOR_CLAUDE.md', 'README_FOR_CLAUDE.json')
check('2a. the export holds every folder the bot writes (also one added later), the tests\' result, the research files, every view, and the prompt (9.9.8: three folders and 38 views)',
      all(n in names for n in need), [n for n in need if n not in names])
ni = {x['path']: x['why'] for x in man['not_included']}
check('2b. what is left out is listed with the reason: the public price history, the recordings (their sample is in), binary state files', 'data/historical' in ni and 'data/record' in ni and 'state/lab/live.pkl' in ni
      and not any(n.startswith('files/data/historical') for n in names), list(ni)[:6])
pr = z.read('PROMPT_FOR_CLAUDE.md').decode(); allb = b''.join(z.read(n) for n in names if n.startswith('files/state'))
check('2c. the prompt says what the system is, where to look first, what is in and what is not; keys are removed', 'views/liveness.json' in pr and 'מה לא נכנס' in pr and 'data/historical' in pr and b'SECRETKEY123' not in allb)
urls = None
m_ = re.search(r"EXPORT_SKIP=\(([^)]*)\)", es); skip = eval('(' + m_.group(1) + ')')
pages = set()
for f in os.listdir(APP):
    if f.endswith('.html'): pages |= set(re.findall(r"fetch\('(/api/[a-zA-Z0-9_/]+)'", open(os.path.join(APP, f), encoding='utf-8').read()))
urls = sorted(u for u in pages if not any(x in u for x in skip))
check('2d. the views of the export are taken from the pages themselves: every /api view a page reads is asked, so a new page is in without a list',
      'for u_ in export_api_urls():' in es and len(urls) >= 35 and all(u in urls for u in ('/api/loop', '/api/factory', '/api/learning', '/api/errors', '/api/registry', '/api/scen', '/api/portfolio', '/api/audit')), len(urls))

# ---------------------------------------------------------------- 3. the last open fixes
check('3a. the live lab\'s daily inputs run also when the missed-opportunity audit fails (9.9.8: a failing audit silently stopped the lab)', "if 'r' in locals(): lab_daily(CUR['m'],r['days'])" in es)
check('3b. a deposit is invested by the core at once, not at the next daily decision', "a deposit is invested by the core at once" in src('livebot.py'))
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('3c. the switch is in config.example.json, on, and explained', cx['engine_safety'].get('liveness_watch') is True and 'engine_safety.liveness_watch' in cx.get('_doc_9.9.9', {}))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
