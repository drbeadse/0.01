"""9.2: the research registry against the result files, the half-size margin short (parity with R6b), the map of the future (causality,
paths, reach chances, the ladder on the paths, calibration), levels by the type of day (R25b), the event calendar and the volatility
clock, the rich direction model in the engine, the AI brain's tool loop and the local language model route, the local brain's new
policy, the allocator, the audit after the 9.2 research, the three new recording analyses, the engine's routes and the pages."""
import os, sys, json, tempfile, time, re, gzip, math
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); home0 = os.path.join(here, '..'); sys.path.insert(0, app); sys.path.insert(0, here)
import numpy as np, pandas as pd
import registry as REG, loop as LP, futuremap as FM, fwdplan as FP, events as EVT, pathmodel as PM, aibrain as AB, localbrain as LBR, alloc as ALC, audit as AUD, obmodel as OBM, harvest as HV, requirements as RQ
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def mk(key=True):
    h = tempfile.mkdtemp(); os.makedirs(f'{h}/state'); os.makedirs(f'{h}/secrets')
    if key: json.dump(dict(key=KEY), open(f'{h}/secrets/anthropic_key.json', 'w'))
    return h
KEY = 'sk-ant-' + 'q' * 40; now = [1794700000.]; clock = lambda: now[0]
class Resp:
    def __init__(s, b): s.b = b
    def read(s): return s.b

# ---- 1. the registry: one source of truth, checked against the result files
S = REG.summary(); ck = REG.check(home0)
check('registry: the 33 tests of 9.2 are still there; the five that passed in 9.2 still pass (9.3 adds more)', S['total'] >= 33 and all(i in S['passed_ids'] for i in ['R3', 'R6b', 'R24', 'R24b', 'R25b']) and sum(1 for t in REG.TESTS if t['ver'] in ('7', '7.7', '8.1', '8.2', '9.0', '9.1', '9.2')) == 33, S)
check('registry: every result file exists and its own verdict agrees with the registry', not [r for r in ck if r['exists'] is False or r['agrees'] is False], [r for r in ck if r['exists'] is False or r['agrees'] is False])
check('registry: at least 20 verdicts are read from the files themselves', sum(1 for r in ck if r['agrees'] is True) >= 20, sum(1 for r in ck if r['agrees'] is True))
t6 = next(t for t in REG.TESTS if t['id'] == 'R6b'); t6['passed'] = False; bad = [r['id'] for r in REG.check(home0) if r['agrees'] is False]; t6['passed'] = True
check('registry: a verdict that contradicts its file is caught', bad == ['R6b'], bad)
check('registry: search by words and by id; the digest has every test', [t['id'] for t in REG.search('R23')] == ['R23'] and 'R25b' in [t['id'] for t in REG.search('R25b')] and len(REG.search('קציר')) >= 5 and len(REG.digest()) == S['total'] and 'עבר' in REG.digest()['R24'])
v = REG.view(home0); check('registry view: rows with part names, no bad file', len(v['rows']) == S['total'] and v['bad'] == [] and v['rows'][0]['parts_he'], v['bad'])
rx = json.load(open(os.path.join(home0, 'research_9.2', 'r9x.json'))); ry = json.load(open(os.path.join(home0, 'research_9.2', 'r9y.json')))
check('research 9.2: R6b passed in both periods with the numbers the pages show', rx['R6b']['passed'] and rx['R6b']['2022+']['half_short']['final'] == 3370.8 and rx['R6b']['2022+']['half_short']['max_dd'] == -32.6 and rx['R6b']['2016-2021']['ok'])
check('research 9.2: R22, R19, R11b, R12e, R18e, R4b, R25 did not pass; R24 and R25b passed', not rx['R19']['passed'] and not any(v_ for k_, v_ in rx['R22'].items() if k_.endswith('passed')) and not any(v_['passed'] for v_ in rx['R11b'].values())
      and not any(v_['passed'] for v_ in rx['R12e'].values()) and not ry['R18e']['passed'] and not ry['R4b']['passed'] and not ry['R25']['passed'] and ry['R24']['passed'] and ry['R24b']['passed'] and ry['R24b']['tail_gap_30'] < 5 and ry['R25b']['passed'] and not ry['R28']['passed'] and ry['R28']['2022+']['final_btc_units'] < 500)
check('research 9.2: the pre-registrations are in the package', all(os.path.isfile(os.path.join(home0, 'research_9.2', f)) for f in ('PREREG.md', 'PREREG_b.md', 'r9x.py', 'r9y.py', 'r9z.py', 'r9w.py', 'r9v.py')))

# ---- 2. the half-size margin short: the loop's code gives R6b's numbers
D = pd.read_csv(os.path.join(here, 'fixtures', 'v7days_2022.csv.gz'), index_col=0, parse_dates=True)
s1 = LP.margin_short_value(D, pd.Timestamp('2022-01-01')); sh = LP.margin_short_value(D, pd.Timestamp('2022-01-01'), size=.5); dd = lambda s: round(float((s / s.cummax() - 1).min() * 100), 1)
check('half-size short: 3,370.8 and a drawdown of -32.6% (R6b), the full size still 3,500.6 and -34.6% (R6)', round(float(sh.iloc[-1]), 1) == 3370.8 and dd(sh) == -32.6 and round(float(s1.iloc[-1]), 1) == 3500.6 and dd(s1) == -34.6, (float(sh.iloc[-1]), dd(sh)))
check('loop: the new families and their verdict rules', LP.FAM['v7m_half']['passed'] and LP.FAM['v7m_half']['route'] == 'margin' and not LP.FAM['v7m']['passed'] and LP.FAM['alloc'].get('min_days') == 56 and not LP.FAM['hv_h_dir4e']['passed'])

# ---- 3. the map of the future
rng = np.random.default_rng(3); n = 1500; idx = pd.date_range('2022-01-01', periods=n, freq='D', tz='UTC'); r = rng.normal(0, .02, n) * np.where(idx.dayofweek >= 5, .6, 1.)
c = 30000 * np.exp(np.cumsum(r)); o = np.r_[c[0], c[:-1]]; hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, .006, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, .006, n)))
Dd = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx)
f1 = FM.filt(Dd); f2 = FM.filt(Dd.iloc[:900])
check('future map: the volatility filter is causal (the same values with or without the later days)', np.allclose(f1['s2'][:899], f2['s2']) and np.allclose(f1['zc'][:899], f2['zc']))
C1, H1, L1 = FM.simulate(f1['zc'], f1['zh'], f1['zl'], f1['next'], f1['V'], 30, 500, seed=1); C2, _, _ = FM.simulate(f1['zc'], f1['zh'], f1['zl'], f1['next'], f1['V'], 30, 500, seed=1)
check('future map: paths are reproducible, positive, and each day\'s high and low contain its close', C1.shape == (500, 30) and np.array_equal(C1, C2) and (C1 > 0).all() and (H1 >= C1 - 1e-12).all() and (L1 <= C1 + 1e-12).all())
Cw, _, _ = FM.simulate(f1['zc'], f1['zh'], f1['zl'], f1['next'] * 9, f1['V'], 7, 2000, seed=2); Cn, _, _ = FM.simulate(f1['zc'], f1['zh'], f1['zl'], f1['next'], f1['V'], 7, 2000, seed=2)
check('future map: three times today\'s volatility gives a wider one-day range', np.std(np.log(Cw[:, 0])) > 2.5 * np.std(np.log(Cn[:, 0])), (np.std(np.log(Cw[:, 0])), np.std(np.log(Cn[:, 0]))))
cal = FM.calibration(Dd, '2024-01-01', (7, 30), 200)
check('future map: on a random walk the 10%-90% band holds the outcome about 80% of the time', 70 <= cal['7']['inside_pct'] <= 90 and 62 <= cal['30']['inside_pct'] <= 95 and cal['7']['n'] > 300, cal)
px = float(c[-1]); od = [dict(side='buy', price=px * .99, label='a'), dict(side='buy', price=px * .9, label='b'), dict(side='sell', price=px * 1.02, label='c')]
m = FM.build(Dd, px, 100., .001, orders=od, n=1000, seed=5); R_ = {x['label']: x for x in m['reach']}
check('future map: the chance to reach an order grows with time and falls with distance', m['ok'] and R_['a']['p1'] <= R_['a']['p7'] <= R_['a']['p30'] and R_['a']['p7'] > R_['b']['p7'] and 0 < R_['c']['p30'] <= 100, R_)
check('future map: the paths carry no drift (about half end above today\'s price)', 42 <= m['price']['30']['up_pct'] <= 58, m['price']['30']['up_pct'])
check('future map: quantiles in order, a fan for every day, loss and gain chances', m['price']['7']['q10'] < m['price']['7']['q50'] < m['price']['7']['q90'] and len(m['fan']) == 30 and set(m['loss']['7']) == {'5', '10', '20'} and m['hold']['30']['q5'] < m['hold']['30']['q95'])
mc = FM.build(Dd, px, 500., 0., n=300, seed=5); check('future map: an account that is all cash does not move', all(abs(v_) < 1e-9 for v_ in mc['hold']['30'].values()), mc['hold']['30'])
Ld = HV.Ladder(cash=200., fee=.0025); Ld.step_bar('t0', px * 1.001, px * .97, px * .98, 1., .02, True, 1., 2., 1.); hv = dict(state=Ld.dump(), vol=.02, params=dict(k=1., m=2., widen=1.), real=True)
mh = FM.build(Dd, px * .98, 200., sum(l['q'] for l in Ld.lots), hv=hv, n=400, n_ladder=60, seed=5)
check('future map: a real harvest ladder is walked along the paths (lots close, buys happen)', 'with_harvest' in mh and mh['harvest']['paths'] == 60 and mh['harvest']['closed_mean'] >= 0 and mh['harvest']['buys_mean'] >= 0, mh.get('harvest'))
hv2 = dict(hv, real=False); check('future map: a shadow ladder is left out of the account', 'with_harvest' not in FM.build(Dd, px, 200., 0., hv=hv2, n=200, seed=5))
check('future map: too little history is refused', not FM.build(Dd.iloc[:100], px, 1., 0.)['ok'])
tr = [dict(day='d', lo=90., hi=110., due='x', real=100.)] * 24 + [dict(day='d', lo=90., hi=110., due='x', real=120.)] * 6
check('future map forward record: under 30 bands = collecting; 80% inside = full score; 50% inside = low', AUD.fmap_live(tr[:10])[0] == 15 and AUD.fmap_live(tr)[0] == 35 and AUD.fmap_live(tr[:6] + tr[24:])[0] == 15 and AUD.fmap_live(tr[:15] + [tr[-1]] * 15)[0] == 10 and AUD.fmap_live([])[0] == 15)

# ---- 4. levels by the type of day (R25b)
lo_k, hi_k = FP.rolling_k(Dd, 730); cd = FP.calibrate_day(Dd.iloc[:-1], Dd.index[-1], 730); j = len(Dd) - 1
check('levels: the multipliers of the planned day are the ones the test R25b used', cd is not None and np.allclose([cd['lo'][p] for p in FP.PROBS], lo_k[j]) and np.allclose([cd['hi'][p] for p in FP.PROBS], hi_k[j]), (cd or {}).get('group'))
we = FP.calibrate(Dd, '2022-01-01', '2100-01-01', dow=(5, 6)); wd = FP.calibrate(Dd, '2022-01-01', '2100-01-01', dow=(0, 1, 2, 3, 4))
check('levels: quieter weekends give nearer levels than weekdays', we['lo'][.2] < wd['lo'][.2] and we['hi'][.2] < wd['hi'][.2], (we['lo'][.2], wd['lo'][.2]))
sat = Dd[Dd.index.dayofweek == 4].index[-1]; pl = FP.plan(Dd[Dd.index <= sat], float(Dd.close[sat]), dict(usd=50., btc=.001)); pw = FP.plan(Dd[Dd.index <= sat + pd.Timedelta(days=2)], float(Dd.close[sat]), dict(usd=50., btc=.001))
check('plan: the day after a Friday is planned as a weekend, the day after a Sunday as a weekday', pl['by_day']['group'] == 'weekend' and pw['by_day']['group'] == 'weekday' and pl['day'] == str(sat + pd.Timedelta(days=1))[:10], (pl['by_day'], pw['by_day']))
check('plan: the half-size short is in the protection table as the one that passed', any('R6b' in p['name'] and p['verdict'] == 'עבר' and p['final'] == 3370.8 for p in pl['protection']))
check('plan: with a short history it falls back to the single multiplier and says so', FP.plan(Dd.iloc[:150], px, dict(usd=1., btc=0.))['by_day'] is None)
tests = ry['R25b']; check('R25b in the file: the gap fell in both groups and both periods', tests['2022+']['weekend']['gap_roll_pts'] < 3 and tests['2022+']['weekday']['gap_roll_pts'] < 1 and tests['2022+']['weekend']['gap_one_pts'] > 10 and tests['2018-2021']['ok'])

# ---- 5. the event calendar and the volatility clock
yrs = {}; [yrs.setdefault(d[:4], []).append(d) for d in EVT.FED]
check('events: eight Fed decisions a year from 2022 to 2027, all on Wednesdays but 7 November 2024', all(len(v_) == 8 for v_ in yrs.values()) and sorted(yrs) == [str(y) for y in range(2022, 2028)] and [d for d in EVT.FED if pd.Timestamp(d).dayofweek != 2] == ['2024-11-07'])
check('events: the decision is at 18:00 UTC in US summer time and 19:00 in winter', EVT.fed_time('2026-07-29').hour == 18 and EVT.fed_time('2026-12-09').hour == 19 and EVT.us_dst('2026-03-08') and not EVT.us_dst('2026-03-07') and not EVT.us_dst('2026-11-01'))
T = lambda s: pd.Timestamp(s, tz='UTC')
check('events now: weekend x0.60, US open x1.77, Fed decision x2.79, a plain hour x1', EVT.now(T('2026-11-15 06:00'))['mult'] == .6 and EVT.now(T('2026-11-16 13:10'))['mult'] == 1.77 and EVT.now(T('2026-12-09 19:30'))['mult'] == 2.79 and EVT.now(T('2026-11-17 03:00'))['mult'] == 1. and EVT.now(T('2026-12-09 03:00'))['fed_day'])
up = EVT.upcoming(T('2026-11-15 06:00'), 14, [dict(id='u1', t='2026-11-20 12:00', name='שלי'), dict(id='u0', t='2026-01-01 00:00', name='ישן')])
check('events upcoming: sorted, the next Fed decision always there, three US opens, the user\'s future event only', [e['ts'] for e in up] == sorted(e['ts'] for e in up) and [e['t'] for e in up if e['kind'] == 'fed'] == ['2026-12-09 19:00'] and sum(1 for e in up if e['kind'] == 'us_open') == 3
      and [e['name'] for e in up if e['kind'] == 'user'] == ['שלי'] and next(e for e in up if e['kind'] == 'expiry')['t'] == '2026-11-27 08:00', [(e['t'], e['kind']) for e in up])
check('events: 2027 dates are marked tentative, 2026 dates are not', any(e['kind'] == 'fed' and e.get('tentative') for e in EVT.upcoming(T('2027-01-20 00:00'), 14)) and not any(e.get('tentative') for e in up))
uh = tempfile.mkdtemp(); os.makedirs(f'{uh}/state'); U = EVT.UserEvents(uh)
check('user events: a bad date or an empty name is refused; a good one is kept and can be removed', not U.add('לא תאריך', 'x')['ok'] and not U.add('2026-12-01 10:00', '')['ok'] and U.add('2026-12-01 10:00', 'דוח')['ok'] and len(EVT.UserEvents(uh).rows) == 1 and U.drop(U.rows[0]['id'])['ok'] and not EVT.UserEvents(uh).rows)
hn = 24 * 400; hidx = pd.date_range('2024-01-01', periods=hn, freq='h', tz='UTC'); hr = rng.normal(0, .004, hn) * np.where(hidx.dayofweek >= 5, .5, 1.) * np.where((hidx.hour == 14) & (hidx.dayofweek < 5), 2., 1.)
hc = 50000 * np.exp(np.cumsum(hr)); Hh = pd.DataFrame(dict(open=np.r_[hc[0], hc[:-1]], high=hc * 1.001, low=hc * .999, close=hc, volume=1.), index=hidx)
ckk = EVT.clock(Hh, '2024-01-01'); g = np.array(ckk['grid'], float)
check('volatility clock: quiet weekends and a loud 14:00 on weekdays show in the grid', g[5:].mean() < .7 and g[:5, 14].mean() > 1.6 and EVT.clock_at(ckk, T('2026-11-16 14:00'))['mult'] > 1.5 and EVT.clock(Hh.iloc[:200]) is None, (g[5:].mean(), g[:5, 14].mean()))
ev = EVT.view(None, [], T('2026-11-15 06:00')); check('events view: now, upcoming, the measured kinds and the source line', ev['now']['day_type'] == 'weekend' and ev['upcoming'] and ev['kinds']['fed']['mult'] == 2.79 and ev['kinds']['funding']['mult'] is None and 'R23' in ev['source'])
check('R23 in the file is what the calendar says', rx['R23']['weekend']['ratio'] == .6 and rx['R23']['us_open']['ratio'] == 1.77 and rx['R23']['fed_decision']['ratio'] == 2.79)

# ---- 6. the rich direction model
n = 5200; idx = pd.date_range('2025-01-01', periods=n, freq='h', tz='UTC'); c = 30000 * np.exp(np.cumsum(rng.normal(0, .006, n))); o = np.r_[c[0], c[:-1]]
h = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.002, low=np.minimum(o, c) * .998, close=c, volume=rng.uniform(1, 5, n)), index=idx)
F1 = PM.features_rich(h); F2 = PM.features_rich(h.iloc[-PM.RICH_MIN:], None, float(h.close.iloc[:-PM.RICH_MIN].max()))
a_, b_ = F1.values[-1], F2.values[-1]; fin = np.isfinite(a_)
check('rich features: a 900-hour window with the earlier high gives the same last row as the whole history', len(F1.columns) == 31 and np.array_equal(np.isfinite(a_), np.isfinite(b_)) and np.allclose(a_[fin], b_[fin], atol=1e-9) and fin.sum() == 28, int(fin.sum()))
cm = pd.DataFrame(dict(CapMVRVCur=1.5, AdrActCnt=rng.uniform(5e5, 9e5, 400), HashRate=rng.uniform(5e8, 9e8, 400)), index=pd.date_range('2024-12-01', periods=400, freq='D', tz='UTC')); oc = PM.onchain_frame(cm)
check('on-chain features: usable two days after their day', oc.index[0] == cm.index[0] + pd.Timedelta(days=2) and set(oc.columns) == set(PM.RICH_ON) and np.isfinite(PM.features_rich(h, oc).mvrv.iloc[-1]))
X = rng.normal(0, 1, (4000, 5)); X[:, 4] = np.nan; y = (X[:, 0] + rng.normal(0, 1, 4000) > 0).astype(float); M2 = PM.fit2(X[:3000], y[:3000], 40); p = PM.predict2(M2, X[3000:])
check('two-model forecast: learns a real signal, ignores an empty feature, gives chances', (p > 0).all() and (p < 1).all() and ((p > .5) == (y[3000:] == 1)).mean() > .7 and not M2['keep'][4], ((p > .5) == (y[3000:] == 1)).mean())
eh = mk(False); calls = []; E = PM.Engine(eh, clock=clock); E.oc_fn = lambda: (calls.append(1), oc)[1]; cut = n - 12
r = E.do_train(h.iloc[:cut], scale=.25)
check('engine: trains the rich model with the others (version 92)', E.M['ver'] == 92 and E.M.get('rich') and E.M['rich']['onchain'] and 'dir0e' in E.M['base'] and len(E.M['rich']['cols']) == 31 and not E.need_train(h.index[cut]), E.M.get('rich_error'))
for i in range(cut, n): E.step(h.iloc[max(0, i - 1500):i + 1], hv=dict(vol=.02, gate=True, k=1., m=2., widen=1.))
sk = E.skill()
check('engine: the rich forecast is made every hour and graded like the others', 0 < E.st['now']['probs']['dir0e'] < 1 and sk['dir0e']['n'] >= 7 and sk['dir0e']['research_bss_pct'] == .49 and sk['dir0e']['base_pct'] is not None and len(calls) == 1, (E.st['now']['probs'].get('dir0e'), sk['dir0e']['n']))
check('engine: a third paper ladder is gated by the rich forecast', set(E.view()['hvh']) == {'plain', 'gated', 'gated_e'} and E.view()['hvh']['gated_e']['value'] is not None and E.view()['rich']['on'] and 'R12e' in E.view()['research'])
E.M['ver'] = 91; check('engine: a model of 9.1 is trained again after the upgrade', E.need_train(h.index[-1]))
E2 = PM.Engine(mk(False), clock=clock); E2.oc_fn = lambda: 1 / 0; E2.do_train(h.iloc[:cut], scale=.25); E2.step(h.iloc[cut - 1500:cut + 1])
check('engine: with no on-chain file the rich model still trains and forecasts', E2.M.get('rich') and not E2.M['rich']['onchain'] and 'dir0e' in E2.st['now']['probs'])
E3 = PM.Engine(mk(False), clock=clock); E3.M = dict(E2.M, rich=None); E3.M['base'] = {k_: v_ for k_, v_ in E2.M['base'].items() if k_ != 'dir0e'}; E3.step(h.iloc[cut - 1500:cut + 1])
check('engine: an old model without the rich part keeps working, and its row shows no number', 'dir0e' not in E3.st['now']['probs'] and E3.skill()['dir0e']['now_pct'] is None and E3.skill()['dir0e']['base_pct'] is None)

# ---- 7. the AI brain's tools
DEC = dict(exposure=.4, short=.1, harvest='on', next_h=12, why='נבדק', expect=dict(dir='up', p=.6, h=24, move_pct=1))
sent = []; script = []
def fake(req, timeout=0):
    body = json.loads(req.data.decode()); sent.append((req.full_url, dict(req.header_items()), body)); out = script.pop(0) if script else dict(stop_reason='end_turn', content=[dict(type='text', text=json.dumps(DEC, ensure_ascii=False))])
    if callable(out): out = out(body)
    return Resp(json.dumps(dict(model='t', usage=dict(input_tokens=5, output_tokens=5), **out)).encode())
tool_use = lambda name, inp, i='tu1': dict(stop_reason='tool_use', content=[dict(type='text', text='בודק'), dict(type='tool_use', id=i, name=name, input=inp)])
tcalls = []
def tool_fn(name, inp):
    tcalls.append((name, inp))
    if name == 'events': raise RuntimeError('boom')
    return dict(touch_within_7d_pct=41.5, note='ok')
CTX = dict(market=dict(v7_core_target=.5, v7_short_frac=.4), events=dict(now=dict(active=[dict(name='סוף שבוע', mult=.6)])), registry=REG.digest(), future=dict(price={'7': {'q10': 1}}),
           engine9=dict(now=dict(flat4=.2, plans=[]), skill=dict(dir0=dict(now_pct=45., base_pct=51., trust=1.), dir0e=dict(now_pct=60., base_pct=51., trust=1.))))
B = AB.AIBrain(mk(), opener=fake, clock=clock); script[:] = [tool_use('level_chance', dict(price=60000))]; r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide, tool_fn=tool_fn)
b1, b2 = sent[0][2], sent[1][2]
check('tools: the first request offers the seven tools of 9.2 (9.3 adds errors and timeframes)', all(n in [t['name'] for t in b1['tools']] for n in ['rule_test', 'level_chance', 'plan_outcomes', 'research', 'events', 'family_record', 'experience']) and all('input_schema' in t for t in b1['tools']))
check('tools: the bot runs the tool the model asked for and sends the result back under the same id', tcalls == [('level_chance', dict(price=60000))] and b2['messages'][1]['role'] == 'assistant' and b2['messages'][2]['content'][0]['type'] == 'tool_result'
      and b2['messages'][2]['content'][0]['tool_use_id'] == 'tu1' and '41.5' in b2['messages'][2]['content'][0]['content'])
d = r['decision']; check('tools: the decision is adopted, with the tools it used, and the use is counted and logged', r['ok'] and d['source'] == 'claude' and d['tools'] == ['level_chance'] and d['exposure'] == .4 and B.st['tool_stats'] == {'level_chance': 1}
                         and B.st['tool_log'][0]['name'] == 'level_chance' and B.st['usage']['calls'] == 2, d.get('tools'))
check('tools: the key is in no log and no state', KEY not in json.dumps(B.st, ensure_ascii=False) and all(KEY not in json.dumps(s_[2]) for s_ in sent))
sent.clear(); tcalls.clear(); script[:] = [tool_use('events', {}), tool_use('no_such_tool', {}, 'tu2')]; B.set_cfg(max_calls_day=24); r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide, tool_fn=tool_fn)
res1 = sent[1][2]['messages'][2]['content'][0]['content']; res2 = sent[2][2]['messages'][4]['content'][0]['content']
check('tools: a tool that fails or does not exist answers with an error and the decision still comes', r['ok'] and 'RuntimeError' in res1 and 'אין כלי כזה' in res2 and tcalls == [('events', {})] and r['decision']['tools'] == ['events', 'no_such_tool'], (res1[:40], res2[:40]))
sent.clear(); tcalls.clear(); script[:] = [tool_use('research', dict(query='x'), f'tu{i}') for i in range(9)]; B.set_cfg(max_tool_rounds=2); r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide, tool_fn=tool_fn)
check('tools: at most max_tool_rounds rounds; the last request has no tools, and a model that still does not answer is replaced by the local brain', len(sent) == 3 and 'tools' in sent[1][2] and 'tools' not in sent[2][2] and len(tcalls) == 2
      and r['ok'] and r['decision']['source'] == 'local', (len(sent), r.get('why_local')))
sent.clear(); script.clear(); B.set_cfg(tools=False); r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide, tool_fn=tool_fn); check('tools off: the request carries no tools', r['ok'] and 'tools' not in sent[0][2] and len(sent) == 1)
dg = B.digest(CTX); check('digest: the calendar, the registry and the map of the future reach the model', dg['events']['now']['active'][0]['mult'] == .6 and len(dg['registry']) == REG.summary()['total'] and dg['future']['price'] and 'rule_test' in AB.SYSTEM and 'R6b' in AB.SYSTEM)
vw = B.view(70000.); check('view: tool names, stats and log; the local language model state', len(vw['tools']['names']) == len(AB.TOOLS) >= 7 and vw['tools']['stats'] and vw['tools']['log'] and vw['llm']['set'] is False and 'llm' in vw['sources'] and 'llm' in vw['modes'])

# ---- 8. a language model on the user's own computer
check('local model address: this computer or the home network only', [AB.local_url_ok(u) for u in ('http://localhost:11434/v1/chat/completions', 'http://127.0.0.1:1234/v1/chat/completions', 'http://192.168.1.20:11434/v1/chat/completions', 'http://10.0.0.5/x',
      'https://api.openai.com/v1/chat/completions', 'http://8.8.8.8/x', 'ftp://localhost/x', 'http://evil.localhost.com/x', '')] == [True, True, True, True, False, False, False, False, False])
B = AB.AIBrain(mk(key=False), opener=fake, clock=clock)
check('local model: a public address is refused and nothing is saved', not B.set_cfg(local_url='https://api.openai.com/v1/chat/completions')['ok'] and B.st['cfg']['local_url'] == '' and not B.has_llm())
B.set_cfg(local_url='http://localhost:11434/v1/chat/completions', local_model='llama3.1'); sent.clear()
script[:] = [dict(choices=[dict(message=dict(content='הנה: ' + json.dumps(dict(DEC, exposure=.3), ensure_ascii=False)))])]; r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide, tool_fn=tool_fn)
u_, hd_, bd_ = sent[0]
check('local model: with no key the chain goes to it, in the OpenAI chat shape, with no key header and no tools', r['ok'] and r.get('llm') and r['decision']['source'] == 'llm' and r['decision']['exposure'] == .3 and u_.startswith('http://localhost:11434')
      and bd_['model'] == 'llama3.1' and [m_['role'] for m_ in bd_['messages']] == ['system', 'user'] and 'tools' not in bd_ and not any('api-key' in k_.lower() for k_ in hd_), (r.get('error'), list(hd_)))
script[:] = [dict(choices=[dict(message=dict(content='אין לי מושג'))])]; r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide)
check('local model: an answer with no decision falls through to the local brain, and says why', r['ok'] and r['decision']['source'] == 'local' and 'המודל המקומי לא החזיר' in r['why_local'], r.get('why_local'))
def down(req, timeout=0): raise OSError('connection refused')
B.opener = down; r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide); check('local model: not running = the local brain decides', r['ok'] and r['decision']['source'] == 'local' and 'לא ענה' in r['why_local'])
B.opener = fake; B.set_cfg(mode='local'); sent.clear(); r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide); check('"local brain only": the language model is not called', r['ok'] and not sent and r['decision']['source'] == 'local')
B2 = AB.AIBrain(mk(), opener=fake, clock=clock); B2.set_cfg(local_url='http://127.0.0.1:1234/v1/chat/completions', local_model='m', mode='llm'); sent.clear(); script[:] = [dict(choices=[dict(message=dict(content=json.dumps(DEC)))])]
r = B2.decide(CTX, 70000., force=True, local_fn=LBR.decide); check('"local model" mode with a key present: Anthropic is not called', r['ok'] and r['decision']['source'] == 'llm' and len(sent) == 1 and 'anthropic' not in sent[0][0])
B2.set_cfg(mode='claude'); sent.clear(); script[:] = [dict(stop_reason='end_turn', content=[dict(type='text', text='לא JSON')])]; r = B2.decide(CTX, 70000., force=True, local_fn=LBR.decide)
check('"Claude only": no fallback to the local model', not r['ok'] and len(sent) == 1 and 'anthropic' in sent[0][0])

# ---- 9. the local brain's policy after R6b and R12e
B = AB.AIBrain(mk(False), opener=fake, clock=clock); d = LBR.decide(CTX, B)
check('local brain: half of V7\'s short on paper, V7\'s core target', d['short'] == .2 and d['exposure'] == .5 and 'R6b' in d['why'], d['why'][:120])
check('local brain: the expectation comes from the rich model when it has one', d['expect']['dir'] == 'up' and abs(d['expect']['p'] - .8 * .6) < 1e-9 and 'המודל העשיר' in d['why'], d['expect'])
c2 = json.loads(json.dumps(CTX)); c2['engine9']['skill']['dir0e']['trust'] = 0.; d2 = LBR.decide(c2, B)
check('local brain: a rich model with no recent skill is not used; the 9.0 model is', d2['expect']['dir'] == 'down' and abs(d2['expect']['p'] - .8 * .55) < 1e-9, d2['expect'])
c3 = json.loads(json.dumps(CTX)); c3['market']['v7_short_frac'] = 0.; c4 = json.loads(json.dumps(CTX)); c4['market']['v7_short_frac'] = 1.
check('local brain: no short outside V7\'s window; never more than half', LBR.decide(c3, B)['short'] == 0. and LBR.decide(c4, B)['short'] == .5 and 'סוף שבוע' in d['views']['vol'])
r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide); P_ = B.st['paper']; check('local brain: the paper account opens the short at margin costs', r['ok'] and P_['sq'] > 0 and abs(P_['short'] - .2) < 1e-9 and B.value(70000.) < 1000.)

# ---- 10. the allocator
rk = AUD.rank({}, {}, None)['rows']; w = ALC.weights(rk)
check('allocator: only the families whose test passed, weighted by score, summing to one', set(w) == {'v6c', 'hv_shadow', 'v7m_half'} and abs(sum(w.values()) - 1) < 1e-3 and w['v6c'] > w['hv_shadow'] > w['v7m_half'], w)
led = {'v6c': [['d1', 100.], ['d2', 110.]], 'hv_shadow': [['d1', 100.], ['d2', 100.]], 'v7m_half': [['d1', 100.], ['d2', 90.]]}; st = {}
ALC.step(st, {k_: v_[:1] for k_, v_ in led.items()}, 'd1', w); v1 = st['value']
check('allocator: the first day buys in (half the account turns over, 0.15%)', abs(v1 - 1000 * (1 - .003 * .5)) < 1e-6 and st['w'] == w and st['day'] == 'd1', v1)
ALC.step(st, led, 'd2', w); exp = v1 * (1 + w['v6c'] * .1 - w['v7m_half'] * .1)
check('allocator: the value moves by each family\'s own move times its weight; a day is counted once', abs(st['value'] - exp) < 1e-6 and ALC.step(st, led, 'd2', w)['value'] == st['value'], (st['value'], exp))
led3 = {k_: v_ + [['d3', v_[-1][1]]] for k_, v_ in led.items()}; w2 = {'v6c': 1.}; v2 = st['value']; ALC.step(st, led3, 'd3', w2, rebalance=True)
check('allocator: a rebalance charges 0.3% of what moved', abs(st['value'] - v2 * (1 - .003 * (1 - w['v6c']))) < 1e-6 and st['w'] == w2 and len(st['hist']) == 2, st['value'])
st2 = {}; ALC.step(st2, {'v6c': [['d1', 100.]]}, 'd1', w); check('allocator: a family with no record yet is not held', st2['w'] == {'v6c': 1.})

# ---- 11. the audit after the 9.2 research
byk = {x['key']: x for x in AUD.rank({}, {}, dict(tests_total=1, tests_fail=0), {'fmap': AUD.fmap_live([])})['rows']}
check('audit: the half-size short and the local brain moved from C to B', byk['margin']['grade'] == 'B' and byk['margin']['score'] == 65 and byk['ailocal']['grade'] == 'B' and byk['ailocal']['score'] == 70 and 'R6b' in byk['margin']['verdict'])
check('audit: the map of the future (B) and the rich direction model (C) are ranked; what failed stays where it was', byk['fmap']['grade'] == 'B' and byk['dir0e']['grade'] == 'C' and byk['harvest']['score'] == 75 and byk['ai']['grade'] == 'D'
      and byk['planner']['grade'] == 'D' and byk['hv_dir4e']['grade'] == 'D' and byk['alloc']['grade'] == 'D' and byk['core']['grade'] == 'A' and byk['levels']['grade'] == 'A' and 'R25b' in byk['levels']['verdict'])
fam = {k_: dict(days=40, m28=dict(ret_pct=v_)) for k_, v_ in (('v6c', 5.), ('v7m_half', 6.5))}; x = {r['key']: r for r in AUD.rank(fam, {}, None)['rows']}['margin']
check('audit: the margin item reads the half-size family\'s live record', x['live'] == 35 and x['score'] == 85, x['live_text'])
ITEM_FAMS = {it.get('fam') for it in AUD.ITEMS if it.get('fam')}; check('audit: every ranked family exists in the loop', ITEM_FAMS <= set(LP.FAM), ITEM_FAMS - set(LP.FAM))

# ---- 12. the recordings: who moves first, the flow of trades, liquidation bursts
oh = tempfile.mkdtemp(); os.makedirs(f'{oh}/state')
def rec(days):
    for dn in range(days):
        t0 = 1794700800 + dn * 86400; ns = 6 * 3600; t = np.arange(t0, t0 + ns); lead = 60000 * np.exp(np.cumsum(rng.normal(0, .0002, ns)))
        buy = rng.uniform(0, 1, ns); sell = rng.uniform(0, 1, ns); day = time.strftime('%Y-%m-%d', time.gmtime(t0))
        fl = pd.Series(buy - sell).rolling(60).sum().shift(1).fillna(0).values; cexp = 60000 * np.exp(np.cumsum(rng.normal(0, .00002, ns) + fl * 2e-6))        # cex: the last minute's flow pushes the price
        for s_, pxs in (('binance', lead), ('bitstamp', np.r_[lead[:2], lead[:-2]]), ('cex', cexp)):
            os.makedirs(f'{oh}/data/record/{s_}', exist_ok=True)
            pd.DataFrame(dict(t=t, o=pxs, h=pxs, l=pxs, c=pxs, v=buy + sell, buy=buy, sell=sell, n=1, lag_ms=100)).to_csv(f'{oh}/data/record/{s_}/{day}_trades1s.csv.gz', index=False, compression='gzip')
        os.makedirs(f'{oh}/data/record/liq', exist_ok=True); lr_ = np.diff(np.log(lead), prepend=np.log(lead[0])); mn = pd.Series(lr_).rolling(60).sum().values; rows = []
        for i in range(120, ns - 1200, 60):
            usd = 2e6 if mn[i] < -.003 else 2e4                                                # a sharp minute down closes longs in a burst
            rows.append((int(t[i]) * 1000, 'SELL', lead[i], usd / lead[i], usd))
        pd.DataFrame(rows, columns=['t_ms', 'side', 'price', 'qty', 'usd']).to_csv(f'{oh}/data/record/liq/{day}_liq.csv.gz', index=False, compression='gzip')
rec(2); res = OBM.run(oh, .25); ll = res['leadlag']
check('recordings: a follower that copies the leader two seconds later is found, and not the other way round', ll['binance→bitstamp']['corr']['5s'] > .25 and ll['binance→bitstamp']['corr']['5s'] > 3 * abs(ll['cex→binance']['corr']['5s']) and ll['binance→bitstamp']['rule']['n'] > 30
      and ll['binance→bitstamp']['rule']['mean_bp'] > 0, (ll['binance→bitstamp']['corr'], ll['cex→binance']['corr']))
check('recordings: under 7 days every analysis says "collecting"', all('אוסף' in v_['status'] for v_ in ll.values()) and all('אוסף' in v_['status'] for v_ in res['flow'].values()) and 'אוסף' in res['liq']['status'])
check('recordings: a flow of trades that pushes the price shows as a positive result', res['flow']['cex']['horizons']['1m']['mean_bp'] > 0 and res['flow']['cex']['horizons']['1m']['t'] > 2 and abs(res['flow']['binance']['horizons']['1m']['t']) < 4, res['flow']['cex']['horizons']['1m'])
check('recordings: liquidation bursts are found and what followed is measured', res['liq']['events'] > 100 and any(v_['n'] >= 10 for v_ in res['liq']['horizons'].values()), res['liq'].get('horizons'))
check('recordings: the file for the audit page has the old and the new parts', all(k_ in json.load(open(f'{oh}/state/obmodel.json', encoding='utf-8')) for k_ in ('streams', 'leadlag', 'flow', 'liq')))
e0 = OBM.extra(tempfile.mkdtemp()); check('recordings: no recordings at all is said, not guessed', all(v_['status'] == 'אין עדיין הקלטות' for v_ in e0['leadlag'].values()) and e0['liq']['status'] == 'אין עדיין הקלטות')

# ---- 13. the engine, the requirements and the pages
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: registry, events, map of the future, tools, allocator, the half-size family and the on-chain source are wired', all(x in eng for x in (("PKG='BTC_Bot_Live_v9." if "PKG='BTC_Bot_Live_v9." in eng else "PKG='BTC_Bot_Live_v0.0"), "'/api/future'", "'/api/events'", "'/api/registry'", "'/api/events/'",
      "a=='tool'", 'tool_fn=ai_tool', "vals['v7m_half']", 'size=.5', 'ALC.step(', "'gated_e','hv_h_dir4e'", 'P9.oc_fn=', 'fmap_track(day,px)', "mk['v7_short_frac']", 'registry=REG.digest()', "'future','registry'", "'local_url','local_model'")))
tools_in_engine = re.findall(r"if name=='([a-z_]+)'", eng) + [x for grp in re.findall(r"if name in \(([^)]*)\):", eng) for x in re.findall(r"'([a-z_]+)'", grp)]   # 9.9: also `if name in ('a','b'):`
check('engine: every tool the model is offered is implemented', set(t['name'] for t in AB.TOOLS) <= set(tools_in_engine), sorted(set(t['name'] for t in AB.TOOLS) - set(tools_in_engine)))
check('engine: a tool can only read and compute (no order, no setting, no key in the tool code)', not re.search(r'place_|cancel_|set_harvest|set_core_mode|secrets|set_cfg|set_authority', eng[eng.index('def ai_tool('):eng.index('def v7_frame(')]))
ids = [r_[0] for r_ in RQ.R]; check('requirements: rows 63 to 71 of 9.2, no duplicates', all(f'ח{i}' in ids for i in range(63, 72)) and len(ids) == len(set(ids)) >= 71, len(ids))
for p_ in ('future', 'registry', 'plan', 'ai', 'audit', 'engine9'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); idl = set(re.findall(r"\$\('([a-zA-Z_0-9]+)'\)", s_)); missing = [i for i in idl if f'id="{i}"' not in s_]
    check(f'page {p_}: every element its script uses exists; the menu has the map and the registry; version 9.2', not missing and 'href="/future"' in s_ and 'href="/registry"' in s_ and ('id="ui-ver">9.' in s_ or 'id="ui-ver">V0.' in s_), missing)
rd = open(os.path.join(home0, 'README.txt'), encoding='utf-8').read(); ch = open(os.path.join(home0, 'CHECKLIST.txt'), encoding='utf-8').read()
check('README and CHECKLIST: 9.2 with what passed and what did not', ('גרסה 9.2' in rd or 'חדש ב-9.2' in rd) and 'R6b' in rd and 'R25b' in rd and 'R22' in rd and '9.2.22' in ch and '[לא בוצע]' in ch.split('גרסה 9.2')[-1])
print('ALL PASSED' if not fails else 'SOME FAILED'); sys.exit(1 if fails else 0)
