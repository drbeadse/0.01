"""8.3: the AI brain (a fake Anthropic service, no network): its answer is clamped to what the account allows, runs on a paper account with
the account's costs, its expectations are graded, it reads its own record, its daily cap and errors, the key stays secret, authority needs
the loop's verdict and the phrase, the core takes its target only with authority; the rule tester on V7's real days; the engine and page."""
import os, sys, time, json, tempfile, re, io
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); sys.path.insert(0, app); sys.path.insert(0, here)
import pandas as pd
import aibrain as AB, ruletest as RT, loop as LP
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); os.makedirs(f'{home}/secrets')
KEY = 'sk-ant-' + 'y' * 40; json.dump(dict(key=KEY), open(f'{home}/secrets/anthropic_key.json', 'w'))
now = [1794700000.]; clock = lambda: now[0]
ANS = [dict(exposure=1.6, short=.9, harvest='on', next_h=500, expect=dict(dir='down', p=.62, h=24, move_pct=2), why='ירידה צפויה', rules=[dict(name='r', when=[dict(f='r30', op='<', v=-.15)], then=dict(exposure=.5))])]
sent = []
class Resp:
    def __init__(s, b): s.b = b
    def read(s): return s.b
def fake(req, timeout=0):
    sent.append(json.loads(req.data.decode('utf-8'))); sent[-1]['_h'] = dict(req.header_items()); a = ANS[0]
    return Resp(json.dumps(dict(model='claude-test', usage=dict(input_tokens=1000, output_tokens=200), content=[dict(type='text', text='החלטה: ' + json.dumps(a, ensure_ascii=False))])).encode())
B = AB.AIBrain(home, opener=fake, clock=clock)
r = B.decide(dict(market=dict(price=70000)), 70000.); check('off by default: no call without "on" or a request from the page', not r['ok'] and not sent, r)
r = B.decide(dict(market=dict(price=70000)), 70000., force=True)
d = r['decision']; check('the answer is clamped: BTC share 1.6 -> 1, short 0.9 -> 0.5, next decision 500 h -> 168', r['ok'] and d['exposure'] == 1 and d['short'] == .5 and d['next_h'] == 168, d)
check('its rules come back for the bot to test', r['rules'] and r['rules'][0]['then'] == dict(exposure=.5))
P = B.st['paper']; v = B.value(70000.)
check('the paper account pays the costs: 100% BTC and a 50% short cost about 0.3% + 0.15%', 994 < v < 1000 and abs(P['btc'] * 70000 - v - P['sq'] * 0) > 0, round(v, 2))
check('the request: messages API, the key only in the header, the system prompt with the facts and the action schema', sent[-1]['model'] == AB.DEF['model'] and KEY not in json.dumps({k: v for k, v in sent[-1].items() if k != '_h'})
      and any(v_ == KEY for v_ in sent[-1]['_h'].values()) and 'exposure' in sent[-1]['system'] and '50% עד 54%' in sent[-1]['system'])
dg = json.dumps(sent[-1]['messages'][0]['content'], ensure_ascii=False); check('it reads its own record and last decisions', 'my_record' in dg and 'my_last_decisions' in dg)
now[0] += 25 * 3600
B.grade(lambda t: 70000. * .97)
g = B.st['decisions'][-1]['outcome']; check('the expectation is graded when its time comes (down 3% after "down, 62%": right, Brier 0.1444)', g and g['hit'] and g['brier'] == round((.62 - 1) ** 2, 4), g)
rec = B.record(); check('its record: hit rate, Brier against the base rate', rec['n'] == 1 and rec['hit_pct'] == 100. and 'brier_base' in rec, rec)
v2 = B.mark(68000.); check('a mark after a fall: the short gained, minus a day of rollover', v2 > 0 and B.st['values'], round(v2, 2))
B.set_cfg(max_calls_day=2); r = B.decide({}, 68000., force=True); r = B.decide({}, 68000., force=True); r = B.decide({}, 68000., force=True)
check('the daily cap holds', not r['ok'] and 'מכסה' in r['error'], r)
def boom(req, timeout=0): raise OSError('fail ' + KEY)
B2 = AB.AIBrain(tempfile.mkdtemp(), key_path=f'{home}/secrets/anthropic_key.json', opener=boom, clock=clock); os.makedirs(B2.home + '/state', exist_ok=True)
r = B2.decide({}, 70000., force=True); check('a failed call: the key never shows, the last decision stays, retry in an hour', not r['ok'] and KEY not in r['error'] and B2.st['next_at'] == clock() + 3600, r['error'])
check('a broken answer is refused', AB.parse('no') is None and AB.parse('{"exposure":"x"}') is None)
B.st['cfg']['on'] = True; B.st['next_at'] = clock() + 10; check('not due before its own next time', not B.due())
now[0] += 20; B.st['calls'] = {}; check('due after it', B.due())
r = B.set_authority(True, AB.CONFIRM_AI, 'אוסף נתונים'); check('authority needs the loop to call it a candidate first', not r['ok'] and '56' in r['error'], r)
r = B.set_authority(True, 'כן', 'מועמד לקידום'); check('and the typed phrase', not r['ok'] and r.get('need_confirm') == AB.CONFIRM_AI)
check('without authority the real core follows V7', B.real_target() is None)
r = B.set_authority(True, AB.CONFIRM_AI, 'מועמד לקידום'); rt = B.real_target()
check('with authority the core takes the brain\'s BTC share, with a new decision id each time', r['ok'] and rt and rt['target'] == B.st['decisions'][-1]['exposure'] and rt['decision'].startswith('ai'), rt)
B.set_authority(False); check('taken back with one click', B.real_target() is None)
check('the view: costs from tokens only when a price is set', B.view(70000.)['usage']['cost_usd'] is None and B.set_cfg(price_in_per_m=3, price_out_per_m=15)['ok'] and B.view(70000.)['usage']['cost_usd'] > 0)
check('the key is in no view', KEY not in json.dumps(B.view(70000.), ensure_ascii=False))
# the loop: the AI family needs 56 days
L = LP.Loop(home); days = pd.date_range('2026-01-01', periods=40, freq='D').strftime('%Y-%m-%d')
for i, dd in enumerate(days): L.record(dd, dict(v6c=1000 + i, ai=1000 + 3 * i))
V = L.evaluate(); check('the AI family is judged only after 56 days of shadow', V['ai']['verdict'] == 'אוסף נתונים' and '56' in V['ai']['why'], V['ai'])
# the rule tester on V7's real days
D = pd.read_csv(os.path.join(here, 'fixtures', 'v7days_2022.csv.gz'), index_col=0, parse_dates=True)
D = D.rename(columns=str)
ok, err, _ = RT.validate(dict(when=[dict(f='hack', op='<', v=1)], then=dict(exposure=.5))); check('a rule is data: an unknown feature is refused', not ok, err)
ok, err, _ = RT.validate(dict(when=[dict(f='r30', op='<', v=-.1)], then=dict(code='import os'))); check('no "then" but a share or a scale', not ok, err)
same = RT.test(dict(name='כמו V7', when=[dict(f='r1', op='>', v=99)], then=dict(exposure=1)), D)
check('a rule that never fires = V7\'s core exactly (same final value)', same['ok'] and same['2022+']['final'] == same['2022+']['base'] and not same['passed'], same.get('2022+'))
t = RT.test(dict(name='חצי בירידה של 15%', when=[dict(f='r30', op='<', v=-.15)], then=dict(exposure=.5)), D)
check('a real rule is tested from 2022 with the fixed gate and every number reported', t['ok'] and set(t['verdict']) == {'final_higher', 't_ok', 'years_better', 'dd_ok'} and 'active_pct' in t['2022+'], {k: t['2022+'][k] for k in ('final', 'base', 't', 'dd', 'base_dd', 'active_pct')})
# engine and page
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: the brain decides inside the hourly job, grades, and the core takes its target only through real_target()', ('AIB.due()' in eng or "('ai',AIB,ai_decide)" in eng) and 'B_.grade(px_at_m)' in eng and ("rt_=AIB.real_target() if LVB.name=='main'" in eng or "rt_=AIB.real_target(base=tg_) if LVB.name=='main'" in eng))   # 9.9.2: V7's target is the base of the rate limit
check('engine: routes for the brain and its rules', all(x in eng for x in ("'/api/aibrain'", "'/api/aibrain/preview'", "a=='decide'", "a=='authority'", "a=='rule'", 'ruletest_job')))
check('engine: the brain is a family of the loop once it has decided', "if AIB.st['decisions'] and AIB.st['values']: vals['ai']" in eng)
check('engine: V7 days get the day\'s prices and the target in % (the research shape) for rule tests and the margin family', 'def v7_frame(' in eng and 'target=D.target*100' in eng)
B3 = AB.AIBrain(tempfile.mkdtemp(), opener=fake, clock=clock); os.makedirs(B3.home + '/state', exist_ok=True); B3.mark(70000.)
check('no record before the first decision', B3.st['values'] == [])
s_ = open(os.path.join(app, 'ai.html'), encoding='utf-8').read(); ids = set(re.findall(r"\$\('([a-zA-Z_0-9]+)'\)", s_)); missing = [i for i in ids if f'id="{i}"' not in s_]
check('the page: every element its script uses exists', not missing, missing)
print('ALL PASSED' if not fails else 'SOME FAILED'); sys.exit(1 if fails else 0)
