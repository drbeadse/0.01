"""9.4: the portfolio manager (seven answers, sleeves gated by test AND route, risk checks, the daily record, the plan of versions), the steps
inside the trend (the zigzag on the candle path, staircases, the continuation events and their outcomes, the live view, the forward test F2),
the research of 9.4 against its files (R42, R48, R49, R50 and the pre-registration order), the registry, the AI tools, the engine's wiring,
the pages, the requirements and the glossary."""
import os, sys, json, tempfile, re, math
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); home0 = os.path.join(here, '..'); sys.path.insert(0, app); sys.path.insert(0, here)
import numpy as np, pandas as pd
import portfolio as PF, steps as ST, registry as REG, errors as ER, aibrain as AB, requirements as RQ
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
rng = np.random.default_rng(94)

# ---- 1. the research of 9.4 and its pre-registration
R4 = os.path.join(home0, 'research_9.4'); J = lambda f: json.load(open(os.path.join(R4, f), encoding='utf-8'))
pre = open(os.path.join(R4, 'PREREG_b.md'), encoding='utf-8').read()
i_m, i_add, i_res, i_am = pre.index('## Part m'), pre.index('### Part m, addendum'), pre.index('### Part m, results'), pre.index('### Part m, amendment of F2')
check('pre-registration: part m, then the R50/F2 addendum, then the results, then the F2 amendment (written before any forward data)', i_m < i_add < i_res < i_am and 'before R50 was computed' in pre and 'before any forward data exists' in pre)
check('pre-registration: R43 and R36 are marked as already answered (R1 and R34), not run again', 'Already answered, not run again' in pre and 'R43' in pre[i_m:i_add] and 'R36' in pre[i_m:i_add])
r42, r48, r49, r50 = J('r42.json'), J('r48.json'), J('r49.json'), J('r50.json')
check('R42: none of E, E60 and C passed; equal risk had the smaller drawdown from 2022 and less money', not any(r42['R42_passed'].values()) and r42['periods']['2022+']['E']['dd'] > r42['periods']['2022+']['v7_core']['dd']
      and r42['periods']['2022+']['E']['final'] < r42['periods']['2022+']['v7_core']['final'] and r42['E_weights_end_of_year']['2020']['harvest'] >= .7)
check('R48: the baseline is R35\'s V7 core exactly (6,601.6 and 3,287.8); none of 4 passed; the reload came by limit 41% to 54% of the time',
      r48['periods']['2018-2021']['v7_core']['final'] == 6601.6 and r48['periods']['2022+']['v7_core']['final'] == 3287.8 and not any(r48['R48_passed'].values())
      and all(40 <= v['reload_by_limit_pct'] <= 54 for p in r48['periods'].values() for v in p['variants'].values()))
check('R49: 40 cases x 5 fees; no case passed level 1 at any fee, 0% included', len(r49['summary']) == 40 and all(v['highest_fee_level1'] is None for v in r49['summary'].values())
      and all(set(c) == {'0.25%', '0.15%', '0.1%', '0.05%', '0%'} for c in r49['cases'].values()))
check('R50: none passed; the random-walk share is biased on shuffled candles (+7 points or more), and against them the real staircases continued less from 15m to 4h',
      not any(r50['R50_passed'].values()) and all(r50['random_walk_check'][k]['edge_pts'] > 6 for k in ('15m', '1h', '4h', '1d'))
      and all(r50['per_tf'][k][p]['long']['hit_minus_shuffled_pts'] < 0 for k in ('15m', '1h', '4h') for p in ('2018-2021', '2022+')) and 't 1.9' in r50['reading'])
check('R50: the trade view is negative from 15m to 4h in both periods', all(r50['per_tf'][k][p]['long']['net_mean_pct'] < 0 for k in ('15m', '1h', '4h') for p in ('2018-2021', '2022+')))

# ---- 2. the registry
S = REG.summary(); ck = {r['id']: r for r in REG.check(home0)}
check('registry: at least the 51 tests of 9.4; the 6 that passed then still pass; R42, R48 and R50 failed with a known cause and a reason; R43, R36, R49 and F2 have no gate',
      S['total'] >= 51 and {'R3', 'R6b', 'R24', 'R24b', 'R25b', 'R41'} <= set(S['passed_ids']) and all(not REG.passed(t) for t in ('R42', 'R48', 'R50'))
      and all(t['cause'] in ER.CAUSES and t['why'] for t in REG.TESTS if t['id'] in ('R42', 'R48', 'R50')) and all(t['passed'] is None for t in REG.TESTS if t['id'] in ('R43', 'R36', 'R49', 'F2')), S)
check('registry: the 9.4 verdicts agree with their files', all(ck[t]['exists'] and ck[t]['agrees'] for t in ('R42', 'R48', 'R50')) and ck['R49']['exists'] and ck['R43']['exists'] and ck['R36']['exists'])
check('registry: the new parts and the search', REG.PARTS.get('portfolio') == 'מנהל התיק' and REG.PARTS.get('steps') and 'R48' in [t['id'] for t in REG.search('מדרגות')])

# ---- 3. the steps: a staircase built by hand
seq = [100, 104, 110, 107, 105, 109, 115, 112, 110, 113.5, 116, 120]
C = np.array(seq, float); O = np.r_[C[0], C[:-1]]; H = np.maximum(O, C); L = np.minimum(O, C)
w = ST.walk(O, H, L, C, .03); kinds = ''.join(p[0] for p in w['pivots']); ev = w['events']
check('walk: pivots L100 H110 L105 H115 L110 in that order', kinds.startswith('LHLHL') and [round(p[1], 1) for p in w['pivots'][:5]] == [100, 110, 105, 115, 110], w['pivots'])
check('walk: one long event when the low of 110 is confirmed at 113.3: target 115 + 0.2%, stop 110 - 0.2%, reached on the next candle', len(ev) == 1 and ev[0]['side'] == 'long' and abs(ev[0]['p'] - 113.3) < 1e-9
      and abs(ev[0]['target'] - 115 * 1.002) < 1e-9 and abs(ev[0]['stop'] - 110 * .998) < 1e-9 and ev[0]['outcome'] == 1 and ev[0]['k_out'] == 10, ev)
e0 = math.log(113.3 / (110 * .998)) / (math.log(115 * 1.002 / 113.3) + math.log(113.3 / (110 * .998))); net0 = 115 * 1.002 * (1 - ST.FEE) / (113.3 * (1 + ST.SLIP) * (1 + ST.FEE)) - 1
check('walk: the random-walk share and the net result of that event by hand', abs(ev[0]['e'] - e0) < 1e-12 and abs(ev[0]['net'] - net0) < 1e-12, (ev[0]['e'], ev[0]['net']))
sc = ST.staircase(w['pivots'], w['d'], w['ext'], 120.)
check('staircase: up, one step, the leg up from 110', sc['kind'] == 'up' and sc['steps'] == 1 and sc['leg'] == 'up' and sc['leg_from'] == 110 and sc['last_top'] == 115, sc)
Cd = np.array([200, 195, 188, 191, 194, 190, 186, 182, 185, 188, 189, 185, 183, 180.]); Od = np.r_[Cd[0], Cd[:-1]]; wd = ST.walk(Od, np.maximum(Od, Cd), np.minimum(Od, Cd), Cd, .03); sd = ST.staircase(wd['pivots'], wd['d'], wd['ext'], 180.)
check('staircase: going down: H200 L188 H194 L182 H189, one short event at 189 x 0.97 that reaches 182 - 0.2%', [round(p[1]) for p in wd['pivots']] == [200, 188, 194, 182, 189] and sd['kind'] == 'down' and sd['steps'] == 1
      and len(wd['events']) == 1 and wd['events'][0]['side'] == 'short' and abs(wd['events'][0]['p'] - 189 * .97) < 1e-9 and wd['events'][0]['outcome'] == 1, (wd['pivots'], wd['events']))
# a random walk: pivots alternate, every event is ordered, outcomes are 0 or 1 and the trade view pays the cost
n = 60000; r = rng.normal(0, .004, n); Cr = 100 * np.exp(np.cumsum(r)); Or = np.r_[100, Cr[:-1]]; Hr = np.maximum(Or, Cr) * np.exp(np.abs(rng.normal(0, .001, n))); Lr = np.minimum(Or, Cr) * np.exp(-np.abs(rng.normal(0, .001, n)))
wr = ST.walk(Or, Hr, Lr, Cr, .008); kk = [p[0] for p in wr['pivots']]; sr = ST.score(wr['events'], 'long')
check('walk on a random walk: pivots alternate; long events have stop < price < target; outcomes 0/1', all(kk[i] != kk[i + 1] for i in range(len(kk) - 1))
      and all(e['stop'] < e['p'] < e['target'] for e in wr['events'] if e['side'] == 'long') and all(e['outcome'] in (0, 1, None) for e in wr['events']), sr)
check('walk on a random walk: the share from the random-walk formula is not a fair baseline at candle resolution (an "edge" appears with nothing to predict: why R50 compares with shuffled candles and F2 is judged on the net); the trade view loses about the cost',
      sr['n'] > 1000 and sr['edge_pts'] > 0 and -0.8 < sr['net_mean_pct'] < -0.3, sr)

# ---- 4. the steps: the live view and the forward test F2
ix = pd.date_range('2025-01-01', periods=320 * 1440, freq='1min', tz='UTC'); wv = np.cumsum(rng.normal(0, .0006, len(ix))); Cm = 60000 * np.exp(wv)
m = pd.DataFrame(dict(open=np.r_[Cm[0], Cm[:-1]], high=np.maximum(Cm, np.r_[Cm[0], Cm[:-1]]) * 1.0002, low=np.minimum(Cm, np.r_[Cm[0], Cm[:-1]]) * .9998, close=Cm), index=ix)
cw = ST.candles(m.iloc[:3 * 10080], '1w', 10080)
check('candles: weeks start on Monday (UTC), high/low/close of the minutes', all(t.dayofweek == 0 for t in cw.index[1:]) and abs(cw.high.iloc[1] - m.high[cw.index[1]:cw.index[2] - pd.Timedelta(minutes=1)].max()) < 1e-9)
home = tempfile.mkdtemp(); os.makedirs(os.path.join(home, 'research_9.4')); [open(os.path.join(home, 'research_9.4', f), 'w').write(open(os.path.join(R4, f)).read()) for f in ('r48.json', 'r49.json', 'r50.json')]
v = ST.view(m, home)
check('view: 9 time frames; candles capped; the year has too few candles; the research rows are attached', v['ok'] and len(v['rows']) == 9 and all(r_['candles'] <= ST.LIVE_CANDLES for r_ in v['rows'] if r_.get('ok'))
      and not [r_ for r_ in v['rows'] if r_['name'] == '1y'][0]['ok'] and [r_ for r_ in v['rows'] if r_['name'] == '1h'][0]['research']['2022+']['long']['n'] > 1000, [(r_['name'], r_.get('ok')) for r_ in v['rows']])
check('view: each row has the staircase, the legs and the live continuation; the shuffled share from R50', all({'kind', 'steps', 'leg', 'up_median_pct', 'live_long'} <= set(r_) for r_ in v['rows'] if r_.get('ok'))
      and [r_ for r_ in v['rows'] if r_['name'] == '4h'][0].get('shuffled_hit_pct') == r50['per_tf']['4h']['shuffled_null_long']['hit_pct'])
check('view: the research digest says R48, R49 and R50 failed', v['research']['R48']['passed'] is False and v['research']['R49']['level1_any_fee'] == [] and v['research']['R50']['passed'] == [])
dg = ST.digest(v); check('digest for the AI: one short line per time frame', len(dg) == 9 and len(json.dumps(dg, ensure_ascii=False)) < 2500, len(json.dumps(dg, ensure_ascii=False)))
f2 = ST.f2_update(m, home, now=pd.Timestamp('2025-03-01', tz='UTC'))
check('F2: starts on the given day, grades 1h, 4h and 1d, judged on the net only after 100 cases', f2['start'] == '2025-03-01' and set(f2['per_tf']) == {'1h', '4h', '1d'} and f2['rule']['judged'].startswith('mean net')
      and all((v_['verdict'] in ('עבר', 'לא עבר')) if v_['n'] >= 100 else v_['verdict'].startswith('אוסף') for v_ in f2['per_tf'].values()), {k: (x['n'], x['verdict']) for k, x in f2['per_tf'].items()})
f2b = ST.f2_update(m, home); check('F2: the start day is kept on the next run; the verdict uses the net (a random walk does not pass)', f2b['start'] == '2025-03-01' and all(x['verdict'] != 'עבר' for x in f2b['per_tf'].values()))
src = open(os.path.join(app, 'steps.py'), encoding='utf-8').read()
check('steps: the F2 verdict reads t_net and the net, not the random-walk share', "(s.get('t_net') or 0) >= F2['t'] and (s.get('net_mean_pct') or 0) > 0" in src and "s.get('t_edge') or 0) >= F2" not in src)

# ---- 5. the portfolio manager
ctx = dict(day='2026-11-15', price=95000., v7=dict(target_pct=50, prev_target_pct=75, value=3300., peak=3500., short_pct=0.), vol=dict(daily=.03, pctile=60.),
           real=dict(mode='live', has_keys=True, equity=1000.), forecasts=[dict(h=1, p_up=52.1), dict(h=7, p_up=55.)], shrink1d=dict(active=True, p_up=51.2),
           registry=['R3', 'R6b', 'R24', 'R24b', 'R25b', 'R41'], events=dict(fed_day=False), harvest=dict(mode='off'), margins=[dict(stage='read')])
d = PF.decide(ctx); Q = {q['q']: q for q in d['questions']}; sl = {s['key']: s for s in d['sleeves']}
check('decide: seven questions, each with an answer, numbers and a reason', len(d['questions']) == 7 and all(q['a'] and q['note'] and isinstance(q['n'], dict) for q in d['questions']), list(Q))
check('decide: the size is V7\'s; risk at one daily move and a bad week in dollars', Q['כמה גדול?']['n']['exposure_pct'] == 50 and Q['כמה גדול?']['n']['risk_1sd_day_usd'] == 15.0 and Q['כמה גדול?']['n']['risk_2sd_week_usd'] == round(1000 * .5 * .03 * math.sqrt(7) * 2, 2))
check('decide: today\'s change of -25 points, its cost at 0.3% a side, and the drawdown from the peak', Q['איפה נכנסים?']['n']['change_pts'] == -25 and Q['כמה זה עולה?']['n']['cost_today_usd'] == 0.75 and Q['מה יראה שטעיתי?']['n']['dd_pct'] == -5.7)
check('decide: sleeves need a passed test AND an open route: V7 in money, harvest and half short passed with their route closed, the rest on paper',
      sl['v7']['state'] == 'בכסף' and sl['v7']['weight'] == .5 and sl['harvest']['state'] == 'עבר, הנתיב סגור' and sl['half_short']['state'] == 'עבר, הנתיב סגור'
      and all(sl[k]['state'] == 'נייר או צל' and sl[k]['weight'] == 0 for k in ('risk_eq', 'mom_w', 'steps', 'small_tf')))
d2 = PF.decide(dict(ctx, registry=['R3', 'R24', 'R41'], margins=[dict(stage='live')], v7=dict(ctx['v7'], short_pct=40.)))
check('decide: a route that is open does not give money when the test is not in the registry; with both, the half short is half of V7\'s short',
      {s['key']: s for s in d2['sleeves']}['half_short']['weight'] == 0 and {s['key']: s for s in PF.decide(dict(ctx, margins=[dict(stage='live')], v7=dict(ctx['v7'], short_pct=40.)))['sleeves']}['half_short']['weight'] == .2)
d3 = PF.decide(dict(ctx, v7=dict(ctx['v7'], value=2500.), vol=dict(daily=.06, pctile=97.), events=dict(fed_day=True)))
check('decide: the risk checks warn on a drawdown past 25% and extreme volatility; a Fed day is shown but is not a warning', set(d3['warnings']) == {'ירידה מהשיא מעל האזהרה', 'תנודתיות לא קיצונית'}
      and any(c['name'] == 'יום החלטת ריבית' and not c['ok'] and c.get('soft') for c in d3['checks']))
d0 = PF.decide({}); check('decide: with nothing known it still answers and warns nothing', len(d0['questions']) == 7 and d0['warnings'] == [] and d0['action'] == 'אין שינוי')
d4 = PF.decide(dict(ctx, v7=dict(ctx['v7'], target_pct=.25 * 100, prev_target_pct=25., value=3500.), vol=dict(daily=.0185, pctile=25.), real=dict(mode='live', has_keys=True, equity=10.)))
check('decide: a tiny account says "less than 1$", and no change at the peak shows 0.0 (not -0.0)', 'פחות מ-1$' in d4['questions'][6]['a'] and d4['questions'][4]['n']['dd_pct'] == 0.0 and str(d4['questions'][4]['n']['dd_pct']) == '0.0')
home2 = tempfile.mkdtemp(); PF.record(home2, d); PF.record(home2, dict(d, action='x')); PF.record(home2, dict(d, day='2026-11-16'))
vw = PF.view(home2); check('record: one per day (the last of a day wins), the view has history, the plan and the targets', vw['records'] == 2 and PF.load(home2)[0]['action'] == 'x' and len(vw['history']) == 2 and vw['plan'][0]['ver'] == '9.4' and len(vw['targets']) == 4)
check('plan: 9.4, 9.5, 9.6, 9.7 in order and 10.0 last; 9.4 says its tests failed; money only at 10.0 with your phrase', [p['ver'] for p in PF.PLAN][:4] == ['9.4', '9.5', '9.6', '9.7'] and PF.PLAN[-1]['ver'] == '10.0' and 'נכשלו' in PF.PLAN[0]['result'] and 'המשפט שלך' in PF.PLAN[-1]['gate'])
dgp = PF.digest(vw); check('digest for the AI: the seven answers and the warnings, short', len(dgp['answers']) == 7 and len(json.dumps(dgp, ensure_ascii=False)) < 2000)
psrc = open(os.path.join(app, 'portfolio.py'), encoding='utf-8').read()
check('portfolio: it never orders and never opens a route (no order, venue or phrase code)', not re.search(r'place_order|venue|confirm_text|\.order\(|requests|urllib', psrc))

# ---- 5b. the in-place upgrade also brings the research folders (until 9.3 it did not, so the registry could not open new result files)
import upgrade as UPG, shutil
_old = tempfile.mkdtemp(); _new = tempfile.mkdtemp()
for _d in ('app', 'frozen', 'tests'): os.makedirs(os.path.join(_old, _d)); os.makedirs(os.path.join(_new, _d))
open(os.path.join(_old, 'app', 'engine.py'), 'w').write("PKG='BTC_Bot_Live_v9.2.zip'\n"); open(os.path.join(_new, 'app', 'engine.py'), 'w').write("PKG='BTC_Bot_Live_v9.4.zip'\n")
os.makedirs(os.path.join(_old, 'research_9.2')); open(os.path.join(_old, 'research_9.2', 'old.json'), 'w').write('{}'); os.makedirs(os.path.join(_old, 'state')); open(os.path.join(_old, 'state', 'keep.txt'), 'w').write('x')
for _d in ('research_9.2', 'research_9.3', 'research_9.4'): os.makedirs(os.path.join(_new, _d)); open(os.path.join(_new, _d, 'r.json'), 'w').write('{}')
UPG.stop_running = lambda *a, **k: True
_rc = UPG.upgrade_in_place(_new, _old, yes=True, out=lambda *a: None)
check('upgrade in place: the research folders 9.2 to 9.4 arrive, the old one is kept aside, state stays', _rc in (0, None) and all(os.path.isfile(os.path.join(_old, d, 'r.json')) for d in ('research_9.2', 'research_9.3', 'research_9.4'))
      and os.path.isfile(os.path.join(_old, 'state', 'keep.txt')) and any(os.path.isfile(os.path.join(_old, k, 'research_9.2', 'old.json')) for k in os.listdir(_old) if k.startswith('app_before_')), (_rc, sorted(os.listdir(_old))))

# ---- 6. AI tools, engine wiring, pages, requirements, glossary
import tempfile as _tf; _b = AB.AIBrain(_tf.mkdtemp())
_dg = _b.digest(dict(errors={'headline': ['x']}, portfolio={'action': 'y'}, steps={'1d': 'z'})) if _b else {}
check('AI digest: the error engine, the manager and the steps reach every decision (9.3 left the error digest out; fixed here)', _dg.get('errors') == {'headline': ['x']} and _dg.get('portfolio') == {'action': 'y'} and _dg.get('steps') == {'1d': 'z'}, sorted(_dg)[:30])
names = [t['name'] for t in AB.TOOLS]; check('AI tools: portfolio and steps added, at least 11, names unique', 'portfolio' in names and 'steps' in names and len(names) >= 11 and len(names) == len(set(names)), names)
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: version 9.x, the manager runs after the error engine, F2 daily, routes, tools, digest, requirements context',
      "tg_.abs().max()<=1.0001: tg_=tg_*100" in eng and re.search(r"PKG='BTC_Bot_Live_v(9|0)\.\d+(\.\d+)?\.zip'", eng) is not None and "d7['short_btc']" in eng and re.search(r"    errors_job\(cl,I_\)\n(    [^\n]*\n){0,2}    portfolio_job\(cl,days7,m\)", eng) is not None and all(x in eng for x in ("PMG.record(HOME,dec)", "STP.f2_update(m,HOME)", "'/api/portfolio'", "'/api/steps'",
                              "if name=='portfolio':", "if name=='steps':", "'timeframes','portfolio','steps'", "portfolio=pm_,steps=st_", "portfolio=S.get('portfolio'),steps_f2=S.get('steps_f2')")))
check('engine: the module names do not clash (PFM is the paper fee model; the manager is PMG, the steps STP) and nothing rebinds them', 'portfolio as PMG, steps as STP' in eng and not re.search(r'(^|[^.\w])(PMG|STP)\s*=', eng, re.M) and 'PFM.view(' not in eng)
for p_ in ('portfolio', 'steps'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); ids_ = set(re.findall(r'id="([^"]+)"', s_)); used = set(re.findall(r"\$\('([^']+)'\)", s_)) | set(re.findall(r"rows\('([^']+)'", s_)) | set(re.findall(r"empty\('([^']+)'", s_))
    missing = sorted(u for u in used if u not in ids_)
    check(f'page {p_}: every element its script uses exists; the menu has both pages; version 9.x', not missing and 'href="/portfolio"' in s_ and 'href="/steps"' in s_ and re.search(r'id="ui-ver">(9\.\d+(\.\d+)?|V0\.\d+)<', s_) and f"fetch('/api/{p_}'" in s_, missing)
pages = [f for f in os.listdir(app) if f.endswith('.html')]; check('every page carries the same 9.x menu', len({re.search(r'id="ui-ver">(9\.\d+(?:\.\d+)?|V0\.\d+)<', open(os.path.join(app, f), encoding='utf-8').read()).group(1) for f in pages if '<!--NAV-->' in open(os.path.join(app, f), encoding='utf-8').read()}) == 1 and all(re.search(r'id="ui-ver">(9\.\d+(\.\d+)?|V0\.\d+)<', open(os.path.join(app, f), encoding='utf-8').read()) for f in pages if '<!--NAV-->' in open(os.path.join(app, f), encoding='utf-8').read()), len(pages))
ids = [r_[0] for r_ in RQ.R]; check('requirements: rows 80 to 84 for 9.4, at least 84 in all, no duplicates', all(f'ח{i}' in ids for i in range(80, 85)) and len(ids) == len(set(ids)) >= 84)
st_ = {r_['id']: r_ for r_ in RQ.status(dict(version='x', portfolio=dict(day='2026-11-15', action='אין שינוי'), steps_f2={'1h': dict(verdict='אוסף: 3 מתוך 100')}))['rows']}
check('requirements: the live states of 9.4', st_['ח83']['state'] == 'בצל' and 'אוסף' in st_['ח82']['detail'] and st_['ח84']['state'] in ('מתוכנן', 'נבדק'), {k: st_[k]['state'] for k in ('ח80', 'ח81', 'ח82', 'ח83', 'ח84')})
G = json.load(open(os.path.join(app, 'glossary.json'), encoding='utf-8')); terms = {a for x in G['entries'] for a in [x['term']] + x.get('aliases', [])}
check('glossary (from 9.4): the new pages\' words are explained', str(G['version']).startswith(('9.', 'V0.')) and all(t in terms for t in ('מנהל התיק', 'שבע השאלות של היום', 'השרוולים', 'בדיקות סיכון', 'מדרגות בתוך המגמה', 'בנרות מעורבבים', 'הגיע לשיא קודם', 'עליות שמכסות עלות')))
rd = open(os.path.join(home0, 'README.txt'), encoding='utf-8').read(); ch = open(os.path.join(home0, 'CHECKLIST.txt'), encoding='utf-8').read()
check('README and CHECKLIST: 9.4 with what failed, what runs forward and the plan', 'גרסה 9.4' in rd and all(x in rd for x in ('R42', 'R48', 'R49', 'R50', 'F2', '9.5', '10.0')) and '9.4.1 ' in ch and '9.4.12' in ch)
print('\nFAILED:', len(fails)); [print(' -', f) for f in fails]; sys.exit(1 if fails else 0)
