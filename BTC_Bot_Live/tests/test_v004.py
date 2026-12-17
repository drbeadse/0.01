"""V0.04: real levers for prediction, decisions and learning, and profit (no new rule for the price's direction: every one tried failed).
  1. a starting point from history for V8 and the V7 control accounts (the same frozen code): their verdict at 14 live days, not 56;
     the loop's L3 rule is unchanged (14 live days that do not contradict the history, t >= 2.5 against V7);
  2. the prediction area counts the parts the board's own forward record shows to beat their base rate (not only the 28-frame learner);
  3. a post-only refusal of a resting order is the price moving: counted, no message, sent again by the chase;
  4. how far each family and each part is from its verdict, and a weekly report."""
import os, sys, json, time, tempfile
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done
import consensus as CNS, loop as LP, authority as AUT

# ---- 1. the starting point of V8 and the V7 controls
home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: SENT.append(a[0] if a else ''); SENT = []
check('1a. V8 and the V7 control accounts can be seeded (switch engine_safety.seed_v7_family, default on); the others that depend on a model or on live results cannot',
      set(E.SEEDABLE_V7) == {'v7v', 'v7n', 'v7s', 'v6c', 'v7ns', 'v7q', 'v7z'} and not ({'planner', 'ai', 'ai_local', 'alloc', 'one'} & set(E.SEEDABLE + E.SEEDABLE_V7)) and E.ES('seed_v7_family'))
src = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('1b. their history is the same frozen call the live account makes, from 2016, without pinning (as the history page)',
      "decide_v7vt(m_,pr_,'2016-01-01',I_,F_,hist=True) if f_=='v7v' else decide_v7(m_,pr_,'2016-01-01',I_,F_,hist=True,**CTRL[f_][1])" in src and "hist_[f_]=s_[s_.index.isin(d.index[ok_])].iloc[-380:]" in src
      and "(f_ in SEEDABLE_V7 and ES('seed_v7_family'))" in src)
hl = tempfile.mkdtemp(); os.makedirs(os.path.join(hl, 'state')); L = LP.Loop(hl, log=lambda *a: None, notify=lambda t: None)
L.rules = dict(LP.RULES_L3) if hasattr(LP, 'RULES_L3') else L.rules
days = pd.date_range('2025-11-01', periods=400, freq='D', tz='UTC'); rng = np.random.default_rng(1)
v7 = pd.Series(1000 * np.exp(np.cumsum(rng.normal(0, .02, 400))), index=days); v8 = v7 * np.exp(np.cumsum(np.full(400, .004)))       # V8 ahead of V7 every day
live0 = 380
for i in range(live0, 400):
    d = str(days[i].date())
    L.record(d, dict(v7=float(v7.iloc[i]), v7v=float(v8.iloc[i])))
seeded = L.seed(dict(v7=v7.iloc[:live0], v7v=v8.iloc[:live0]), str(days[live0].date()))
check('1c. the loop takes the starting points (never rewrites one)', seeded == 2 and L.seed(dict(v7v=v8.iloc[:live0]), 'x') == 0)
vv = L.evaluate(None, None, None, str(days[-1].date())) if 'evaluate' in dir(L) else {}
v = (vv or L.st.get('verdicts') or {}).get('v7v') or {}
check('1d. with its starting point V8 is judged once it has 14 live days (here 19 daily returns), not 56; it failed its registered test (R1), so even far ahead of V7 it is a "miss to research", never a candidate',
      v.get('verdict') == 'פספוס לחקירה' and (v.get('start') or {}).get('live_days') == 19 and v.get('passed_test') is False, (v.get('verdict'), (v.get('start') or {}).get('live_days')))
calls = []; A = AUT.Authority(L, notify=lambda t: None, log=lambda *a: None); A.A.update(on=True)
A._connect(dict(v7v=dict(verdict='מועמד לקידום')), '2026-12-14', dict(core_mode=lambda m: (calls.append(m), dict(ok=True))[1]), False, True)
check('1e. V8 a candidate: the authority moves the real core to the conservative mode (its own route, as in V0.02)', calls == ['conservative'], calls)

# ---- 2. the board's forward record in the prediction area
def board(days_, lean_fn, outcome_fn, group='short'):
    R = []
    for i in range(days_):
        R.append(dict(day=f'd{i}', vol_pct=None, graded={group: outcome_fn(i)}, rows=[dict(src='good', group=group, lean=lean_fn(i)), dict(src='coin', group=group, lean=1 if i % 2 else -1),
                                                                                    dict(src='always_up', group=group, lean=1)]))
    return R
rng2 = np.random.default_rng(7); out = [(.02 if rng2.random() < .55 else -.02) for _ in range(400)]
R = board(400, lambda i: 1 if out[i] > 0 else -1, lambda i: out[i])                                 # 'good' knows the outcome
A2 = CNS.alive(R)
check('2a. a part that beats the base rate with enough independent cases is alive; a coin and "always up" in a rising market are not',
      A2['alive'] == ['good'] and A2['rows']['coin']['verdict'] == 'לא חי' and not A2['rows']['always_up']['alive'], {k: (v['edge_pts'], v['t'], v['verdict']) for k, v in A2['rows'].items()})
A3 = CNS.alive(board(29, lambda i: 1 if out[i] > 0 else -1, lambda i: out[i]))
check('2b. fewer than 30 independent cases: "not decided", with how many are missing', not A3['alive'] and A3['rows']['good']['verdict'] == 'לא הוכרע' and A3['rows']['good']['need'] == 1)
A4 = CNS.alive(board(100, lambda i: 1 if out[i] > 0 else -1, lambda i: out[i], group='week'))
check('2c. weekly leans made every day overlap: 100 of them count about 14 independent cases, not 100', abs(A4['rows']['good']['independent'] - 100 / 7) < .1 and not A4['rows']['good']['alive'])
check('2d. the bar rises with the number of parts judged', A2['bar'] == CNS._t_required(3))
check('2e. the rating counts the learner\'s alive frames and the board\'s alive parts together (the same cap of 6)', "x_['board_alive']=CNS.alive(consensus_log().read()); a_|={f'board:{k_}' for k_ in x_['board_alive']['alive']}" in src)

# ---- 3. a post-only refusal
from hx993 import Env
def fresh(e):
    for c_, o_ in list(e.bot.st['orders'].items()):
        if o_.get('sleeve') == 'core' and not o_.get('final'): e.bot._cancel(o_, resend=True)
Ev = Env(usd=1000., btc=0., px=70000., core_target=.5); b = Ev.bot; m0 = len(Ev.msgs); n0 = len(b.st.get('events') or [])
b.venue.place = (lambda orig: (lambda *a, **k: dict(orig(*a, **k), status='rejected', reject='Post-only order would take liquidity')))(b.venue.place); fresh(Ev)
b.st['order_types'] = dict(post_only='accepted_unproven'); Ev.step(4)
ev = [e for e in (b.st.get('events') or [])[n0:] if 'נדחתה' in str(e.get('text'))]
check('3a. a post-only refusal: counted, no message to the user, said to be sent again', (b.st.get('post_only') or {}).get('rejected_quiet', 0) >= 1 and len(Ev.msgs) == m0 and ev and 'תישלח שוב' in ev[-1]['text'], (b.st.get('post_only'), Ev.msgs[m0:], ev[-1:]))
Ev2 = Env(usd=1000., btc=0., px=70000., core_target=.5); b2 = Ev2.bot; m2 = len(Ev2.msgs)
b2.venue.place = (lambda orig: (lambda *a, **k: dict(orig(*a, **k), status='rejected', reject='Insufficient funds')))(b2.venue.place); fresh(Ev2); Ev2.step(2)
check('3b. any other refusal still sends its message', len(Ev2.msgs) > m2)

# ---- 4. days to the verdict, and the weekly report
E.LOOP.st['verdicts'] = dict(v7=dict(verdict='מדד', days=20), v7v=dict(verdict='אוסף נתונים', days=5, start=dict(live_days=5, t=-.23)), planner=dict(verdict='אוסף נתונים', days=9, interim=dict(t=.4)))
V = E.verdicts_view(now=pd.Timestamp('2026-12-12', tz='UTC').timestamp())
f = {x['f']: x for x in V['families']}
check('4a. each family: its days, what it needs (14 with a starting point, else its minimum), how many are left and the day of its verdict',
      f['v7v']['need'] == E.LOOP.rules.get('live_min', 14) and f['v7v']['left'] == f['v7v']['need'] - 5 and f['v7v']['seeded'] and f['planner']['need'] >= 56 and f['planner']['t'] == .4
      and f['v7v']['due'] == str((pd.Timestamp('2026-12-12') + pd.Timedelta(days=f['v7v']['left'])).date()), V['families'])
m = E.weekly_report(force=True); m2 = E.weekly_report()
check('4b. the weekly report: the real rating, the families nearest a verdict, the board, the authority; once a week',
      m and 'הדירוג האמיתי' in m and 'הכי קרובים לפסק דין' in m and 'שיעור הבסיס' in m and m2 is None and SENT and SENT[-1] == m, m)
rd = open(os.path.join(APP, 'ready.html'), encoding='utf-8').read()
check('4c. the readiness page shows the table, and the engine serves it', "fetch('/api/verdicts'" in rd and "('/api/verdicts',verdicts_view)" in src and 'weekly_report()' in src)
cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8'))
check('5. the switches are in config.example.json, on, and explained', cx['engine_safety'].get('seed_v7_family') is True and cx['reports'].get('weekly') is True
      and all(k in cx.get('_doc_V0.04', {}) for k in ('engine_safety.seed_v7_family', 'reports.weekly', 'board_alive', 'post_only_quiet')))
done()
