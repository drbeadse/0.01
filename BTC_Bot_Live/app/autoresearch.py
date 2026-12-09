"""9.9.14 (the last track of the plan): research that runs by itself, with no outside model and no key.

Until now a question the bot raised about itself waited for a person: "a miss to research" was a line on a page, an idea that passed in
the factory had no follow-up, and nobody re-ran the execution study. This module keeps ONE queue of such questions, answers one a day
with the tools the bot already has, writes down what was asked and what came out, and sends one summary a week.

Where questions come from (found by itself, once each):
  miss        a family of the loop that failed its test but is ahead of V7 forward (verdict "פספוס לחקירה");
  neighbours  an idea that passed in the factory: its neighbours on the parameter grid are added to the factory's own queue, so a
              result that holds only at one exact setting shows itself;
  part_edge   a part of the board that won at least 65% of 10 or more contradictions;
  exec        the execution study (execlearn.py), again every 30 days and whenever 20 new real fills came in;
  degraded    a family whose live result fell under what its test promised (the decay watch).

What answering means, by kind (each handler is given by the engine; a kind with no handler stays waiting and says so):
  miss        when the family's rule can be replayed: the same comparison against V7 on the three years before the live period, which
              the live result never saw. Ahead there too (t >= 2) = "worth a pre-registered test"; otherwise "the live lead is not
              in the history: probably the period". A family with no replay is looked at again after 28 more live days;
  neighbours  the ideas are added; the factory tests one idea a day by its own gate;
  part_edge   a note: the one decision (consensus.one) already gives that part more weight; nothing else changes;
  exec        the study is run and its recommendation kept;
  degraded    the family's route check and its numbers are written down for the user.

Nothing here moves money, changes a rule or approves anything: the strongest thing an answer can do is add an idea to the factory's
test queue or put a line in the weekly summary."""
import json, os, time

KINDS = dict(v7lab='שדרוגי V7', plan='תכנון הצעדים', miss='פספוס למחקר', neighbours='שכנים של רעיון שעבר', part_edge='חלק שמנצח בסתירות', exec='מחקר הביצוע', degraded='משפחה שנחלשה')


class Research:
    def __init__(self, home, clock=time.time, log=None):
        self.home = home; self.path = os.path.join(home, 'state', 'research.json'); self.logp = os.path.join(home, 'state', 'research_log.jsonl'); self.clock = clock; self.log = log or (lambda *a: None)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('items', {}), ('last_run', None), ('last_digest', None), ('n_done', 0)): self.st.setdefault(k, v)

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False, default=str)
        os.replace(self.path + '.tmp', self.path)

    def today(self): return time.strftime('%Y-%m-%d', time.gmtime(self.clock()))

    def add(self, kind, key, text, data=None, not_before=None):
        """One question per (kind, key). Returns True when it is new."""
        if kind not in KINDS: return False
        i = f'{kind}:{key}'
        if i in self.st['items']: return False
        self.st['items'][i] = dict(id=i, kind=kind, key=str(key), text=str(text)[:300], data=data or {}, added=self.today(), state='waiting', not_before=not_before, tries=0)
        return True

    def collect(self, src):
        """src: dict(misses=[{family, why}], passed_ideas=[{id, text}], record=[consensus record rows], degraded=[{family, why}],
        exec=dict(last=day or None, fills=n)). Adds what is new; returns how many."""
        n = 0
        for m in src.get('misses') or []: n += self.add('miss', m['family'], f"{m.get('label') or m['family']}: {m.get('why') or ''}", dict(family=m['family']))
        for i in src.get('passed_ideas') or []: n += self.add('neighbours', i['id'], f"השכנים של: {i.get('text') or i['id']}", dict(id=i['id']))
        for r in src.get('record') or []:
            if int(r.get('contra_n') or 0) >= 10 and float(r.get('contra_pct') or 0) >= 65: n += self.add('part_edge', r['src'], f"{r.get('label') or r['src']} ניצח ב-{r['contra_pct']}% מ-{r['contra_n']} סתירות", dict(src=r['src']))
        for d in src.get('degraded') or []: n += self.add('degraded', f"{d['family']}@{self.today()[:7]}", f"{d.get('label') or d['family']}: {d.get('why') or 'נחלש מול מה שהמבחן הבטיח'}", dict(family=d['family']))
        ex = src.get('exec')
        if ex is not None:
            last = ex.get('last'); fills = int(ex.get('fills') or 0); prev = int(self.st.get('exec_fills') or 0)
            due = last is None or (time.mktime(time.strptime(self.today(), '%Y-%m-%d')) - time.mktime(time.strptime(str(last)[:10], '%Y-%m-%d'))) >= 30 * 86400 or fills - prev >= 20
            if due and self.add('exec', self.today(), 'מחקר הביצוע: כמה זמן פקודה צריכה לחכות כלימיט', dict(fills=fills)): self.st['exec_fills'] = fills; n += 1
        if n: self.save()
        return n

    def queue(self):
        order = dict(exec=0, v7lab=0, degraded=1, miss=2, plan=2, neighbours=3, part_edge=4); t = self.today()
        q = [x for x in self.st['items'].values() if x['state'] == 'waiting' and (not x.get('not_before') or x['not_before'] <= t)]
        return sorted(q, key=lambda x: (order.get(x['kind'], 9), x['added'], x['id']))

    def run_one(self, handlers):
        """One question a day. handlers: {kind: fn(item) -> dict(verdict, text, again_in_days=None, data=None)}."""
        t = self.today()
        if self.st.get('last_run') == t: return None
        q = self.queue()
        if not q: return None
        it = q[0]; fn = (handlers or {}).get(it['kind']); it['tries'] += 1; self.st['last_run'] = t
        if fn is None: res = dict(verdict='ממתין', text='אין עדיין כלי שעונה על שאלה כזו לבד', again_in_days=30)
        else:
            try: res = fn(it) or dict(verdict='ממתין', text='אין תשובה', again_in_days=7)
            except Exception as e: res = dict(verdict='נכשל', text=f'{type(e).__name__}: {str(e)[:160]}', again_in_days=7)
        again = res.get('again_in_days')
        if again and it['tries'] < 6:
            it['not_before'] = time.strftime('%Y-%m-%d', time.gmtime(self.clock() + float(again) * 86400)); it['last'] = dict(day=t, verdict=res.get('verdict'), text=res.get('text'))
        else: it.update(state='done', done=t, verdict=res.get('verdict'), result=res.get('text')); self.st['n_done'] += 1
        row = dict(day=t, id=it['id'], kind=it['kind'], kind_he=KINDS[it['kind']], question=it['text'], verdict=res.get('verdict'), answer=res.get('text'), data=res.get('data'), final=it['state'] == 'done')
        os.makedirs(os.path.dirname(self.logp), exist_ok=True)
        with open(self.logp, 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
        self.save(); self.log('research', it['id'], res.get('verdict')); return row

    def read_log(self, n=60):
        out = []
        try:
            with open(self.logp, encoding='utf-8') as f:
                for ln in f:
                    try: out.append(json.loads(ln))
                    except Exception: continue
        except OSError: pass
        return out[-n:]

    def digest(self, weekday=0):
        """Once a week (Monday): the lines of the last 7 days as one message, or None."""
        t = self.today(); tm = time.gmtime(self.clock())
        if tm.tm_wday != weekday or self.st.get('last_digest') == t: return None
        cut = time.strftime('%Y-%m-%d', time.gmtime(self.clock() - 7 * 86400)); rows = [r for r in self.read_log(200) if r['day'] > cut]
        self.st['last_digest'] = t; self.save()
        if not rows: return None
        w = sum(1 for x in self.st['items'].values() if x['state'] == 'waiting')
        return '🔬 המחקר שרץ לבד, השבוע:\n' + '\n'.join(f"• {r['kind_he']}: {r['question'][:90]} ← {r['verdict']}: {str(r['answer'])[:140]}" for r in rows[-8:]) + f'\nבתור: {w} שאלות.'

    def view(self):
        it = sorted(self.st['items'].values(), key=lambda x: (x['state'] != 'waiting', x['added']), reverse=False)
        return dict(waiting=[x for x in it if x['state'] == 'waiting'][:40], done=[x for x in it if x['state'] == 'done'][-40:][::-1], log=self.read_log(40)[::-1], n_done=self.st['n_done'],
                    last_run=self.st.get('last_run'), kinds=KINDS)
