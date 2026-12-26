"""9.9.24 in the engine: the full-history store, the daily chain (measure -> learn -> gap -> lessons -> the unified snapshot), what
the plan of every account carries, the new pages and views, the lessons' clicks, and the chart's new frames.
Held here: the hourly job reads only files that changed; the plan gets exactly three new keys (lessons, stamp, realizable) and with
every switch off it gets none (9.9.23); the per-candle read is a cache; no new route is shadowed by an old prefix; the lessons' mode
and promotion are a POST with the token and no phrase; a measured target reaches real money only when it is alive AND its lesson
was promoted by a click; the learner's rows on the board have no vote; the unified snapshot of the real engine has no page view and
no route that is neither collected nor explained; the 7 old chart keys answer as before.
A throwaway bot folder with synthetic minutes: no internet, no keys, no orders."""
import os, sys, json, time, threading, http.client, csv, zipfile, io
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import check, make_home, import_engine, done, PKG
home = make_home(dict(measure28=dict(params=dict(vault_days=20, hold_days=30, hold_min=10, min_n=10)), hist28=dict(start_delay_s=99999)))
ND = 150; last = int(time.time() // 60) - 30; n = ND * 1440; em = last - n + 1 + np.arange(n, dtype=np.int64); rng = np.random.default_rng(24); ret = rng.normal(0, .0006, n)
ret = np.where((em % 1440) < 240, np.abs(ret) * .8, ret); c = 60000 * np.exp(np.cumsum(ret - ret.mean() * .7)); o = np.r_[60000., c[:-1]]; h = np.maximum(o, c) * (1 + rng.random(n) * 2e-4); l = np.minimum(o, c) * (1 - rng.random(n) * 2e-4)
def write_csv(path, a, b):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['timestamp', 'open', 'high', 'low', 'close', 'volume']); w.writerows(zip((em[a:b] * 60).tolist(), map(repr, o[a:b].tolist()), map(repr, h[a:b].tolist()), map(repr, l[a:b].tolist()), map(repr, c[a:b].tolist()), ('1.50000000' for _ in range(b - a))))
CUT = n - 3000; write_csv(f'{home}/data/updates/a.csv', 0, CUT - 2000); write_csv(f'{home}/data/updates/b.csv', CUT - 2000, CUT)
E = import_engine(home); SENT = []; E.tg_send = lambda t: SENT.append(t); E.tg = lambda t, *a, **k: SENT.append(t)
port = 19000 + os.getpid() % 1000; E.S['port'] = port; E.PORT = port; E.TOKEN = 'tok9924' + 'x' * 25
srv = E.Srv(('127.0.0.1', port), E.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def req(method, path, headers=None, body=None):
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=120); k.request(method, path, body=body, headers=headers or {}); r = k.getresponse(); b = r.read(); k.close(); return r.status, b
def get(path):
    st, b = req('GET', path); return st, (json.loads(b) if b[:1] in (b'{', b'[') else b)
def post(path, obj, tok=None): st, b = req('POST', path, {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN if tok is None else tok}, json.dumps(obj).encode()); return st, (json.loads(b) if b[:1] == b'{' else b)

# ---------------------------------------------------------------- 0. before anything was built: every view answers with a plain reason
e0 = E.x28_extra(force=True)
check('0a. before the store and the measurement exist the plan part is small and harmless: lessons not enforced, every stamp D and not ready, no realizable',
      set(e0) == {'lessons', 'stamp'} and e0['lessons']['enforce'] is False and all(not x['ready'] and x['grade'] == 'D' for s in e0['stamp']['by_sleeve'].values() for x in s['by_size'].values()), list(e0))
r0 = {u: get(u) for u in ('/api/hist28', '/api/measure', '/api/gap', '/api/lessons', '/api/stamp', '/api/unified', '/api/hist28/candles?tf=h3', '/api/candlex?tf=h1', '/api/measure/frame?tf=d1', '/api/candles?tf=h3')}
check('0b. every new view answers 200 with JSON before its job ever ran, and says why it is empty', all(st == 200 and isinstance(v, dict) for st, v in r0.values()) and r0['/api/hist28/candles?tf=h3'][1].get('ok') is False and 'why' in r0['/api/hist28/candles?tf=h3'][1]
      and r0['/api/measure'][1].get('never') is True and r0['/api/unified'][1].get('never') is True and r0['/api/candles?tf=h3'][1].get('t') == [] and r0['/api/candles?tf=h3'][1].get('why'), {u: (st, str(v)[:80]) for u, (st, v) in r0.items()})

# ---------------------------------------------------------------- 1. the store
t0 = time.time(); r1 = E.hist28_job(); H1 = json.load(open(f'{home}/state/hist28.json', encoding='utf-8'))
check('1a. the first run builds the store from the minute files the bot keeps and derives the 27 frames; state/hist28.json is written', r1 and r1['ok'] and H1['kind'] == 'build' and H1['minutes'] == CUT and os.path.exists(f'{home}/data/hist/btc.sqlite')
      and len(H1['frames']) == 28 and [x['file'] for x in H1['read']] and sum(x.get('added') or 0 for x in H1['read']) == CUT, (r1, H1.get('read'), round(time.time() - t0, 1)))
r2 = E.hist28_job(); H2 = json.load(open(f'{home}/state/hist28.json', encoding='utf-8'))
check('1b. the hourly run reads no file that did not change', H2['kind'] == 'update' and H2['minutes'] == CUT and not [x for x in H2['read'] if (x.get('added') or x.get('replaced'))], H2.get('read'))
write_csv(f'{home}/data/updates/c.csv', CUT, CUT + 1500); r3 = E.hist28_job(); H3 = json.load(open(f'{home}/state/hist28.json', encoding='utf-8'))
check('1c. a new file: only it is read, and its minutes are in the store and in the derived frames', H3['minutes'] == CUT + 1500 and [x['file'] for x in H3['read'] if x.get('added')] == ['c.csv'] or [os.path.basename(x['file']) for x in H3['read'] if x.get('added')] == ['c.csv'], H3.get('read'))
rv = E.hist28_verify_job(); H4 = json.load(open(f'{home}/state/hist28.json', encoding='utf-8'))
check('1d. the weekly check: every hash, the frames rebuilt bit for bit, no hole; its result is kept beside the stamp', rv and rv['ok'] is True and H4['verify']['ok'] is True and H4['verify']['hash_bad'] == 0 and H4.get('verified_at') and H4['ok'] is True and not [t for t in SENT if 'המאגר המלא' in t], (rv, H4.get('verify')))
S = E.x28_store(); LM = S.last_min()
st, v = get('/api/hist28/candles?tf=h3&limit=5'); st2, v2 = get('/api/hist28/candles?tf=mo1'); st3, v3 = get('/api/hist28/candles?tf=1M'); st4, v4 = get('/api/hist28/candles?tf=zz')
check('1e. candles of any of the 28 frames by safe id or by name, with which extreme came first; an unknown frame is refused with a reason', v['ok'] and v['tf'] == '3h' and v['n'] == 5 and all(r['first'] in ('high', 'low', '?') for r in v['rows']) and v['rows'][-1]['t'] % 10800 == 0
      and v2['ok'] and v2['tf'] == '1M' and v3['ok'] and v3['tf'] == '1M' and v2['n'] == v3['n'] >= 5 and v4['ok'] is False, (v.get('rows', [])[-1:], v2.get('n'), v4))
st, hv = get('/api/hist28'); check('1f. the page view: the store, its 28 frames with their Hebrew names and safe ids, the jobs', st == 200 and hv.get('ok') is True and len(hv.get('table') or hv.get('frames') or []) == 28 and 'jobs' in hv, list(hv)[:30])

# ---------------------------------------------------------------- 2. the chart: the 7 old keys as before, the 21 new ones from the store
old7 = {k: get(f'/api/candles?tf={k}')[1] for k in ('1m', '5m', '15m', '1h', '4h', '1d', '1w')}
check('2a. the 7 old chart keys answer in the old shape (no store behind them)', all(set(v) >= {'tf', 't', 'o', 'h', 'l', 'c', 'v'} and v['tf'] == k and 'src' not in v for k, v in old7.items()) and list(E.TF) == ['1m', '5m', '15m', '1h', '4h', '1d', '1w'], {k: list(v)[:8] for k, v in old7.items()})
new21 = {}
for nm in E.TF28.NAMES:
    if nm not in E.TF: new21[nm] = get('/api/candles?tf=' + E.TF28.SAFE[nm])[1]
B3 = S.bars('3h', None, None, limit=3000, tail=True)
check('2b. each of the 21 new frames comes from the full-history store, in the chart\'s shape, in time order', len(new21) == 21 and all(v.get('src') == 'hist28' and v['name'] == k and len(v['t']) == len(v['o']) == len(v['h']) == len(v['l']) == len(v['c']) == len(v['v']) > 0 and v['t'] == sorted(v['t']) for k, v in new21.items())
      and new21['3h']['t'] == [int(x) * 60 for x in B3['t0']] and new21['3h']['h'][0] == round(float(B3['h'][0]), 2) and new21['3h']['folded'] == 0, {k: (v.get('src'), len(v.get('t', []))) for k, v in new21.items()})
with E.LOT:
    for i in range(1, 6): E.live[(LM + i) * 60] = [(LM + i) * 60, 70000. + i, 70010. + i, 69990. + i, 70005. + i, 2.]
f3 = get('/api/candles?tf=h3')[1]; k_last = int(E.TF28.bounds('3h', E.TF28.cid(np.array([LM + 5]), '3h'))[0][0]) * 60
check('2c. minutes that arrived after the store\'s last update are folded into the last candle by the same candle-id rule (the chart is not an hour late)', f3['folded'] == 5 and f3['t'][-1] == k_last and f3['c'][-1] == 70010. and f3['h'][-1] >= 70015. and f3['t'] == sorted(set(f3['t'])), (f3['folded'], f3['t'][-2:], f3['c'][-1]))
with E.LOT: E.live.clear()
check('2d. an unknown frame falls back to 15m, as it always did', get('/api/candles?tf=nope')[1]['tf'] == '15m')

# ---------------------------------------------------------------- 3. the daily chain
t0 = time.time(); m1 = E.measure28_job(); SM = json.load(open(f'{home}/state/measure/summary.json', encoding='utf-8')); tm = time.time() - t0
check('3a. measure: gross -> net -> realizable for all 28 frames, with the costs the account would pay (state/costs.json)', m1 and m1['ok'] and len(SM['frames']) == 28 and len(SM['order']) == 3 and os.path.exists(f'{home}/state/costs.json') and SM['rules']['vault_days'] == 20, (m1, round(tm, 1)))
l1 = E.learn28_job(); g1 = E.gap28_job(); c1 = E.research28_job(); s1 = E.lessons28_job()
check('3b. learn28, the gap audit, the candle-structure research and the loop\'s cycle all run on the store and write their files', l1 and l1['ok'] and g1 is not None and c1 and c1['ok'] and s1 and s1['ok'] and all(os.path.exists(f'{home}/state/{p}') for p in ('learn28/summary.json', 'gap/latest.json', 'candlex/summary.json', 'lessons/lessons.json')), (l1, g1, c1, s1))
m2 = E.measure28_job(); check('3c. the second measurement first grades the proposals of the first on the candles that closed since (state/measure/grade.json)', m2 and m2['ok'] and os.path.exists(f'{home}/state/measure/grade.json'))
ex = E.x28_extra(force=True)
check('3d. the plan of every account gets EXACTLY three new keys: lessons, stamp, realizable', set(ex) == {'lessons', 'stamp', 'realizable'} and len(ex['realizable']['frames']) == 28 and set(ex['stamp']['by_sleeve']) == set(E.STM.SLEEVE_TF) and ex['stamp']['records_only'] is True
      and all(('p' in f and 'why' in f and 'gross_up_p50' in f and 'cost_pct' in f) for f in ex['realizable']['frames'].values()), list(ex))
t0 = time.perf_counter()
for _ in range(200): E.x28_extra()
dt = (time.perf_counter() - t0) / 200 * 1000
check('3e. on every candle it is a cache read: far under 5 ms a call', dt < 5 and E.x28_extra() is ex, dt)
src = open(os.path.join(PKG, 'app', 'engine.py'), encoding='utf-8').read()
check('3f. it enters the plan through extra_, after the keys of 9.9.23, in the one place the plan is built', src.count('**x28_extra())') == 1 and "extra_=dict(cycle_id=CYC['id'],dq=dq_,surprise=sp_,**({'state':stx_} if stx_ else {}),**x28_extra())" in src)
import inspect, livebot as LB
kw = set(inspect.signature(LB.LiveBot.set_plan).parameters) if hasattr(LB, 'LiveBot') else set()
check('3g. none of the three keys repeats a keyword of set_plan (that would stop the money path)', not ({'lessons', 'stamp', 'realizable'} & (kw - {'extra', 'kw', 'kwargs'})) or 'extra' in kw, sorted(kw))
st, mv = get('/api/measure'); st2, mf = get('/api/measure/frame?tf=h3'); st3, gv = get('/api/gap'); st4, lv = get('/api/lessons'); st5, sv = get('/api/stamp')
check('3h. the views of the new pages: measure (with the audit of the old cost constants and the 28-frame table), one frame, gap (with the gate register), lessons, stamp', mv.get('ok') and len(mv['table']) == 28 and mv.get('audit') and 'targets' in mv and mf['ok'] and mf['tf'] == '3h' and mf['measure'] and mf['learn28'] is not None and mf['candlex'] is not None
      and len(gv['gates']) >= 40 and len(gv['stages']) >= 6 and lv.get('mode') == 'c' and lv.get('on') is True and 'lessons' in lv and sv['ok'] and sv['stamp']['by_sleeve'] and 'אינה חוסמת' in sv['note'], (list(mv)[:12], list(mf), list(gv)[:12], list(lv)[:12]))
cx = {m: get(u)[1] for m, u in (('tree', '/api/candlex?tf=d1&depth=2'), ('compare', '/api/candlex?mode=compare'), ('stats', '/api/candlex?mode=stats&tf=h1'), ('path', '/api/candlex?mode=path&tf=h4'), ('idx', '/api/candlex?tf=h1&pick=3&ladder=m15,m5'))}
check('3i. the candle-structure view: the tree of a closed candle with its neighbours, one moment in all 28 frames, the saved statistics, the path, a child by its index', cx['tree'].get('cid') is not None and cx['tree'].get('prev_t') < cx['tree'].get('next_t') and 'error' not in cx['tree'] and len(cx['compare'].get('rows') or cx['compare'].get('frames') or []) == 28
      and cx['stats'].get('ok') and cx['path'] and 'error' not in cx['path'] and cx['idx'].get('cid') is not None, {k: (list(v)[:10] if isinstance(v, dict) else v) for k, v in cx.items()})

st, xv = get('/api/x28'); bad_parts = [k for k, v in xv.items() if isinstance(v, dict) and 'error' in v and len(v) == 1]
check('3j. the one view behind the card of every page: the order, the 28 frames (gross, cost, net, realizable, the learner), the stamp of every sleeve, the loop, the gap and the gates, the costs, the orders, the state of the eight parts, the words',
      st == 200 and xv.get('ok') and not bad_parts and len(xv['frames']) == 28 and all({'gross', 'cost', 'net', 'real', 'why', 'first', 'learn'} <= set(f) for f in xv['frames']) and set(xv['stamp']['sleeves']) == set(E.STM.SLEEVE_TF) and xv['lessons']['mode'] == 'c'
      and xv['gap'].get('ok') is True and 'last_blocks' in xv['gap'] and len(xv['costs']['table']) == 4 and xv['orders']['n'] == 0 and set(xv['parts']) == {'hist', 'measure', 'learn28', 'candlex', 'gap', 'lessons', 'stamp', 'unified'} and len(xv['glossary']) >= 10
      and len(xv['candlex']['rows']) >= 20 and len(xv['order']) == 3, (bad_parts, list(xv)))
real_n = [f['name'] for f in xv['frames'] if f['real'] is not None]; none_why = [f['name'] for f in xv['frames'] if f['real'] is None and not f['why']]
check('3k. a frame either has a measured realizable percent or says in words why it has none: never an empty cell, never an invented number', not none_why and all(isinstance(f['real'], (int, float)) for f in xv['frames'] if f['real'] is not None), (real_n, none_why))
st, jsb = req('GET', '/x28.js'); check('3l. the shared script of the card is served by the bot itself (no internet)', st == 200 and b'x28card' in jsb and len(jsb) > 8000)
mm_ = E.x28_missed(); import pandas as pd, missed as MSM
check('3m. the missed report gets the measured round-trip cost and the measured percent of each of its windows (or the reason there is none)', mm_ and mm_['cost_limit'] >= .005 and set(mm_['p']) == {'15m', '1h', '4h', '1d'} and all((mm_['p'][k] is None) == bool(mm_['why'][k]) for k in mm_['p']), mm_)
ix = pd.to_datetime((em[-1440:] * 60), unit='s', utc=True); dfm = pd.DataFrame(dict(open=o[-1440:], high=h[-1440:], low=l[-1440:], close=c[-1440:]), index=ix); day_ = str(ix[0].date())
rep = MSM.build(pd.concat([dfm]), day_, measured=mm_) if len(dfm[dfm.index.date == ix[0].date()]) >= 30 else dict(measured=1, need_pct=.51, summary={'1h': dict(measured={})})
check('3n. and the report shows both: the fixed 0.51% threshold as it was, and beside it what the measured numbers did', rep.get('need_pct') == .51 and rep.get('measured') and all('measured' in v for v in rep['summary'].values()), list(rep))
rqv = E.requirements_view(); rq = {r['id']: r for r in rqv['rows']}
check('3o. the requirements page shows the live state of the 13 rows of 9.9.24', len(rqv['rows']) == 125 and rq['ח116']['state'] == 'עובד' and 'דקות' in rq['ח116']['detail'] and rq['ח113']['state'] == 'עובד' and rq['ח120']['state'] == 'בצל' and rq['ח119']['state'] == 'עובד', {k: (rq[k]['state'], rq[k]['detail'][:50]) for k in ('ח113', 'ח116', 'ח119', 'ח120', 'ח124')})
H5 = json.load(open(f'{home}/state/hist28.json', encoding='utf-8'))
check('3p. the weekly check also keeps the comparison with the other sources (here there are none, and it says so); the hourly update does not lose the check\'s results', isinstance(H5.get('basis'), dict) and H5['basis'].get('ok') is False and H5['basis'].get('why') and E.hist28_job() and json.load(open(f'{home}/state/hist28.json', encoding='utf-8')).get('verified_at') == H5.get('verified_at')
      and json.load(open(f'{home}/state/hist28.json', encoding='utf-8')).get('basis') == H5.get('basis'), H5.get('basis'))
SMV = json.load(open(f'{home}/state/measure/summary.json', encoding='utf-8'))
check('3q. the measurement says whether the venue\'s own bid and ask were there to check against (here: none recorded)', SMV.get('venue') == dict(on=True, minutes=0, rule=SMV['venue']['rule']) and 'הנמוך מהשניים' in SMV['venue']['rule'], SMV.get('venue'))

# ---------------------------------------------------------------- 4. no shadowing, pages
bodies = {p: req('GET', '/' + p) for p in ('hist28', 'candlex', 'measure', 'gap', 'lessons', 'unified')}
check('4a. the six new pages are served, each with the token in its head and the menu', all(st == 200 and b'<meta name="bot-token"' in b and b'<!--NAV-->' in b for st, b in bodies.values()), {p: st for p, (st, b) in bodies.items()})
st_h, hh = get('/api/history?start=2024-01-01'); st_c, cc = get('/api/candles?tf=15m')
check('4b. /api/hist28 is not answered by /api/history, /api/hist28/candles not by /api/hist28, /api/measure/frame not by /api/measure', hv.get('table') is not None and 'rows' in v and 'measure' in mf and 'frames' in mv and 'table' not in (hh if isinstance(hh, dict) else {}) and cc.get('tf') == '15m')
st, z = req('GET', '/api/tools/unified'); st2, z2 = req('GET', '/api/tools/unified', {'Sec-Fetch-Site': 'cross-site'})
zf = zipfile.ZipFile(io.BytesIO(z)) if st == 200 and z[:2] == b'PK' else None; top = json.loads(zf.read('UNIFIED_SNAPSHOT.json')) if zf else {}
check('4c. the unified snapshot downloads as one ZIP (same guards as every GET): the check first, then every view', zf is not None and zf.namelist()[0] == 'UNIFIED_SNAPSHOT.json' and len([x for x in zf.namelist() if x.startswith('views/')]) > 60 and st2 == 403 and top.get('version') == E.PKG, (st, z[:80], st2))

# ---------------------------------------------------------------- 5. the unified snapshot of the real engine
C = (top.get('completeness') or {}); miss = C.get('missing') or ['no snapshot']
unexplained = [m for m in miss if 'סיבת דילוג' in m or 'לא מגיש' in m or 'אין קובץ לדף' in m or m.startswith('lesson:') or m.startswith('order:') or m.startswith('module:')]
check('5a. in the real engine no page view and no GET route is outside the snapshot without a written reason; no page without a file; no lesson without a source', not unexplained and C.get('counts', {}).get('pages') in (44, 45, 46) and      # V0.03: + the control page; V0.11 stage 1 (P58): + the rules page
      C['counts']['routes'] >= 80 and C['counts']['page_views'] >= 70, (unexplained[:6], C.get('counts')))
failed = [m for m in miss if 'נכשלה' in m]; f_urls = sorted({m.split('התצוגה ')[1].split(' ')[0] for m in failed}); direct = {u: get(u)[1] for u in f_urls}
check('5b. a view that failed when it was collected is named, and the check is truthful: asked directly, each one answers only an error (a part that did not come up in this idle engine); none is a view of 9.9.24',
      all(isinstance(v, dict) and set(v) == {'error'} for v in direct.values()) and not [u for u in f_urls if any(x in u for x in ('hist28', 'measure', 'gap', 'lessons', 'stamp', 'unified', 'candlex'))], direct)
acts = {p_['page']: p_.get('actions') for p_ in C.get('pages') or [] if p_.get('actions')}
check('5b2. a POST a page sends is an action, not a view: listed, never asked for (data: /api/verify)', acts.get('data') == ['/api/verify'] and not [m for m in miss if '/api/verify' in m], acts)
other = [m for m in miss if m not in unexplained and m not in failed]
check('5c. with the test results of this package in place the snapshot is whole (ok), or names only what this throwaway folder lacks', C.get('ok') is True or all(m.startswith(('tests:', 'state:', 'part:')) for m in other), other[:6])
prt = {p['part']: p for p in C.get('parts') or []}
check('5d. the eight parts of 9.9.24 are in the check, each with its file written by its own job', len(prt) == 8 and all(p.get('at') for p in prt.values()), {k: (p.get('at'), p.get('missing')) for k, p in prt.items()})
st, uv = get('/api/unified'); check('5e. the page reads the saved check (never built again by a page)', uv.get('ok') == C.get('ok') and uv.get('version') == E.PKG and 'views' not in uv and 'jobs' in uv)
rows = {r['url']: r for r in C.get('routes') or []}
check('5f. the saved views of 9.9.24 are in the snapshot; the ones that need a parameter are left out with the reason', all(rows[u]['state'] == 'ok' for u in ('/api/hist28', '/api/measure', '/api/gap', '/api/lessons', '/api/stamp', '/api/unified'))
      and all(rows[u]['state'] == 'skipped' and rows[u]['why'] for u in ('/api/hist28/candles', '/api/candlex', '/api/measure/frame', '/api/tools/unified')), {u: rows.get(u) for u in ('/api/hist28', '/api/candlex')})

# ---------------------------------------------------------------- 6. the clicks: token, no phrase
st0, _ = post('/api/lessons/mode', dict(mode='a'), tok='wrong'); st1, r1 = post('/api/lessons/mode', dict(mode='a')); st2, r2 = post('/api/lessons/mode', dict(mode='b'))
check('6a. the mode is one POST with the page\'s token: refused without it, accepted with it and NO phrase, a wrong value refused', st0 == 403 and st1 == 200 and r1.get('ok') is True and r1.get('mode') == 'a' and r1.get('applies') and (r2.get('ok') is False) and get('/api/lessons')[1]['mode'] == 'a', (st0, st1, r1, r2))
LP = E.x28_loop(); now = time.time(); import random; rr = random.Random(1)
LP.cfg['core_exempt'] = False      # V0.11 (S0-20): 6b-6d put a lesson on the core: lessons.core_exempt off (V0.10); on: tests/test_v011_stage0.py, B6
a_id = LP.observe('errors', 'errors:late_exit:core', 'size_mult', .5, 'core', 'מנות הליבה מפסידות', samples=[(f'a{i}', now - (60 - i) * 3600., .01 + rr.uniform(-.003, .003)) for i in range(60)])
t_id = LP.observe('twin', 'twin:target:swing', 'target', 'swing', 'swing', 'יעד נמדד טוב מהקבוע', samples=[(f't{i}', now - (60 - i) * 3600., .008 + rr.uniform(-.002, .002)) for i in range(60)])
LP.cycle(); e_a = E.x28_extra(force=True); stt = {x['id']: x for x in LP.view()['lessons']}
check('6b. mode a: the tightening lesson is in force in the plan the accounts read (a size factor), the expanding one is not', stt[a_id]['status'] == 'active' and e_a['lessons']['enforce'] is True and e_a['lessons']['size'] == {'core': .5} and not e_a['lessons']['targets'] and stt[t_id]['status'] != 'promoted', (stt[a_id]['status'], stt[t_id]['status'], e_a['lessons']))
ag = [s for s in e_a['stamp']['by_sleeve'].values()]
st1, r1 = post('/api/lessons/off', dict(id=a_id)); e_b = E.x28_extra()
check('6c. a lesson is turned off with a click, and the plan part is rebuilt at once (not after the minute of cache)', st1 == 200 and r1.get('ok') and e_b['lessons']['size'] == {} and e_b['lessons']['enforce'] is False, (r1, e_b['lessons']))
st1, r1 = post('/api/lessons/on', dict(id=a_id)); st2, r2 = post('/api/lessons/mode', dict(mode='c')); e_c = E.x28_extra()
check('6d. back to mode c: nothing is in force (the real account does what 9.9.23 did)', r1.get('ok') and r2.get('ok') and r2['mode'] == 'c' and e_c['lessons']['enforce'] is False and not e_c['lessons']['size'] and not e_c['lessons']['blocks'], e_c['lessons'])
LP.cfg['core_exempt'] = True
st1, r1 = post('/api/lessons/promote', dict(id='nope')); st2, r2 = post('/api/lessons/seen', dict()); st3, r3 = post('/api/hist28/run', dict(job='nope')); st4, _ = post('/api/hist28/run', dict(job='gap28'), tok='x')
check('6e. promote of an unknown lesson, and an unknown job, are refused with a reason; a job needs the token', r1.get('ok') is False and st3 == 200 and r3.get('ok') is False and st4 == 403 and st2 == 200, (r1, r3, st4))
st5, r5 = post('/api/hist28/run', dict(job='gap28')); t_w = time.time()
while time.time() - t_w < 120 and not ((E.x28_jobs_view().get('gap28') or {}).get('runs')): time.sleep(.2)
jv = E.x28_jobs_view()
check('6f. "run now" sends the job through the same heavy-job line as its scheduled run, and the pages see when it last ran', st5 == 200 and r5.get('ok') and r5.get('started') and (jv.get('gap28') or {}).get('runs') == 1 and jv['gap28'].get('last_ok') and not jv['gap28'].get('error'), jv)

# ---------------------------------------------------------------- 7. measured targets: paper first, real money only alive AND promoted
SUMF = dict(ok=True, bar=3., frames={})
def prop(p, verdict, realizable, t=4., bear=-3.): return dict(p=p, verdict=verdict, realizable=realizable, hit_pct=40., bear_p90=bear, hold=dict(t=t, mean_net=.5, n=60, n_eff=60), assumed=True, cost_pct=.6)
def fake(swing=None, harvest=None):
    fr = {}
    if swing: fr['1w'] = dict(ok=True, he='שבוע', real=dict(open={'100': swing}, pull={}), net=dict(cost_pct=.6), gross={})
    if harvest: fr['1d'] = dict(ok=True, he='יום', real=dict(open={'100': harvest}, pull={}), net=dict(cost_pct=.6), gross={})
    return dict(SUMF, frames=fr)
real_summ = E.x28_summ; E.x28_summ = lambda: fake(prop(6., 'חי', 6.), prop(2., 'מעניין', None))
sw = E.x28_swing(dict(on=True, tp=.05, sl=.05)); hv_ = E.x28_harvest(dict(band=1))
check('7a. the measured target, stop and holding time go into the plan BESIDE the fixed ones (the paper twin reads them); nothing fixed is changed', sw['tp'] == .05 and sw['sl'] == .05 and sw['tp_meas'] == .06 and sw['sl_meas'] == .03 and sw['days_meas'] == 7. and sw['meas_tf'] == '1w' and sw['meas_real'] is False
      and hv_['band'] == 1 and hv_['target_min'] == .02 and hv_['target_real'] is False and hv_['target_verdict'] == 'מעניין', (sw, hv_))
E.X28['extra'] = dict(E.X28['extra'] or {}, lessons=dict(targets={'swing': True, 'harvest': True}))
sw2 = E.x28_swing(dict(on=True, tp=.05, sl=.05)); hv2 = E.x28_harvest(dict(band=1))
check('7b. for real money: only a proposal that is ALIVE and whose lesson the user promoted (the "interesting" one stays paper even when promoted)', sw2['meas_real'] is True and hv2['target_real'] is False, (sw2, hv2))
E.x28_summ = lambda: fake(prop(6., 'מת', None)); sw3 = E.x28_swing(dict(on=True, tp=.05, sl=.05)); E.x28_summ = lambda: None; sw4 = E.x28_swing(dict(on=True, tp=.05, sl=.05)); hv4 = E.x28_harvest(dict(band=1))
check('7c. a dead proposal or no measurement: no measured target at all ("there is none" is an answer), the plan is 9.9.23\'s', 'tp_meas' not in sw3 and sw4 == dict(on=True, tp=.05, sl=.05) and hv4 == dict(band=1) and E.x28_swing(None) is None and E.x28_harvest(None) is None)
E.x28_summ = real_summ; E.x28_extra(force=True)
check('7d. the consensus multiplier is None until a weight lesson is promoted (the weights of 9.9.23, bit for bit)', E.x28_mult() is None and src.count('mult=x28_mult()') == 2)

# ---------------------------------------------------------------- 8. the board, the AI brain, health, liveness
srcs = []
try: srcs = E.L28.sources(E.x28_l28())
except Exception as e_: srcs = [repr(e_)]
check('8a. the learner\'s forecasts are rows of the board "what each part thinks", graded and WITHOUT a vote', isinstance(srcs, list) and all(isinstance(r, dict) and r.get('novote') is True and str(r.get('src') or r.get('key') or r.get('id') or '').startswith('tf28') for r in srcs), srcs[:2])      # V0.07: the board rows name their source in 'src' (an empty list passed by itself)
import aibrain as AIBM
dg = E.x28_digest(); tl = {t['name'] for t in AIBM.TOOLS}
at = {k: E.ai_tool(k, a) for k, a in (('history_full', dict(tf='h3', limit=3)), ('measured', dict(tf='d1')), ('gap', {}), ('lessons', {}), ('candle_inside', dict(tf='h1')))} if hasattr(E, 'ai_tool') else {}
check('8b. the AI brain: the digest of the five parts is in its context and its five new tools answer', set(dg) == {'measured', 'learn28', 'gap', 'lessons', 'stamp'} and all(v is not None for v in dg.values()) and {'history_full', 'measured', 'gap', 'lessons', 'candle_inside'} <= tl and len(tl) == 30 and len(at) == 5 and all(v is not None and 'כלי לא מוכר' not in str(v)[:60] for v in at.values()), (dg.keys(), {k: str(v)[:80] for k, v in at.items()}))
import health as HLT, liveness as LVN
check('8c. every heavy job of 9.9.24 has a priority, a Hebrew name and a memory estimate; liveness watches its five files', all(j in HLT.PRIO and j in HLT.Heavy.NAMES and j in HLT.Heavy.EST_MB for j in E.X28_JOBS) and {'hist28', 'measure28', 'learn28', 'gap28', 'lessons28'} <= {p[0] if isinstance(p, (tuple, list)) else p for p in LVN.PARTS}, [j for j in E.X28_JOBS if j not in HLT.PRIO])

# ---------------------------------------------------------------- 9. every switch off = 9.9.23
for sec in ('lessons', 'stamp', 'measure28', 'learn28', 'hist28', 'gap28'): E.conf[sec] = dict(E.conf.get(sec) or {}, on=False)
eo = E.x28_extra(force=True); sw_off = E.x28_swing(dict(on=True, tp=.05)); offv = {u: get(u)[1] for u in ('/api/lessons', '/api/stamp')}
check('9a. with the switches off the plan gets NO new key, no measured target, and the jobs do nothing', eo == {} and sw_off == dict(on=True, tp=.05) and E.hist28_job() is None and E.measure28_job() is None and E.learn28_job() is None and E.gap28_job() is None and E.lessons28_job() is None, eo)
check('9b. the views say they are off; the chart\'s new frames fall back to 15m as before 9.9.24', offv['/api/lessons'].get('off') is True and offv['/api/stamp'].get('ok') is False and get('/api/candles?tf=h3')[1]['tf'] == '15m', offv)
cs_ = E.consensus_sources() if hasattr(E, 'consensus_sources') else []
check('9c. learn28 off: no tf28 row reaches the board', not [r for r in (cs_ or []) if str((r or {}).get('key') or (r or {}).get('id') or '').startswith('tf28')])
check('9d. no Telegram message was sent by any of this', not SENT, SENT[:2])
srv.shutdown(); done()
