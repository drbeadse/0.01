"""V0.06: the supervisor (Claude through the Anthropic API, aisuper.py) and the guardian process (guardian.py). No internet: the official
SDK talks to a mock transport (the request it would send is checked, the answer is a recorded stream), or a fake client."""
import os, sys, json, time, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
fails = []; TMP = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600], flush=True); (None if cond else fails.append(name))
def tmp():
    d = tempfile.mkdtemp(); TMP.append(d); os.makedirs(d + '/state'); os.makedirs(d + '/secrets'); return d
import aisuper as AS, trials as TR, guardian as GD

ANS = dict(summary='הביצוע זול; הקציר עולה כסף', findings=[dict(area='execution', severity='high', text='x', evidence='y')], anomalies=[dict(what='a', why='b')],
           proposals=[dict(title='הקטנת רצועת הליבה', hypothesis='h', family='core', test_plan='replay ואז צל 28 יום', expected_effect='+2 נ״ב', risk='עוד סבבים')])

# ---- 1. the real SDK against a mock transport (when the official library is installed)
try:
    import anthropic, httpx2; HAVE = True
except Exception: HAVE = False
SEEN = []
def sse(text, stop='end_turn', category=None):
    md = {'stop_reason': stop, 'stop_sequence': None}
    if category: md['stop_details'] = {'type': 'refusal', 'category': category, 'explanation': 'x'}
    ev = [('message_start', {'type': 'message_start', 'message': {'id': 'msg_1', 'type': 'message', 'role': 'assistant', 'model': AS.MODEL, 'content': [], 'stop_reason': None, 'stop_sequence': None,
                                                                   'usage': {'input_tokens': 10000, 'output_tokens': 1, 'cache_read_input_tokens': 0, 'cache_creation_input_tokens': 1500}}})]
    if text is not None:
        ev += [('content_block_start', {'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}}),
               ('content_block_delta', {'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': text}}),
               ('content_block_stop', {'type': 'content_block_stop', 'index': 0})]
    ev += [('message_delta', {'type': 'message_delta', 'delta': md, 'usage': {'output_tokens': 900}}), ('message_stop', {'type': 'message_stop'})]
    return ''.join(f'event: {e}\ndata: {json.dumps(d)}\n\n' for e, d in ev).encode()
REPLY = [sse(json.dumps(ANS, ensure_ascii=False))]
if HAVE:
    def handler(req):
        SEEN.append((str(req.url), dict(req.headers), json.loads(req.content)))
        return httpx2.Response(200, headers={'content-type': 'text/event-stream', 'request-id': 'req_t'}, content=REPLY[0])
    cli = lambda: anthropic.Anthropic(api_key='test', base_url='http://mock.local', http_client=httpx2.Client(transport=httpx2.MockTransport(handler)), max_retries=0)
    h = tmp(); T = TR.Trials(h); S = AS.Supervisor(h, client_factory=cli, trials=T)
    r = S.review_now({'rating': 5.7, 'loop': {'v7v': 'אוסף נתונים'}}, 'manual')
    u, hd, b = SEEN[-1]
    check('1a. a review through the official SDK: answered and read', r['ok'] and (r['review'] or {}).get('summary') == ANS['summary'], r)
    check('1b. the model claude-opus-5-5, effort high, the answer bound to a JSON schema', b['model'] == 'claude-opus-5-5' and b['output_config']['effort'] == 'high' and b['output_config']['format']['type'] == 'json_schema')
    check('1c. server-side fallbacks on a policy decline (beta server-side-fallback-2026-07-01, "default")', hd.get('anthropic-beta') == 'server-side-fallback-2026-07-01' and b.get('fallbacks') == 'default', (hd.get('anthropic-beta'), b.get('fallbacks')))
    check('1d. the stable instructions are cached; no sampling parameters; thinking left to the model (adaptive)', b['system'][0].get('cache_control') == {'type': 'ephemeral'} and not any(k in b for k in ('temperature', 'top_p', 'top_k', 'thinking')))
    check('1e. the dossier goes as sorted JSON (a stable prefix); the key only in its header, never in the text', '"loop"' in b['messages'][0]['content'] and 'api_key' not in b['messages'][0]['content'] and (hd.get('x-api-key') == 'test' or hd.get('authorization') == 'Bearer test') and 'test' not in b['messages'][0]['content'])
    check('1f. the cost is booked from the usage (10,000 in, 1,500 cache write, 900 out at Opus 5.5 prices)', abs(S.spent() - (10000 * 4 + 1500 * 5 + 900 * 20) / 1e6) < 1e-6, S.spent())
    check('1g. the proposal is a hypothesis in the trials register (proposed: not counted, not applied)', T.count() == 0 and any(x.get('status') == 'proposed' and x.get('by') == 'aisuper' for x in T.rows()) and S.st['proposals'][0]['state'] == 'proposed', T.rows())
    pid = S.st['proposals'][0]['id']; S.promote(pid)
    check('1h. the user\'s click moves it to the pre-registration queue (still nothing applied)', S.st['proposals'][0]['state'] == 'queued' and any(x.get('status') == 'registered' for x in TR.Trials(h).rows()))
    REPLY[0] = sse(None, stop='refusal', category='cyber'); r = S.review_now({'x': 1}, 'manual')
    check('1i. a refusal is recorded as such, never read as an answer', not r['ok'] and 'סירב' in str(r.get('error')), r)
    REPLY[0] = sse('{"summary": "cut', stop='max_tokens'); r = S.review_now({'x': 1}, 'manual')
    check('1j. a cut answer (max_tokens) is recorded, not parsed', not r['ok'] and 'max_tokens' in str(r.get('error')), r)
    REPLY[0] = sse(json.dumps(dict(answer='הקציר עלה 4 נקודות מול V7 השבוע', proposals=[]), ensure_ascii=False)); r = S.ask('מה עלה הכי הרבה כסף?', {'x': 1})
    check('1k. a question: effort medium, answered', r['ok'] and 'הקציר' in r['answer'] and SEEN[-1][2]['output_config']['effort'] == 'medium', r)
    def bad(req): return httpx2.Response(401, json={'type': 'error', 'error': {'type': 'authentication_error', 'message': 'invalid x-api-key'}})
    S2 = AS.Supervisor(tmp(), client_factory=lambda: anthropic.Anthropic(api_key='bad', base_url='http://mock.local', http_client=httpx2.Client(transport=httpx2.MockTransport(bad)), max_retries=0))
    r = S2.review_now({'x': 1})
    check('1l. a wrong key is told in plain words and nothing is booked as spent', not r['ok'] and 'המפתח' in str(r.get('error')) and S2.spent() == 0., r)
else:
    check('1. (the official anthropic library is not installed here: the SDK checks are skipped; requirements.txt pins it)', True)

# ---- 2. the cap, the weekly batch, the schedule (a fake client)
class Msg:
    def __init__(self, text, stop='end_turn'):
        self.content = [type('B', (), dict(type='text', text=text))()]; self.stop_reason = stop; self.model = AS.MODEL; self._request_id = 'r'
        self.usage = type('U', (), dict(input_tokens=10000, output_tokens=1000, cache_read_input_tokens=0, cache_creation_input_tokens=0))()
class FakeBatches:
    def __init__(self): self.made = []; self.status = 'in_progress'
    def create(self, requests): self.made.append(requests); return type('Bt', (), dict(id='msgbatch_1', processing_status='in_progress'))()
    def retrieve(self, bid): return type('Bt', (), dict(id=bid, processing_status=self.status))()
    def results(self, bid):
        res = type('R', (), dict(type='succeeded', message=Msg(json.dumps(ANS, ensure_ascii=False))))()
        return [type('X', (), dict(custom_id='weekly', result=res))()]
class FakeClient:
    def __init__(self): self.messages = type('M', (), {})(); self.messages.batches = FakeBatches(); self.beta = type('B', (), {})(); self.beta.messages = self; self.n = 0
    def stream(self, **kw):
        self.n += 1; me = self
        class C:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def get_final_message(s): return Msg(json.dumps(ANS, ensure_ascii=False))
        return C()
fc = FakeClient(); NOW = [time.mktime(time.strptime('2026-12-13 10:00', '%Y-%m-%d %H:%M')) - time.timezone]     # a Sunday (week_day 6)
h = tmp(); S = AS.Supervisor(h, client_factory=lambda: fc, clock=lambda: NOW[0], notify=lambda t: SENT.append(t), trials=TR.Trials(h)); SENT = []
r = S.tick(lambda: {'d': 1})
check('2a. on its day the weekly review goes through the Batches API (half price), with no fallbacks there', (r or {}).get('weekly', {}).get('ok') and len(fc.messages.batches.made) == 1 and 'fallbacks' not in fc.messages.batches.made[0][0]['params'], r)
fc.messages.batches.status = 'ended'; NOW[0] += 3600; r = S.tick(lambda: {'d': 1})
check('2b. the batch is read when it ended; its summary is sent; its cost is booked at half', S.st['reviews'][-1]['kind'] == 'weekly' and SENT and abs(S.spent() - (10000 * 4 + 1000 * 20) / 1e6 / 2) < 1e-9, (S.st['reviews'][-1:], S.spent()))
NOW[0] += 3600; S.tick(lambda: {'d': 1})
check('2c. once a week only', len(fc.messages.batches.made) == 1)
r = S.tick(lambda: {'d': 1}, anomaly='kill switch'); r2 = S.tick(lambda: {'d': 1}, anomaly='kill switch again')
check('2d. an anomaly gets an immediate review, at most one a day', (r or {}).get('event', {}).get('ok') and 'event' not in (r2 or {}), (r, r2))
S.cfg['budget_usd_month'] = S.spent() + .01; r = S.review_now({'d': 1})
check('2e. the monthly cap is checked before a call against the most it could cost: no call past it', not r['ok'] and 'התקרה' in r['error'], r)
S.cfg['on'] = False; check('2f. switched off: the schedule does nothing', S.tick(lambda: {'d': 1}, anomaly='x') is None)
S3 = AS.Supervisor(tmp()); ok3, why3 = S3.available()
check('2g. with no key and no sign-in it says what to do (a key on the AI page, ant auth login, or ANTHROPIC_API_KEY)', ok3 or ('ant auth login' in str(why3) or 'anthropic' in str(why3)), why3)

# ---- 3. the engine wiring
src = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('3a. the engine builds the dossier from its own records (no keys, no account ids) and runs the supervisor hourly in its job slot',
      'def aisuper_dossier()' in src and "JOBS.thread('aisuper',aisuper_job" in src and "('/api/aisuper'" in src and "self.path.startswith('/api/aisuper/')" in src and 'secrets' not in src[src.index('def aisuper_dossier'):src.index('def aisuper_anomaly')])
check('3b. requirements pin the official SDK; START_WINDOWS installs it on an existing install without stopping the bot if it fails',
      'anthropic==' in open(os.path.join(here, '..', 'requirements.txt')).read() and 'import anthropic' in open(os.path.join(here, '..', 'START_WINDOWS.cmd'), encoding='utf-8').read())
check('3c. the AI page has the supervisor: ask, review now, the proposals with the button to the pre-registration queue', all(x in open(os.path.join(APP, 'ai.html'), encoding='utf-8').read() for x in ("/api/aisuper/ask", "/api/aisuper/review", "/api/aisuper/promote")))

import re, subprocess, shutil as _sh
nd = _sh.which('node')
if nd:
    bad = []
    for f_ in ('ai.html', 'control.html', 'risk.html', 'live.html'):
        for i_, js_ in enumerate(re.findall(r'<script>(.*?)</script>', open(os.path.join(APP, f_), encoding='utf-8').read(), re.S)):
            tf = os.path.join(tmp(), f'{f_}_{i_}.js'); open(tf, 'w', encoding='utf-8').write(js_)
            r_ = subprocess.run([nd, '--check', tf], capture_output=True, text=True)
            if r_.returncode: bad.append((f_, r_.stderr.strip().splitlines()[-1:]))
    check('3d. the scripts of the pages V0.06 changed parse (node --check)', not bad, bad)
else: check('3d. (node is not installed here: the page scripts are parsed by the browser smoke run)', True)

# ---- 4. the guardian
g = tmp(); now = time.time()
open(g + '/state/heartbeat.csv', 'w').write(f'{int(now - 30 * 60)}\n'); os.makedirs(g + '/state/live')
json.dump(dict(mode='live'), open(g + '/state/live/state.json', 'w')); json.dump(dict(key='k', secret='s', account_id='a'), open(g + '/secrets/cex_keys.json', 'w'))
class GA:
    def __init__(self): self.cancelled = []
    def orders(self, acct): return [dict(clientOrderId='blco1', side='BUY', status='NEW'), dict(clientOrderId='blha2', side='SELL', status='NEW'), dict(clientOrderId='web3', side='BUY', status='NEW')]
    def cancel(self, cid): self.cancelled.append(cid)
ga = GA(); MSG = []
G = GD.Guardian(g, api_factory=lambda k, s: ga, notify=MSG.append, clock=lambda: now)
r = G.step()
check('4a. no heartbeat for 20 minutes on a live account: the bot\'s resting buys are cancelled; its sells and the website\'s orders stay', ga.cancelled == ['blco1'], ga.cancelled)
check('4b. with a message, once per episode', MSG and 'השומר' in MSG[0] and G.step() is None and ga.cancelled == ['blco1'])
open(g + '/state/heartbeat.csv', 'a').write(f'{int(now)}\n'); os.makedirs(g + '/state/decisions')
open(g + '/state/decisions/2026-12.jsonl', 'w').write(json.dumps(dict(bar=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now - 60)), status='ok')) + '\n')
G.step(); check('4c. when bars are decided again the episode ends', G.episode is None)
open(g + '/state/decisions/2026-12.jsonl', 'w').write(json.dumps(dict(bar=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now - 40 * 60)), status='ok')) + '\n')
check('4d. a live heartbeat but no decided bar for 25 minutes is a stall too', 'לולאת ההחלטות' in str(G.stalled()), G.stalled())
json.dump(dict(mode='shadow'), open(g + '/state/live/state.json', 'w')); ga.cancelled = []; G.episode = None; G.step()
check('4e. nothing is cancelled when no account is live', ga.cancelled == [])
check('4f. START_WINDOWS starts it beside the engine', 'app\\guardian.py' in open(os.path.join(here, '..', 'START_WINDOWS.cmd'), encoding='utf-8').read())
for d in TMP: shutil.rmtree(d, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
