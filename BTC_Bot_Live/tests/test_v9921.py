"""9.9.21: the time machine (replay.py): the arena and the coin tracks run over the history one simulated day after another, a gate against
looking ahead, a vault that opens once per version, stress tests and the parity of the live record. No exchange, no internet."""
import os, sys, time, json, tempfile, math
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import replay as RP, multi as M, arena as AR
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')

# ---------------------------------------------------------------- 1. the coin tracks walked forward
rng = np.random.default_rng(21); n = 24 * 1500; idx = pd.date_range('2022-01-01', periods=n, freq='h'); cols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT', 'LTCUSDT']
mk = rng.normal(0, .006, n).cumsum(); C = pd.DataFrame({c: 100 * np.exp(mk + rng.normal(0.00002 * i, .004, n).cumsum()) for i, c in enumerate(cols)}, index=idx)
F = pd.DataFrame(0., index=idx, columns=cols); F.loc[idx.hour % 8 == 0] = .0003 + rng.normal(0, .00005, (int((idx.hour % 8 == 0).sum()), len(cols)))
R = M.run(C, F); W = RP.walk(R, 365); T = W['T']; D = R['daily']
check('1a. the walk stops before the vault: none of the last 365 days is in it', len(T) > 300 and T.index[-1] <= D.index[-366] and T.index[0] >= D.index[580], (T.index[0], T.index[-1]))
p0 = W['picks'][5]; i0 = int(np.searchsorted(D.index, pd.Period(p0['month']).start_time)); D2 = D.copy(); D2.iloc[i0:] = D2.iloc[i0:].values[::-1] * 5 + .02
check('1b. the variant of a month is chosen from the days before the month only', M.choose(D.iloc[:i0], R['P']) == M.choose(D2.iloc[:i0], R['P']) == {k: p0[k] for k in M.VARIANTS}, p0)
mo = T[T.index.to_period('M') == pd.Period(p0['month'])]
check('1c. each recorded day is the return of the variant chosen for its month', all(abs(float(mo[tr].iloc[3]) - float(D.at[mo.index[3], p0[tr]])) < 1e-12 for tr in M.VARIANTS))
Cw = C.copy(); Cw.iloc[-24 * 420:] = Cw.iloc[-24 * 420:].values * RP._shock(24 * 420)[:, None]; Ww = RP.walk(M.run(Cw, F), 0); W0 = RP.walk(R, 0); cutm = str((C.index[-24 * 420] - pd.Timedelta(days=32)).to_period('M'))
check('1i. the walk itself: changing the last 420 days changes no choice and no recorded day of the months before them', [p for p in Ww['picks'] if p['month'] < cutm] == [p for p in W0['picks'] if p['month'] < cutm] and len([p for p in W0['picks'] if p['month'] < cutm]) >= 3)
g1 = RP.gate_tracks(C, F); g2 = RP.gate_walk(C, F)
check('1d. the gate passes the tracks and the walk: changing the last 500 hours moves nothing before them', g1['ok'] is True and g2['ok'] is True and g1['max_diff'] == 0., (g1, g2))
import types; real = M.w_fast
def cheat(Cx, v, P): return real(Cx, v, P).shift(-2).fillna(0.)      # a track that reads two hours ahead
M.w_fast = cheat; g3 = RP.gate_tracks(C, F); M.w_fast = real
check('1e. the gate catches a track that looks ahead', g3['ok'] is False and g3['max_diff'] > 0, g3)
rep = RP.walk_report(C, F, None, 365); rows = {r['track']: r for r in rep['rows']}
check('1f. the report: every track, the allocator and the two holdings, by year, with the t that is needed', rep['ready'] and set(rows) == {'trend', 'rank', 'carry', 'fast', 'alloc', 'alloc_risk', 'hold_btc', 'hold_eq'} and rep['t_required'] == RP.t_required(16) and len(rows['alloc']['years']) >= 2 and rows['hold_btc']['passed'] is None, rep['t_required'])
st = {s['test']: s for s in rep['stress']}
check('1g. stress: double costs, every decision an hour late, without bitcoin: each is run and judged, and double costs earn less', set(st) == {'cost2', 'late1', 'nobig'} and all('alloc' in s and 'holds' in s for s in st.values()) and st['cost2']['tracks']['fast'] < rows['fast']['t'], {k: v.get('alloc', v.get('error')) for k, v in st.items()})
late = M.run(C, F, dict(delay=1))['hourly']
check('1h. "an hour late" really moves every position one hour (the returns differ, and nothing reads ahead)', float((late['f_48_24'] - R['hourly']['f_48_24']).abs().sum()) > 0 and RP.t_required(16) > RP.t_required(15))

# ---------------------------------------------------------------- 2. parity of the live record
h2 = tempfile.mkdtemp(); clk = [0.]; m = M.Multi(h2, clock=lambda: clk[0])
for k in (24 * 6, 24 * 5, 24 * 3 + 5, 24 * 2, 7, 0):
    Ck = C.iloc[:len(C) - k]; clk[0] = Ck.index[-1].timestamp() + 3700; m.step(Ck, F)
pa = RP.parity(m.st['live'], m.st['live_var'], R)
check('2a. the live record equals the replay of the same days with the same variants', pa['ok'] is True and pa['days'] >= 6 and pa['worst'] < 1e-9, pa)
L2 = json.loads(json.dumps(m.st['live'])); dmid = sorted(L2['trend'])[2]; L2['trend'][dmid] += .01
pb = RP.parity(L2, m.st['live_var'], R)
check('2b. a live day that differs from the replay is found and named', pb['ok'] is False and pb['differ'][0]['day'] == dmid and pb['differ'][0]['track'] == 'trend', pb['differ'][:1])
check('2c. with too few whole days it says so and does not pass or fail', RP.parity({'trend': {'2026-01-01': .01}}, {}, R)['ok'] is None)

# ---------------------------------------------------------------- 3. the arena, one simulated day after another
nh = 24 * 640; hi = pd.date_range('2024-01-01', periods=nh, freq='h', tz='UTC'); r = rng.normal(0.00003, .006, nh); c = 30000 * np.exp(np.cumsum(r))
h = pd.DataFrame({'open': np.r_[c[0], c[:-1]], 'high': c * 1.002, 'low': c * .998, 'close': c, 'volume': 1.}, index=hi)
home = tempfile.mkdtemp(); os.makedirs(home + '/state'); X = RP.Replay(home, version='T1', clock=lambda: 1.8e9)
P = dict(start=str((hi[-1] - pd.Timedelta(days=60)).date()), vault_days=20, budget_s=3)
r1 = X.arena_run(h, None, P); n1 = len(X.st['arena'])
check('3a. the replay works inside a time budget and says how much is left', r1['stepped'] == n1 and 0 < n1 and (r1['left'] > 0 or r1['done']), r1)
for _ in range(60):
    rr = X.arena_run(h, None, dict(P, budget_s=20))
    if rr['done']: break
rows = X.st['arena']; days = [x['day'] for x in rows]
check('3b. it continues from where it stopped: every day once, in order, up to the vault and not into it', rr['done'] and days == sorted(set(days)) and days[0] == P['start'] and pd.Timestamp(days[-1]) <= (hi[-1].normalize() - pd.Timedelta(days=20)).tz_localize(None) and len(days) >= 38, (days[0], days[-1], len(days)))
X2 = RP.Replay(home, version='T1'); check('3c. the replay survives a restart', len(X2.st['arena']) == len(rows) and X2.arena_run(h, None, P)['stepped'] == 0)
check('3d. the price written for a day is the close of that day, the last candle the arena saw', abs(rows[5]['px'] - float(h['close'][h.index.normalize() == pd.Timestamp(rows[5]['day'], tz='UTC')].iloc[-1])) < 1e-9)
check('3e. the replay has its own arena and never touches the live one', os.path.exists(home + '/state/replay_arena/state/arena.json') and not os.path.exists(home + '/state/arena.json'))
fake = [dict(day=str(d.date()), px=float(100 * 1.01 ** i), n_champ=int(i >= 20), judge=1. if i >= 20 else 0., meta=0., meta_raw=-1., best_hold=1., tested=50, need=3.3, top_t=1., champs=['x'] if i >= 20 else []) for i, d in enumerate(pd.date_range('2025-01-01', periods=40))]
ar = RP.Replay.arena_report(fake); A = {x['key']: x for x in ar['rows']}
exp_j = (1.01 ** 19) * (1 - .003) - 1                        # in from day 20: 19 daily moves of 1%, one entry cost
check('3f. the report: a position decided on a day earns the next day, with the cost of each change; the judge account stays out until there is a champion',
      abs(A['judge']['ret'] - round(exp_j * 100, 2)) < .02 and A['hold']['ret'] > A['judge']['ret'] > 0 > A['meta_raw']['ret'] and A['meta']['ret'] == 0 and ar['days_with_champion'] == 20 and ar['first_champion'] == fake[20]['day'], (A['judge']['ret'], round(exp_j * 100, 2)))
ga = RP.gate_arena(h, None, 300, 12); check('3g. the gate passes the arena on these prices', ga['ok'] is True, ga)
realp = AR.position
AR.position = lambda Mx, g: np.r_[realp(Mx, g)[3:], 0, 0, 0]; gb = RP.gate_arena(h, None, 300, 12); AR.position = realp
check('3h. the gate catches an arena account that looks ahead', gb['ok'] is False and gb['failed'], gb.get('failed'))

# ---------------------------------------------------------------- 4. the vault
check('4a. a vault cannot be opened before the replay reached it', RP.Replay(tempfile.mkdtemp(), version='T1').open_vault(h, None, None, None, P)['ok'] is False)
o1 = X.open_vault(h, None, C, F, dict(P, vault_days=20))
check('4b. opening runs the locked days once: the arena through them, and the tracks on them', o1['ok'] and len(X.st['vault_arena']) >= 18 and X.st['vault_arena'][0]['day'] > rows[-1]['day'] and o1['result']['tracks']['days'] == 20 and o1['result']['n'] == 1, (len(X.st['vault_arena']), o1.get('error')))
check('4c. every opening is one more try: the t that is needed is higher than before', o1['result']['tracks']['t_required'] == RP.t_required(17) > RP.t_required(16))
o2 = X.open_vault(h, None, C, F, P); check('4d. it opens once per version of the bot', o2['ok'] is False and 'T1' in o2['error'] and X.can_open() is False)
X3 = RP.Replay(home, version='T2'); check('4e. the openings are kept for good, and a new version may open once more', len(X3.st['opens']) == 1 and X3.can_open() is True)
check('4f. the days of the vault are kept apart from the replay record', len(X3.st['arena']) == len(rows))

# ---------------------------------------------------------------- 5. one step, and in the bot
home5 = tempfile.mkdtemp(); os.makedirs(home5 + '/state'); Y = RP.Replay(home5, version='T1', clock=lambda: 1.8e9); o = Y.step(h, None, C, F, dict(P, budget_s=2), None, m.st['live'], m.st['live_var'])
check('5a. one step: the gates on the real data, the walk, the stress, the parity, and a piece of the arena replay', o['ok'] and len(o['gates']['parts']) == 3 and all(g['ok'] for g in o['gates']['parts']) and o['walk']['ready'] and o['parity']['ok'] is True and o['arena_progress']['stepped'] > 0 and o['can_open'], [g.get('ok') for g in o['gates']['parts']])
t0 = time.time(); Y.step(h, None, C, F, dict(P, budget_s=1)); check('5b. the gates and the walk run once a day, not every hour', Y.st['gates']['day'] == time.strftime('%Y-%m-%d', time.gmtime(1.8e9)) and time.time() - t0 < 8)
Y.st['gates'] = dict(day=Y.st['gates']['day'], parts=[dict(part='arena', he='הזירה', ok=False)]); nb = len(Y.st['arena']); o = Y.step(h, None, None, None, dict(P, budget_s=2))
check('5c. a part that failed the gate is not replayed, and the view says so', len(Y.st['arena']) == nb and o['gates_failed'] == ['הזירה'])
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); lh = src('learning.html')
check('5d. the engine runs it hourly in its own thread, shows it on the learning page and at /api/replay, and the vault opens only with its phrase',
      "threading.Thread(target=replay_job,name='replay',daemon=True).start()" in eng and "('replay',replay_view)" in eng and "!='פתח כספת'" in eng and "replay().open_vault(" in eng)
check('5e. the page has the gate, the arena replay, the walk, the stress, the parity and the vault', all(k in lh for k in ('rpgt', 'rpat', 'rpwt', 'rpst', 'rppa', 'rpop', 'rpOpen', 'D.replay')))
check('5f. the switch and the settings are in config.example.json and explained', cx['engine_safety'].get('replay') is True and cx['replay']['vault_days'] == 365 and all(k in cx.get('_doc_9.9.21', {}) for k in ('engine_safety.replay', 'replay', 'replay_vault')))
check('5g. the module cannot send an order or read a key', not any(w in src('replay.py') for w in ('api_key', 'secret', 'place_order', 'livebot', 'cexapi')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
