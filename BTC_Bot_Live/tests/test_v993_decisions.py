"""9.9.3 batch C3 (engine), stage 2: the decision record (state/decisions/YYYY-MM.jsonl, append only, hash chain), the cycle id in
every plan and in the record with what each account was told, the stage times and failures; atomic and fsync'ed JSON writes for
run.json, the baselines, harvest_params.json and verify.json (audit I4)."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import check, make_home, import_engine, done, PKG
sys.path.insert(0, os.path.join(PKG, 'app'))
import decisions as DCL, atomicio as AIO

# ---- 1. the chain
h = make_home(); T = [1_800_000_000.]
L = DCL.DecisionLog(h, clock=lambda: T[0])
for i in range(5): L.append(dict(cycle_id=f'c{i}', stages={'prep': i}, plans={'main': dict(core_target=.5)})); T[0] += 300
v = DCL.verify(h); check('1 five records, the chain verifies', v['ok'] and v['n'] == 5, v)
L2 = DCL.DecisionLog(h, clock=lambda: T[0]); L2.append(dict(cycle_id='after_restart')); v = DCL.verify(h)
check('1 after a restart the chain goes on from the last line on disk', v['ok'] and v['n'] == 6, v)
T[0] += 40 * 86400; L2.append(dict(cycle_id='next_month')); v = DCL.verify(h)
check('1 a new month starts a new file and the chain crosses it', v['ok'] and v['n'] == 7 and len(L2.files()) == 2, (v, L2.files()))
p = os.path.join(h, 'state', 'decisions', L2.files()[0]); lines = open(p, encoding='utf-8').read().splitlines()
bad = lines[:]; r = json.loads(bad[2]); r['plans']['main']['core_target'] = 1.0; bad[2] = json.dumps(r, ensure_ascii=False)
open(p, 'w', encoding='utf-8').write('\n'.join(bad) + '\n'); v = DCL.verify(h)
check('1 a line changed afterwards is found (its line number)', not v['ok'] and v['bad'].endswith(':3') and 'שונתה' in v['why'], v)
open(p, 'w', encoding='utf-8').write('\n'.join(lines[:2] + lines[3:]) + '\n'); v = DCL.verify(h)
check('1 a line removed is found (the chain breaks)', not v['ok'] and 'נקטעה' in v['why'], v)

# ---- 2. atomic writes (audit I4)
p = os.path.join(h, 'state', 'run.json'); AIO.write_json(p, dict(start='2026-01-01'))
real = os.replace
def boom(a, b): raise OSError('power cut')
os.replace = boom
try: AIO.write_json(p, dict(start='CHANGED'))
except OSError: pass
os.replace = real
check('2 a write cut before the replace leaves the old file whole (9.9.1 wrote run.json in place)', json.load(open(p)) == dict(start='2026-01-01'))
import inspect
src = inspect.getsource(AIO.write_bytes); check('2 the content is flushed and fsync\'ed before the replace', src.index('os.fsync(f.fileno())') < src.index('os.replace(tmp, path)'))
es = open(os.path.join(PKG, 'app', 'engine.py'), encoding='utf-8').read()
check('2 run.json, the baselines, harvest_params.json and verify.json go through the atomic writer', es.count('wjson(RUN,run)') == 6 and all(f'wjson({x},' in es for x in ('BF3', 'BF4', 'BF5', 'BF6', 'BF7', 'bf', 'HVP')) and "wjson(f'{HOME}/state/verify.json',r)" in es
      and "json.dump(run,open(RUN" not in es and '_AIO.write_json(p, res)' in open(os.path.join(PKG, 'app', 'verify.py'), encoding='utf-8').read())

# ---- 3. the engine's record of a bar: cycle id, plans, stage times, failures
E = import_engine(make_home())
class B:
    def __init__(s, n, mode): s.name = n; s.st = {'mode': mode, 'stage': mode}; s.plan = None
    def set_plan(s, p): s.plan = p
bar = int(time.time()) // 300 * 300 - 300; E.cycle_start(bar); cid = E.CYC['id']
E.ACCTS.clear(); E.MARG.clear(); a = B('main', 'shadow'); E.ACCTS['main'] = a; E.LVB = a; mg = B('mg', 'paper'); E.MARG['mg'] = mg
dq = dict(ok=True, blocked=[]); sp = dict(down4h=False, active=False, t=None)
a.set_plan(dict(t='x', px=70000., cycle_id=cid, dq=dq, surprise=sp, twin=dict(core_target=.6, v7_target=.5, ai=True, decision_day='2026-11-18', bid=dict(state=1, level=69000., notional=300.), gate=dict(unknown=False))))
mg.set_plan(dict(t='x', px=70000., window=False, core_target=.5, cycle_id=cid, dq=dq))
E.CYC['dq'] = dq; E.CYC['surprise'] = sp; E.tk('prep'); E.money_path_done(bar, True); E.stage_fail('V3', 'Traceback\nRuntimeError: boom'); E.cycle_end('partial')
rec = DCL.DecisionLog(E.HOME).read(5)[-1]
check('3 one record per bar with its cycle id, status, stage times, money-path time and the failed part', rec['cycle_id'] == cid and rec['status'] == 'partial' and 'prep' in rec['stages'] and rec['money_s'] is not None and 'V3' in rec['fails'], rec)
check('3 V7\'s target and the AI\'s (it had authority) are in the record', rec['v7_target'] == .5 and rec['ai_target'] == .6, (rec['v7_target'], rec['ai_target']))
check('3 what each account was told (spot and margin), by the same cycle id', rec['plans']['main']['bid']['level'] == 69000. and rec['plans']['main']['cycle_id'] == cid and rec['plans']['mg']['short_window'] is False and rec['dq'] == dq, rec['plans'])
E.cycle_start(bar + 300); a.set_plan(dict(t='y', cycle_id='old')); E.cycle_end('ok'); rec2 = DCL.DecisionLog(E.HOME).read(5)[-1]
check('3 a plan from another cycle (an account whose plan failed) is not listed as this bar\'s', 'main' not in rec2['plans'], rec2['plans'])
check('3 the chain of the engine\'s record verifies', DCL.verify(E.HOME)['ok'])
E.conf.setdefault('engine_safety', {})['decision_log'] = False; n0 = len(DCL.DecisionLog(E.HOME).read(50)); E.cycle_start(bar + 600); E.cycle_end('ok')
check('3 engine_safety.decision_log off: nothing is written', len(DCL.DecisionLog(E.HOME).read(50)) == n0)
# batch C5: live_plan adds each account's own Risk Authority decision to the shared extra (ex_of), so the margin plan reads ex_of(n_)
check('3 live_plan passes cycle_id, dq and surprise to every spot and margin plan', es.count('**(extra or {})') == 2 and '**(ex_of(n_) or {})' in es and 'live_plan_one(bot,m,pr,I_,F,px,bar,labt,extra=ex_of(n_))' in es
      and 'live_plan(m,pr,I_,F_,px,bar,extra=extra_,risk=' in es)
done()
