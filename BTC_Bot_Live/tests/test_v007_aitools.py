"""V0.07: the supervisor's tools (aisuper.TOOLS, engine.aisuper_tool). Claude may open the bot's own records while it reviews or answers;
every tool only reads, the arguments are checked before a tool runs, each round's cost is booked and the monthly cap is checked before
the next round, a refused or cut turn runs no tool, and the last round must answer. Also the log triage, the pre-registration draft and
the page's settings. No internet: a fake client, and the official SDK against a mock transport."""
import os, sys, json, time, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done
import aisuper as AS, trials as TR

ANS = dict(summary='נבדק ביומן ההחלטות', findings=[dict(area='execution', severity='high', text='x', evidence='y')], anomalies=[], proposals=[dict(title='p', hypothesis='h', family='core', test_plan='t', expected_effect='e', risk='r')])
class B:
    def __init__(self, **k): self.__dict__.update(k)
class Msg:
    def __init__(self, content, stop):
        self.content = content; self.stop_reason = stop; self.model = AS.MODEL; self._request_id = 'r'
        self.usage = B(input_tokens=8000, output_tokens=500, cache_read_input_tokens=2000, cache_creation_input_tokens=0)
class FC:
    """a fake client: each call returns the next scripted message; it keeps what it was sent"""
    def __init__(self, script): self.script = list(script); self.sent = []; self.beta = B(messages=self); self.messages = self
    def stream(self, **kw):
        self.sent.append(json.loads(json.dumps(kw, default=lambda o: o.__dict__))); m = self.script.pop(0)
        class C:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def get_final_message(s): return m
        return C()
tool = lambda i, n, inp: B(type='tool_use', id=i, name=n, input=inp)
text = lambda t: B(type='text', text=t)
def sup(script, home=None, **cfg):
    h = home or tempfile.mkdtemp(); os.makedirs(h + '/state', exist_ok=True); fc = FC(script)
    S = AS.Supervisor(h, client_factory=lambda: fc, trials=TR.Trials(h), cfg=cfg); return S, fc

# ---- 1. the loop
calls = []
S, fc = sup([Msg([text('אבדוק'), tool('t1', 'loop_family', {'key': 'v7'})], 'tool_use'), Msg([text(json.dumps(ANS, ensure_ascii=False))], 'end_turn')])
S.tool_fn = lambda n, i: calls.append((n, i)) or {'verdict': 'מדד'}
r = S.review_now({'d': 1}, 'manual')
check('1a. Claude opens a tool, gets its result, then answers: the review is read and names the tools it opened', r['ok'] and calls == [('loop_family', {'key': 'v7'})] and [u['name'] for u in r['review']['tools']] == ['loop_family'], r)
s2 = fc.sent[1]['messages']
check('1b. the second round carries the assistant turn unchanged and one tool_result with the same id', s2[-2]['role'] == 'assistant' and s2[-1]['content'][0]['tool_use_id'] == 't1' and 'מדד' in s2[-1]['content'][0]['content'])
check('1c. every tool is strict and streamed eagerly, all of them only read (12 tools)', len(fc.sent[0]['tools']) == 12 and all(t['strict'] and t['eager_input_streaming'] and t['input_schema']['additionalProperties'] is False for t in fc.sent[0]['tools']))
check('1d. no forced tool choice (the model rejects it); the conversation is cached between rounds', 'tool_choice' not in fc.sent[0] and fc.sent[0].get('cache_control') == {'type': 'ephemeral'})
check('1e. each round\'s cost is booked', sum(1 for x in open(S.logp) if json.loads(x).get('round')) == 2)
# invalid arguments: not run, answered as an error
calls = []
S, fc = sup([Msg([tool('t2', 'log_search', {'pattern': 'x', 'n': 5, 'evil': 1})], 'tool_use'), Msg([text(json.dumps(ANS, ensure_ascii=False))], 'end_turn')])
S.tool_fn = lambda n, i: calls.append(n) or {}
r = S.review_now({'d': 1})
res = fc.sent[1]['messages'][-1]['content'][0]
check('2a. arguments outside the schema: the tool does not run; Claude gets an INVALID_JSON error result to try again', calls == [] and res.get('is_error') and 'INVALID_JSON' in res['content'], res)
check('2b. the checker: a wrong type, a missing key, an unknown tool', AS._valid('decision_records', {'days': '3', 'only_problems': True}) and AS._valid('orders_life', {'days': 3}) and AS._valid('nope', {}) and AS._valid('cost_report', {}) is None)
calls = []
S, fc = sup([Msg([tool('t3', 'loop_family', {'key': 'v7'})], 'refusal')]); S.tool_fn = lambda n, i: calls.append(n) or {}
r = S.review_now({'d': 1})
check('2c. a refused turn with a tool call in it: the tool never runs', calls == [] and not r['ok'] and 'סירב' in str(r.get('error')), r)
S, fc = sup([Msg([tool('t%d' % k, 'cost_report', {})], 'tool_use') for k in range(3)] + [Msg([text(json.dumps(ANS, ensure_ascii=False))], 'end_turn')], tool_rounds=3)
S.tool_fn = lambda n, i: {}; r = S.review_now({'d': 1})
check('2d. the last allowed round is sent with tool_choice none, so it must answer', r['ok'] and fc.sent[-1].get('tool_choice') == {'type': 'none'} and len(fc.sent) == 4)
# V0.10: a cap the review itself fits in (0.40$ >= its worst case of 0.39$), so it starts and a later round is stopped (with 0.10$ the review was
# refused before its first round, and the check of each round was never reached)
S, fc = sup([Msg([tool('t%d' % k, 'cost_report', {})], 'tool_use') for k in range(6)], budget_usd_month=.4)
S.tool_fn = lambda n, i: {'big': 'x' * 6000}; r = S.review_now({'d': 1})
check('2e. the monthly cap is checked before every round: the review stops when the next round could pass it', not r['ok'] and 'עצרה את הסבב' in str(r.get('error')) and 1 < len(fc.sent) < 6 and S.spent() <= .4 + 1e-9, (r.get('error'), len(fc.sent), S.spent()))
S, fc = sup([Msg([text(json.dumps(ANS, ensure_ascii=False))], 'end_turn')], tools=False); S.tool_fn = lambda n, i: {}
S.review_now({'d': 1}); check('2f. tools off: one call with the dossier only (as V0.06)', 'tools' not in fc.sent[0])

# ---- 3. the official SDK against a mock transport
try:
    import anthropic, httpx2; HAVE = True
except Exception: HAVE = False
if HAVE:
    def sse(blocks, stop):
        ev = [('message_start', {'type': 'message_start', 'message': {'id': 'm', 'type': 'message', 'role': 'assistant', 'model': AS.MODEL, 'content': [], 'stop_reason': None, 'stop_sequence': None, 'usage': {'input_tokens': 9000, 'output_tokens': 1}}})]
        for i, b in enumerate(blocks):
            if b[0] == 'tool':
                ev += [('content_block_start', {'type': 'content_block_start', 'index': i, 'content_block': {'type': 'tool_use', 'id': b[1], 'name': b[2], 'input': {}}}),
                       ('content_block_delta', {'type': 'content_block_delta', 'index': i, 'delta': {'type': 'input_json_delta', 'partial_json': json.dumps(b[3])}}),
                       ('content_block_stop', {'type': 'content_block_stop', 'index': i})]
            else:
                ev += [('content_block_start', {'type': 'content_block_start', 'index': i, 'content_block': {'type': 'text', 'text': ''}}),
                       ('content_block_delta', {'type': 'content_block_delta', 'index': i, 'delta': {'type': 'text_delta', 'text': b[1]}}), ('content_block_stop', {'type': 'content_block_stop', 'index': i})]
        ev += [('message_delta', {'type': 'message_delta', 'delta': {'stop_reason': stop, 'stop_sequence': None}, 'usage': {'output_tokens': 400}}), ('message_stop', {'type': 'message_stop'})]
        return ''.join(f'event: {e}\ndata: {json.dumps(d)}\n\n' for e, d in ev).encode()
    REPL = [sse([('tool', 'toolu_1', 'decision_records', {'days': 2, 'only_problems': True})], 'tool_use'), sse([('text', json.dumps(ANS, ensure_ascii=False))], 'end_turn')]; SEEN = []
    def handler(req):
        SEEN.append(json.loads(req.content)); return httpx2.Response(200, headers={'content-type': 'text/event-stream'}, content=REPL[len(SEEN) - 1])
    h = tempfile.mkdtemp(); os.makedirs(h + '/state')
    S = AS.Supervisor(h, client_factory=lambda: anthropic.Anthropic(api_key='t', base_url='http://mock.local', http_client=httpx2.Client(transport=httpx2.MockTransport(handler)), max_retries=0))
    got = []; S.tool_fn = lambda n, i: got.append((n, i)) or {'n': 3}
    r = S.review_now({'d': 1}, 'manual')
    check('3a. through the official SDK: the streamed tool input is read and checked, the tool runs, the answer comes back', r['ok'] and got == [('decision_records', {'days': 2, 'only_problems': True})], (r, got))
    a2 = SEEN[1]['messages']
    check('3b. the second request echoes the assistant\'s tool_use and answers it by id, with the fallbacks and the schema kept', a2[-2]['content'][0]['type'] == 'tool_use' and a2[-1]['content'][0]['tool_use_id'] == 'toolu_1'
          and SEEN[1].get('fallbacks') == 'default' and SEEN[1]['output_config']['format']['type'] == 'json_schema')
else: check('3. (the official library is not installed here: the SDK round is skipped)', True)

# ---- 4. the engine's tools
home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: None
json.dump(dict(key='SECRETKEY123456', secret='SECRETVALUE98765'), open(f'{home}/secrets/cex_keys.json', 'w'))
open(f'{home}/state/engine.log', 'a').write('2026-12-13 10:00:00 live api failed with SECRETKEY123456 in the url\n2026-12-13 10:00:01 Traceback (most recent call last)\n')
os.makedirs(f'{home}/state/decisions', exist_ok=True)
open(f'{home}/state/decisions/{time.strftime("%Y-%m")}.jsonl', 'w').write(json.dumps(dict(bar=time.strftime('%Y-%m-%dT%H:%M:00Z', time.gmtime()), status='failed_pre_money', money_s=45., stages={'prep': 40.}, fails={'prep': 'x'})) + '\n')
R = {n: E.aisuper_tool(n, {'days': 2, 'only_problems': True} if n == 'decision_records' else {'days': 3, 'sleeve': 'all'} if n == 'orders_life' else {'kind': 'problems', 'n': 10} if n == 'account_events'
                          else {'key': 'v7'} if n == 'loop_family' else {'family': ''} if n == 'trials_register' else {'pattern': 'failed', 'n': 10} if n == 'log_search' else {'query': 'V7'} if n == 'research_registry' else {}) for n in AS.TOOL_NAMES}
check('4a. every tool answers in a fresh home (an empty record is an answer, not an error)', all(isinstance(v, dict) for v in R.values()) and not [n for n, v in R.items() if v.get('error') and n not in ('loop_family',)], {n: v.get('error') for n, v in R.items()})
check('4b. the decision record: a failed, slow bar is found with its slow stage', R['decision_records']['n'] == 1 and R['decision_records']['rows'][0]['status'] == 'failed_pre_money' and R['decision_records']['rows'][0]['slow'][0][0] == 'prep', R['decision_records'])
check('4c. the log search finds the line, and the key in it is removed before it leaves', R['log_search']['matches'] >= 1 and 'SECRETKEY123456' not in json.dumps(R['log_search']) and '***' in json.dumps(R['log_search'], ensure_ascii=False), R['log_search'])
open(f'{home}/state/overrides.jsonl', 'a').write(json.dumps(dict(t='2026-12-13 10:00:00', acct='main', what='x', args={'note': 'SECRETKEY123456'}, ok=True)) + '\n'); R2 = E.aisuper_tool('safety_state', {})
check('4c2. a tool that reads a record as it is: the key in it is removed on the way out too (the log search cleans its own lines, this one does not)', len(R2['overrides']) >= 1 and R2['overrides'][-1].get('t') == '2026-12-13 10:00:00' and 'SECRETKEY123456' not in json.dumps(R2), R2.get('overrides'))
check('4d. the engine hands its tools to the supervisor', E.AISUP.tool_fn is not None and E.AISUP.view()['tools'] is True)
E.LOGX['off'] = None; L1 = E.log_new_problems(); open(f'{home}/state/engine.log', 'a').write('2026-12-13 11:00:00 bar part failed V3 again\n'); L2 = E.log_new_problems()
check('4e. the triage reads only the new problem lines since its last look, scrubbed', any('Traceback' in x for x in L1) and L2 == ['2026-12-13 11:00:00 bar part failed V3 again'] and not any('SECRETKEY' in x for x in L1), (L1, L2))

# ---- 5. the triage, the pre-registration draft, the settings
S, fc = sup([Msg([text(json.dumps(ANS, ensure_ascii=False))], 'end_turn')] * 3); S.tool_fn = lambda n, i: {}; MSG = []; S.notify = MSG.append
r1 = S.triage(['x failed'], {'d': 1}); r2 = S.triage(['y failed'], {'d': 1}); r3 = S.triage([], {'d': 1})
check('5a. the triage: once a day when there are new problems; a high finding is sent', r1['ok'] and r2 is None and r3 is None and MSG and 'שגיאות' in MSG[0] and 'log_new_problems' in fc.sent[0]['messages'][0]['content'])
PRE = dict(title='כותרת', question='q', hypothesis='h', data='d', before_vault='b', vault='v', measure='m', bar='t>=3', trials='N=50', what_changes='צל בלבד', what_does_not='כסף')
S, fc = sup([Msg([text(json.dumps(ANS, ensure_ascii=False))], 'end_turn'), Msg([text(json.dumps(PRE, ensure_ascii=False))], 'end_turn')]); S.tool_fn = lambda n, i: {}
S.review_now({'d': 1}); pid = S.st['proposals'][0]['id']
check('5b. a proposal not yet queued gets no draft', not S.draft_prereg(pid, {'d': 1})['ok'])
S.promote(pid); r = S.draft_prereg(pid, {'d': 1})
check('5c. a queued proposal becomes research_queue/<id>.md: question, data, both periods, the measure and the bar, what changes (shadow only)',
      r['ok'] and os.path.exists(os.path.join(S.home, r['path'])) and 't>=3' in open(os.path.join(S.home, r['path']), encoding='utf-8').read() and 'הרף' in r['text'], r)
h = S.home; S.set_cfg(budget_usd_month=7.5, tools=False, triage=False); S2 = AS.Supervisor(h)
check('5d. the page\'s settings outlive a restart (cap, tools, triage)', S2.cfg['budget_usd_month'] == 7.5 and S2.cfg['tools'] is False and S2.cfg['triage'] is False)
check('5e. the AI page: the tools each review opened, the settings, the draft button', all(x in open(os.path.join(APP, 'ai.html'), encoding='utf-8').read() for x in ('כלים שפתח', 'sv_bud', '/api/aisuper/prereg', '/api/aisuper/cfg')))
done()
