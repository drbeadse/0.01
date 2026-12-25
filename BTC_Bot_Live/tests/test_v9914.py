"""9.9.14: the one decision on paper (track 4 completed), execution learning on paper (track 5), research that runs by itself (track 6).
No exchange, no internet, no outside model."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import consensus as CN, execlearn as XL, autoresearch as AR, loop as LP, liveness as LIV
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')

# ---------------------------------------------------------------- 1. the one decision
def board(leans):
    return CN.build([dict(src='v7', label='V7', kind='exposure', h=720, value=.5)] + [dict(src=s, label=s, kind='prob', h=h, value=.5 + .1 * l, base=.5) for s, h, l in leans], px=60000., now=1.)
b_up = board([('a', 4, 1), ('b', 24, 1), ('c', 168, 0)]); b_mix = board([('a', 4, 1), ('b', 24, -1)]); b_dn = board([('a', 4, -1), ('b', 24, -1)]); b_long = board([('a', 720, -1), ('b', 720, -1)])
o1 = CN.one(b_up, .5); o2 = CN.one(b_mix, .5); o3 = CN.one(b_dn, .5); o4 = CN.one(b_long, .5); o5 = CN.one(b_up, 1.); o6 = CN.one(b_dn, 0.)
check('1a. V7 is the base; the other parts (horizons up to a week) lean together = one step of 25 points; split or quiet = V7 itself; parts of a month and more do not vote; never above 100% or below 0',
      (o1['exposure'], o2['exposure'], o3['exposure'], o4['exposure'], o5['exposure'], o6['exposure']) == (.75, .5, .25, .5, 1., 0.) and not any(v['src'] == 'v7' for v in o1['voters']), (o1['score'], o2['score'], o3['score']))
rec = [dict(src='a', n=60, right=45, wrong=10), dict(src='b', n=60, right=20, wrong=35)]; W = CN.weights(rec); o7 = CN.one(b_mix, .5, rec)
check('1b. a part\'s weight is what its graded record earned (never below the floor): the part that was right carries the split vote', W['a'] > .45 and W['b'] == CN.ONE['floor'] and o7['exposure'] == .75 and CN.one(None, None) is None, (W, o7['score']))
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); P = CN.OnePaper(home)
v1 = P.step('2026-12-01', 60000., o1); v1b = P.step('2026-12-01', 66000., o1); v2 = P.step('2026-12-02', 66000., o2)
want1 = 1000. * (1 - .75 * .003); want2 = want1 * (1 + .75 * .1) * (1 - .25 * .003)
check('1c. the paper account: the exposure decided yesterday earns today\'s move, 0.3% on every change, one row a day, kept on disk', abs(v1 - want1) < 1e-6 and v1b == v1 and abs(v2 - want2) < 1e-6 and CN.OnePaper(home).view()['days'] == 2
      and CN.OnePaper(home).view()['differ_days'] == 1, (v1, v2, want2))
check('1d. it is a family of the loop judged forward against V7 (no test on history, 56 days), and the planner, the scenario engine and the similar states are on the board now',
      LP.FAM['one']['passed'] is False and LP.FAM['one'].get('min_days') == 56 and "LOOP.record(day,{'one':float(v_)}" in eng and "src='planner'" in eng and "src=f'scen{h_}'" in eng and "src='analog_'+k_" in eng)

# ---------------------------------------------------------------- 2. execution learning
n = 3000; c = np.full(n, 100.); o = c.copy(); h = c + .001; l = c - .001                     # a flat market that never trades through a resting limit
r0 = XL.simulate(1, o, h, l, c, 0.); r4 = XL.simulate(1, o, h, l, c, 4.); rl = XL.simulate(1, o, h, l, c, None)
check('2a. at once = half a spread and the taker fee; a limit that is never traded through waits its hours and then pays the same; limit-only gives up and its cost is the move it missed (0 here)',
      abs(r0['cost_bp'] - 26.5) < 1e-6 and r4['how'] == 'taker' and r4['minutes'] == 240 and abs(r4['cost_bp'] - 26.5) < 1e-6 and rl['how'] == 'missed' and abs(rl['cost_bp']) < 1e-9, (r0, r4, rl))
l2 = l.copy(); l2[7] = 99.9; rf = XL.simulate(1, o, h, l2, c, 4.); l3 = l.copy(); l3[7] = 100 * (1 - .00015); rt = XL.simulate(1, o, h, l3, c, 4.)
check('2b. a limit is filled only when a later minute trades THROUGH it (touching is not enough), at the limit, with the maker fee', rf['how'] == 'maker' and rf['minutes'] == 7 and abs(rf['cost_bp'] - (15 - 1.5)) < 1e-6 and rt['how'] == 'taker')
up = 100. * np.exp(np.arange(n) * .0002); ru = XL.simulate(1, up, up * 1.0001, up * .9999, up, 4.); rs = XL.simulate(-1, up, up * 1.0001, up * .9999, up, 4.)
check('2c. the price runs away from a buy: waiting 4 hours costs the run (far more than buying at once); the same run fills a sell at once', ru['how'] == 'taker' and ru['cost_bp'] > 400 and rs['how'] == 'maker' and rs['minutes'] <= 2, (ru, rs))
rng = np.random.default_rng(5); N = 400 * 1440; ix = pd.date_range('2024-01-01', periods=N, freq='1min', tz='UTC'); px = 50000 * np.exp(np.cumsum(rng.normal(0, .0006, N)))
m = pd.DataFrame(dict(open=px, high=px * 1.0004, low=px * .9996, close=np.r_[px[1:], px[-1]]), index=ix)
days = pd.DataFrame(dict(target=np.repeat([0., .5, .25, .75, 1., .5, 0., .25], 45)[:360]), index=pd.date_range('2024-01-01', periods=360, freq='D', tz='UTC')); days.iloc[::9, 0] = days.iloc[::9, 0].values[::-1][:len(days.iloc[::9])]
ev = XL.events_from_v7(days, since='2024-01-01'); S = XL.study(m, ev)
chg = days['target'].diff().fillna(0.); chg = chg[chg.abs() > 1e-9]      # V0.11 FINB (OWN-1): the engine trades row D's target at D 00:05 (test_v011_finb.py checks it against its ledger); until then a day later
check('2d. the events are V7\'s own target changes, the order goes at 00:05 UTC of the day of the new target, a rise is a buy', len(ev) >= 20 and [t for t, _ in ev] == [d + pd.Timedelta(minutes=5) for d in chg.index] and [s for _, s in ev] == [1 if x > 0 else -1 for x in chg], len(ev))
check('2e. the waiting time is chosen on the first 60% and reported on the last 40% it never saw; limit-only is reported and never chosen; the answer is a sentence, with its t',
      S['ok'] and S['n_train'] + S['n_test'] == S['n'] and S['n_train'] == int(S['n'] * .6) and S['chosen']['policy'] != 'limit_only' and set(S['test']) == {p for p, _ in XL.POLICIES} and S['text'] and S['chosen']['n'] == S['n_test'], S.get('chosen'))
check('2f. too few events = no study, with the reason', XL.study(m, ev[:5])['ok'] is False)
R = XL.reality({'a': dict(side='buy', filled=.001, avg=60060., mid=60000., fee=.09, sleeve='core', tif='GTC'), 'b': dict(side='sell', filled=.001, avg=59970., mid=60000., fee=.15, sleeve='core', tif='IOC'), 'c': dict(side='buy', filled=0, avg=None, mid=1)})
h2 = tempfile.mkdtemp(); os.makedirs(f'{h2}/state/live'); json.dump(dict(rows={str(i): dict(cid='blco' + str(i), type='Limit', status='filled' if i < 18 else 'cancelled', filled='0.001' if i < 18 else '0.0') for i in range(25)}), open(f'{h2}/state/live/exchange_history.json', 'w'))
F = XL.fill_share(h2)
check('2g. reality beside the model: the account\'s fills against the mid when placed, and how many of the core\'s limit orders were filled (real account: 18 of 25)',
      R['n'] == 2 and abs(R['mean_bp'] - ((10 + 15) + (5 + 25)) / 2) < .05 and F['n'] == 25 and F['filled'] == 18 and F['pct'] == 72. and F['note'] and XL.fill_share(tempfile.mkdtemp())['n'] == 0, (R, F))
XL.save(h2, S); check('2h. the result is kept (state/execlearn.json); it changes no order: the engine only reads the fee model and writes the page', XL.load(h2)['chosen'] == S['chosen'] and 'chase_max_hours' not in eng.split('def exec_study')[1].split('def research_daily')[0])

# ---------------------------------------------------------------- 3. research that runs by itself
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); clock = [time.mktime((2026, 12, 7, 12, 0, 0, 0, 0, 0)) - time.timezone]; Q = AR.Research(home, clock=lambda: clock[0])
srcs = dict(misses=[dict(family='hv_h', label='קציר שעתי', why='t=2.7')], passed_ideas=[dict(id='I1', text='מגמה 100')], record=[dict(src='p9', label='4 שעות', contra_n=12, contra_pct=70.), dict(src='x', contra_n=3, contra_pct=100.)],
            degraded=[dict(family='hv_shadow', label='קציר')], exec=dict(last=None, fills=5))
n1 = Q.collect(srcs); n2 = Q.collect(srcs)
check('3a. the bot\'s own questions are found by themselves, once each: a miss, the neighbours of an idea that passed, a part that wins contradictions (10 or more, 65%), a weakened family, the execution study', n1 == 5 and n2 == 0 and len(Q.st['items']) == 5, (n1, n2, list(Q.st['items'])))
calls = []
H = dict(exec=lambda it: (calls.append('exec'), dict(verdict='הושלם', text='אין מה לשנות'))[1], miss=lambda it: (calls.append('miss'), dict(verdict='ממתין', text='אין שחזור', again_in_days=28))[1],
         neighbours=lambda it: (calls.append('nb'), dict(verdict='נוספו', text='2 שכנים'))[1], degraded=lambda it: 1 / 0)
r1 = Q.run_one(H); r1b = Q.run_one(H); clock[0] += 86400; r2 = Q.run_one(H); clock[0] += 86400; r3 = Q.run_one(H); clock[0] += 86400; r4 = Q.run_one(H); clock[0] += 86400; r5 = Q.run_one(H)
check('3b. one question a day, the most urgent first (execution, weakened, miss, neighbours, part); a handler that fails is written down and tried again later, not lost',
      r1['kind'] == 'exec' and r1b is None and r2['kind'] == 'degraded' and r2['verdict'] == 'נכשל' and not r2['final'] and r3['kind'] == 'miss' and not r3['final'] and r4['kind'] == 'neighbours' and r4['final'] and r5['kind'] == 'part_edge' and r5['verdict'] == 'ממתין',
      [(r['kind'], r['verdict'], r['final']) for r in (r1, r2, r3, r4, r5)])
clock[0] += 86400; r6 = Q.run_one(H); it = Q.st['items']['miss:hv_h']
check('3c. a question that must wait (28 more live days) is not asked again before its time', r6 is None and it['state'] == 'waiting' and it['not_before'] > Q.today(), (r6, it.get('not_before')))
lg = Q.read_log(); Q2 = AR.Research(home, clock=lambda: clock[0])
check('3d. what was asked and what came out is kept in a log (append only) and survives a restart', len(lg) == 5 and lg[0]['question'] and lg[0]['answer'] and Q2.st['n_done'] == 2 and len(Q2.view()['log']) == 5, Q2.st['n_done'])
clock[0] = time.mktime((2026, 12, 14, 12, 0, 0, 0, 0, 0)) - time.timezone; d1 = Q.digest(); d2 = Q.digest(); clock[0] += 86400; d3 = Q.digest()
check('3e. one summary a week, on Monday, once, with the last 7 days only', bool(d1) and 'משפחה שנחלשה' in d1 and 'מחקר הביצוע' not in d1 and d2 is None and d3 is None, (d1 or '')[:120])
clock[0] += 40 * 86400; n3 = Q.collect(dict(exec=dict(last='2026-12-07', fills=5))); n4 = Q.collect(dict(exec=dict(last=Q.today(), fills=30)))
check('3f. the execution study comes back after 30 days, or after 20 new real fills', n3 == 1 and n4 == 0 and Q.collect(dict(exec=dict(last=Q.today(), fills=60))) == 0, (n3, n4))
check('3g. the engine: a miss with a replay is answered from the year before the live period; neighbours go to the factory\'s own queue; nothing in the research moves money or approves anything',
      "s_['t']>=2" in eng and "FAC.neighbours(i_['template'],i_['params'])" in eng and all(w not in eng.split('def research_daily')[1].split('def consensus_now')[0] for w in ('set_harvest', 'set_mode', 'set_envelope', 'set_autonomy', 'accept(')))
check('3h. the three are on the learning page, in the export views and under the liveness watch', all(k in src('learning.html') for k in ('onetxt', 'xltb', 'rstb')) and "/api/research" in eng and {'one', 'research'} <= {p[0] for p in LIV.PARTS})
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('4. the switch is in config.example.json, on, and explained', cx['engine_safety'].get('autoresearch') is True and 'engine_safety.autoresearch' in cx.get('_doc_9.9.14', {}))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
