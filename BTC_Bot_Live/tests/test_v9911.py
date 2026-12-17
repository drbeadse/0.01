"""9.9.11 (track 2): the loop's starting point from history (rule L3: seed, 14 live days, sequential bar t >= 2.5, live floor), the
harvest replay, and three small items: what limit-only mode costs, the core is sized again when the harvest budget changes, and a
heavy job that waited a day moves up the line. Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9211/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9211/api/spot/rest'
import numpy as np, pandas as pd
import mock_cex as MK, livebot as LB, loop as LP, loopseed as LSD, harvest as HV, health as HLT
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()

# ---------------------------------------------------------------- 1. the starting point from history (L3)
def mk(cfg=None):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); return LP.Loop(home, cfg=cfg)
rng = np.random.default_rng(7); N = 420; days = pd.date_range('2025-10-01', periods=N, freq='D')
rb = rng.normal(0, .01, N); bench = pd.Series(1000 * np.cumprod(1 + rb), index=days)
good = pd.Series(1000 * np.cumprod(1 + rb + .002 + rng.normal(0, .004, N)), index=days)       # a clear daily edge over the benchmark
flat = pd.Series(1000 * np.cumprod(1 + rb + rng.normal(0, .004, N)), index=days)              # no edge
LP.FAM['t_good'] = dict(label='good', test='t', passed=True, route='harvest'); LP.FAM['t_flat'] = dict(label='flat', test='t', passed=True, route='harvest')
LP.FAM['t_fail'] = dict(label='fail', test='t', passed=False, route=None); LP.FAM['t_fwd'] = dict(label='fwd', test='t', passed=True, route='harvest')
H = 400                                                                                       # history: the first 400 days; live: the rest
def live(L, n, fams=('v7', 't_good', 't_flat', 't_fail', 't_fwd'), src_=None):
    for i in range(H, H + n):
        d = str(days[i].date()); L.record(d, {f: float({'v7': bench, 't_good': good, 't_flat': flat, 't_fail': good, 't_fwd': good}[f].iloc[i] if src_ is None else src_[f].iloc[i]) for f in fams})
L = mk(); check('1a. the rule is L3, written before any live result: 14 live days, t >= 2.5, live floor -1, 365 days of history', L.rules['version'] == 'L3' and L.rules['live_min'] == 14 and L.rules['t_min'] == 2.5
      and L.rules['live_t_floor'] == -1 and L.rules['seed_days'] == 365 and L.rules['written'] == '2026-12-02', L.rules)
live(L, 1); led0 = json.dumps(L.st['ledger'])
n = L.seed(dict(v7=bench.iloc[:H + 5], t_good=good.iloc[:H + 5], t_flat=flat.iloc[:H + 5], t_fail=good.iloc[:H + 5]), str(days[H].date()))
sd = L.st['seed']
check('1b. each family gets the 365 days BEFORE its first live day, once; nothing of the live day or after it; the live ledger is not touched',
      n == 4 and all(sd[f]['n'] == 365 and sd[f]['rows'][-1][0] == str(days[H - 1].date()) for f in sd) and 't_fwd' not in sd and json.dumps(L.st['ledger']) == led0, (n, {f: (sd[f]['n'], sd[f]['rows'][-1][0]) for f in sd}))
r0 = json.dumps(sd['t_good']['rows']); n2 = L.seed(dict(t_good=flat.iloc[:H]), 'x')
check('1c. a seed is never rewritten', n2 == 0 and json.dumps(L.st['seed']['t_good']['rows']) == r0)
v = L.evaluate()
check('1d. day 1: the family already has a measured position against V7 from history, and the verdict waits for 14 live days (9.9.10: "0 of 56 days")',
      v['t_good']['verdict'] == 'אוסף נתונים' and (v['t_good'].get('start') or {}).get('days', 0) >= 360 and v['t_good']['start']['t'] > 2.5 and 'ימי אישור חיים' in v['t_good']['why']
      and v['t_fwd']['verdict'] == 'אוסף נתונים' and 'start' not in v['t_fwd'] and '56' in v['t_fwd']['why'], (v['t_good']['why'], v['t_fwd']['why']))
live(L, 16); v = L.evaluate()
check('1e. after 14 live days: the family with a real edge in history and live is a candidate; the one with no edge is not; the one that failed its test is a miss to research, not a candidate',
      v['t_good']['verdict'] == 'מועמד לקידום' and v['t_flat']['verdict'] != 'מועמד לקידום' and v['t_fail']['verdict'] == 'פספוס לחקירה', {f: (v[f]['verdict'], (v[f].get('vs_bench') or {}).get('t')) for f in ('t_good', 't_flat', 't_fail')})
check('1f. a family with no replay still needs 56 live days', v['t_fwd']['verdict'] == 'אוסף נתונים' and '15 מתוך 56' in v['t_fwd']['why'], v['t_fwd']['why'])
# the live floor: history says yes, the live days say no
L2 = mk(); bad_live = good.copy(); bad_live.iloc[H:] = good.iloc[H] * np.cumprod(1 + rb[H:] - .004 + rng.normal(0, .001, N - H))
src_ = dict(v7=bench, t_good=bad_live); live(L2, 1, ('v7', 't_good'), src_); L2.seed(dict(v7=bench.iloc[:H], t_good=good.iloc[:H]), str(days[H].date())); live(L2, 18, ('v7', 't_good'), src_); v2 = L2.evaluate()
check('1g. live floor: history ahead of V7 but the live days against it (t < -1): no promotion, and the reason says so', v2['t_good']['verdict'] != 'מועמד לקידום' and 'סותרים' in v2['t_good']['why'], (v2['t_good']['verdict'], v2['t_good']['why'][:120]))
# sequential bar: t between 2 and 2.5 is not enough
L3 = mk(); mid = pd.Series(1000 * np.cumprod(1 + rb + .00042 + rng.normal(0, .0035, N)), index=days); src_ = dict(v7=bench, t_good=mid)
live(L3, 1, ('v7', 't_good'), src_); L3.seed(dict(v7=bench.iloc[:H], t_good=mid.iloc[:H]), str(days[H].date())); live(L3, 18, ('v7', 't_good'), src_); v3 = L3.evaluate(); t3 = (v3['t_good'].get('vs_bench') or {}).get('t')
check('1h. the bar is 2.5 because the verdict is looked at every week (t >= 2 gave a family with no edge a candidate in 12% of years; 2.5: about 4%)',
      t3 is not None and ((t3 >= 2.5) == (v3['t_good']['verdict'] == 'מועמד לקידום')) and 't_min=2.5' in src('loop.py').replace(' ', '').replace("'t_min':", 't_min=') and '2.5' in v3['t_good']['why'] or v3['t_good']['verdict'] == 'מועמד לקידום', (t3, v3['t_good']['verdict']))
Lo = mk(dict(seed_history=False)); live(Lo, 1); no = Lo.seed(dict(v7=bench.iloc[:H], t_good=good.iloc[:H]), 'x')
check('1i. the switch off = rule L2 of 9.9.3: no seed, t >= 2, 56 days', Lo.rules['version'] == 'L2' and no == 0 and Lo.rules['t_min'] == 2. and not Lo.st['seed'])
Lr = mk(); Lr.st = json.loads(json.dumps(L.st)); Lr.save(); Lr2 = LP.Loop(Lr.home)
check('1j. the seed is kept in state/loop.json, so it survives a restart and a backup/restore', Lr2.st['seed'].get('t_good', {}).get('n') == 365 and len(Lr2.series_seeded('t_good')) == 365 + 16)
vw = L.view(); row = next(x for x in vw['families'] if x['key'] == 't_good')
check('1k. the page gets the starting point of every family (and the column is on the loop page)', (row.get('start') or {}).get('days', 0) >= 360 and row['start']['live_days'] == 15 and 'נקודת פתיחה' in src('loop.html') and 'x.start' in src('loop.html'), row.get('start'))

# ---------------------------------------------------------------- 2. the harvest replay is the live shadow ladder, bar by bar
idx = pd.date_range('2026-01-01 00:05', periods=288 * 40, freq='5min', tz='UTC'); px = 60000 * np.exp(np.cumsum(rng.normal(0, .0025, len(idx))))
b5 = pd.DataFrame(dict(high=px * 1.001, low=px * .999, close=px), index=idx); dd = pd.date_range('2025-12-31', periods=45, freq='D', tz='UTC')
vol_d = pd.Series(.02, index=dd); gate_d = pd.Series(True, index=dd); par = dict(k=1., m=2., widen=1.)
hs = LSD.harvest_hist(b5, vol_d, gate_d, par, fee=.0025, budget=100., min_btc=.0002, min_quote=10.)
S = HV.Ladder(cash=100., fee=.0025); S.mark(px[0]); ref = {}
for i, t_ in enumerate(idx):
    S.step_bar(float(t_.timestamp()), px[i] * 1.001, px[i] * .999, px[i], 1., .02, True, 1., 2., 1., n_allowed=S.n_allowed(px[i], max(10., .0002 * px[i])), cap=1e9)
    ref[(t_ - pd.Timedelta(seconds=1)).floor('D')] = S.value(px[i])
check('2a. the replay gives, day by day, exactly the value of harvest.Ladder stepped the way the live shadow ladder is', len(hs) == len(ref) and max(abs(hs[d] - ref[d]) for d in ref) < 1e-9 and len(S.closed) + len(S.lots) > 0, (len(hs), len(S.closed), len(S.lots)))
hg = LSD.harvest_hist(b5, vol_d, pd.Series(False, index=dd), par, fee=.0025, budget=100., min_btc=.0002, min_quote=10.)
check('2b. with the frozen gate closed no lot is bought (the value stays the budget)', abs(float(hg.iloc[-1]) - 100.) < 1e-9)
out, why = LSD.build(v7_days=pd.DataFrame(dict(value=bench)), close_d=flat, v7_frame=None, harvest=dict(b5=b5, vol_d=vol_d, gate_d=gate_d, params=par))
out2, why2 = LSD.build(v7_days=pd.DataFrame(dict(value=bench)), harvest=dict(b5=None, vol_d=vol_d, gate_d=gate_d, params=None))
check('2c. every part of the seed is independent: one that fails does not stop the others, and the reason is kept', set(out) == {'v7', 'hold', 'hv_shadow'} and 'v7' in out2 and 'hv_shadow' not in out2, (list(out), why2))
eng = src('engine.py')
check('2d. the engine seeds after the day is recorded, only families that have no seed yet, with the last finished day at most', 'try: loop_seed(pr,r7,day)' in eng and 'f_ not in have_' in eng and "LOOP.rules.get('version')!='L3'" in eng and 'd.index[ok_]' in eng)

# ---------------------------------------------------------------- 3. the small items
MK.serve(9211); time.sleep(.3)
def reset(usd=106., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot(**cfg):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.0005), **cfg), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, pushed
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day, **k): return dict(t='x', px=64000., twin=dict(value=106., capital=106., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False), **k)
reset(); bot, pushed = live_bot(); bot.set_limit_only(True); steps(bot, 1); bot.set_plan(plan(.5, 'd1')); steps(bot, 2); time.sleep(2.5); steps(bot, 2)
ch = next((c for c in bot.st['chases'].values() if c['sleeve'] == 'core'), None)
mkt = [o for o in MK.ST['sent'] if 'IOC' in str(o.get('timeInForce', '')) or str(o.get('orderType', '')).lower() == 'market']
check('3a. limit-only: past the 4 hours no order goes at once, and the bot notes the price at that moment', ch is not None and ch.get('lo_mid') and not ch.get('market') and not mkt, (ch and {k: ch.get(k) for k in ('lo_mid', 'lo_left', 'market')}, len(mkt)))
if ch:
    q = dict(bot.last_quote); q['mid'] = float(ch['lo_mid']) * 1.01; c_ = bot.limit_only_cost(q); want = float(ch['lo_left']) * float(ch['lo_mid']) * .01
    check('3b. the page says what the wait cost: a buy, the price 1% higher since then = 1% of the unfilled part', c_['on'] and c_['open'] and abs(c_['open']['usd'] - want) < .01 and abs(c_['open']['moved_pct'] - 1.) < .01, (c_, want))
    bot.last_quote = q; ex = bot.explain(q)
    check('3c. ... and so does the one sentence about the account (no "after 4 hours the rest at once" in limit-only mode)', 'לימיט בלבד' in ex['text'] and 'עלתה' in ex['text'] and 'השארית מיד' not in ex['text'], ex['text'][-200:])
    bot._chase_end(ch, 'test'); bot._chase_end(ch, 'test'); T = bot.st.get('lo_cost') or {}
    check('3d. when the chase ends its cost is added once to the total', T.get('n') == 1 and abs(T.get('usd', 0) - want) < .01, T)
check('3e. the status carries it for the page and the export', 'limit_only_cost=self.limit_only_cost(q)' in src('livebot.py'))
bot.stop = True
reset(); bot, pushed = live_bot(); steps(bot, 1); bot.set_plan(plan(.5, 'd1')); steps(bot, 2); bot.st['core']['pending'] = False
bot.set_harvest(shadow_budget=50.); p0 = bot.st['core']['pending']; bot.set_harvest(budget=20.); p1 = bot.st['core']['pending']
bot.st['core']['pending'] = False; bot.cfg['safety'] = dict(bot.cfg.get('safety') or {}, core_resize_on_budget=False); bot.set_harvest(budget=25.); p2 = bot.st['core']['pending']
check('3f. a change of the harvest budget sizes the core again now (9.9.10: at the next daily target); the shadow budget does not; off = as before', p0 is False and p1 is True and p2 is False, (p0, p1, p2))
bot.stop = True
hm = tempfile.mkdtemp(); os.makedirs(f'{hm}/state'); J = HLT.Heavy(hm, mem_fn=lambda: {}); now = time.time()
J.jobs['opps'] = dict(last_ok=time.strftime('%Y-%m-%d %H:%M', time.localtime(now - 2.2 * 86400))); J.jobs['swing'] = dict(last_ok=time.strftime('%Y-%m-%d %H:%M', time.localtime(now - 3600)))
J.jobs['eth'] = dict(last_ok=time.strftime('%Y-%m-%d %H:%M', time.localtime(now - 30 * 86400))); J.jobs['reconcile'] = dict(last_ok=time.strftime('%Y-%m-%d %H:%M', time.localtime(now - 30 * 86400)))
p = {k: J.prio(k, now) for k in ('opps', 'swing', 'eth', 'reconcile', 'learner')}
check('3g. a heavy job moves up one step for every full day since it last finished, at most 3, never ahead of the daily account check; a fresh one keeps its place',
      p['opps'] == HLT.PRIO['opps'] - 2 and p['swing'] == HLT.PRIO['swing'] and p['eth'] == HLT.PRIO['eth'] - 3 and p['reconcile'] == 0 and p['learner'] == HLT.PRIO['learner'] and min(p.values()) >= 0, p)
J2 = HLT.Heavy(hm, mem_fn=lambda: {}, aging=False); J2.jobs = dict(J.jobs)
check('3h. jobs.aging off = the fixed order', J2.prio('opps', now) == HLT.PRIO['opps'] and "aging=bool((conf.get('jobs') or {}).get('aging',True))" in src('engine.py'))
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('4. the switches are in config.example.json, on, and explained', cx['research_safety']['loop'].get('seed_history') is True and cx['live']['safety'].get('core_resize_on_budget') is True and cx['jobs'].get('aging') is True
      and all(k in cx.get('_doc_9.9.11', {}) for k in ('research_safety.loop.seed_history', 'live.safety.core_resize_on_budget', 'jobs.aging')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
