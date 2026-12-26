"""9.9.19: the arena reads more than the price and puts accounts together by itself; margin runs on paper from the start and can go to
real money by itself once everything is ready; the earlier versions are paced on a slow computer.
No exchange, no internet: the margin API here is a stand-in."""
import os, sys, time, json, tempfile, math
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import arena as AR, arenadata as AD, margin as MG, loop as LP
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')

# ---------------------------------------------------------------- 1. data that is not the price
home = tempfile.mkdtemp(); C = os.path.join(home, 'data', 'collect'); os.makedirs(C); os.makedirs(os.path.join(home, 'frozen')); rng = np.random.default_rng(19)
days = pd.date_range('2023-01-01', periods=1400, freq='D'); sec = np.array([int(d.timestamp()) for d in days]); ms = sec * 1000
pd.DataFrame(dict(t=sec, value=50 + 25 * np.sin(np.arange(1400) / 37.) + rng.normal(0, 6, 1400), cls='x')).to_csv(f'{C}/fear_greed.csv', index=False)
pd.DataFrame(dict(t=ms, rate=rng.normal(.0001, .0002, 1400))).to_csv(f'{C}/funding_binance.csv', index=False)
pd.DataFrame(dict(time=days.strftime('%Y-%m-%d'), CapMVRVCur=1.5 + np.cumsum(rng.normal(0, .01, 1400)), FlowInExNtv=rng.random(1400) * 1e4, FlowOutExNtv=rng.random(1400) * 1e4)).to_csv(f'{C}/cm_live.csv', index=False)
pd.DataFrame(dict(observation_date=days.strftime('%Y-%m-%d'), SP500=4000 * np.exp(np.cumsum(rng.normal(.0003, .01, 1400))))).to_csv(f'{C}/fred_SP500.csv', index=False)
pd.DataFrame(dict(observation_date=days.strftime('%Y-%m-%d'), DTWEXBGS=120 * np.exp(np.cumsum(rng.normal(0, .003, 1400))))).to_csv(f'{C}/fred_DTWEXBGS.csv', index=False)
open(f'{C}/dvol.csv', 'w').write('broken')
EX, notes = AD.load(home)
check('1a. the series the bot already collects are read if they are there; a missing or broken file is left out with a note, and the rest still load', {'fng', 'fund', 'mvrv', 'exflow', 'spx', 'dxy'} <= set(EX) and 'dvol' in notes and 'vix' in notes and 'dvol' not in EX, (sorted(EX), notes))
dd = pd.date_range('2026-06-01', periods=5, freq='D', tz='UTC'); s = pd.Series([1., 2., 3., 4., 500.], index=dd); base = pd.Series(np.arange(400.) % 7, index=pd.date_range('2025-04-27', periods=400, freq='D', tz='UTC'))
full = pd.concat([base, s]); hd = pd.date_range('2026-06-05', periods=48, freq='1h', tz='UTC').floor('D'); z1 = AD.hourly_z(full, hd, 'fng'); z2 = AD.hourly_z(full, hd, 'spx')
check('1b. no number is used before it existed: the value of a day is seen only from the next day (two days for the slow public sources)', abs(z1[0]) < 5 and z1[30] > 10 and abs(z2[30]) < 5, (z1[0], z1[30], z2[30]))
N = 24 * 1300; ix = pd.date_range('2023-01-10', periods=N, freq='1h', tz='UTC'); px = 30000 * np.exp(np.cumsum(rng.normal(0, .006, N))); H = pd.DataFrame(dict(open=px, high=px * 1.002, low=px * .998, close=px, volume=1.), index=ix)
M = AR.Market(H, EX); M0 = AR.Market(H)
check('1c. the market tells which kinds it can run: the data kinds only when their series is here', {'value', 'mood', 'flow', 'macro', 'crowd', 'compose'} <= set(M.kinds()) and not ({'value', 'mood', 'flow', 'macro', 'crowd'} & set(M0.kinds())) and 'compose' in M0.kinds() and M.have >= {'fng', 'mvrv'})
EX2 = {k: v.copy() for k, v in EX.items()}
for k in EX2: EX2[k].iloc[-20:] = EX2[k].iloc[-20:] * 3 + 5
H2 = H.copy(); H2.iloc[-300:, H2.columns.get_loc('close')] *= 1.2; M2 = AR.Market(H2, EX2); bad = []; r3 = np.random.default_rng(4)
for k in M.kinds():
    for _ in range(6 if k == 'compose' else 2):
        g = AR.random_genome(r3, k, M); p1 = AR.position(M, g); p2 = AR.position(M2, g)
        if not np.allclose(p1[:-24 * 23], p2[:-24 * 23]) or p1.min() < -1 or p1.max() > 1: bad.append(AR.gid(g))
check('1d. no look-ahead in the data kinds and in the composed kind: changing the last 20 days of every series and the last 300 prices changes no position before them', not bad and (len(M.kinds()) == 14 or (len(M.kinds()) == 15 and 'gen' in M.kinds())), bad[:3])      # V0.03: + the rules the arena generates (gen), checked here too
# ---------------------------------------------------------------- 2. the kind the arena puts together, the lessons, the hourly cull
sp = sum(int(np.prod([len(v) for v in AR.GRID[k].values()])) for k in M.kinds()); ids = {AR.gid(AR.random_genome(r3, 'compose', M)) for _ in range(300)}; g = AR.random_genome(r3, 'compose', M0)
check('2a. the composed kind: an entry, a filter by the market\'s state, an exit, one side or two; thousands of different accounts, described in words; without data only the price entries are drawn',
      sp > 15000 and len(ids) > 250 and AR.describe(dict(kind='compose', p=dict(entry='fear', n=48, th=1., filt='with_week', exit='time', hold=72, short=1))) == 'הרכבה: פחד (48 שעות, סף 1), רק עם מגמת השבוע, יציאה אחרי 72 שעות, גם שורט'
      and all(AR.ENTRY_NEEDS.get(AR.random_genome(r3, 'compose', M0)['p']['entry']) is None for _ in range(60)), (sp, len(ids)))
m1 = AR.mutate(r3, dict(kind='compose', p=dict(entry='mom', n=48, th=1., filt='any', exit='flip', hold=72, short=0)))
check('2b. a child of a composed account keeps its entry and changes one other part', m1['p']['entry'] == 'mom' and sum(1 for k in m1['p'] if m1['p'][k] != dict(entry='mom', n=48, th=1., filt='any', exit='flip', hold=72, short=0)[k]) <= 1)
ah = tempfile.mkdtemp(); os.makedirs(f'{ah}/state'); A = AR.Arena(ah); o = A.step(H.iloc[:-24 * 30], extra=EX); W = (A.st.get('lessons') or {}).get('weights') or {}
check('2c. the lessons of the state: each kind\'s record in the market\'s current state, read from FIT only, gives the weight newcomers are drawn by (0.5 to 3)', set(W) == set(M.kinds()) and all(.5 <= v <= 3. for v in W.values()) and 'M.day < hold0' in src('arena.py').split('def lessons')[1].split('def cull')[0], W)
A.st['pop'][0]['born'] = str((H.index[-24 * 60]).date()); rows = [AR.score(AR.Market(H.iloc[:-24 * 29 - 6], EX), g_, g_.get('born'))[0] for g_ in A.st['pop']]; rows[0]['live'] = dict(n=12, t=-2.6, ret_pct=-9., dd_pct=-9.); id0 = AR.gid(A.st['pop'][0])
n_c = A.cull(AR.Market(H.iloc[:-24 * 29 - 6], EX), rows, '2026-07-01'); rows[1]['live'] = dict(n=4, t=-5., ret_pct=-30., dd_pct=-30.); id1 = AR.gid(A.st['pop'][1]); n_c2 = A.cull(AR.Market(H.iloc[:-24 * 29 - 6], EX), [dict(r, live=(r['live'] if i == 1 else dict(n=0, t=0., dd_pct=0.))) for i, r in enumerate(rows)], '2026-07-01')
check('2d. all the time, not once a day: an account whose live record broke (t under -2 after 10 days, or 20% under its top) leaves that hour and another enters; a young account is not judged yet',
      n_c == 1 and AR.gid(A.st['pop'][0]) != id0 and A.st['retired'][-1]['why'].startswith('נשבר בזמן אמת') and n_c2 == 0 and AR.gid(A.st['pop'][1]) == id1 and len(A.st['pop']) == AR.POP)
o2 = A.step(H.iloc[:-24 * 29 - 6], extra=EX); r = o2['overall'][0]
check('2e. a wider competition: in how many of the market\'s states the account did not lose, and one overall score beside profit and being right; the champion\'s rule is unchanged',
      {'overall', 'states'} <= set(r) and r['states']['of'] >= 3 and o2['overall'][0]['overall'] >= o2['overall'][-1]['overall'] and 'now_best' in o2 and o2['data'] and "r['hold']['t'] >= need and live_days >= LIVE_MIN_DAYS" in src('arena.py'))
check('2f. the engine reads the series once a day and hands them to the arena; the page shows the data, the kinds, the lessons and the overall table', "ADT.load(HOME)" in eng and "extra=ARX.get('extra')" in eng and all(k in src('learning.html') for k in ('arov', 'arx', 'A.lessons')))

# ---------------------------------------------------------------- 3. margin: paper from the start, real money by itself when ready
class Api:
    def positions(self, pair=None): return []
mh = tempfile.mkdtemp(); os.makedirs(f'{mh}/state'); os.makedirs(f'{mh}/secrets', exist_ok=True); clock = [1_800_000_000.]; told = []
# V0.11 (stage 0, RISK-2): the ladder of 9.9.19 below is V0.10's, with margin_safety.auto_down_only off (on by default: the ladder no longer moves to real
# money or to full size by itself; tests/test_v011_stage0.py B9 drives that)
mb = MG.MarginBot(mh, name='margin', cfg=dict(deposit_usd=100., safety=dict(auto_down_only=False)), notify=told.append, log=lambda *a: None, clock=lambda: clock[0], api_factory=lambda k, s: Api())
mb.save_keys('k', 's'); r = mb.set_stage('paper'); s0 = mb.auto_status()
check('3a. paper needs no lock: the account runs on paper at once; the list says everything between it and real money, and which of it only the user can do', r.get('ok') and mb.st['stage'] == 'paper' and not s0['ready'] and any('אישור מראש' in x for x in s0['yours']) and any('פוזיציית בדיקה' in x for x in s0['missing']), s0['missing'])
pxv = [60000.]
for i in range(24 * 16):                                                                       # 16 days of paper: the window opens and closes four times, the price falls while it is open
    clock[0] += 3600; day = i // 24; win = (day % 4) < 2; pxv[0] -= (45. if win else 0.); px = pxv[0]
    mb.set_plan(dict(px=px, window=win, core_target=0. if win else .5)); mb._paper(px)
rec = mb.paper_record()
check('3b. the paper record: days, shorts opened and closed, the result after the fee and the daily rollover, the worst fall', rec['days'] >= 14 and rec['closed'] >= 3 and rec['shorts'] >= 3 and rec['fees'] > 0 and rec['rollover'] > 0 and rec['pnl_pct'] > 0, rec)
bad_ = mb.pre_approve('כן'); ok_ = mb.pre_approve(MG.CONFIRM_MARGIN); a1 = mb.auto_live()
check('3c. the one-time consent needs the margin phrase and opens nothing; with a lock still closed (the action names, the test position) the ladder does nothing and says what is missing',
      not bad_['ok'] and ok_['ok'] and mb.st['stage'] == 'paper' and a1['action'] == 'none' and any('פוזיציית בדיקה' in x for x in a1['missing']), a1)
mb.cfg['actions'] = dict(open='openPosition', close='closePosition', positions='getPositions'); mb.st['actions_verified'] = True; mb.st['positions'] = dict(ok=True, detail='0'); mb.set_plan(dict(px=50000., window=False, lab_approved_short=True))
s1 = mb.auto_status(); a2 = mb.auto_live()
check('3d. everything ready (the consent, every lock, 14 paper days, 3 closed paper shorts, no paper loss): the ladder moves the account to real money by itself, at HALF size, and says so',
      s1['ready'] and a2 == dict(action='live', scale=.5) and mb.st['stage'] == 'live' and any('הסולם העביר' in m for m in told), (s1['missing'], a2))
mb.set_plan(dict(px=50000., window=True, core_target=0., lab_approved_short=True)); w_half = mb.wanted()[0]; clock[0] += 15 * 86400; mb.live_equity = lambda px: 101.; a3 = mb.auto_live(); w_full = mb.wanted()[0]
check('3e. half size while it proves itself; full size after 14 days in real money with the account not under what was put in', abs(w_half - .25) < 1e-9 and a3 == dict(action='full') and abs(w_full - .5) < 1e-9, (w_half, a3, w_full))
mb2 = MG.MarginBot(tempfile.mkdtemp() + '/x', name='m2', cfg=dict(deposit_usd=100.), notify=lambda t: None, log=lambda *a: None, clock=lambda: clock[0], api_factory=lambda k, s: Api()) if False else None
mh3 = tempfile.mkdtemp(); os.makedirs(f'{mh3}/state'); os.makedirs(f'{mh3}/secrets', exist_ok=True); mb3 = MG.MarginBot(mh3, name='margin', cfg=dict(deposit_usd=100.), notify=lambda t: None, log=lambda *a: None, clock=lambda: clock[0], api_factory=lambda k, s: Api())
mb3.save_keys('k', 's'); mb3.set_stage('paper'); mb3.cfg['actions'] = dict(open='o', close='c', positions='getPositions'); mb3.st['actions_verified'] = True; mb3.st['positions'] = dict(ok=True, detail='0'); mb3.set_plan(dict(px=5e4, window=False, lab_approved_short=True)); mb3.pre_approve(MG.CONFIRM_MARGIN)
a4 = mb3.auto_live(); mb3.pre_approve(''); 
check('3f. learning from paper is a condition, not a courtesy: with every lock open and the consent given but no paper record yet, nothing goes to real money; the consent can be taken back', a4['action'] == 'none' and mb3.st['stage'] == 'paper' and any('נייר' in x for x in a4['missing']) and not mb3.st['auto'].get('approved'))
L = LP.Loop(tempfile.mkdtemp() + '/s') if False else None
hh = tempfile.mkdtemp(); os.makedirs(f'{hh}/state'); L = LP.Loop(hh); e1 = L.set_envelope(True, 100, 50, 5, 20, ['margin'], LP.ENV_CONFIRM); ma = eng.split('def margin_auto():')[1].split('def margin_prepare')[0]
check('3g. margin can be put inside the envelope; the engine calls the automatic move only at level 2 with margin allowed, puts a reading account on paper, and writes every answer in the loop\'s decisions',
      e1['ok'] and e1['envelope']['allowed'] == ['margin'] and "LOOP.level()>=2 and 'margin' in" in ma and "mb_.set_stage('paper')" in ma and "LOOP.st['decisions'].append" in ma and 'e_mg' in src('loop.html') and 'mg_auto_b' in src('live.html') and "a=='pre_approve'" in eng)
check('3h. the paper short keeps running beside the real one, so the two can be compared', "self.st['stage'] in ('paper', 'live') and px and self.st.get('paper')" in src('margin.py'))

# ---------------------------------------------------------------- 4. the earlier versions on a slow computer
blk = eng.split("old_now=pace_due('old',bar) or 'v5_trips' not in pr")[1].split("tk('V6')")[0]
check('4. V5 and V6 (copies of each other by the diversity measure) are paced like the control accounts on a slow computer, always run on the first bar of a day (V7 needs their trips), and are marked to the price in between; V7 itself is never paced',
      # V0.11 (S0-18, engine_safety.pace_skip_pxd): marked to the price only after a run of this process succeeded (as V4), from PXD; off = V0.10's expressions
      "if not old_now and ('v5' in PXD or not ES('pace_skip_pxd',True)): raise PaceSkip()" in blk and "if not old_now and ('v6' in PXD or not ES('pace_skip_pxd',True)): raise PaceSkip()" in blk
      and "except PaceSkip: V5v=PXD['v5']['c5']+PXD['v5']['b5']*px if ES('pace_skip_pxd',True) and 'v5' in PXD else c5+b5_*px" in blk
      and "except PaceSkip: V6v=PXD['v6']['c6']+PXD['v6']['b6']*px if ES('pace_skip_pxd',True) and 'v6' in PXD else c6+b6_*px" in blk
      and "PXD['v5']=dict(c5=c5,b5=b5_)" in blk and "PXD['v6']=dict(c6=c6,b6=b6_)" in blk and 'PaceSkip' not in eng.split("tk('V6')")[1].split("tk('V7')")[0])
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('5. the switch is in config.example.json, on, and explained', cx['engine_safety'].get('margin_paper_auto') is True and all(k in cx.get('_doc_9.9.19', {}) for k in ('engine_safety.margin_paper_auto', 'margin_auto_live', 'arena_data', 'arena_compose')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
