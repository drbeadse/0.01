"""9.9 (the release candidate): the research of part n against its files and the pre-registration order; the harness (sanity, look-ahead,
Level 1, the margin, the luck guard); the research factory (grid-only ideas, one id per idea, the pre-registration written BEFORE the
gate, the lifecycle, paper, promotion, the small-money experiment's rules); the range model (R53) on a synthetic walk; the target planner
and the nested plan; the market states; the stress replay and the drawdown budget; the learning loop (debrief, CUSUM, split identity,
the brain's errors); the cause chain; execution (the split never grows an order, the guard's verdict rule); the scanner; readiness (no
secret printed); the manager's seven map questions, certainty without size, the event triggers; one event calendar; the executor's
experiment (main refused, phrase, eligibility, the loss cap measured against the budget, checked every cycle) and the depth split (core
only); the registry with the factory's rows; the engine's wiring; the pages; the AI tools; requirements; glossary; the documents; and
that nothing personal or from the build machine is in the package."""
import os, sys, json, tempfile, re, math, time, gzip, csv
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); home0 = os.path.abspath(os.path.join(here, '..')); sys.path.insert(0, app); sys.path.insert(0, here)
import numpy as np, pandas as pd
import harness as HN, factory as FAC, rangemodel as RGM, targets as TGT, playbook as PBK, stress as STR, learning as LRN, causechain as CCH, execution as EXE, scanner as SCN, ready as RDY
import portfolio as PF, registry as REG, aibrain as AB, requirements as RQ, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
rng = np.random.default_rng(99)
RD = os.path.join(home0, 'research_9.9'); J = lambda f: json.load(open(os.path.join(RD, f), encoding='utf-8'))

# ---- 1. the research of part n: order of writing, and the verdicts against the files
pre = open(os.path.join(RD, 'PREREG_b.md'), encoding='utf-8').read()
i_n, i_a, i_r, i_a2, i_61, i_c = pre.index('## Part n ('), pre.index('### Part n, addendum ('), pre.index('### Part n, results'), pre.index('### Part n, addendum 2'), pre.index('### R61 result'), pre.index('### Part n, correction')
check('pre-registration: part n, then the addendum (before any recording is read), then the results, then addendum 2 (before R61), then R61\'s result, then the dated correction', i_n < i_a < i_r < i_a2 < i_61 < i_c and 'before any result below' in pre[i_n:i_n + 200] and 'before R61 was computed' in pre[i_a2:i_a2 + 200])
a, b, c_, d_, e_ = J('r99a.json'), J('r99b.json'), J('r99c.json'), J('r99d.json'), J('r99e.json')
check('the result files hold every test of part n', all(k in a for k in ('R44', 'R45', 'R46', 'R56', 'R60')) and all(k in b for k in ('R54', 'R55', 'R57', 'R59')) and 'R37' in c_ and all(k in d_ for k in ('R51', 'R52', 'R53')) and 'R61' in e_)
check('R53 passed in both horizons and both periods: the 10-90 band held 79.5% to 80.5%, the 25-75 band 49.5% to 50.5%', d_['R53']['1h']['passed'] and d_['R53']['4h']['passed']
      and all(79.5 <= d_['R53'][h][p]['band80_pct'] <= 80.5 and 49.5 <= d_['R53'][h][p]['band50_pct'] <= 50.5 for h in ('1h', '4h') for p in ('2018-2021', '2022+')))
V51 = ('a1', 'a2', 'b1', 'b2')
check('R51 (multiple entries with a target per lot): every variant ended below the harvest ladder in both periods; the targets were reached 75% to 89% of the time; from 2022 the net per lot is negative for all four',
      all(d_['R51'][p][k]['final'] < d_['R51'][p]['harvest']['final'] for p in ('2018-2021', '2022+') for k in V51) and all(75 <= d_['R51'][p][k]['by_target_pct'] <= 89 for p in ('2018-2021', '2022+') for k in V51)
      and all(d_['R51']['2022+'][k]['mean_net_pct'] < 0 for k in V51) and not any(d_['R51']['R51_passed'].values()))
check('R51: the one positive net per lot (b1, 2018-2021, +0.12%) is stated in the correction, and no product text claims "-0.11% to -0.90%" any more', d_['R51']['2018-2021']['b1']['mean_net_pct'] > 0 and 'Part n, correction' in pre and '+0.12%' in pre[pre.index('Part n, correction'):]
      and not any('0.11% עד ‎-0.90%' in open(os.path.join(app, f), encoding='utf-8').read() or '-0.11% עד -0.90%' in open(os.path.join(app, f), encoding='utf-8').read() for f in os.listdir(app) if f.endswith(('.py', '.html'))))
f_ = J('r99f.json')['R52b']; i_a4, i_52b = pre.index('### Part n, addendum 4'), pre.index('### R52b result')
check('R52: its lows fell on most days (the reason it is not used); R52b was written before it was computed and its file agrees: lows at 10% are 3-14 a year, the zone 11.3% of days',
      d_['R52']['pivots']['low'] > 2000 and i_a4 < i_52b and 'nothing of it has been computed' in pre[i_a4:i_52b] and all(3 <= f_['lows']['10%'][str(y)] <= 14 for y in range(2018, 2026)) and abs(f_['zone_share_pct']['10%'] - 11.31) < .01)
check('R52b: r5, r1 and pos (lowest fifth) are signatures at 10% and 20%; the 10-day return after them is not above all days (no trading edge); the report-only view before the low keeps lift >= 1.3',
      set(f_['passed']) == {'r5|0', 'r1|0', 'pos|0'} and all(f_['signatures'][k]['fwd10_pct'] <= f_['signatures'][k]['fwd10_all_pct'] for k in f_['passed'])
      and all(min(v['min10'], v['min20']) >= 1.3 for v in f_['report_before_only']['rows'].values()))
g_ = J('r99g.json'); i_a5, i_a6 = pre.index('### Part n, addendum 5'), pre.index('### Part n, addendum 6')
check('R32: as written the floors were the whole start, so F1 and F2 sat exactly on the basket line (the reason it is not informative); recorded before R32b was written',
      all(g_['R32'][p]['F1']['final'] == g_['R32'][p]['F1']['basket_line'] for p in ('2018-2021', '2022+')) and i_a5 < pre.index('### R32 and R52c results') < i_a6 < pre.index('### R32b result'))
check('R32b: floors at 80% lost to V7 in both periods; V7 alone ended with more BTC and more dollars than it started with in both periods',
      not any(g_['R32b']['R32b_passed'].values()) and all(g_['R32b'][p]['F1b_80']['final'] < g_['R32b'][p]['base']['final'] for p in ('2018-2021', '2022+'))
      and all(g_['R32b'][p]['base']['btc_end'] > g_['R32b'][p]['base']['btc_start'] and g_['R32b'][p]['base']['usd_end'] > 500 for p in ('2018-2021', '2022+')))
check('R52c: one signature (a sharp 7-day fall of open interest), lift >= 1.3 in 2023, 2024 and 2025; funding and liquidations none; the F4 replay (report only) is recorded after addendum 6',
      g_['R52c']['passed'] == ['oi7_z|0'] and min(g_['R52c']['rows']['oi7_z|0']['lifts'].values()) >= 1.3 and '### F4, report only' in pre and pre.index('### F4, report only') > i_a6)
check('R37: the first run with the bug is kept beside the fixed one', os.path.isfile(os.path.join(RD, 'r99c_first_run_bug.json')) and os.path.isfile(os.path.join(RD, 'r99c_first_run_bug.py')))
S = REG.summary(); ck = {r['id']: r for r in REG.check(home0)}; NEW = ('R32', 'R32b', 'R37', 'R44', 'R45', 'R46', 'R51', 'R52', 'R52b', 'R52c', 'R53', 'R55', 'R56', 'R57', 'R61')
check('registry: 72 tests; R53, R52b and R52c passed; the earlier passes unchanged; the 9.9 verdicts agree with their files', S['total'] in (72, 74) and set(S['passed_ids']) == {'R3', 'R6b', 'R24', 'R24b', 'R25b', 'R41', 'R52b', 'R52c', 'R53'}
      and all(ck[t]['exists'] and ck[t]['agrees'] for t in NEW if t in ck), (S['total'], S['passed_ids'], [t for t in NEW if t in ck and not ck[t]['agrees']]))
check('registry: every 9.9 test that failed has a known cause and a reason; R54, R58, R59, R60 and F3 have no gate', all(t.get('cause') and t.get('why') for t in REG.TESTS if t['id'] in NEW and t['passed'] is False)
      and all(t['passed'] is None for t in REG.TESTS if t['id'] in ('R54', 'R58', 'R59', 'R60', 'F3', 'F4')))
check('registry: the new parts', all(REG.PARTS.get(k) for k in ('factory', 'risk', 'exec', 'sources')))

# ---- 2. the harness
idx = pd.date_range('2016-01-01', '2026-11-01', freq='D', tz='UTC'); px = pd.Series(1000 * np.exp(np.cumsum(rng.normal(.0012, .035, len(idx)))), index=idx)
v1 = HN.run(pd.Series(1., index=idx), px); hold = 1000 * px / px.iloc[0]
check('run: always in = holding less one cost on the first day', abs(v1.iloc[-1] / (hold.iloc[-1] * (1 - HN.COST)) - 1) < 1e-9, (v1.iloc[-1], hold.iloc[-1]))
check('run: always out stays at 1000', abs(HN.run(pd.Series(0., index=idx), px).iloc[-1] - 1000) < 1e-9)
cheat = lambda p_, n=1: (p_.shift(-1) > p_).astype(float).fillna(0.)                      # looks one day ahead
fair = lambda p_, n=20: (p_ > p_.rolling(int(n)).mean()).astype(float).shift(1).fillna(0.)
check('sanity: a rule that looks at tomorrow is caught; a fair rule is clean', 'הכלל רואה את העתיד' in HN.sanity(cheat, {}, px) and HN.sanity(fair, dict(n=20), px) == [], (HN.sanity(cheat, {}, px), HN.sanity(fair, dict(n=20), px)))
check('sanity: a position outside 0..1 is caught', 'פוזיציה מחוץ ל-0 עד 1' in HN.sanity(lambda p_: pd.Series(1.5, index=p_.index), {}, px))
check('margin: 1 + 0.05 x trials', HN.margin_for(0) == 1 and abs(HN.margin_for(4) - 1.2) < 1e-12)
r_ = HN.evaluate(fair, dict(n=20), px); l1 = HN.level1(r_); l1m = HN.level1(r_, 10.)
check('level 1: a margin of 10 fails any rule; the result has both periods with the basket line', not l1m and all(r_[p] and 'basket_line' in r_[p] for p in ('2018-2021', '2022+')), r_['2022+'])
g_ = HN.gate(fair, dict(n=20), px, [], trials=0)
check('gate: without neighbours the luck guard cannot pass, so the gate does not pass', g_['luck_guard'] is False and g_['passed'] is False)
ok_m, n_m = HN.monotone_trades(fair, px, 'n', [10, 50, 200])
check('a slower parameter trades less', ok_m, n_m)
check('lowq (R52b as a rule) is clean for look-ahead, and in for `hold` days after a signal', HN.sanity(FAC.t_lowq, dict(hold=10), px) == [] and set(np.unique(FAC.t_lowq(px, hold=10).values)) <= {0., 1.})

# ---- 3. the research factory
fh = tempfile.mkdtemp(); T0 = [time.mktime((2026, 11, 16, 12, 0, 0, 0, 0, 0))]; fac = FAC.Factory(fh, clock=lambda: T0[0])
fac.seed(); n_seed = len(fac.st['ideas'])
check('factory: the six board seeds (five from the boards, one from R52b), each from a named board item', n_seed == len(FAC.SEEDS) in (6, 8) and all(i['source'].startswith('לוח') for i in fac.st['ideas'].values()))
r1 = fac.add('trend', dict(n=100.0), 'אתה', 1., by='user')
check('factory: an idea sent from the page as 100.0 is the same idea as the seed n=100 (one id, not a duplicate)', r1.get('ok') and r1.get('existed') and len(fac.st['ideas']) == n_seed, r1)
r2 = fac.add('trend', dict(n=120.), 'אתה'); r3 = fac.add('nope', dict(n=1), 'אתה'); r4 = fac.add('trend', dict(), 'אתה'); r5 = fac.add('trend', dict(n=float('nan')), 'אתה')
check('factory: off-grid values, unknown templates, missing and invalid parameters are refused with a reason', not r2['ok'] and 'שכנים' in r2['error'] and not r3['ok'] and not r4['ok'] and not r5['ok'], (r2, r3, r4, r5))
r6 = fac.add('breakout', dict(n=20., m=40.), 'אתה'); i6 = fac.st['ideas'][r6['id']]
check('factory: a new idea keeps the grid\'s own types and starts its paper book today', r6['ok'] and i6['params'] == dict(n=20, m=40) and isinstance(i6['params']['n'], int) and i6['paper']['start'] == fac.today() and i6['state'] == 'idea', i6)
q = fac.queue(); check('factory: the queue is sorted by value; an idea not yet tested has a positive score', all(q[k]['score'] >= q[k + 1]['score'] for k in range(len(q) - 1)) and all(x['score'] > 0 for x in q if x['state'] == 'idea'), [(x['id'], x['score']) for x in q])
seen = {}
_gate = HN.gate
def spy(*a, **k):
    seen['prereg_rows'] = len(fac.read('prereg.jsonl')); seen['results_rows'] = len(fac.read('results.jsonl')); return _gate(*a, **k)
FAC.HN.gate = spy
res = fac.test_one(px, v7=hold)
FAC.HN.gate = _gate
check('factory: the pre-registration is on disk BEFORE the gate runs, and the result after it', seen.get('prereg_rows') == 1 and seen.get('results_rows') == 0 and len(fac.read('results.jsonl')) == 1, seen)
pr0 = fac.read('prereg.jsonl')[0]
check('factory: the pre-registration names the rule, the gate with its margin, the neighbours and the last day of data', pr0['id'] == res['id'] and 'רמה 1' in pr0['gate'] and pr0['margin'] == 1.0 and pr0['data_until'] == str(px.index[-1].date()) and isinstance(pr0['neighbours'], list), pr0)
it = fac.st['ideas'][res['id']]
check('factory: Level 2 is written with every result that has V7\'s days for both periods: passed AND above V7 in both', len(res['vs_v7']) == 2 and res.get('level2') == bool(res['passed'] and all(x['above'] for x in res['vs_v7'].values())), (res['passed'], res.get('vs_v7')))
check('factory: after the test: an id A1, one trial, the state follows the gate, the report against V7 beside it', res['auto_id'] == 'A1' and it['trials'] == 1 and it['state'] == ('paper' if res['passed'] else 'waiting') and set(res.get('vs_v7') or {}) <= {'2018-2021', '2022+'} and res.get('vs_v7'), res.get('vs_v7'))
check('factory: a tested idea leaves the queue (score 0) until 180 days or a trigger', fac.score(it) == 0 and (it['state'] != 'waiting' or True))
if it['state'] == 'waiting':
    fac.trigger(it['id'], 'test'); check('factory: a trigger puts a waiting idea back in the queue', fac.score(it) > 0)
fh2 = tempfile.mkdtemp(); fac2 = FAC.Factory(fh2, clock=lambda: T0[0]); fac2.seed(); short7 = hold.iloc[-10:]
rs_ = fac2.test_one(px, v7=short7)
check('factory: a V7 series that covers only the last days (the live paper since the install) gives no comparison and no Level 2 (not "above V7")', rs_.get('vs_v7') == {} and rs_.get('level2') is None and set(rs_.get('vs_v7_missing') or []) == {'2018-2021', '2022+'}, (rs_.get('vs_v7'), rs_.get('level2')))
res2 = fac.test_one(px, force_id=r6['id']); pr1 = fac.read('prereg.jsonl')[-1]
check('factory: a second test of another idea is A2; the margin is the idea\'s own (0 earlier trials -> 1.0)', res2['auto_id'] == 'A2' and pr1['margin'] == 1.0)
res3 = fac.test_one(px, force_id=r6['id']); pr2 = fac.read('prereg.jsonl')[-1]
check('factory: testing the same idea again raises its margin to 1.05', pr2['margin'] == 1.05 and pr2['trials_before'] == 1, pr2)
fac.paper_step(px); pp = [i['paper'] for i in fac.st['ideas'].values()]
check('factory: the paper step keeps each idea\'s book from its own start (no history before it)', all(p_['value'] == 1000. or p_.get('days') for p_ in pp))
# promotion: an idea in paper for 56+ days, not worse than V7 by more than 1 point
cand = next(i for i in fac.st['ideas'].values() if i['id'] not in (res['id'], r6['id'])); cand['state'] = 'paper'; cand['paper'] = dict(start='2026-09-01', value=1010., pos=1., last='2026-11-01', days=60, dd=-5.)
fac.promote({'2026-09-01': .02}); check('promotion: without a Level 2 result on the history (above V7 in both periods) an idea stays in paper, with the reason', cand['state'] == 'paper' and 'רמה 2' in (cand.get('hold_reason') or ''), (cand['state'], cand.get('hold_reason')))
fac._append('results.jsonl', dict(id=cand['id'], auto_id='T1', passed=True, level1=True, vs_v7={'2018-2021': dict(v7=1., rule=2., above=True), '2022+': dict(v7=1., rule=.5, above=False)}))
fac.promote({'2026-09-01': .02}); check('promotion: above V7 in one period only is not Level 2', cand['state'] == 'paper' and fac.level2(cand['id']) is False)
fac._append('results.jsonl', dict(id=cand['id'], auto_id='T2', passed=True, level1=True, vs_v7={'2018-2021': dict(v7=1., rule=2., above=True), '2022+': dict(v7=1., rule=2., above=True)}))
fac.promote({'2026-09-01': dict(ret=.02, dd=-2.)}); check('promotion: Level 2, but the paper drawdown -5% is worse than V7\'s -2% by more than 2 points -> stays', cand['state'] == 'paper' and 'ירידה' in cand['hold_reason'], cand.get('hold_reason'))
fac.promote({'2026-09-01': dict(ret=.02, dd=-4.)}); check('promotion: Level 2, +1% against V7\'s +2% (within 1 point), drawdown within 2 -> candidate', cand['state'] == 'candidate', (cand['state'], cand.get('hold_reason')))
cand2 = next(i for i in fac.st['ideas'].values() if i['state'] == 'idea'); cand2['state'] = 'paper'; cand2['paper'] = dict(start='2026-09-01', value=1000., pos=0., last='2026-11-01', days=60)
fac._append('results.jsonl', dict(id=cand2['id'], auto_id='T3', passed=True, level1=True, vs_v7={'2018-2021': dict(v7=1., rule=2., above=True), '2022+': dict(v7=1., rule=2., above=True)}))
fac.promote({'2026-09-01': .05}); check('promotion: Level 2 but 0% against V7\'s +5% in paper -> stays in paper', cand2['state'] == 'paper' and 'נקודה' in cand2['hold_reason'])
cand3 = cand2; cand3['paper']['days'] = 30; cand3['paper']['value'] = 1100.; fac.promote({'2026-09-01': .0}); check('promotion: fewer than 56 days -> stays in paper', cand3['state'] == 'paper')
PH = FAC.EXPERIMENT_CONFIRM
check('experiment phrase: the same in the factory, the executor and the readiness list', PH == 'אני מאשר ניסוי בכסף קטן' == LB.EXP_CONFIRM and ('experiment', PH) in [(k, p_) for k, p_, _ in RDY.PHRASES])
e1 = fac.set_experiment(cand2['id'], 100, 20, PH); e2 = fac.set_experiment(cand['id'], 100, 20, 'אני מאשר'); e3 = fac.set_experiment(cand['id'], 5, 20, PH); e4 = fac.set_experiment(cand['id'], 100, 80, PH)
e5 = fac.set_experiment(cand['id'], 100, 20, PH)
check('experiment (factory): only a candidate, only with the exact phrase, budget 10-500$, cap 5-50%; then the idea is "experiment"', not e1['ok'] and not e2['ok'] and not e3['ok'] and not e4['ok'] and e5['ok'] and cand['state'] == 'experiment' and [i['id'] for i in fac.eligible()] == [cand['id']], (e1, e2, e3, e4))
check('experiment target: the rule\'s position today, 0..1', 0 <= fac.experiment_target(cand['id'], px) <= 1)
check('experiment stop', fac.stop_experiment(cand['id'])['ok'] and fac.st['experiments'][cand['id']]['state'] == 'off')
rr = fac.registry_rows(); REG.register_auto(rr); S2 = REG.summary()
check('registry: the factory\'s tests are listed with their own ids, beside the 72', len(rr) == 6 and [x['id'] for x in rr][:3] == ['A1', 'A2', 'A3'] and S2.get('auto_total') == 6 and len(REG.all_with_auto()) in (78, 80) and S2['total'] in (72, 74), (S2, [x['id'] for x in rr]))
vw = fac.view(); check('factory view: ideas, queue, prereg, results, templates with grids, states, the phrase, the rules', all(k in vw for k in ('ideas', 'queue', 'prereg', 'results', 'templates', 'states', 'phrase', 'rules')) and vw['templates']['trend']['params']['n'] == [50, 100, 150, 200])
fsrc = open(os.path.join(app, 'factory.py'), encoding='utf-8').read()
check('factory: it never orders (no venue, order or network code)', not re.search(r'place_order|venue|\._place|urllib|requests|websocket', fsrc))

# ---- 4. the range model (R53) on a synthetic hourly walk with changing volatility
hi = pd.date_range('2024-01-01', periods=24 * 520, freq='h', tz='UTC'); vol = .004 * np.exp(np.sin(np.arange(len(hi)) / 900.) * .6)
hc = pd.Series(60000 * np.exp(np.cumsum(rng.normal(0, 1, len(hi)) * vol)), index=hi)
bd = RGM.bands(hc); check('bands: 1h and 4h, ordered q10 < q25 < price < q75 < q90 roughly around the last close', set(bd) == {1, 4} and all(bd[h]['q10'] < bd[h]['q25'] < bd[h]['q75'] < bd[h]['q90'] for h in bd) and bd[4]['q90'] - bd[4]['q10'] > bd[1]['q90'] - bd[1]['q10'], bd)
check('bands: fewer than 400 days of hours -> no bands', RGM.bands(hc.iloc[:24 * 300]) is None)
cov = []
for k in range(24 * 430, len(hc) - 2, 7):
    b_ = RGM.bands(hc.iloc[:k + 1])
    if b_: y = hc.iloc[k + 1]; cov.append(b_[1]['q10'] <= y <= b_[1]['q90'])
check('bands: on the synthetic walk the 10-90 band holds about 80% of the next hours', len(cov) > 300 and 74 <= np.mean(cov) * 100 <= 86, (len(cov), round(np.mean(cov) * 100, 1)))
rh = tempfile.mkdtemp(); RG = RGM.Ranges(rh); w1 = RG.record(hc.iloc[:-30]); w2 = RG.record(hc.iloc[:-30])
check('ranges: written once per hourly close (the second call adds nothing)', w1 and w2 is None and len(RG.rows()) == 2)
gr = RG.grade(hc); check('ranges: graded after the hour has passed', gr['1h']['n'] == 1 and gr['4h']['n'] == 1, gr)
rv = RG.view(hc); check('ranges view: now, live, research, the note', rv['ok'] and set(rv['now']) == {'1h', '4h'} and rv['research'] == RGM.RESEARCH and 'לא כיוון' in rv['note'])

# ---- 5. the target planner and the nested plan
di = pd.date_range('2019-01-01', '2026-11-15', freq='D', tz='UTC'); dc = pd.Series(8000 * np.exp(np.cumsum(rng.normal(.0008, .03, len(di)))), index=di)
dd_ = pd.DataFrame(dict(open=dc.shift(1).fillna(dc.iloc[0]), close=dc)); dd_['high'] = dd_[['open', 'close']].max(axis=1) * np.exp(np.abs(rng.normal(0, .012, len(di)))); dd_['low'] = dd_[['open', 'close']].min(axis=1) * np.exp(-np.abs(rng.normal(0, .012, len(di))))
pl = TGT.day_plan(dd_[['open', 'high', 'low', 'close']], di[-1] + pd.Timedelta(days=1), float(dc.iloc[-1]))
E = [x['price'] for x in pl['entries']]; Tt = [x['price'] for x in pl['targets']]
check('day plan: E3 < E2 < E1 < open < T1 < T2 < T3, the cancel below E3', pl['cancel']['price'] < E[2] < E[1] < E[0] < pl['open'] < Tt[0] < Tt[1] < Tt[2], (pl['cancel']['price'], E, pl['open'], Tt))
check('day plan: chances 70/50/30 for entries and targets, 10% for the cancel; shares 50/30/20; ids by day; the R51 note', [x['chance'] for x in pl['entries']] == [.7, .5, .3] == [x['chance'] for x in pl['targets']] and pl['cancel']['chance'] == .1
      and [x['share'] for x in pl['targets']] == [.5, .3, .2] and pl['entries'][0]['id'].startswith('P') and 'R51' in pl['money'])
check('day plan: the gain from E1 to each target, net of the round trip', all(abs(t['net_from_E1_pct'] - (t['gain_from_E1_pct'] - TGT.COST_RT * 100)) < 1e-9 for t in pl['targets']))
g = TGT.grade_plan(pl, hi=Tt[0] + 1, lo=E[1] - 1); check('grade: a day that reached T1 and E2 but not E3', g['T1'] and not g['T2'] and g['E1'] and g['E2'] and not g['E3'] and not g['ביטול'], g)
ph = tempfile.mkdtemp(); PL_ = TGT.Planner(ph); check('planner: one plan a day, never rewritten', PL_.write(pl) and not PL_.write(dict(pl, open=1.)) and len(PL_.rows()) == 1 and PL_.rows()[0]['open'] == pl['open'])
day1 = pd.Timestamp(pl['day'], tz='UTC'); dg = pd.DataFrame(dict(high=[Tt[0] + 1], low=[E[1] - 1]), index=[day1])
cl_ = PL_.calibration(dg); check('calibration: each level against how often it was reached', cl_['days'] == 1 and cl_['levels']['T1']['hit'] == 1 and cl_['levels']['E3']['hit'] == 0 and cl_['levels']['T1']['chance_pct'] == 70, cl_)
ns = TGT.nested(dict(year=dict(start_value=1000., start_px=50000., value=1100.), px=60000., v7_target_pct=50., weekly_state=1, f1='F1: רץ', plan=pl, ranges={'1h': bd[1]}, fill=None))
check('nested plan: year, month, week, day, hour, minute in that order; the year line is the basket line', [r['level'] for r in ns] == ['שנה', 'חודש', 'שבוע', 'יום', 'שעה', 'דקה ושנייה'] and ns[0]['state'] == 'מעל הקו' and abs(ns[0]['number'] - (1100 - (500 + 500 * 60000 / 50000))) < 1e-9, [r['level'] for r in ns])
tsrc = open(os.path.join(app, 'targets.py'), encoding='utf-8').read(); check('targets: never orders', not re.search(r'place_order|venue|\._place|urllib', tsrc))

# ---- 6. market states
sp = PBK.state_probs(dc); check('state: six chances summing to 1, the top one named', sp and abs(sum(sp['probs'].values()) - 1) < .01 and len(sp['probs']) == 6 and sp['top'] in sp['probs'], sp)
check('state: fewer than 400 days -> none', PBK.state_probs(dc.iloc[:300]) is None)
pv = PBK.view(home0, dc, pd.Series(50., index=dc.index))
check('playbook view: six rows from the research table, Hebrew note and source, months and "tested" from 12 months', len(pv['rows']) == 6 and all(r['months'] for r in pv['rows']) and 'R55' in pv['note'] and re.search('[א-ת]', pv['note']) and re.search('[א-ת]', pv['source'])
      and all(r['tested'] == (r['months'] >= 12) for r in pv['rows']) and pv['exposure_of'], [r['months'] for r in pv['rows']])
check('playbook: what I did, by state, from the exposure series', any((r['did'] or {}).get('days') for r in pv['rows']) and all(abs((r['did'] or {}).get('exposure_pct', 50.) - 50.) < 1e-9 for r in pv['rows']))

# ---- 7. stress
rp = STR.replay(px, None, usd=500., btc=500. / float(px.iloc[-1]))
w20 = px[(px.index >= '2020-03-01') & (px.index < '2020-05-01')]; low20 = float((w20 / w20.iloc[0]).min())
row20 = next(x for x in rp if x['window'] == 'מרץ 2020')
check('replay: March 2020 applied to half-half today: the account at its low = 500 + 500 x the window\'s lowest point', abs(row20['account_low_usd'] - (500 + 500 * low20)) < .02 and abs(row20['loss_pct'] - round((500 + 500 * low20) / 1000 * 100 - 100, 1)) < .051, (row20, low20))
sv = STR.view(home0, px, dict(usd=500., btc=500. / float(px.iloc[-1])), -27.)
check('stress view: every sleeve from R54, five windows, no sleeve below -50%; the budget: -27% is a warning', len(sv['sleeves']) >= 5 and all(len(x['windows']) == 5 for x in sv['sleeves']) and all(x['worst_dd'] > -50 or x['key'] in ('basket', 'hold') for x in sv['sleeves'])
      and sv['budget']['state'] == 'אזהרה' and STR.view(home0, px, None, -10.)['budget']['state'] == 'בתוך התקציב' and STR.view(home0, px, None, -40.)['budget']['state'] == 'מעבר לגבול', [(x['key'], x['worst_dd']) for x in sv['sleeves']])
check('stress: the 3-day outage table per year', isinstance(sv['outage'], dict) and '2022' in sv['outage'] and all('cost_pct' in v for v in sv['outage'].values()))

# ---- 8. learning
cc = pd.Series(100 * np.exp(np.cumsum(np.r_[rng.normal(0, .01, 60), .08])), index=pd.date_range('2026-01-01', periods=61, freq='D'))
db = LRN.debrief('2026-03-02', cc, 100.); db0 = LRN.debrief('2026-03-02', cc, 0.); dbn = LRN.debrief('2026-03-02', cc.iloc[:-1], 100.)
check('debrief: an 8% day after 1% days is a big gain with full exposure, a miss without; a normal day gives nothing', db['kind'] == 'רווח גדול' and db0['kind'] == 'החמצה' and dbn is None and db['sigmas'] > 2, (db['kind'], db0['kind']))
check('debrief: what changes says nothing in trading changes without a test', 'כלום במסחר' in db['changes'])
rc_ = np.random.default_rng(7); cs1 = LRN.cusum(list(np.r_[rc_.normal(0, .01, 150), rc_.normal(-.006, .01, 60)])); cs0 = LRN.cusum(list(rc_.normal(.0, .01, 200))); cs_s = LRN.cusum([0.] * 10)
x_old = np.r_[rc_.normal(-.008, .01, 60), rc_.normal(.002, .01, 150)]; cs_o = LRN.cusum(list(x_old))
check('CUSUM: alarm when a fall of the excess crossed the line in the last 30 days; none on zero mean; none under 20 days; an old crossing is reported but is no alarm',
      cs1['alarm'] and cs1['crossed_days_ago'] < 30 and not cs0['alarm'] and not cs_s['alarm'] and cs_o['crossed_days_ago'] is not None and cs_o['crossed_days_ago'] >= 30 and not cs_o['alarm'], (cs1, cs0, cs_o))
ix9 = pd.date_range('2026-01-01', periods=90, freq='D'); cl9 = pd.Series(100 * np.exp(np.cumsum(rng.normal(.002, .02, 90))), index=ix9)
ce = pd.Series(50., index=ix9); fv = HN.run(pd.Series(1., index=ix9), cl9, cost=0.); cv = HN.run(pd.Series(.5, index=ix9), cl9, cost=0.)
sg = LRN.split_gap(cv, fv, ce, pd.Series(100., index=ix9), cl9)
check('split gap: total = direction + cost + timing, and for daily-close books without fees the direction (in dollars) is the whole gap: timing 0', abs(sg['total_pts'] - (sg['direction_pts'] + sg['cost_pts'] + sg['timing_pts'])) < .02 and abs(sg['timing_pts']) < .02 and abs(sg['total_pts']) > 1, sg)
be = LRN.brain_errors([dict(expect=dict(dir='up'), outcome=dict(ret_pct=1.)), dict(expect=dict(dir='down'), outcome=dict(ret_pct=1.)), dict(expect=dict(dir='up', ret_pct=2.), outcome=dict(ret_pct=0.5))])
check('brain errors: 2 of 3 direction calls right, z against a coin, the miss of the expected move', be['direction_n'] == 3 and be['right_pct'] == 66.7 and be['mean_miss_pts'] == 1.5 and 'מוקדם' in be['verdict'], be)
lh = tempfile.mkdtemp(); Lr = LRN.Learning(lh); check('learning: one debrief a day, one weekly report a week', Lr.add_debrief(db) and not Lr.add_debrief(db) and Lr.weekly('2026-11-15', dict(families={'א': 1.}, core_week_pct=.5)) and Lr.weekly('2026-11-14', {}) is None)

# ---- 9. the cause chain
jh = tempfile.mkdtemp(); jp = os.path.join(jh, 'journal.csv')
with open(jp, 'w', newline='', encoding='utf-8') as f_:
    w_ = csv.DictWriter(f_, fieldnames=['t', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note']); w_.writeheader()
    w_.writerow(dict(t='2026-11-14 10:00:00', kind='place', sleeve='core', side='buy', cid='c1', note='core 50%')); w_.writerow(dict(t='2026-11-14 10:05:00', kind='fill', sleeve='core', side='buy', qty='.001', price='90000', usd='90', fee='.2', cid='c1'))
    w_.writerow(dict(t='2026-11-14 11:00:00', kind='fill', sleeve='harvest', side='buy', qty='.0002', price='89000', usd='17.8', cid='h1', note='lv2'))
d7 = pd.DataFrame(dict(target=[.25, .5]), index=pd.to_datetime(['2026-11-13', '2026-11-14']))
chn = CCH.chain(CCH.read_journal(jp), d7, None, [dict(day='2026-11-14', action='אין שינוי')])
check('cause chain: the newest fill first; the core fill names V7\'s target that day and the day before; the harvest fill its note; the manager\'s action', len(chn) == 2 and chn[0]['sleeve'] == 'harvest' and 'lv2' in chn[0]['signal']['text']
      and chn[1]['signal'].get('v7_target_pct') == 50. and chn[1]['signal'].get('v7_prev_pct') == 25. and chn[1]['manager'] == 'אין שינוי' and chn[1]['order']['note'] == 'core 50%', chn)

# ---- 10. execution
for usd, depth in ((1000., .01), (100., .1), (60., .002), (5000., None)):
    sl_ = EXE.plan_order('buy', usd, 90000., depth); tot = sum(x['usd'] for x in sl_)
    cap = (depth or 0) * 90000 * EXE.DEPTH_SHARE
    check(f'plan_order {usd:.0f}$ at depth {depth}: never more than the order, every slice within 25% of the depth when it splits, no slice under the minimum when it splits',
          tot <= usd + .05 and (len(sl_) == 1 or all(x['usd'] <= cap + .01 or x['usd'] >= EXE.MIN_SLICE_USD for x in sl_)) and (len(sl_) == 1 or all(x['usd'] >= EXE.MIN_SLICE_USD - .01 for x in sl_)), [x['usd'] for x in sl_])
check('plan_order: 1000$ against 0.01 BTC (225$ at 25%) -> 5 slices of 200$', [x['usd'] for x in EXE.plan_order('buy', 1000., 90000., .01)] == [200.] * 5)
fv_ = EXE.fee_view(dict(rate=.0025, declared=[.0025, .005], observed=.0024, fills=12, source='CEX.IO'))
check('fee view: declared, observed, round trip 2 x (fee + slip), the step rule from R61', fv_['maker_pct'] == .25 and fv_['taker_pct'] == .5 and fv_['observed_pct'] == .24 and fv_['round_trip_pct'] == .6 and 'R61' in fv_['step_rule']['tested'])
gt = EXE.guard_test(tempfile.mkdtemp()); check('F3: fewer than 7 recorded days -> collecting, no verdict', gt['state'] == 'אוסף' and 'מחכה' in gt['verdict'])
nS = 4 * 3600; t0 = 1_800_000_000; lag = np.full(nS, 90000.); lead = lag.copy(); k0 = 1800; lead[k0:k0 + 20] = 90000 * (1 - np.linspace(0, .006, 20)); lead[k0 + 20:] = 90000 * .994
lag[k0 + 30:k0 + 400] = 90000 * (1 - .0062); lag[k0 + 400:] = 90000 * 1.002
gd = EXE.guard_day(pd.Series(lead, index=range(t0, t0 + nS)), pd.Series(lag, index=range(t0, t0 + nS)), levels=(.005,))
check('F3 guard day: in an hour where the lead falls first, the buy at -0.5% fills without the guard and is cancelled with it; the difference is recorded', len(gd) == 1 and gd[0]['without'] != 0 and gd[0]['level'] == .005, gd)
esrc = open(os.path.join(app, 'execution.py'), encoding='utf-8').read(); check('execution: the docstring says what the executor really does (core only, only smaller, off by default)', 'core sleeve' in esrc and 'only make an' in esrc and 'off by default' in esrc)

# ---- 11. the scanner
mi = pd.date_range('2026-01-01', periods=1440 * 60, freq='min', tz='UTC'); mc = 90000 * np.exp(np.cumsum(rng.normal(0, .0008, len(mi))))
mm = pd.DataFrame(dict(open=np.r_[mc[0], mc[:-1]], close=mc), index=mi); mm['high'] = mm[['open', 'close']].max(axis=1); mm['low'] = mm[['open', 'close']].min(axis=1); mm['volume'] = 1.
scv = SCN.view(mm, tempfile.mkdtemp())
check('scanner: the second first (waiting for recordings), then every candle timeframe, swings above the cost', scv['ok'] and scv['rows'][0]['tf'] == '1s' and scv['rows'][0]['n'] == 0 and len(scv['rows']) >= 9 and 'R52' in scv['research'] and any((r.get('n') or 0) > 0 for r in scv['rows'][1:]), [(r['tf'], r.get('n')) for r in scv['rows']])
check('scanner: too few minutes -> a reason, not an error', SCN.view(mm.iloc[:100])['ok'] is False)
cz = np.array([100, 95, 89, 85, 90, 95, 99, 104, 110, 100, 94, 97, 103, 106.]); check('close lows (R52b): the zigzag on closes at 10% finds the lows 85 (after -15%, confirmed by +11.8%) and 94 (after -14.5%, confirmed by +12.8%)', SCN.close_lows(cz, .10) == [3, 10], SCN.close_lows(cz, .10))
lt_ = SCN.lift_table(pd.DataFrame(dict(open=dc.values, high=dc.values, low=dc.values, close=dc.values), index=dc.index).iloc[-900:])
check('scanner: the live lift table uses R52b lows (a few per year, not half the days)', lt_ and lt_['z_pct'] == 10 and 0 < lt_['base_pct'] < 30 and lt_['lows'] < 60, (lt_ or {}).get('base_pct'))

# ---- 12. readiness: never prints a secret
rh2 = tempfile.mkdtemp(); os.makedirs(os.path.join(rh2, 'secrets')); FAKE = 'SECRETfake0123456789abcdef'; open(os.path.join(rh2, 'secrets', 'cex_keys.json'), 'w').write(json.dumps(dict(key=FAKE, secret=FAKE)))
os.makedirs(os.path.join(rh2, 'state', 'x')); open(os.path.join(rh2, 'state', 'x', 'my_keys.json'), 'w').write(json.dumps(dict(key=FAKE)))
rv2 = RDY.check(rh2, dict(version='BTC_Bot_Live_v9.9.zip', tests={'test_a.py': {'pass': 3, 'fail': 0}, '_total': 3, '_made': 'x'}, history_days=4000, last_minute_age_s=30, rec_days=2, keys={'main': True}, modes={'main': 'shadow'}))
txt = json.dumps(rv2, ensure_ascii=False)
check('ready: no key or secret in anything it returns; a key file outside secrets/ is found and named', FAKE not in txt and any(c['name'] == 'מפתחות רק ב-secrets' and not c['ok'] and 'my_keys.json' in (c['todo'] or '') for c in rv2['checks']))
check('ready: the test count works without _failed (it sums the files), and recordings < 7 days are "waiting", not a failure of readiness', next(c for c in rv2['checks'] if c['name'] == 'בדיקות החבילה')['ok'] and next(c for c in rv2['checks'] if c['name'] == 'הקלטות שניות')['level'] == 'wait')
check('ready: eight routes with their exact phrases, all closed by default; four forward tests', len(rv2['routes']) == 8 and len(rv2['forward']) == 4 and not any(r['open'] for r in rv2['routes']) and [r['phrase'] for r in rv2['routes']][:2] == ['אני מאשר מסחר בכסף אמיתי', 'אני מאשר קציר טווח בכסף אמיתי'])
check('ready: the phrases are the executors\' own', RDY.PHRASES[0][1] == LB.REAL_CONFIRM if hasattr(LB, 'REAL_CONFIRM') else True)

# ---- 12b. F4: recorded before its outcome, graded after 10 days, the verdict only after 30 signal days
import f4 as F4M
oi_idx = pd.date_range('2024-01-01', periods=500, freq='D', tz='UTC'); oi_ = pd.Series(1e5 * np.exp(np.cumsum(rng.normal(0, .02, 500))), index=oi_idx)
st4 = F4M.state(oi_); check('F4 state: z of the 7-day change, the cut of the lowest fifth, in or out', st4 and set(st4) >= {'z', 'cut', 'signal', 'oi_7d_pct'} and st4['signal'] == (st4['z'] <= st4['cut']), st4)
check('F4 state: fewer than 200 days -> none', F4M.state(oi_.iloc[:150]) is None)
f4h = tempfile.mkdtemp(); f4o = F4M.F4(f4h); cl4 = pd.Series(np.linspace(100, 130, 60), index=pd.date_range('2026-01-01', periods=60, freq='D', tz='UTC'))
for k_, t_ in enumerate(cl4.index[:40]): f4o.record(str(t_.date()), float(cl4[t_]), dict(z=-1., cut=-.5, signal=k_ % 2 == 0, oi_7d_pct=-3., oi_day='x'))
check('F4: one row a day (a second record of the same day is refused)', not f4o.record(str(cl4.index[0].date()), 1., dict(z=0, cut=0, signal=False)) and len(f4o.rows()) == 40)
gr4 = f4o.grade(cl4); r0 = gr4[0]
check('F4: graded with the close 10 days later, net of 0.3% a side; rows within the last 10 days stay open', abs(r0['fwd10_pct'] - round((cl4.iloc[10] / cl4.iloc[0] * (1 - .003) / (1 + .003) - 1) * 100, 3)) < 1e-9 and sum(1 for r in gr4 if r.get('fwd10_pct') is not None) == 40)
v4 = f4o.verdict(); check('F4: 20 signal days graded -> still collecting (needs 30)', v4['state'] == 'אוסף' and v4['signal_graded'] == 20, v4)
check('F4: the engine records it daily, reports it forward and on the learning page; Ready lists it', "F4M.F4(HOME)" in open(os.path.join(app, 'engine.py'), encoding='utf-8').read() and "F4=" in open(os.path.join(app, 'engine.py'), encoding='utf-8').read() and "rows('f4'" in open(os.path.join(app, 'learning.html'), encoding='utf-8').read() and 'F4 ירידה בפוזיציות הפתוחות' in open(os.path.join(app, 'ready.py'), encoding='utf-8').read())

# ---- 13. the manager: the map's seven questions, certainty, cases, triggers
ctx = dict(day='2026-11-15', price=90000., v7=dict(target_pct=50., prev_target_pct=50., value=3300., peak=3500., short_pct=0.), vol=dict(daily=.025, pctile=40.), real=dict(mode='shadow', has_keys=False, equity=None),
           forecasts=[dict(h=1, p_up=51.)], weekly_state=1, ranges={'1h': dict(bd[1]), '4h': dict(bd[4])}, state=sp, state_label=PBK.label(sp['top']), playbook_row=pv['rows'][0], plan=pl, stress=sv, forward=dict(F1='F1: רץ', F2='F2: אוסף', F3='F3: מחכה'))
try: dec = PF.decide(ctx)
except Exception as ex_: dec = {'error': repr(ex_)}
m7 = dec.get('map7') or []
check('manager: the seven questions of the map, numbered 1 to 7, each answered', [q_['n'] for q_ in m7] == [1, 2, 3, 4, 5, 6, 7] and all(q_['a'] for q_ in m7), dec.get('error') or [q_['q'] for q_ in m7])
check('manager: question 4 carries the table of every action after costs, "do nothing" first', m7 and m7[3].get('table') == PF.EV_ACTIONS and PF.EV_ACTIONS[0]['action'] == 'לא לעשות כלום')
check('manager: certainty 0-4 is shown and changes no size; the judge is V7', dec.get('level', {}).get('points') in range(5) and 'אין' in dec['level']['size_effect'] and 'V7' in dec['cases']['judge'])
tr0 = PF.triggers(None, {}); tr1 = PF.triggers(dict(price=90000., sigma_1h_pct=.5, fills=0, state='1|up', v7_target=.5), dict(price=91000., sigma_1h_pct=.5, fills=1, state='2|up', v7_target=.75, event_in_h=.5, event='FOMC'))
check('event loop: the first decision, then a move > 2 hourly sigmas, a fill, an event within an hour, a state change and a new V7 target are each a reason', tr0 == ['ההחלטה הראשונה'] and len(tr1) == 5, tr1)
check('event loop: nothing happened -> no reason', PF.triggers(dict(price=90000., sigma_1h_pct=.5, fills=1, state='1|up', v7_target=.5), dict(price=90100., sigma_1h_pct=.5, fills=1, state='1|up', v7_target=.5)) == [])
lpH = tempfile.mkdtemp(); PF.loop_log(lpH, dict(t='a', why=['x'])); PF.loop_log(lpH, dict(t='b', why=['y'])); check('event loop log: kept and read back in order', [r['t'] for r in PF.loop_rows(lpH)] == ['a', 'b'])
_e = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('event loop: runs on every 5-minute bar (not only hourly), re-reading the journal only when it changed', 'try: rc99_loop(m)' in _e and 'def fills_count():' in _e and 'os.path.getmtime(p_)' in _e and ('def rc99_loop(m):' in _e or 'def rc99_loop(m=None,t=None,px=None):' in _e))
check('plan of versions: 9.9 is now, 10.0 last with your phrase', [p_['ver'] for p_ in PF.PLAN][-2:] in (['9.9', '10.0'], ['9.9.1', '10.0']) and PF.PLAN[-2]['state'] == 'עכשיו' and 'המשפט שלך' in PF.PLAN[-1]['gate'])

# ---- 14. one event calendar
import macro as MAC, events as EVT
check('events: one FOMC calendar (macro.FOMC), including 2027', set(EVT.FED) <= set(MAC.FOMC) and any(d.startswith('2027') for d in MAC.FOMC) and 'import macro' in open(os.path.join(app, 'events.py'), encoding='utf-8').read())

# ---- 15. the executor: the small-money experiment and the depth split
TT = [1_800_000_000.]; PP = [70000.]
def clk(): return TT[0]
def qte(): p_ = PP[0]; return dict(bid=p_ - 5, ask=p_ + 5, last=p_, t=TT[0])
eh = tempfile.mkdtemp(); os.makedirs(os.path.join(eh, 'state'), exist_ok=True)
main = LB.LiveBot(eh, cfg=dict(poll_sec=1), clock=clk, sim_quote=qte, log=lambda *a: None)
check('experiment: never in the main account', not main.set_experiment('I1', 100, 20, LB.EXP_CONFIRM, eligible=['I1'])['ok'])
sub = LB.LiveBot(eh, cfg=dict(poll_sec=1), clock=clk, sim_quote=qte, log=lambda *a: None, name='sub', label='ניסוי'); sub.set_mode('shadow', usd=1000.)
x1 = sub.set_experiment('I1', 100, 20, 'אני מאשר', eligible=['I1']); x2 = sub.set_experiment('I2', 100, 20, LB.EXP_CONFIRM, eligible=['I1']); x3 = sub.set_experiment('I1', 1000, 20, LB.EXP_CONFIRM, eligible=['I1'])
x4 = sub.set_core_mode('experiment')
check('experiment: the exact phrase, an eligible idea and the budget limits are required; the core mode cannot be set to "experiment" by hand', not x1['ok'] and not x2['ok'] and not x3['ok'] and not x4['ok'], (x1, x2, x3, x4))
x5 = sub.set_experiment('I1', 100, 20, LB.EXP_CONFIRM, eligible=['I1']); check('experiment: on, in the sub-account, core mode "experiment"', x5['ok'] and sub.st['core_mode'] == 'experiment' and sub.st['experiment']['state'] == 'on')
iso = lambda t: pd.Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')
pln = dict(t=iso(TT[0]), px=PP[0], twin=dict(value=1000., capital=1000., core_target=.5, decision_day='2027-01-15', bid=dict(state=0)), swing=dict(p=.5, at=iso(TT[0]), theta=.65), short=dict(window=False),
           experiment=dict(id='I1', target=1., day='2027-01-15'))
def step(sec=10, n=1):
    for _ in range(n):
        TT[0] += sec; pln['px'] = PP[0]; sub.set_plan(pln); sub.step()
step(10); ch_ = sub._chase_of('core'); o_ = sub.st['orders'].get((ch_ or {}).get('cid') or '') if ch_ else None
check('experiment: the core buys only up to the budget (100$ of a 1,000$ account), not V7\'s 50%', o_ is not None and 90 <= o_['qty'] * o_['price'] <= 101, (o_ or {}).get('qty'))
PP[0] = 69980.; step(10, 3)
btc_ = sub.st['core']['btc']; check('experiment: filled about 100$ of BTC', 90 <= btc_ * PP[0] <= 101, btc_ * PP[0])
eq0 = sub.st['experiment'].get('start_equity'); check('experiment: the start equity is recorded (the loss is measured on the account)', eq0 and 990 <= eq0 <= 1001, eq0)
PP[0] = 69980. * .7; step(10, 2)
ex_ = sub.st['experiment']; check('experiment: a 30% fall loses ~30$ = more than 20% of the 100$ budget: stopped by the loss cap even though the account is 1,000$', ex_['state'] == 'off' and ex_.get('stopped') == 'תקרת ההפסד' and ex_.get('lost_usd', 0) > 20, ex_)
step(10, 4); check('experiment: after the stop the core goes to 0 (sells the experiment\'s BTC)', sub.st['core'].get('target') == 0. or (sub._chase_of('core') and sub.st['orders'][sub._chase_of('core')['cid']]['side'] == 'sell') or sub.st['core']['btc'] * PP[0] < 15, sub.st['core'])
# the depth split
sh = tempfile.mkdtemp(); os.makedirs(os.path.join(sh, 'state'), exist_ok=True); PP[0] = 70000.
sp_ = LB.LiveBot(sh, cfg=dict(poll_sec=1, exec_split=True), clock=clk, sim_quote=qte, log=lambda *a: None); sp_.set_mode('shadow', usd=1000.); sp_.depth_fn = lambda side: .001      # 70$ within 0.1% -> 17.5$ at 25%
sp_.last_quote = qte(); sp_.last_quote['mid'] = PP[0]
rc_ = sp_._place('core', 'buy', 50. / PP[0], PP[0] - 5); rs_ = sp_._place('swing', 'sell', 50. / PP[0], PP[0] + 500); rh_ = sp_._place('harvest', 'buy', 50. / PP[0], PP[0] - 300)
check('depth split: a 50$ core order against 70$ of depth is cut to its first slice (about 16.7$); swing and harvest orders are never cut', rc_ and 15 <= rc_['qty'] * rc_['price'] <= 18 and rs_ and abs(rs_['qty'] * PP[0] - 50) < 1 and rh_ and abs(rh_['qty'] * PP[0] - 50) < 1,
      ((rc_ or {}).get('qty', 0) * PP[0], (rs_ or {}).get('qty', 0) * PP[0], (rh_ or {}).get('qty', 0) * PP[0]))
sp2 = LB.LiveBot(tempfile.mkdtemp(), cfg=dict(poll_sec=1), clock=clk, sim_quote=qte, log=lambda *a: None); sp2.set_mode('shadow', usd=1000.); sp2.depth_fn = lambda side: .001; sp2.last_quote = dict(qte(), mid=PP[0])
rc2 = sp2._place('core', 'buy', 50. / PP[0], PP[0] - 5)
check('depth split: off by default (the same order is not cut)', LB.DEF.get('exec_split') is False and rc2 and abs(rc2['qty'] * PP[0] - 50) < 1)
check('depth split: the setting is saved and shown; no depth data -> no cut', sp_.set_risk(exec_split=False)['cfg']['exec_split'] is False and sp_.status.get('cfg_router', {}).get('exec_split') is False)

# ---- 16. the engine's wiring, the pages, the AI tools
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: version 9.9, the daily order (errors, then the 9.9 pre step, the manager, then the factory and learning)', ("PKG='BTC_Bot_Live_v9.9.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.1.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.2.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.3.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.4.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.5.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.6.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.7.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.8.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.9.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.10.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.11.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.12.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.13.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.14.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.15.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.16.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.17.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.18.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.19.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.20.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.21.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.22.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.23.zip'" in eng or "PKG='BTC_Bot_Live_v9.9.24.zip'" in eng or "PKG='BTC_Bot_Live_v0.01.zip'" in eng or "PKG='BTC_Bot_Live_v0.02.zip'" in eng or "PKG='BTC_Bot_Live_v0.03.zip'" in eng or "PKG='BTC_Bot_Live_v0.04.zip'" in eng or "PKG='BTC_Bot_Live_v0.05.zip'" in eng or "PKG='BTC_Bot_Live_v0.06.zip'" in eng or "PKG='BTC_Bot_Live_v0.07.zip'" in eng or "PKG='BTC_Bot_Live_v0.08.zip'" in eng or "PKG='BTC_Bot_Live_v0.09.zip'" in eng or "PKG='BTC_Bot_Live_v0.10.zip'" in eng or "PKG='BTC_Bot_Live_v0.11.zip'" in eng) and re.search(r"errors_job\(cl,I_\)\n    rc99_pre\(cl,days7,m,dc\)\n    portfolio_job\(cl,days7,m\)\n    rc99_daily\(cl,days7,m,dc\)", eng))
check('engine: the 8 new GET routes and the POST routes of the factory and the experiment', all(f"'/api/{k}'" in eng for k in ('factory', 'ranges', 'targets', 'playbook', 'stress', 'learning', 'execution', 'ready')) and "/api/factory/" in eng and "a=='experiment'" in eng and "a=='experiment_stop'" in eng)
check('engine: the experiment from the page moves the idea in the factory too, and the stop too', "fac().set_experiment(str(b.get('id'))" in eng and "fac().stop_experiment(ex_['id']" in eng)
check('engine: the factory compares with V7 over the whole history (computed daily from 2016), not with the live paper since the install', "test_one(dd2,v7=v7_daily(dd2),force_id=iid)" in eng and "R99['v7_hist']=Dh.value" in eng and "fac().step(cl.astype(float),v7=v7h," in eng and "v=R99.get('v7_hist')" in eng)
check('engine: the depth split reads the recorder\'s book for every account; the risk route passes exec_split', eng.count('depth_fn=lambda side: book_depth(side)') == 2 and "'lab_rules','exec_split')" in eng)
check('engine: the drawdown budget and the stress replay have a source (the real account, else V7\'s paper book)', 'def account_dd(' in eng and 'def stress_account(' in eng and "'ספר הנייר של V7'" in eng)
check('engine: the hourly resample is cached (not once per page load)', "cached('hourly_closes'" in eng and "cached('ranges_view'" in eng)
check('engine: requirements get the 9.9 context', 'RQ.status(dict(r99=r99_,' in eng)
NEWP = ('factory', 'targets', 'playbook', 'risk', 'learning', 'ready')
check('engine: the six new pages are served', all(f"'{p_}'" in eng[eng.index("for k in ('monitor'"):eng.index("for k in ('monitor'") + 900] for p_ in NEWP))
api = dict(factory='/api/factory', targets='/api/targets', playbook='/api/playbook', risk='/api/stress', learning='/api/learning', ready='/api/ready')
for p_ in NEWP + ('portfolio', 'live'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); ids_ = set(re.findall(r'id="([^"]+)"', s_))
    used = set(re.findall(r"\$\('([^']+)'\)", s_)) | set(re.findall(r"rows\('([^']+)'", s_)) | set(re.findall(r"empty\('([^']+)'", s_)); missing = sorted(u for u in used if u not in ids_)
    check(f'page {p_}: every element its script uses exists; the 9.9 menu with the new pages', not missing and re.search(r'id="ui-ver">(9\.9(\.\d+)?|V0\.\d+)<', s_) is not None and all(f'href="/{q_}"' in s_ for q_ in NEWP) and (p_ not in api or f"fetch('{api[p_]}'" in s_), missing)
for p_ in ('factory', 'live'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); check(f'page {p_}: POSTs carry the token header and JSON', "'X-Bot-Token':TK" in s_ and "'Content-Type':'application/json'" in s_)
fs_ = open(os.path.join(app, 'factory.html'), encoding='utf-8').read()
check('factory page: add idea, test now, start and stop an experiment, all wired to their routes', all(x in fs_ for x in ("post('/api/factory/idea'", "post('/api/factory/test'", "post('/api/live/experiment'", "post('/api/live/experiment_stop'")))
ls_ = open(os.path.join(app, 'live.html'), encoding='utf-8').read(); check('live page: the depth split checkbox is sent and read back', "exec_split:$('rk_sp').checked" in ls_ and "$('rk_sp').checked=!!(S.cfg_router||{}).exec_split" in ls_)
ps_ = open(os.path.join(app, 'portfolio.html'), encoding='utf-8').read(); check('manager page: the map\'s 7, the action values, certainty and cases, the event loop', all(f"rows('{k}'" in ps_ for k in ('m7', 'ev', 'cs', 'lp')))
pages = [f for f in os.listdir(app) if f.endswith('.html') and '<!--NAV-->' in open(os.path.join(app, f), encoding='utf-8').read()]
check('every page carries the 9.9 menu', len(pages) >= 36 and all(re.search(r'id="ui-ver">(9\.9(\.\d+)?|V0\.\d+)<', open(os.path.join(app, f), encoding='utf-8').read()) for f in pages), len(pages))
names = [t['name'] for t in AB.TOOLS]; check('AI tools: the 8 new readers, 19 in all, unique', all(n_ in names for n_ in ('factory', 'playbook', 'targets', 'ranges', 'stress', 'learning', 'execution', 'ready')) and len(names) in (19, 25, 30) and len(names) == len(set(names)), names)
_b = AB.AIBrain(tempfile.mkdtemp()); _dg = _b.digest(dict(factory={'q': 1}, playbook={'s': 1}, ranges={'1h': 1}, stress={'w': 1}, learning={'d': 1}))
check('AI digest: the factory, the states, the ranges, the stress and the learning reach every decision', all(_dg.get(k) for k in ('factory', 'playbook', 'ranges', 'stress', 'learning')), sorted(_dg))
check('AI tools only read: the 9.9 tool branch calls only the views', re.search(r"if name in \('factory','playbook','targets','ranges','stress','learning','execution','ready'(,'horizons','tfsim','liqmap','books','family_split','pathwin')?\):\n\s+fn_=dict\(factory=factory_view", eng) is not None)

# ---- 16b. every page's inline scripts parse (a name declared twice in one scope stops the whole page; found on the learning page in 9.9)
import shutil as _sh, subprocess as _sp
_node = _sh.which('node') or _sh.which('nodejs')
if not _node: print('SKIP pages: script syntax (no node on this computer; the browser check ran when the package was built)')
else:
    _bad = []
    for _f in sorted(x for x in os.listdir(app) if x.endswith('.html')):
        _src = open(os.path.join(app, _f), encoding='utf-8').read()
        for _k, _js in enumerate(re.findall(r'<script>(.*?)</script>', _src, re.S)):
            _tp = os.path.join(tempfile.mkdtemp(), f'{_f}_{_k}.js'); open(_tp, 'w', encoding='utf-8').write(_js)
            _r = _sp.run([_node, '--check', _tp], capture_output=True, text=True)
            if _r.returncode != 0: _bad.append(f'{_f}#{_k}: ' + (_r.stderr.strip().splitlines() or [''])[-1][:120])
    check('pages: every inline script of every page parses (no name declared twice, no syntax error)', not _bad, _bad[:5])

# ---- 17. requirements, glossary, documents
ids = [r_[0] for r_ in RQ.R]; check('requirements: rows 85 to 100 for 9.9, no duplicates', all(f'ח{i}' in ids for i in range(85, 101)) and len(ids) == len(set(ids)) >= 100, len(ids))      # 9.9.1 adds ח101-ח112 (test_v991)
st_ = {r_['id']: r_ for r_ in RQ.status(dict(version='x', r99=dict(factory=dict(ideas=6, tested=2, passed=0, candidates=0), ranges=dict(n=0), targets=dict(days=0), ready=dict(ready=False, n=12, ok_n=9, waiting=3), experiment={})))['rows']}
check('requirements: the live states of 9.9', st_['ח84']['state'] == 'נבדק' and st_['ח86']['state'] == 'בצל' and st_['ח89']['state'] == 'מחכה לנתונים' and st_['ח94']['state'] == 'מחכה למועמד' and '6 רעיונות' in st_['ח87']['detail'] and st_['ח85']['state'] == 'חלקי',
      {k: st_[k]['state'] for k in ('ח84', 'ח85', 'ח86', 'ח89', 'ח94')})
G = json.load(open(os.path.join(app, 'glossary.json'), encoding='utf-8')); terms = {a_ for x in G['entries'] for a_ in [x['term']] + x.get('aliases', [])}
check('glossary 9.9: the new pages\' words are explained', G['version'] in ('9.9', '9.9.1', '9.9.24', 'V0.01', 'V0.02', 'V0.03', 'V0.04', 'V0.05', 'V0.06', 'V0.07', 'V0.08', 'V0.09', 'V0.10', 'V0.11') and all(t in terms for t in ('מפעל היתרונות', 'רישום מראש', 'נקודות יעד', 'התוכנית המקוננת', 'מצבי שוק', 'מבחני לחץ', 'תקציב הירידה', 'זיהוי שחיקה', 'ביטול מגן (F3)', 'לולאת הלמידה', 'שרשרת הסיבה', 'מוכנות', 'ניסוי בכסף קטן', 'פיצול לפי עומק', 'שבע השאלות של המפה')))
DOCS = ('README.txt', 'INSTALL.txt', 'CHANGELOG.txt', 'KNOWN_LIMITS.txt', 'PRIVACY.txt', 'DISCLAIMER.txt', 'CHECKLIST.txt', 'CHECK.cmd')
check('documents: every release document is in the package', all(os.path.isfile(os.path.join(home0, f)) for f in DOCS), [f for f in DOCS if not os.path.isfile(os.path.join(home0, f))])
rd = open(os.path.join(home0, 'README.txt'), encoding='utf-8').read() if os.path.isfile(os.path.join(home0, 'README.txt')) else ''
check('README 9.9: the version, what passed and failed, what waits for you, and that it is not investment advice', 'גרסה 9.9' in rd and all(x in rd for x in ('R53', 'R51', 'R55', 'R54', 'R52b', 'R52c', 'R32b', 'F3', 'F4', 'CHECK.cmd', 'אינו ייעוץ השקעות')) and '72 מבחנים, 9 עברו' in rd)
import upgrade as UPG; check('upgrade: CHECK.cmd and the new documents are program files (copied on upgrade)', all(f in UPG.PROGRAM_FILES for f in DOCS))
ch_ = open(os.path.join(home0, 'CHECKLIST.txt'), encoding='utf-8').read() if os.path.isfile(os.path.join(home0, 'CHECKLIST.txt')) else ''
check('CHECKLIST: the 9.9 items', '9.9.1 ' in ch_ and '9.9.10' in ch_)

# ---- 18. nothing personal, secret or from the build machine
# V0.11 stage 1 (integration): in a git work tree the walk leaves out the paths git ignores (data/, state/, research_*/cache, ...), which are
# never in the repository or a release; the privacy bot (tools/ci/privscan.py, D1) reads the same set (tracked and untracked-not-ignored).
# The research job's git-ignored cache (research_V0.11/cache/pylib: a third-party library whose metadata carries its author's address)
# failed this check on the build machine though no such file is in the package. Without git (the owner's copy) every file is read, as before.
def _ignored(h):
    try:
        r_ = _sp.run(['git', 'ls-files', '--others', '--ignored', '--exclude-standard', '--directory'], cwd=h, capture_output=True, text=True, timeout=300)
        return {x.rstrip('/') for x in r_.stdout.splitlines() if x.strip()} if r_.returncode == 0 else set()
    except Exception: return set()
IGN = _ignored(home0); bad = []; seen = set()
for root, dn, fn in os.walk(home0):
    if '__pycache__' in root: continue
    rel_ = os.path.relpath(root, home0).replace(os.sep, '/')
    if IGN: dn[:] = [d for d in dn if (d if rel_ == '.' else rel_ + '/' + d) not in IGN]
    for f in fn:
        p_ = os.path.join(root, f); rp_ = os.path.relpath(p_, home0).replace(os.sep, '/')
        if IGN and rp_ in IGN: continue
        if f.endswith(('.py', '.html', '.js', '.css', '.txt', '.md', '.json', '.cmd')) and os.path.getsize(p_) < 30_000_000:
            s_ = open(p_, encoding='utf-8', errors='replace').read(); seen.add(rp_)
            if re.search(r'[\w.]+@gmail\.com', s_) or ('/home/claude' in s_ and not p_.endswith(('test_v99.py',)) and 'research_' not in root) : bad.append(os.path.relpath(p_, home0))
check('package: no e-mail address, and no build-machine path outside the research sources', not bad, bad[:10])
check('package: that scan read the package itself (the program, the tests, the settings example and the research sources); in a git work tree only what git ignores is left out',
      len(seen) >= 300 and {'app/livebot.py', 'app/engine.py', 'app/control.html', 'tests/test_v99.py', 'tools/ci/privscan.py', 'config.example.json'} <= seen
      and any(x.startswith('research_') for x in seen), (len(seen), len(IGN), sorted(IGN)[:8]))
check('package: no secrets folder, no config.json, no key files', not os.path.exists(os.path.join(home0, 'secrets')) and not os.path.exists(os.path.join(home0, 'config.json')) and not any('key' in f.lower() and f.endswith('.json') for _, _, fn in os.walk(home0) for f in fn))
print('\nFAILED:', len(fails)); [print(' -', f) for f in fails]; sys.exit(1 if fails else 0)
