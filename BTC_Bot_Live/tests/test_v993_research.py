"""9.9.3 batch C4 (audit v9.9.1 R1, v2 N4/N8, stage 6.4): the research harness and the factory.
Each case first reproduces the 9.9.2 behaviour with its switch off (the leak test of audit_v991/evidence/leaktest.py, the robustness
checks that never blocked, the decay measure against holding and only on page view, the dead errors->factory route), then the fix."""
import sys, os, tempfile, json, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import harness as HN, factory as FAC, errors as ER, learning as LRN
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:400]); (None if cond else fails.append(name))
H0, F0, L0 = dict(HN.SAFE), dict(FAC.SAFE), dict(LRN.SAFE)
def reset(): HN.SAFE.update(H0); FAC.SAFE.update(F0); LRN.SAFE.update(L0); HN._CANARY.clear()

rng = np.random.default_rng(0); idx = pd.date_range('2016-01-01', '2026-11-01', freq='D', tz='UTC')
px = pd.Series(np.exp(np.cumsum(rng.normal(.001, .03, len(idx)))) * 400, index=idx)
def ok_rule(px, n=100): return (px > px.rolling(n).mean()).astype(float).shift(1).fillna(0.)
def leak_same_bar(px, n=100): return (px > px.rolling(n).mean()).astype(float).fillna(0.)
def leak_oracle(px): return (px.pct_change() > 0).astype(float).fillna(0.)
def leak_1day(px): return (px.shift(-1) > px).astype(float).fillna(0.)

# ---- 1. R1: the look-ahead check (audit_v991/evidence/leaktest.py)
HN.SAFE['leak_k1'] = False
check('9.9.2 reproduced: a rule without shift(1) and a perfect oracle pass the look-ahead check (sanity == [])', HN.sanity(leak_same_bar, {}, px) == [] and HN.sanity(leak_oracle, {}, px) == [],
      (HN.sanity(leak_same_bar, {}, px), HN.sanity(leak_oracle, {}, px)))
fin = HN.evaluate(leak_oracle, {}, px)['2022+']['final']; check(f'9.9.2 reproduced: the oracle reaches {fin:.3g} from 1,000$ in 2022+', fin > 1e6, fin)
reset()
for f in (leak_same_bar, leak_oracle, leak_1day):
    check(f'9.9.3: {f.__name__} is caught ("sees the future")', 'הכלל רואה את העתיד' in HN.sanity(f, {}, px), HN.sanity(f, {}, px))
check('9.9.3: the correct rule (shift(1)) is still clean', HN.sanity(ok_rule, {}, px) == [], HN.sanity(ok_rule, {}, px))
dirty = []
for k, t in FAC.TEMPLATES.items():
    for i in range(3):
        pr = {p: (g[i] if i < len(g) else g[-1]) for p, g in t['params'].items()}; b = HN.sanity(t['fn'], pr, px)
        if b: dirty.append((k, pr, b))
check('9.9.3: every factory template on its grid is clean under the stricter check', not dirty, dirty)
check('9.9.3: the canary (an oracle and a no-shift rule) is caught', HN.canary()['ok'], HN.canary())
HN.SAFE['leak_k1'] = False; HN._CANARY.clear()
g = HN.gate(ok_rule, dict(n=100), px, [dict(n=100)])
check('9.9.3: with the leak check broken (leak_k1 off) the canary fails and gate() passes nothing', not HN.canary()['ok'] and not g['passed'] and any('אורקל' in x for x in g['sanity']), g['sanity'])
reset()

# ---- 2. N4: red team, sensitivity, second source are gates
up = pd.Series(np.exp(np.cumsum(np.random.default_rng(1).normal(.002, .02, len(idx))) + .6 * np.sin(np.arange(len(idx)) / 120.)) * 400, index=idx)
def fragile(px, n=100):
    """The trend rule at n=100; any other n holds only a fifth (a result that exists at one parameter value only)."""
    p = (px > px.rolling(int(n)).mean()).astype(float).shift(1).fillna(0.); return p if int(n) == 100 else p * .2
HN.SAFE['gates'] = False; g0 = HN.gate(fragile, dict(n=100), up, [dict(n=100)])
check('9.9.2 reproduced: a rule that breaks at x0.75 / x1.25 passes the gate (sensitivity computed after passed, never read)', g0['passed'] and g0['sensitivity']['fragile'], (g0['passed'], g0.get('sensitivity')))
reset(); g1 = HN.gate(fragile, dict(n=100), up, [dict(n=100)])
check('9.9.3: the same rule is blocked by the sensitivity gate, with the reason', not g1['passed'] and g1['level1'] and g1['luck_guard'] and any('רגישות' in x for x in g1['blocked_by']), (g1['passed'], g1.get('blocked_by')))
g2 = HN.gate(ok_rule, dict(n=100), up, [dict(n=100)])
check('9.9.3: a robust rule on the same prices still passes all gates', g2['passed'] and g2['gates_ok'], (g2['passed'], g2.get('blocked_by'), g2['level1'], g2['luck_guard']))
ok_, why_ = HN.gates_ok(dict(robust=True), dict(fragile=False), dict(available=True, sensitive=True)); check('9.9.3: a second source that differs by more than 10% blocks', not ok_ and 'מקור שני' in why_[0])
ok_, why_ = HN.gates_ok(dict(robust=True), dict(fragile=False), dict(available=False)); check('9.9.3: no second source available is not a block', ok_)

def factory_with(state, result, paper_days=60, start='2026-08-01'):
    h = tempfile.mkdtemp(); F = FAC.Factory(h, clock=lambda: pd.Timestamp('2026-10-30', tz='UTC').timestamp())
    F.add('trend', dict(n=100), 'test'); i = next(iter(F.st['ideas'].values())); i['state'] = state; i['paper'] = dict(start=start, value=1100., pos=1., last=None, days=paper_days, dd=-5.)
    F._append('results.jsonl', dict(dict(id=i['id'], auto_id='A1', tested='2026-07-31 00:10:00', passed=True, level1=True, luck_guard=True, sanity=[], margin=1.,
                                        vs_v7={'2018-2021': dict(above=True), '2022+': dict(above=True)}, level2=True), **result))
    return F, i
res_bad = dict(result={'2022+': dict(final=3000., basket_line=1500.)}, red_team=dict(robust=False), sensitivity=dict(fragile=False), second_source=dict(available=False))
FAC.SAFE['gates'] = False; F, i = factory_with('paper', res_bad); F.promote({i['paper']['start']: dict(ret=.05, dd=-6.)})
check('9.9.2 reproduced: an idea whose red team failed becomes a candidate (promote() never read it)', i['state'] == 'candidate', (i['state'], i.get('hold_reason')))
reset(); F, i = factory_with('paper', res_bad); F.promote({i['paper']['start']: dict(ret=.05, dd=-6.)})
check('9.9.3: paper -> candidate needs the red team, sensitivity and second source of its last test', i['state'] == 'paper' and 'צוות אדום' in (i.get('hold_reason') or ''), (i['state'], i.get('hold_reason')))

# ---- 3. N8: decay against the test's promise, daily, with a trigger and a demotion
dd_ = pd.date_range('2025-06-01', '2026-10-30', freq='D', tz='UTC'); n_ = len(dd_)
pxd = pd.Series(40000 * np.exp(np.cumsum(np.random.default_rng(3).normal(0, .002, n_))), index=dd_)      # a flat market: no excess over the basket line
res_ok = dict(result={'2022+': dict(final=3000., basket_line=1500.)}, red_team=dict(robust=True), sensitivity=dict(fragile=False), second_source=dict(available=False))
res_hi = dict(res_ok, result={'2022+': dict(final=30000., basket_line=1500.)})      # a test that promised 20x the basket line (0.18% a day)
FAC.SAFE['decay'] = False; F, i = factory_with('candidate', res_hi); F.paper_step(pxd)
check('9.9.2 reproduced: a candidate far below its test\'s promise is not touched (no daily decay watch in the factory)', i['state'] == 'candidate' and not i.get('trigger') and not i.get('degraded'), (i['state'], i['paper'].get('decay')))
reset(); F, i = factory_with('candidate', res_hi); F.paper_step(pxd); c = i['paper'].get('decay') or {}
check('9.9.3: the CUSUM against the promise (ln(30000/1500) over the 2022+ days) alarms', c.get('alarm') and abs(c['mu0_pct'] - math.log(20) / (pd.Timestamp('2026-07-31') - pd.Timestamp('2022-01-01')).days * 100) < 1e-3, c)
check('9.9.3: the alarm triggers a retest, marks the idea degraded and moves it down one stage (candidate -> paper)', i['state'] == 'paper' and i.get('trigger') and i.get('degraded', {}).get('from_state') == 'candidate'
      and F.st['demoted_now'] and F.st['demoted_now'][0]['to'] == 'paper', (i['state'], i.get('trigger'), F.st.get('demoted_now')))
F.paper_step(pxd); check('9.9.3: not demoted again the next day (30 days between two demotions)', i['state'] == 'paper' and not F.st['demoted_now'])
F, i = factory_with('experiment', res_hi); F.st['experiments'][i['id']] = dict(id=i['id'], state='on'); F.paper_step(pxd)
check('9.9.3: an experiment idea that degrades goes down to paper; the experiment is marked (stopping its money is a separate switch)', i['state'] == 'paper' and F.st['experiments'][i['id']].get('degraded') and F.st['experiments'][i['id']]['state'] == 'on', (i['state'], F.st['experiments']))
F, i = factory_with('paper', res_hi); F.paper_step(pxd); check('9.9.3: a paper idea that degrades goes to the waiting room with a trigger (tested again)', i['state'] == 'waiting' and F.score(i) > 0, (i['state'], F.score(i)))
F, i = factory_with('candidate', res_ok, start='2026-10-01'); pu = pd.Series(np.exp(np.log(40000) + np.cumsum(np.full(n_, .004))), index=dd_); F.paper_step(pu)
check('9.9.3: an idea that keeps its promise is not degraded', i['state'] == 'candidate' and not (i['paper'].get('decay') or {}).get('alarm'), i['paper'].get('decay'))
v = F.view(); check('9.9.3: the factory page has the decay log, the degraded mark and the switches', 'decay_log' in v and 'safety' in v and all('degraded' in x for x in v['ideas']))

# loop families: against the test's promise, not holding (learning.decay_vs_promise)
days = pd.date_range('2026-06-01', periods=80, freq='D'); r_ = np.random.default_rng(4)
ser = {'hold': pd.Series(1000 * np.cumprod(1 + np.full(80, .01)), index=days), 'hv_shadow': pd.Series(1000 * np.cumprod(1 + r_.normal(.0003, .0005, 80)), index=days),
       'v7': pd.Series(1000 * np.cumprod(1 + r_.normal(.001, .02, 80)), index=days)}
ser['v7m_half'] = ser['v7'] * np.cumprod(1 + r_.normal(-.006, .001, 80))
LRN.SAFE['vs_promise'] = False; d0 = LRN.decay_vs_promise(lambda f: ser.get(f))
check('9.9.2 reproduced: the harvest sleeve, above what R3 promised against cash, alarms against holding', d0['hv_shadow']['alarm'] and d0['hv_shadow']['bench'] == 'hold', d0.get('hv_shadow'))
reset(); d1 = LRN.decay_vs_promise(lambda f: ser.get(f))
check('9.9.3: against its promise (R3, vs cash) the same sleeve is fine', not d1['hv_shadow']['alarm'] and d1['hv_shadow']['bench'] == 'cash' and d1['hv_shadow']['mu0_pct'] > 0, d1.get('hv_shadow'))
check('9.9.3: the half-size short that loses 0.6% a day to V7 (R6b promised +0.003%) alarms', d1['v7m_half']['alarm'] and d1['v7m_half']['bench'] == 'v7', d1.get('v7m_half'))

# ---- 4. N8: the error engine's ideas reach the factory as data
view = dict(where=[dict(significant=True, what='כיוון ליום', state='תנודתיות גבוהה', worse_pct=30, t=3.1, n=200)],
            forecasts=dict(dir=[dict(h=7, causes=[dict(code='no_resolution', title='לא מבחין', size='Brier 0.25')])]),
            trades={'v7': dict(label='V7', by_cause=[dict(code='cost', share_pct=40, n=12, usd=30.)])})
ide = ER.ideas(view)
check('9.9.3: errors.ideas carries a template and parameters on the factory grid', {x.get('template') for x in ide} == {'volcap', 'weekly', 'breakout'}, [(x['title'], x.get('template'), x.get('params')) for x in ide])
FAC.SAFE['structured_ideas'] = False; F = FAC.Factory(tempfile.mkdtemp()); F.seed(error_ideas=[dict(x) for x in ide]); n_old = sum(1 for x in F.st['ideas'].values() if x['by'] == 'errors' or 'מנוע הטעויות' in x['source'])
check('9.9.2 reproduced: the keyword route adds nothing from the error engine (no title has "שבוע" and "מומנטום")', n_old == 0, n_old)
reset(); F = FAC.Factory(tempfile.mkdtemp()); ei = [dict(x) for x in ide]; F.seed(error_ideas=ei); got = [F.st['ideas'].get(x.get('factory_id')) for x in ei]
check('9.9.3: each error idea reaches the factory as its template (two are the board seeds already there, one is new)', all(got) and sorted(x['template'] for x in got) == ['breakout', 'volcap', 'weekly']
      and any(x['by'] == 'errors' and 'מנוע הטעויות' in x['source'] for x in got), [(x.get('title'), x.get('factory_id')) for x in ei])
check('the error ideas use only grid values (the luck guard needs neighbours)', all(any(abs(v - g) < 1e-9 for g in FAC.TEMPLATES[t['template']]['params'][k]) for t in ER.IDEA_TEMPLATES.values() for k, v in t['params'].items()))

es = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'engine.py'), encoding='utf-8').read()
check('engine: the switches reach harness/factory/learning; decay daily in loop_job; demotions sent; the experiment stop only behind its switch',
      "(HNS,'harness'),(FAC,'factory'),(LRN,'learning')" in es and 'LRN.decay_vs_promise(LOOP.series)' in es and "fac().st.get('demoted_now')" in es and "get('decay_stops_experiment',False)" in es)
print('passed all' if not fails else f'FAILED {len(fails)}: {fails}')
sys.exit(1 if fails else 0)
