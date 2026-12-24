"""V0.11 stage 1, batch F4 (FB-15): the critical-event outbox.

The field report: Telegram is not configured on the owner's computer, so stops, engine errors, integrity alarms and real-money losses were
pushed nowhere. Until now engine.tg() put a message on a bounded in-memory queue only when Telegram was configured: without it the message was
dropped at once, and with it a message that failed twice was dropped too (a restart lost the queue).

Here a critical event is kept until a channel delivers it:
  put()      the event goes to state/outbox.json (written atomically) with its kind, text and time; a repeat of the same text within
             DEDUP_S is counted on the first one, not added again;
  pump()     each unsent event is tried on the channel when its next try is due; a failure is counted and the next try backs off
             (RETRY_S doubling up to MAX_RETRY_S); without a configured channel nothing is tried and every event waits;
  view()     what the pages show: whether a channel works, the unsent events (newest first) and the last few sent. While events wait and
             no channel works, every page shows them (ui.js reads /api/bar) and the control page prompts the setup with a test button.
The outbox sends nothing but the text it was given, to the owner's own channel; it never places, changes or cancels an order.
Stdlib only."""
import json, os, threading, time

RETRY_S = 30.
MAX_RETRY_S = 1800.
DEDUP_S = 600.
QUEUED_S = 120.         # an event also handed to the engine's Telegram queue waits this long for the queue's delivery before the outbox sends it
KEEP_SENT = 50
MAX_UNSENT = 500
# F4 fix round: one pump sends at most PUMP_MAX events, GAP_S apart (Telegram takes about one message a second to a chat); the setup and test
# buttons send at most FORCE_MAX in their own request and leave the rest due for the outbox's loop
PUMP_MAX = 20
GAP_S = 1.
FORCE_MAX = 10
KINDS_HE = dict(halt='עצירה', engine='תקלה במנוע', integrity='התראת שלמות', loss='הפסד בכסף אמיתי', money='נתיב הכסף', owner='דולרים בלי בעלים', other='התראה',
                state='מצב מסחר', reply='תשובה לפקודה מהטלפון',
                decision='החלטה יומית שלא בוצעה', plan_burn='התוכנית לא מגיעה למבצע', foreign='פעילות שאינה שלך בחשבון', drill='תרגיל שנכשל', data='נתונים')      # V0.11 S2D (X3, X5, X7)
# V0.11 stage 2 (S2A, M3): the minimal priority outbox. With prio on (the engine turns it on while enforce.phone is not 'off'), the due events go
# out state changes and money alerts first, then the rest, each class oldest first; off = stage 1 (oldest first). X3 completes it in B5.
PRIO = dict(halt=0, state=0, money=0, loss=0, integrity=0, reply=0, foreign=0, decision=0, plan_burn=0, owner=1, engine=1, drill=1, data=1, other=2)


class Outbox:
    def __init__(self, path, send=None, configured=None, log=None, clock=time.time):
        """path: the JSON file; send(text) -> raises or returns (ok, error); configured() -> True when a channel is set up"""
        self.path = path; self.send = send; self.configured = configured or (lambda: False); self.log = log or (lambda *a: None); self.clock = clock; self.prio = False
        self.lock = threading.RLock(); self.st = dict(unsent=[], sent=[], seq=0, last_ok=None, last_err=None, last_try=None)
        try:
            o = json.load(open(path, encoding='utf-8'))
            if isinstance(o, dict) and isinstance(o.get('unsent'), list): self.st.update(o)
        except Exception: pass

    def _save(self):
        try:
            d = os.path.dirname(self.path); os.makedirs(d, exist_ok=True); tmp = f'{self.path}.tmp{os.getpid()}'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.st, f, ensure_ascii=False); f.flush(); os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except Exception as e: self.log('outbox save', type(e).__name__)

    def put(self, kind, text, queued=False, note=''):
        """keeps one critical event until a channel delivers it; returns its record. queued: the engine's Telegram queue has it too (its
        delivery calls delivered(); the outbox sends it only when that has not happened within QUEUED_S). note (V0.11 S2D fix round): a line
        about the event (over the budget, fired before) that is added when it is sent and is not a part of what makes two events the same"""
        now = float(self.clock()); text = str(text)
        with self.lock:
            for e in reversed(self.st['unsent']):
                if e['text'] == text and now - float(e['t']) <= DEDUP_S:
                    e['n'] = int(e.get('n') or 1) + 1; e['last'] = round(now, 1)
                    if note: e['note'] = str(note)
                    self._save(); return e
            self.st['seq'] = int(self.st.get('seq') or 0) + 1
            e = dict(id=self.st['seq'], kind=str(kind or 'other'), text=text, t=round(now, 1), ts=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(now)), tries=0, next=round(now + QUEUED_S, 1) if queued else 0., n=1)       # due at once, or after the queue's grace
            if note: e['note'] = str(note)
            self.st['unsent'].append(e)
            if len(self.st['unsent']) > MAX_UNSENT:          # the oldest beyond the bound are counted, never silently lost
                drop = self.st['unsent'][:-MAX_UNSENT]; self.st['unsent'] = self.st['unsent'][-MAX_UNSENT:]; self.st['dropped'] = int(self.st.get('dropped') or 0) + len(drop)
            self._save(); return e

    def ingest(self, path):
        """events another process kept for this outbox (the guardian: state/outbox_in.jsonl, one JSON line each), read from where the last
        call stopped; returns how many were added"""
        with self.lock:              # F4 fix round: one reader at a time (the page's view and the loop read it together: each line was kept twice, ×2)
            try: sz = os.path.getsize(path)
            except OSError: return 0
            off = int(self.st.get('in_off') or 0)
            if sz < off: off = 0                       # the file was replaced
            if sz == off: return 0
            n = 0
            try:
                with open(path, 'rb') as f: f.seek(off); data = f.read(); end = off + len(data)
                if not data.endswith(b'\n'): cut = data.rfind(b'\n') + 1; data = data[:cut]; end = off + cut       # a line still being written waits
                for ln in data.decode('utf-8', 'replace').splitlines():
                    try: o = json.loads(ln)
                    except Exception: continue
                    if o.get('text'): self.put(str(o.get('kind') or 'other'), '🛡 ' + str(o['text']) if not str(o['text']).startswith('🛡') else str(o['text'])); n += 1
                self.st['in_off'] = end; self._save()
            except Exception as e: self.log('outbox ingest', type(e).__name__)
            return n

    def delivered(self, text):
        """the engine's queue delivered a message: an unsent event whose text it carries leaves the outbox (as sent)"""
        text = str(text)
        with self.lock:
            hit = [e for e in self.st['unsent'] if e['text'] and e['text'] in text]
            if not hit: return 0
            now = round(float(self.clock()), 1)
            self.st['unsent'] = [e for e in self.st['unsent'] if not any(e is h for h in hit)]
            self.st['sent'] = (self.st.get('sent') or [])[-(KEEP_SENT - len(hit)):] + [dict(h, sent=now, by='queue') for h in hit]; self.st.update(last='ok', last_ok=now, last_err=None)
            self._save(); return len(hit)

    def mark(self, ok, err=None):
        """the result of a send made outside the outbox (the setup's or the test button's message): the channel works or does not"""
        with self.lock:
            now = round(float(self.clock()), 1)
            if ok: self.st.update(last='ok', last_ok=now, last_err=None)
            else: self.st.update(last='err', last_err=dict(t=now, error=str(err)[:160]))
            self._save()

    def pump(self, force=False, limit=None, gap=0., sleep=time.sleep):
        """tries every unsent event whose next try is due (force: all of them now, the test button); returns how many were delivered.
        F4 fix round: at most `limit` events, oldest first, `gap` seconds apart; a forced pump makes the rest due now (the loop sends them)."""
        if not self.send or not self.configured(): return 0
        now = float(self.clock()); n = 0
        with self.lock:
            due = [e for e in self.st['unsent'] if force or float(e.get('next') or 0) <= now]
            if self.prio: due.sort(key=lambda e: (PRIO.get(str(e.get('kind') or 'other'), 2), int(e.get('id') or 0)))      # V0.11 S2A: state changes and money alerts first
            if limit is not None and len(due) > int(limit):
                if force:
                    for e in due[int(limit):]: e['next'] = 0.          # due at once (as a new event), for the loop
                due = due[:int(limit)]
        for i, e in enumerate(due):
            with self.lock:              # F4 fix round: the queue may have delivered it meanwhile (delivered()): not sent twice
                if not any(u['id'] == e['id'] for u in self.st['unsent']): continue
            if i and gap > 0: sleep(gap)
            txt = e['text'] + (f" (×{e['n']})" if int(e.get('n') or 1) > 1 else '') + str(e.get('note') or '') + (f"\n(נשמר ב-{e['ts']} UTC ונשלח באיחור)" if now - float(e['t']) > 120 else '')
            try:
                r = self.send(txt); ok, err = (r if isinstance(r, tuple) else (True, None))
            except Exception as x: ok, err = False, type(x).__name__
            with self.lock:
                self.st['last_try'] = round(now, 1)
                if ok:
                    self.st['unsent'] = [u for u in self.st['unsent'] if u['id'] != e['id']]
                    self.st['sent'] = (self.st.get('sent') or [])[-(KEEP_SENT - 1):] + [dict(e, sent=round(now, 1), by='outbox')]; self.st['last_ok'] = round(now, 1); self.st['last_err'] = None; self.st['last'] = 'ok'; n += 1
                else:
                    e['tries'] = int(e.get('tries') or 0) + 1; e['next'] = round(now + min(MAX_RETRY_S, RETRY_S * 2 ** (e['tries'] - 1)), 1); e['err'] = str(err)[:160]
                    self.st['last_err'] = dict(t=round(now, 1), error=str(err)[:160]); self.st['last'] = 'err'
        if due:
            with self.lock: self._save()
        return n

    def sent_itself(self, eid):
        """F4 fix round: the outbox already sent event `eid` itself (the Telegram queue was slower than QUEUED_S): the queue does not send it again"""
        with self.lock: return any(e.get('by') == 'outbox' and e.get('id') == eid for e in self.st.get('sent') or [])

    def due_count(self):
        """how many unsent events are due now (the loop comes back sooner while some wait)"""
        now = float(self.clock())
        with self.lock: return sum(1 for e in self.st['unsent'] if float(e.get('next') or 0) <= now)

    def working(self):
        """a channel is configured and its last attempt did not fail"""
        if not self.configured(): return False
        return self.st.get('last') != 'err'

    def view(self, n=20):
        with self.lock:
            un = list(self.st['unsent']); se = list(self.st.get('sent') or [])
        return dict(configured=bool(self.configured()), working=self.working(), unsent=len(un), items=[dict(id=e['id'], kind=e['kind'], he=KINDS_HE.get(e['kind'], e['kind']), text=(e['text'] + str(e.get('note') or ''))[:300], ts=e['ts'], tries=e.get('tries'), n=e.get('n'), err=e.get('err')) for e in un[::-1][:n]],
                    sent=[dict(id=e['id'], kind=e['kind'], text=e['text'][:200], ts=e['ts'], sent=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(float(e['sent'])))) for e in se[::-1][:10]],
                    last_ok=self.st.get('last_ok'), last_err=self.st.get('last_err'), dropped=int(self.st.get('dropped') or 0))

    def banner(self):
        """the line every page shows while critical events wait (None when nothing waits or a channel delivers them)"""
        v = self.view(1)
        if not v['unsent']: return None
        why = 'טלגרם לא מוגדר' if not v['configured'] else ('הערוץ לא עונה' if not v['working'] else 'נשלחות')
        if v['configured'] and v['working']: return None
        return dict(unsent=v['unsent'], why=why, last=(v['items'][0] if v['items'] else None), configured=v['configured'])
