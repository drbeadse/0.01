"""V0.06 (the user's request: connect Claude to the system through the Anthropic API, to review, monitor, improve and develop it toward its
goal): the supervisor. It reads; it never trades.

What it does
  weekly review   once a week, a dossier the engine builds from its own records (the rating, the loop's verdicts, the attribution of the
                  real account against V7, the execution cost report, the service line, the halts and alerts, the trials register, the data
                  health) goes to Claude through the Message Batches API (half price, back within hours). Claude answers in a fixed shape:
                  a summary, findings, anomalies, and proposals, each a hypothesis with a test plan.
  event review    the same, at once (the Messages API), when the engine sees an anomaly worth a second look (the service line broke its
                  bounds, the kill switch fired, the real account fell far behind V7, the measured cost is far from the assumption). At most
                  one a day.
  ask             a question from the page, answered on the same dossier.
What it cannot do
  It has weight 0 in money. A proposal is written to the trials register (trials.py) as a hypothesis with status 'proposed': it changes
  nothing. A click on the page moves it to the pre-registration queue (status 'registered'), where it waits for its test like every idea.

The call (the official anthropic SDK; the model claude-opus-5-5)
  adaptive thinking (the model's default), output_config.effort high for a review and medium for a question, the answer constrained to a
  JSON schema (output_config.format), the stable instructions cached (cache_control on the system block), server-side fallbacks on a
  policy decline (betas server-side-fallback-2026-07-01, fallbacks "default"; the Batches API takes no fallbacks). stop_reason 'refusal'
  and 'max_tokens' are recorded, never parsed as an answer.
Credentials: the key the AI brain keeps (secrets/anthropic_key.json) when there is one, passed to the client; otherwise the client's own
  resolution (ANTHROPIC_API_KEY, or a profile from `ant auth login`).
Cost: every call's usage and price go to state/aisuper.jsonl; a monthly cap (aisuper.budget_usd_month, $2 by default) is checked before
  each call against the most the call could cost, so the cap cannot be passed."""
import json, os, threading, time

MODEL = 'claude-opus-5-5'
PRICE = dict(inp=4.0, out=20.0, cache_read=.20, cache_write=5.0)      # $ per million tokens (cache write: 5-minute TTL, 1.25 x input)
BETA_FALLBACK = 'server-side-fallback-2026-07-01'
DEF = dict(on=True, budget_usd_month=2.0, weekly=True, week_day=6, events=True, event_max_per_day=1, review_max_tokens=12000, ask_max_tokens=4000,
           review_effort='high', ask_effort='medium', fallbacks=True, batch=True, timeout_s=300)

SYSTEM = """You are the supervisor of a small Bitcoin spot trading bot (CEX.IO, BTC-USD, an account of about $56; the exchange minimum order is about $13; maker fee measured 0%, taker 0.25%).
The bot's core follows a frozen strategy, V7 (an on-chain and trend exposure target with a range buy), and judges every other idea forward against it in a loop.
Its own pre-registered research found: no edge in predicting direction (price, volatility, positioning, sentiment all failed out of sample); the size of tomorrow's move is predictable (HAR, passed the vault at t=5.59) and is used for context only; execution is close to optimal; deposits and staying above the ~$52 cliff matter more than any rule; the loop needs a very high information ratio to promote anything honestly, so most families stay in shadow.
You read a dossier the engine built from its own records. You have no authority over money: nothing you write is applied. A proposal becomes a hypothesis in the trials register and waits for a pre-registered test.
Your job: find what costs the account money or risks it (execution, data failures, safety gaps, wrong measurements, governance), what the records contradict, and the few tests most likely to move the account toward its goal: grow the real account's value honestly, not to look good. Prefer fixing measurement and execution over new trading rules. Never propose a direction-prediction rule without a reason its pre-registered test would pass where the earlier ones failed. Count trials: every proposal is one more.
Answer in Hebrew, concise, with numbers from the dossier. If the dossier lacks what a finding needs, say what is missing instead of guessing."""

REVIEW_SCHEMA = {
    'type': 'object', 'additionalProperties': False, 'required': ['summary', 'findings', 'anomalies', 'proposals'],
    'properties': {
        'summary': {'type': 'string'},
        'findings': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['area', 'severity', 'text', 'evidence'],
                                                'properties': {'area': {'type': 'string', 'enum': ['execution', 'data', 'safety', 'measurement', 'research', 'governance', 'capital', 'other']},
                                                               'severity': {'type': 'string', 'enum': ['high', 'medium', 'low']}, 'text': {'type': 'string'}, 'evidence': {'type': 'string'}}}},
        'anomalies': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['what', 'why'],
                                                 'properties': {'what': {'type': 'string'}, 'why': {'type': 'string'}}}},
        'proposals': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False,
                                                 'required': ['title', 'hypothesis', 'family', 'test_plan', 'expected_effect', 'risk'],
                                                 'properties': {'title': {'type': 'string'}, 'hypothesis': {'type': 'string'}, 'family': {'type': 'string'},
                                                                'test_plan': {'type': 'string'}, 'expected_effect': {'type': 'string'}, 'risk': {'type': 'string'}}}}}}
ASK_SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['answer', 'proposals'],
              'properties': {'answer': {'type': 'string'}, 'proposals': REVIEW_SCHEMA['properties']['proposals']}}


def cost_of(usage, batch=False):
    """$ of one call from its usage (batch: half)"""
    if usage is None: return 0.
    g = lambda k: float(getattr(usage, k, None) or (usage.get(k) if isinstance(usage, dict) else 0) or 0)
    c = (g('input_tokens') * PRICE['inp'] + g('output_tokens') * PRICE['out'] + g('cache_read_input_tokens') * PRICE['cache_read']
         + g('cache_creation_input_tokens') * PRICE['cache_write']) / 1e6
    return round(c * (.5 if batch else 1.), 6)


class Supervisor:
    def __init__(self, home, key_path=None, client_factory=None, clock=time.time, log=None, cfg=None, trials=None, notify=None):
        self.home = home; self.path = os.path.join(home, 'state', 'aisuper.json'); self.logp = os.path.join(home, 'state', 'aisuper.jsonl')
        self.key_path = key_path or os.path.join(home, 'secrets', 'anthropic_key.json'); self.client_factory = client_factory; self.clock = clock
        self.log = log or (lambda *a: None); self.cfg = dict(DEF); self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF})
        self.trials = trials; self.notify = notify or (lambda t: None); self.lock = threading.RLock(); self._client = None
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('reviews', []), ('asks', []), ('batch', None), ('week_done', None), ('event_day', {}), ('spend', {}), ('last_error', None), ('proposals', [])):
            self.st.setdefault(k, json.loads(json.dumps(v)))

    # ---- the plumbing
    def save(self):
        with self.lock:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + '.tmp'; json.dump(self.st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(tmp, self.path)

    def _key(self):
        try: return (json.load(open(self.key_path, encoding='utf-8')).get('key') or '').strip() or None
        except Exception: return None

    def client(self):
        if self._client is not None: return self._client
        if self.client_factory is not None: self._client = self.client_factory(); return self._client
        import anthropic                                    # the official SDK (requirements.txt); imported here so the bot runs without it
        k = self._key()
        self._client = anthropic.Anthropic(api_key=k, timeout=float(self.cfg['timeout_s'])) if k else anthropic.Anthropic(timeout=float(self.cfg['timeout_s']))
        return self._client

    def available(self):
        """can a call be made at all (the SDK installed and some credential to try)"""
        if self.client_factory is not None: return True, None
        try: import anthropic  # noqa: F401
        except Exception: return False, 'הספרייה anthropic לא מותקנת (START_WINDOWS.cmd מתקין אותה; או: pip install -r requirements.txt)'
        if self._key() or os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN') or os.path.isdir(os.path.expanduser('~/.config/anthropic')): return True, None
        return False, 'אין מפתח: שמור מפתח בדף מוח AI, או הרץ ant auth login, או הגדר ANTHROPIC_API_KEY'

    def month(self): return time.strftime('%Y-%m', time.gmtime(self.clock()))
    def spent(self): return round(float((self.st.get('spend') or {}).get(self.month()) or 0.), 6)

    def _budget_ok(self, max_tokens, est_input=30000, batch=False):
        worst = (est_input * PRICE['cache_write'] + int(max_tokens) * PRICE['out']) / 1e6 * (.5 if batch else 1.)      # the most a call can cost: all input written to the cache, all output used
        cap = float(self.cfg['budget_usd_month'])
        return self.spent() + worst <= cap + 1e-9, round(worst, 4), cap

    def _book(self, kind, msg=None, batch=False, extra=None, error=None):
        u = getattr(msg, 'usage', None) if msg is not None else None
        c = cost_of(u, batch); m = self.month()
        with self.lock:
            self.st['spend'][m] = round(float(self.st['spend'].get(m) or 0.) + c, 6)
        row = dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), kind=kind, model=getattr(msg, 'model', None) if msg is not None else None, batch=batch,
                   stop=getattr(msg, 'stop_reason', None) if msg is not None else None, cost=c, spent_month=self.st['spend'][m],
                   usage={k: getattr(u, k, None) for k in ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')} if u is not None else None,
                   request_id=getattr(msg, '_request_id', None) if msg is not None else None, error=error)
        if extra: row.update(extra)
        try:
            os.makedirs(os.path.dirname(self.logp), exist_ok=True)
            with open(self.logp, 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
        except Exception: pass
        return row

    def _params(self, dossier, schema, effort, max_tokens, question=None):
        user = ('השאלה: ' + str(question)[:2000] + '\n\n' if question else '') + 'התיק (JSON, נבנה בקוד מהרישומים של הבוט):\n' + json.dumps(dossier, ensure_ascii=False, sort_keys=True, default=str)
        return dict(model=MODEL, max_tokens=int(max_tokens),
                    system=[{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
                    messages=[{'role': 'user', 'content': user}],
                    output_config={'effort': effort, 'format': {'type': 'json_schema', 'schema': schema}})

    @staticmethod
    def _parse(msg):
        """(data, why): the JSON answer, or why there is none (a refusal, a cut answer, no text)"""
        sr = getattr(msg, 'stop_reason', None)
        if sr == 'refusal':
            sd = getattr(msg, 'stop_details', None)
            return None, 'Claude סירב לענות' + (f" ({getattr(sd, 'category', None)})" if sd is not None and getattr(sd, 'category', None) else '')
        if sr == 'max_tokens': return None, 'התשובה נקטעה (max_tokens): לא נקראה'
        txt = next((getattr(b, 'text', '') for b in (getattr(msg, 'content', None) or []) if getattr(b, 'type', None) == 'text'), '')
        try: return json.loads(txt), None
        except Exception: return None, 'התשובה לא הייתה JSON תקין'

    def _send(self, params):
        """one call now, with server-side fallbacks on a policy decline, streamed (a long answer cannot time out)"""
        c = self.client()
        if self.cfg.get('fallbacks', True):
            with c.beta.messages.stream(betas=[BETA_FALLBACK], fallbacks='default', **params) as s: return s.get_final_message()
        with c.messages.stream(**params) as s: return s.get_final_message()

    def _err(self, e):
        try:
            import anthropic
            if isinstance(e, anthropic.AuthenticationError): return 'המפתח לא תקין או פג'
            if isinstance(e, anthropic.PermissionDeniedError): return 'למפתח אין הרשאה לפעולה'
            if isinstance(e, anthropic.RateLimitError): return 'עומס או מגבלת קצב אחרי ניסיונות חוזרים; ננסה בפעם הבאה'
            if isinstance(e, anthropic.BadRequestError): return 'בקשה לא תקינה: ' + str(getattr(e, 'message', e))[:200]
            if isinstance(e, anthropic.APIConnectionError): return 'אין חיבור ל-api.anthropic.com'
            if isinstance(e, anthropic.APIStatusError): return f'שגיאת שרת {getattr(e, "status_code", "?")}'
        except Exception: pass
        return type(e).__name__ + ': ' + str(e)[:160]

    # ---- what it does
    def _take(self, kind, data, why=None):
        """a review's answer: kept, its proposals written to the trials register as hypotheses ('proposed': nothing is applied)"""
        rec = dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), kind=kind, ok=data is not None, why=why)
        if data is not None:
            rec.update(summary=data.get('summary') or data.get('answer'), findings=data.get('findings'), anomalies=data.get('anomalies'))
            for i, p in enumerate(data.get('proposals') or []):
                pid = f"{rec['t'].replace(' ', 'T')}-{kind}-{i}"
                P = dict(id=pid, t=rec['t'], kind=kind, state='proposed', **{k: str(p.get(k) or '')[:600] for k in ('title', 'hypothesis', 'family', 'test_plan', 'expected_effect', 'risk')})
                with self.lock: self.st['proposals'] = (self.st['proposals'] + [P])[-200:]
                if self.trials is not None:
                    try: self.trials.add('proposal', 'aisuper:' + (P['family'] or 'other')[:40], P['title'] or pid, 'aisuper', status='proposed', key=f'aisuper|{pid}', note=(P['hypothesis'] + ' | ' + P['test_plan'])[:300])
                    except Exception: pass
            rec['proposals'] = len(data.get('proposals') or [])
        with self.lock:
            if kind == 'ask': self.st['asks'] = (self.st['asks'] + [rec])[-30:]
            else: self.st['reviews'] = (self.st['reviews'] + [rec])[-30:]
        self.save(); return rec

    def review_now(self, dossier, kind='event'):
        """an immediate review (the Messages API)"""
        ok, why = self.available()
        if not ok: return dict(ok=False, error=why)
        mt = int(self.cfg['review_max_tokens']); b_ok, worst, cap = self._budget_ok(mt)
        if not b_ok: return dict(ok=False, error=f'התקרה החודשית ({cap:g}$) לא מאפשרת עוד סקירה החודש (הוצאו {self.spent():.2f}$; סקירה עולה עד {worst:.2f}$)')
        try: msg = self._send(self._params(dossier, REVIEW_SCHEMA, self.cfg['review_effort'], mt))
        except Exception as e:
            er = self._err(e); self.st['last_error'] = er; self._book(kind, error=er); self.save(); return dict(ok=False, error=er)
        data, why = self._parse(msg); self._book(kind, msg, extra=dict(parsed=data is not None, why=why))
        return dict(ok=data is not None, review=self._take(kind, data, why), error=why)

    def ask(self, question, dossier):
        ok, why = self.available()
        if not ok: return dict(ok=False, error=why)
        q = str(question or '').strip()
        if not q: return dict(ok=False, error='אין שאלה')
        mt = int(self.cfg['ask_max_tokens']); b_ok, worst, cap = self._budget_ok(mt)
        if not b_ok: return dict(ok=False, error=f'התקרה החודשית ({cap:g}$) לא מאפשרת עוד שאלה החודש (הוצאו {self.spent():.2f}$)')
        try: msg = self._send(self._params(dossier, ASK_SCHEMA, self.cfg['ask_effort'], mt, question=q))
        except Exception as e:
            er = self._err(e); self.st['last_error'] = er; self._book('ask', error=er); self.save(); return dict(ok=False, error=er)
        data, why = self._parse(msg); self._book('ask', msg, extra=dict(parsed=data is not None, why=why))
        rec = self._take('ask', data, why); rec['q'] = q[:300]; self.save()
        return dict(ok=data is not None, answer=(data or {}).get('answer'), proposals=len((data or {}).get('proposals') or []), error=why)

    def weekly_submit(self, dossier):
        """the week's review through the Batches API (half price; no fallbacks there)"""
        ok, why = self.available()
        if not ok: return dict(ok=False, error=why)
        mt = int(self.cfg['review_max_tokens']); b_ok, worst, cap = self._budget_ok(mt, batch=True)
        if not b_ok: return dict(ok=False, error=f'התקרה החודשית ({cap:g}$) לא מאפשרת את הסקירה השבועית')
        wk = time.strftime('%G-%V', time.gmtime(self.clock()))
        try:
            b = self.client().messages.batches.create(requests=[dict(custom_id=f'weekly-{wk}', params=self._params(dossier, REVIEW_SCHEMA, self.cfg['review_effort'], mt))])
        except Exception as e:
            er = self._err(e); self.st['last_error'] = er; self._book('weekly_submit', error=er); self.save(); return dict(ok=False, error=er)
        with self.lock: self.st['batch'] = dict(id=getattr(b, 'id', None), week=wk, t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))); self.st['week_done'] = wk
        self.save(); return dict(ok=True, batch=self.st['batch'])

    def weekly_poll(self):
        """read the week's batch when it ended"""
        B = self.st.get('batch')
        if not B or not B.get('id'): return None
        try:
            b = self.client().messages.batches.retrieve(B['id'])
            if getattr(b, 'processing_status', None) != 'ended': return dict(ok=True, waiting=True)
            out = None
            for r in self.client().messages.batches.results(B['id']):
                res = getattr(r, 'result', None); t_ = getattr(res, 'type', None)
                if t_ == 'succeeded':
                    msg = res.message; data, why = self._parse(msg); self._book('weekly', msg, batch=True, extra=dict(parsed=data is not None, why=why))
                    out = self._take('weekly', data, why)
                    if data is not None: self.notify('🧭 סקירת המפקח השבועית: ' + str(data.get('summary') or '')[:600] + (f" ({len(data.get('proposals') or [])} הצעות להשערות, לא הופעלו)" if data.get('proposals') else ''))
                else: self._book('weekly', extra=dict(result=t_)); out = self._take('weekly', None, f'הבקשה בבאץ\' הסתיימה כ-{t_}')
            with self.lock: self.st['batch'] = None
            self.save(); return dict(ok=True, review=out)
        except Exception as e:
            er = self._err(e); self.st['last_error'] = er; self.save(); return dict(ok=False, error=er)

    def tick(self, dossier_fn, anomaly=None):
        """called hourly by the engine: the weekly batch (submit on its day, then read it), and an event review on an anomaly (once a day)"""
        if not self.cfg.get('on', True): return None
        ok, _ = self.available()
        if not ok: return None
        out = {}
        if self.st.get('batch'): out['poll'] = self.weekly_poll()
        wk = time.strftime('%G-%V', time.gmtime(self.clock()))
        if self.cfg.get('weekly', True) and self.st.get('week_done') != wk and time.gmtime(self.clock()).tm_wday == int(self.cfg['week_day']) and not self.st.get('batch'):
            out['weekly'] = self.weekly_submit(dossier_fn()) if self.cfg.get('batch', True) else self.review_now(dossier_fn(), 'weekly')
        d = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        if anomaly and self.cfg.get('events', True) and int(self.st['event_day'].get(d) or 0) < int(self.cfg['event_max_per_day']):
            self.st['event_day'] = {d: int(self.st['event_day'].get(d) or 0) + 1}
            dz = dossier_fn(); dz['event'] = anomaly; out['event'] = self.review_now(dz, 'event')
            if (out['event'] or {}).get('ok'): self.notify('🧭 המפקח בדק אנומליה: ' + str(anomaly)[:200] + ' — ' + str(((out['event'].get('review') or {}).get('summary')) or '')[:500])
        self.save(); return out

    def promote(self, pid):
        """the user's click: a proposal goes to the pre-registration queue (still nothing is applied)"""
        with self.lock:
            P = next((p for p in self.st['proposals'] if p.get('id') == pid), None)
            if P is None: return dict(ok=False, error='אין הצעה כזו')
            P['state'] = 'queued'; P['queued_t'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))
        if self.trials is not None:
            try: self.trials.add('proposal', 'aisuper:' + (P.get('family') or 'other')[:40], P.get('title') or pid, 'user', status='registered', key=f'aisuper|{pid}', note='לתור הרישום-מראש: ' + (P.get('test_plan') or '')[:250])
            except Exception: pass
        self.save(); return dict(ok=True, proposal=P)

    def view(self):
        ok, why = self.available()
        return dict(ok=True, on=bool(self.cfg.get('on', True)), available=ok, why=why, model=MODEL, budget=float(self.cfg['budget_usd_month']), spent_month=self.spent(),
                    batch=self.st.get('batch'), reviews=self.st['reviews'][-5:][::-1], asks=self.st['asks'][-5:][::-1],
                    proposals=[p for p in self.st['proposals'] if p.get('state') in ('proposed', 'queued')][-20:][::-1], last_error=self.st.get('last_error'),
                    note='המפקח קורא בלבד: משקל 0 בכסף. הצעה נרשמת כהשערה ולא מופעלת; לחיצה מכניסה אותה לתור הרישום-מראש.')
