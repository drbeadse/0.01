"""9.9.18: the arena (paper accounts that really differ, judged so that luck does not win), the diversity measure, bitcoin the bot did
not buy managed by the core, and two defects found in the user's export: the learning page got none of its new sections, and the
execution study never ran on a real install. Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile, math
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9218/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9218/api/spot/rest'
os.environ.pop('BOT_HALT_MODE', None)
import numpy as np, pandas as pd
import arena as AR, diversity as DV, learning as LRN, mock_cex as MK, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')

# ---------------------------------------------------------------- 1. the two defects from the export
home = tempfile.mkdtemp(); L = LRN.Learning(home); v = L.view(dict(liveness=dict(text='x'), consensus=dict(days=3), one=dict(value=1000.), research=dict(n_done=2), arena=dict(ok=True), split=None))
check('1a. everything the engine hands the learning page reaches it (until 9.9.17 only six named keys passed: the liveness table, the board, the one decision, the research queue were computed and never shown; found in the user\'s export)',
      v.get('ok') and v['liveness']['text'] == 'x' and v['consensus']['days'] == 3 and v['one']['value'] == 1000. and v['research']['n_done'] == 2 and v['arena']['ok'] and 'debrief' in v and 'weekly' in v, sorted(v))
page = src('learning.html'); keys = set(__import__('re').findall(r"[^\w.]D\.(\w+)\|\|", page)) - {'why', 'error'}; ex = eng.split('def learning_view():')[1].split('def book_depth')[0]
miss = [k for k in keys if f"'{k}'" not in ex and k not in ('debrief', 'weekly')]
check('1b. every section the page reads is a key the engine fills (checked by name, both ways)', len(keys) >= 12 and not miss, (sorted(keys), miss))
xs = eng.split('def exec_study():')[1].split('def exec_apply')[0]
check('1c. the execution study reads V7\'s target changes over the whole history (the live V7 account starts at the install day: on the real install the study said "0 target changes" and never ran)', 'vf_=rt7_frame()' in xs and "target=vf_['target']/100." in xs)

# ---------------------------------------------------------------- 2. the arena
rng = np.random.default_rng(18); N = 24 * 1300; ix = pd.date_range('2023-01-01', periods=N, freq='1h', tz='UTC')
drift = np.where((np.arange(N) // (24 * 60)) % 3 == 0, .0004, np.where((np.arange(N) // (24 * 60)) % 3 == 1, -.0004, 0.)); px = 30000 * np.exp(np.cumsum(drift + rng.normal(0, .006, N)))
H = pd.DataFrame(dict(open=px, high=px * 1.002, low=px * .998, close=px, volume=1.), index=ix); M = AR.Market(H)
st = M.state(168); nowv = M.now()
check('2a. the market is read three ways (up, down, range) on three horizons, from closed bars; all three states occur', set(np.unique(st)) == {-1, 0, 1} and set(nowv['horizons']) == {'יום', 'שבוע', 'חודש'} and 0 <= nowv['cell'] < 27)
H2 = H.copy(); H2.iloc[-500:, H2.columns.get_loc('close')] *= 1.3; M2 = AR.Market(H2); bad = []
for k in AR.GRID:
    g = AR.random_genome(np.random.default_rng(3), k); p1 = AR.position(M, g); p2 = AR.position(M2, g)
    if not np.allclose(p1[:-500], p2[:-500]): bad.append(k)
    if p1.min() < -1 or p1.max() > 1: bad.append(k + ':range')
check('2b. no look-ahead in any of the eight kinds: a change of the last 500 prices changes no position before them; positions stay inside -1..1 (long, out or SHORT)', not bad and len(AR.GRID) >= 8, bad)
pos = np.zeros(M.T); pos[1000:2000] = 1.; pos[3000:4000] = -1.; x = AR.net(M, pos)
check('2c. what a position earns: it is held over the NEXT bar; every change costs 0.3%; a short pays its carry', abs(x[1000] + AR.COST) < 1e-12 and abs(x[1001] - (np.exp(M.r[1001]) - 1)) < 1e-12 and abs(x[2000] - ((np.exp(M.r[2000]) - 1) - AR.COST)) < 1e-12
      and abs(x[3001] - (-(np.exp(M.r[3001]) - 1) - AR.CARRY_H)) < 1e-12 and x[500] == 0.)
check('2d. the judge\'s bar rises with the number of different accounts ever tried: the best of N accounts with no edge reaches about sqrt(2 ln N) by luck', AR.t_required(50) < AR.t_required(366) and abs(AR.t_required(366) - (math.sqrt(2 * math.log(366)) + .5)) < .01 and AR.t_required(1) > 1.5)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); A = AR.Arena(home); o = A.step(H.iloc[:-24 * 20]); t1 = A.st['tested']; ids1 = {AR.gid(g) for g in A.st['pop']}
o = A.step(H.iloc[:-24 * 19 - 6]); o3 = A.step(H.iloc[:-24 * 19 - 3]); ids2 = {AR.gid(g) for g in A.st['pop']}
check('2e. a population of different kinds; a new day breeds (the weak leave, children, joins and newcomers enter), the same day does not; an account that comes back is not counted as a new try',
      o['population'] == AR.POP and len({g['kind'] for g in A.st['pop']}) >= 4 and bool(o['bred']) and o3['bred'] is None and ids1 != ids2 and A.st['tested'] == len(A.st['seen']) and A.st['tested'] > t1 and len(o['retired']) > 0, (o['population'], len({g['kind'] for g in A.st['pop']}), A.st['tested'], t1, o['bred'], o3['bred'], len(o['retired'])))
r = o['profit'][0]; rows = o['profit']
check('2f. every account is scored on three stretches kept apart: FIT (breeding only), HOLD (the judge only, the last 180 days), LIVE (after it was born); the breeding score reads FIT alone',
      {'fit', 'hold', 'live', 'fitness', 'right', 'why', 'champion'} <= set(r) and r['hold']['n'] in (180, 181) and abs(r['fitness'] - round(r['fit']['t'] + r['fit']['dd_pct'] / 25., 3)) < 1e-9 and 'S[i][0][\'fitness\']' in src('arena.py'))
need = o['t_required']; ch_ok = all((not x['champion']) or (x['fit']['t'] > 0 and x['hold']['t'] >= need and (x.get('live') or {}).get('n', 0) >= AR.LIVE_MIN_DAYS and (x.get('live') or {}).get('t', 0) > -1) for x in rows)
check('2g. a champion needs all of: positive FIT, HOLD over the bar, 14 live days that do not contradict; an account born today cannot be one', ch_ok and not any(x['champion'] for x in rows if (x.get('live') or {}).get('n', 0) < AR.LIVE_MIN_DAYS), (need, len(o['champions'])))
P = np.vstack([AR.position(M, g) for g in A.st['pop'][:6]]); X = np.vstack([AR.net(M, p) for p in P]); mp, pick, tc, cnt = AR.meta_run(M, P, X)
days_changed = sum(1 for t in range(801, M.T) if pick[t] != pick[t - 1] and M.day[t] == M.day[t - 1])
X2 = X.copy(); X2[:, -300:] = 5.; mp2, pick2, _, _ = AR.meta_run(M, P, X2)
check('2h. the engine over the engines: it chooses once a day (never inside a day), only an account with a record over its bar in the current state, else it stays out; what it does at a bar does not depend on later returns',
      days_changed == 0 and np.array_equal(pick[:-300], pick2[:-300]) and AR.META['t_min'] == 1.5 and AR.META['n_min'] == 100 and set(np.unique(pick)) <= set(range(-1, 6)), (days_changed, AR.META))
m_ = o['meta']
check('2i. the meta account is judged like every account, and until it passes it is paper only: it does not vote on the board', 'champion' in m_ and 'judge' in m_ and (m_['champion'] or 'לא מצביע בלוח' in m_['judge']) and "if m_.get('champion') else None" in eng.split('def arn_():')[1].split('add(arn_)')[0])
pv = o['plans']; A2 = AR.Arena(home)
check('2j. plans: every leader says what it sees, where it stands, since when, and what would prove it wrong; closed plans are kept with what happened; the state survives a restart',
      all({'saw', 'wrong_if', 'px', 't', 'side_he'} <= set(p) for p in pv['open']) and 'by_kind' in pv and A2.st['gen'] == A.st['gen'] and len(A2.st['pop']) == AR.POP)
ri = [x for x in o['right']]
check('2k. being right is kept apart from earning: the side taken against the side the next day went, and against how often that happens with no knowledge', all({'hit_pct', 'base_pct', 'skill_pts', 'n'} <= set(x['right']) for x in ri) and (not ri or ri[0]['right']['skill_pts'] >= ri[-1]['right']['skill_pts']))
check('2l. the engine runs the arena once an hour in its own thread (it cannot slow a bar), records the meta account as a family of the loop, and the page shows it', "threading.Thread(target=arena_job,name='arena',daemon=True).start()" in eng and "LOOP.record(day,{'ar_meta'" in eng
      and all(k in page for k in ('artb', 'arrt', 'arpl', 'armeta')) and 'ARX[\'busy\']' in eng)

# ---------------------------------------------------------------- 3. the diversity measure
T = 400; t_ix = pd.date_range('2026-11-01', periods=T, freq='1h', tz='UTC'); rb = rng.normal(0, .004, T); rz = rng.normal(0, .004, T)
V = pd.DataFrame(dict(v7=1000 * np.cumprod(1 + rb), v7n=1000 * np.cumprod(1 + rb * 1.0 + rng.normal(0, .00005, T)), v6=1000 * np.cumprod(1 + 1.5 * rb + rng.normal(0, .0025, T)), other=1000 * np.cumprod(1 + rz + .0004), v3=1000.), index=t_ix)
D = DV.analyze(V, 'v7'); R = {r['key']: r for r in D['rows']}
check('3a. an account that moves like V7 is called a copy and not counted as an opinion; one V7 does not explain is called different; one that does not move is "not trading"',
      D['ok'] and R['v7n']['verdict'] == 'העתק של V7' and R['other']['verdict'] == 'שונה באמת' and R['v6']['verdict'] == 'הולך עם V7, עם הבדל' and R['v3']['verdict'] == 'לא סוחר' and 'v7n' in R['v7']['copies'], {k: r['verdict'] for k, r in R.items()})
check('3b. the effective number of independent accounts is far below the count when they move together, and each account says how much of it IS V7 and what is left', D['n_trading'] == 4 and 1. < D['n_eff'] < 3. and abs(R['v6']['beta'] - 1.5) < .2 and R['other']['alpha_t'] is not None and abs(R['other']['beta']) < .3, (D['n_eff'], R['v6']['beta'], R['other']['alpha_t']))
check('3c. too little data says so instead of a number', DV.analyze(V.iloc[:20], 'v7')['ok'] is False and "('diversity',diversity_view)" in eng and 'dvtb' in page)

# ---------------------------------------------------------------- 4. bitcoin the bot did not buy
MK.serve(9218); time.sleep(.3)
def reset(usd, btc):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=56000., strict_types=True, candle_422=0, type_refused=0)
def live_bot(**cfg):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **cfg), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=56000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None); return b, pushed
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day): return dict(t='x', px=56000., twin=dict(value=32., capital=32., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False))
reset(7., .00046722); bot, pushed = live_bot(); steps(bot, 1); bot.st['manual']['lot'] = .00046722; bot.st['core']['btc'] = 0.
bot.set_plan(plan(0., 'd1')); steps(bot, 3)
sells = [c for c in bot.st['chases'].values() if c['sleeve'] == 'core' and c['side'] == 'sell']; sent = [o for o in MK.ST['sent'] if str(o.get('clientOrderId', '')).startswith('blco')]
check('4a. the export\'s case: V7 says 0%, the account holds 0.00046722 BTC the bot did not buy (78% of it). The core takes them and sells them with its target; one message says what was taken and how to switch it off',
      bot.st['manual']['lot'] == 0. and len(sells) == 1 and abs(sells[0]['qty'] - .00046722) < 2e-8 and len(sent) >= 1 and sum(1 for m in pushed if 'לקחה לניהול' in m) == 1 and (bot.st.get('adopted') or [{}])[0].get('btc') == .00046722,
      (bot.st['manual'], len(sells), [m for m in pushed if 'לקחה' in m][:1]))
bot.stop = True
reset(7., .00046722); bot, pushed = live_bot(safety=dict(manage_manual=False)); steps(bot, 1); bot.st['manual']['lot'] = .00046722; bot.st['core']['btc'] = 0.; bot.set_plan(plan(0., 'd1')); steps(bot, 3)
check('4b. live.safety.manage_manual off = 9.9.17: the bot does not touch what it did not buy', abs(bot.st['manual']['lot'] - .00046722) < 1e-12 and not [c for c in bot.st['chases'].values() if c['side'] == 'sell'] and not [o for o in MK.ST['sent'] if str(o.get('clientOrderId', '')).startswith('blco')])
bot.stop = True
reset(60., 0.); bot, pushed = live_bot(); steps(bot, 1); bot.set_plan(plan(0., 'd1')); steps(bot, 1); r = bot.manual_order('buy', 'market', usd=15); steps(bot, 3)
check('4b2. bitcoin the user bought with the bot\'s own manual-order page is his decision: it stays in the manual lot and the core does not sell it', r.get('ok') and bot.st['manual']['lot'] > 0 and abs(bot.st['manual']['lot'] - bot.st['manual'].get('keep', 0)) < 1e-12 and not bot.st.get('adopted')
      and not [c for c in bot.st['chases'].values() if c['sleeve'] == 'core' and c['side'] == 'sell'], (bot.st['manual'], bot.st.get('adopted')))
bot.stop = True
mp_ = eng.split('def margin_prepare():')[1].split('def research():')[0]
check('4c. margin: when the account\'s key works there, a margin account is made in the reading stage with that key; a real short stays behind the margin account\'s own locks and phrase (nothing here sets it live)',
      "ACM.add('margin'" in mp_ and 'save_keys' in mp_ and "set_stage('live'" not in mp_ and "any(a_['kind']=='margin' for a_ in ACM.list())" in mp_ and 'margin_prepare()' in eng)
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('5. the switches are in config.example.json, on, and explained', cx['engine_safety'].get('arena') is True and cx['live']['safety'].get('manage_manual') is True and all(k in cx.get('_doc_9.9.18', {}) for k in ('engine_safety.arena', 'live.safety.manage_manual')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
