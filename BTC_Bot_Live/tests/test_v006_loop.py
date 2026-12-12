"""V0.06 packages 2 and 4 (a light loop, honest judging): the paper accounts once per daily preparation, the freezes, the stall guard,
the heartbeat and the service line, the loop's rules L4 (fixed evaluation dates, an anytime-valid test, futility, a ramp, pruning) and
the authority's ramp cap."""
import os, sys, json, time
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done
import loop as LP, seqtest as SQ, authority as AUT

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: SENT.append(a[0] if a else ''); SENT = []
src = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()

# ---- 1. the paper accounts once per preparation
E.PACE['day'] = {}
r1 = [E.pace_due('paper', 1000, day=1), E.pace_due('paper', 1300, day=1), E.pace_due('paper', 1600, day=1), E.pace_due('paper', 1900, day=2)]
check('1a. a paper account runs on the first bar after a preparation, is marked to the price on the bars after it, and runs again after the next', r1 == [True, False, False, True], r1)
E.conf.setdefault('engine_safety', {})['paper_daily'] = False
check('1b. switch engine_safety.paper_daily off: the pace of V0.05 (every bar on a fast computer)', E.pace_due('paper', 2200, day=2) is True)
E.conf['engine_safety']['paper_daily'] = True
check('1c. D, V3 and V4 skip to the marked value (their holdings x the price); V5, V6, the controls and V8 by the same preparation count; V7 itself every bar',
      "if not paper_now and 'd' in PXD: raise PaceSkip()" in src and "if not paper_now and 'v3' in PXD: raise PaceSkip()" in src and "if not paper_now and 'v4' in PXD: raise PaceSkip()" in src
      and "old_now=pace_due('old',bar,day=pday_)" in src and "ctrl_now=pace_due('ctrl',bar,day=pday_)" in src and "r7=decide_v7(m,pr,run['v7_start'],I_,Fb)" in src)
check('1d. the data time and the phase still move every bar (they were set inside V3\'s block)', "set_(data_until=str(m.index[-1])[:16],closed=closed,open_lots=openl,phase='פעיל'," in src.split("except PaceSkip:\n                # V0.06: the hours between")[1][:900])

# ---- 2. the freezes
fz = E.frozen_view()
check('2a. arena, multi, the futures test, the ideas, the scenario engine per bar, analog and the live margin stage are frozen by default, each with its reason',
      {x['key'] for x in fz['items'] if x['frozen']} == {'arena', 'multi', 'futx', 'ideas', 'scen_bar', 'analog', 'margin_live'} and all(x['why'] for x in fz['items']))
E.ARX['busy'] = False; E.BHX['h'] = pd.DataFrame(dict(close=np.ones(24 * 500))); called = []
E.arena = lambda: called.append(1)
E.arena_job(); check('2b. the frozen arena does not run', not called)
E.conf['freeze'] = dict(arena=False)
check('2c. config.json freeze.arena false brings it back', E.FRZ('arena') is False and E.FRZ('multi') is True)
import margin as MGM
check('2d. the live margin stage is refused while frozen (also the ladder\'s own move)', MGM.FROZEN_LIVE is True and 'FROZEN_LIVE' in open(os.path.join(APP, 'margin.py'), encoding='utf-8').read())

# ---- 3. the stall guard, the heartbeat, the service line
check('3a. a preparation stuck 45 minutes is a stall; the guard sends Telegram (directly, waiting up to 8 s) and writes state/stall.jsonl before it exits',
      "str(ph or '').startswith('מכין') and time.time()-PHT['t']>2700" in src and 't_.join(8)' in src and 'stall.jsonl' in src and "stall_exit('לא עובד נר חדש" in src)
check('3b. the hourly backup runs in its own job slot (it held the heartbeat thread)', "JOBS.thread('auto_backup',auto_backup_job" in src)
calls = []
import urllib.request as UR
E.urllib.request.urlopen = lambda *a, **k: calls.append(a[0].full_url) or type('R', (), dict(read=lambda s, n=None: b'OK'))()
E.conf['ops'] = dict(heartbeat_url='https://hc-ping.example/abc'); E.HBP['t'] = 0
E.S['decision_time'] = (pd.Timestamp.now(tz='UTC') - pd.Timedelta(minutes=30)).isoformat()[:19]; E.ops_ping(); time.sleep(.3)
c0 = len(calls); E.S['decision_time'] = pd.Timestamp.now(tz='UTC').isoformat()[:19]; E.ops_ping(); time.sleep(.3)
check('3c. the external heartbeat: a ping only while the decision is fresh (a 30-minute-old decision sends nothing), never more than every 5 minutes',
      c0 == 0 and calls == ['https://hc-ping.example/abc'] and (E.ops_ping() is None and len(calls) == 1), calls)
d_ = '2026-12-10'; os.makedirs(f'{home}/state/decisions', exist_ok=True)
with open(f'{home}/state/decisions/2026-12.jsonl', 'w') as f:
    for i in range(288):
        hh, mm = divmod(i * 5, 60)
        if i % 10 == 0: continue
        f.write(json.dumps(dict(cycle_id=f'20261210T{hh:02d}{mm:02d}Z-abc', bar=f'{d_}T{hh:02d}:{mm:02d}:00Z', status='ok', money_ok=True, money_s=2. + (i % 7), stages=dict(D=.01, V3=.01))) + '\n')
s_ = E.slo_daily(force_day=d_)
check('3d. the daily service line: bars, money-path p50/p95, bars with no decision, restarts, memory', s_ and s_['bars'] == 259 and s_['no_decision'] == 29 and s_['money_p50_s'] and s_['money_p95_s'] >= s_['money_p50_s'], s_)
check('3e. it is on the control page with the frozen parts', "fetch('/api/slo'" in open(os.path.join(APP, 'control.html'), encoding='utf-8').read() and "('/api/slo',slo_view)" in src)

# ---- 4. the loop's rules L4
x0 = [float(v) for v in np.random.default_rng(1).normal(0, .01, 400)]
j0 = SQ.judge(x0); x1 = [v + .004 for v in x0]; j1 = SQ.judge(x1); xb = [v - .003 for v in x0]; jb = SQ.judge(xb)
check('4a. the anytime-valid test: no excess does not pass; a large excess passes; a clearly worse family is futile', not j0['passed'] and j1['passed'] and jb['futile'] and not j1['futile'], (j0, j1, jb))
rng = np.random.default_rng(7); passed = 0
for k in range(200):
    x = []; hit = False
    for dd in range(300):
        x.append(float(rng.normal(0, .01)))
        if dd >= 27 and dd % 7 == 0 and SQ.judge(x)['passed']: hit = True; break
    passed += hit
check('4b. read every week for 300 days with no edge, it passes in at most 5% of the runs (a t test read that way passes far more often)', passed / 200 <= .05, passed)
L = LP.Loop(home + '/l4', cfg=dict(rules_l4=True)); os.makedirs(home + '/l4', exist_ok=True)
due, nxt = L.eval_due('2027-01-20')
check('4c. the evaluation dates are fixed: every 28 days from 2027-01-10 (the forward vault\'s first)', due == '2027-01-10' and nxt == '2027-02-07' and L.eval_due('2026-12-20')[0] is None)
idx = pd.date_range('2026-11-01', periods=120, freq='D')
v7 = pd.Series(np.cumprod(1 + rng.normal(0, .01, 120)), index=idx) * 100
L.st['ledger'] = {'v7': [[str(d.date()), float(x)] for d, x in v7.items()],
                  'planner': [[str(d.date()), float(x)] for d, x in (v7 * np.cumprod(1 + np.full(120, .006))).items()],
                  'mom_w': [[str(d.date()), float(x)] for d, x in v7.items()]}
out = {'planner': dict(verdict='מועמד לקידום', why='L3'), 'mom_w': dict(verdict='פועל כרגיל', why='L3')}
L._l4(out, '2027-01-05')
check('4d. between the evaluation dates an L3 candidate is only provisional: it moves nothing', out['planner']['verdict'] == 'מועמד זמני', out['planner'])
check('4e. a family without a reason to be judged daily is archived (kept and recorded)', out['mom_w']['verdict'] == 'ארכיון', out['mom_w'])
out = {'planner': dict(verdict='מועמד לקידום', why='L3')}; L._l4(out, '2027-01-10')
check('4f. on the evaluation date, with the live test passed: a candidate at the first step of the ramp (10% of the way)', out['planner']['verdict'] == 'מועמד לקידום' and out['planner']['l4']['ramp'] == .10, out['planner'])
out = {'planner': dict(verdict='מועמד לקידום', why='L3')}; L._l4(out, '2027-01-15')
check('4g. between the dates it keeps its step', out['planner']['verdict'] == 'מועמד לקידום' and L.st['l4']['fam']['planner']['ramp'] == .10)
out = {'planner': dict(verdict='מועמד לקידום', why='L3')}; L._l4(out, '2027-02-07')
check('4h. the next date, still passing: the next step (25%)', L.st['l4']['fam']['planner']['ramp'] == .25, L.st['l4']['fam']['planner'])
check('4i. the engine runs L4 by default (loop.rules), the active families are 5-10 with a reason each', E.LOOP.cfg.get('rules_l4') is True and 5 <= len(LP.RULES_L4['active']) <= 10 and all(f in LP.RULES_L4['why_active'] for f in LP.RULES_L4['active']))

# ---- 5. the authority follows the ramp
class LS:
    cfg = dict(rules_l4=True); st = dict(verdicts={'planner': dict(l4=dict(ramp=.10))})
    def champion(self): return None
A = AUT.Authority(LS()); A.A.update(on=True, frozen=False, champion=dict(f='planner', step=3, since='2027-01-01'))
r_ = A.champion_target(.5, lambda f: 1.)
check('5. the core follows a champion only as far as its ramp: 10% of the way, not the 100% of its third weekly step', r_ and abs(r_['share'] - .10) < 1e-9 and abs(r_['target'] - .55) < 1e-9, r_)
done()
