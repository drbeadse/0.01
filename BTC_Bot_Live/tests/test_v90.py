"""9.0: the forecasting and planning engine (live resolver = the research labels, training, hourly forecasts written before their outcome and
graded, the paper planner with and without lessons, lessons blocking and retiring, regret, the experience store), and the AI brain's
views, memory, consistency and own limit plans."""
import os, sys, json, tempfile, time, re
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); sys.path.insert(0, app)
import numpy as np, pandas as pd
import pathmodel as PM, aibrain as AB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
rng = np.random.default_rng(7); n = 30000
idx = pd.date_range('2021-01-01', periods=n, freq='h', tz='UTC'); c = 30000 * np.exp(np.cumsum(rng.normal(0, .006, n))); o = np.r_[c[0], c[:-1]]
h = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * (1 + np.abs(rng.normal(0, .003, n))), low=np.minimum(o, c) * (1 - np.abs(rng.normal(0, .003, n))), close=c, volume=rng.uniform(10, 100, n)), index=idx)
O, H, L, C = (h[k].values.astype(np.float64) for k in ('open', 'high', 'low', 'close'))
B = lambda *rows: [(f't{i}', *r) for i, r in enumerate(rows)]
p = dict(o=100., off=.01, tp=.02, sl=.02, fee=.0025)
check('plan: the buy never fills in 12 hours -> no trade', PM.resolve(p, B(*[(100, 100.5, 99.5, 100)] * 12))['status'] == 'nofill')
check('plan: still open before the 12 hours end', PM.resolve(p, B(*[(100, 100.5, 99.5, 100)] * 5))['status'] == 'open')
r = PM.resolve(p, B((100, 100, 98.9, 99.5), (99.5, 101.2, 99.4, 101))); check('plan: fill, then the target in a later hour', r['status'] == 'target' and abs(r['pnl'] - (1.02 * .9975 / 1.0025 - 1)) < 1e-12, r)
r = PM.resolve(p, B((100, 102, 98.9, 100.5), (100.5, 100.8, 100.2, 100.6))); check('plan: no target in the hour of the fill itself', r['status'] == 'open' and r['filled'], r)
r = PM.resolve(p, B((100, 100, 98.9, 99.5), (99.5, 101.5, 96.9, 97))); check('plan: a stop and a target in one hour = the stop', r['status'] == 'stop' and r['pnl'] < -.02, r)
mism = 0
for j, (off, tp, sl) in enumerate(PM.PLANS):
    cls, pn, en = PM.plan_label(O, H, L, C, off, tp, sl, PM.TF, PM.TH, .0025, PM.SLIP)
    for i in rng.integers(500, n - 200, 60):
        bars = [(str(idx[k]), O[k], H[k], L[k], C[k]) for k in range(i, i + PM.TF + PM.TH)]
        r = PM.resolve(dict(o=O[i], off=off, tp=tp, sl=sl, fee=.0025), bars)
        mism += int(['nofill', 'target', 'stop', 'timeout'].index(r['status']) != cls[i] or abs(r['pnl'] - pn[i]) > 1e-9)
check('the live resolver gives exactly the research labels (360 random hours, six plans)', mism == 0, mism)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); E = PM.Engine(home)
check('no forecast before the first training', E.step(h.iloc[:5000]) is None and E.need_train(idx[-1]))
cut = n - 300; r = E.do_train(h.iloc[:cut]); M = E.M
check('training: four forecast models, six plan models, base rates, volatility thirds, a lesson table', set(M['models']) == {'path0', 'path1', 'dir0', 'dir1'} and len(M['plan']) == 6 and len(M['vt']) == 2 and all(.2 < v < .8 for v in M['base'].values()), r)
check('training never sees the last 72 hours before it', M['n'] <= cut - 72)
E2 = PM.Engine(home); check('the models are kept on disk and loaded at start', E2.M is not None and not E2.need_train(idx[cut]) and E2.need_train(idx[cut] + pd.Timedelta(days=8)))
for i in range(cut, n + 1): E.step(h.iloc[max(0, i - 1500):i])
v = E.view(); sk = v['skill']
check('every forecast is written before its outcome and graded when its time comes', all(s['n'] > 100 for s in sk.values()) and all(s['brier'] is not None and s['bss_pct'] is not None for s in sk.values()), {k: (s['n'], s['bss_pct']) for k, s in sk.items()})
check('the skill is measured against the base rate of the training years', all(abs(s['brier_base'] - .25) < .03 and abs(s['bss_pct']) < 25 for s in sk.values()), {k: s['bss_pct'] for k, s in sk.items()})
check('the hour\'s six plans: buy < open, target > buy > stop, chances and an expected value', len(v['now']['plans']) == 6 and all(x['stop'] < x['buy'] < x['target'] and x['buy'] < v['now']['open'] and 0 <= x['p_fill'] <= 1 for x in v['now']['plans']))
check('regret is counted once all six plans of an hour are known', v['regret']['n'] > 200 and v['regret']['best_pct'] >= 0, v['regret'])
xp = [json.loads(l) for f_ in os.listdir(f'{home}/state/experience') for l in open(f'{home}/state/experience/{f_}', encoding='utf-8')]
check('the experience store: one line per forecast with the market cell and features', sum(1 for x in xp if x['kind'] == 'forecast') >= 299 and all('cell' in x and 'feat' in x for x in xp if x['kind'] == 'forecast'), len(xp))
# the planner with a forced edge, lessons blocking and retiring
for P_ in E.M['plan']: P_['mean'] = [0., .05, .04, .03]
E.st['lessons'] = [dict(plan=j, cell=cc, kind='bad', days=99, mean_pct=-1., t=-5., adopted='2020-01-01', retired=None) for j in range(6) for cc in [f'{a}{b}{d}' for a in range(3) for b in range(2) for d in range(4)]]
n0_ = (len(E.st['acc']['lessons']['slots']), len(E.st['acc']['raw']['slots'])); E.st['acc']['raw']['slots'] = E.st['acc']['raw']['slots'][:2]; n0_ = (n0_[0], len(E.st['acc']['raw']['slots']))
E.st['last_hour'] = None; E.step(h.iloc[n - 1500:n])
A = E.st['acc']
check('a lesson blocks the placement in the account that obeys lessons; the other account places', len(A['lessons']['slots']) <= n0_[0] and len(A['raw']['slots']) == n0_[1] + 1 and A['lessons']['blocked'] >= 1, (n0_, len(A['lessons']['slots']), len(A['raw']['slots'])))
pl = A['raw']['slots'][-1]; check('a placed plan has its size (a third of the equity), cell and expected value', abs(pl['size'] - A['raw']['eq'] / 3) < 1e-9 and pl['cell'] and pl['ev_pct'] > .05, pl)
E.st['lesson_watch'][f"{pl['j']}|{pl['cell']}"] = dict(n=20, s=.3); E.st['last_hour'] = None; E.step(h.iloc[n - 1500:n])
check('a lesson whose blocked trades would have made money is retired by itself', any(l.get('retired') for l in E.st['lessons'] if l['plan'] == pl['j'] and l['cell'] == pl['cell']))
check('the brief for the AI brain: forecasts with their skill, the planner, regret, research', set(E.brief()) >= {'now', 'skill', 'planner', 'regret', 'research'})
src = open(os.path.join(app, 'pathmodel.py'), encoding='utf-8').read(); check('the engine has no exchange in it', 'cexapi' not in src and 'venue' not in src)
# the AI brain
d = AB.parse(json.dumps(dict(exposure=.4, views=dict(trend='עולה', meanrev='גבוה', vol='רגוע', risk='בינוני', x='y'), plans=[dict(off_pct=1, tp_pct=2, sl_pct=2)] * 5, lessons=['אל תהפוך מהר', 'לקח 2', 'לקח 3', 'לקח 4'])))
check('the brain\'s answer: four views, at most 3 plans (clamped), at most 3 lessons', set(d['views']) == {'trend', 'meanrev', 'vol', 'risk'} and len(d['plans']) == 3 and d['plans'][0] == dict(off=.01, tp=.02, sl=.02) and len(d['lessons']) == 3)
bh = tempfile.mkdtemp(); os.makedirs(f'{bh}/state'); os.makedirs(f'{bh}/secrets'); json.dump(dict(key='sk-ant-' + 'z' * 40), open(f'{bh}/secrets/anthropic_key.json', 'w'))
now = [1794700000.]; ans = [dict(exposure=.2)]; sent = []
class Resp:
    def __init__(s, b): s.b = b
    def read(s): return s.b
def fake(req, timeout=0):
    sent.append(json.loads(req.data.decode())); return Resp(json.dumps(dict(model='t', usage={}, content=[dict(type='text', text=json.dumps(ans[0], ensure_ascii=False))])).encode())
Br = AB.AIBrain(bh, opener=fake, clock=lambda: now[0]); Br.set_cfg(max_calls_day=24)
for x in (.2, .8, .2, .8, .75):
    ans[0] = dict(exposure=x, views=dict(trend='a', meanrev='b', vol='c', risk='d'), plans=[dict(off_pct=1, tp_pct=2, sl_pct=2)], lessons=['היפוך מהיר עלה עמלות']); Br.decide(dict(engine9=dict(x=1)), 70000., force=True); now[0] += 3600
K = Br.consistency(); check('consistency: 3 big changes, 2 reversals in 5 decisions', K['big_changes'] == 3 and K['reversals'] == 2, K)
dg = sent[-1]['messages'][0]['content']; check('the brain reads the engine, its memory, its consistency and its plans\' record', all(k in dg for k in ('engine9', 'my_lessons', 'my_consistency', 'my_plans', 'היפוך מהיר')))
check('a lesson is kept once in its memory', len(Br.st['lessons']) == 1)
check('the prompt asks for views before deciding and warns about unproven forecasts', 'views' in sent[-1]['system'] and 'רעש' in sent[-1]['system'])
Br.st['plans'] = [dict(t=None, o=None, fee=.0025, off=.01, tp=.02, sl=.02, decision='x')]
Br.step_plans(lambda t0: [], 'h0', 100., PM.resolve); check('a new plan gets the open of the next hour', Br.st['plans'][0]['o'] == 100. and Br.st['plans'][0]['t'] == 'h0')
Br.step_plans(lambda t0: B((100, 100, 98.9, 99.5), (99.5, 101.2, 99.4, 101)), 'h2', 101., PM.resolve)
pv = Br.plans_view(); check('the brain\'s limit plan is resolved by the engine\'s rules and scored', pv['filled'] == 1 and pv['wins'] == 1 and pv['open'] == 0 and pv['recent'][0]['result'] == 'target', pv)
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: hourly step, weekly training as a heavy job at the memory\'s size, the planner as two families of the loop, routes',
      all(x in eng for x in ('P9.step(', "JOBS.thread('path9_train'", 'scale=HLT.scale()', "vals['planner']", "vals['planner_raw']", "'/api/engine9'", '/api/engine9/train', 'B_.step_plans(', "P9.xp('ai_decision'")))
for p_ in ('engine9', 'ai'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); ids = set(re.findall(r"\$\('([a-zA-Z_0-9]+)'\)", s_)); missing = [i for i in ids if f'id="{i}"' not in s_]
    check(f'page {p_}: every element its script uses exists, and the menu has the engine', not missing and 'href="/engine9"' in s_, missing)
print('ALL PASSED' if not fails else 'SOME FAILED'); sys.exit(1 if fails else 0)
