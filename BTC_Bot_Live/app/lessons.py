"""9.9.24: the error loop. Every error and every missed opportunity becomes a LESSON with a life cycle, and a lesson in force changes
what the bot does next time - so the same failure is counted when it happens twice.

Until now the errors page, the missed report, the opportunity audit and the loop page were things to read. Nothing in them changed a
weight, an order condition or a size (the two exceptions: the one-day forecast's shrink, and the slow road through the factory).

A lesson:  id, key (its signature: source, gate code or error tag, sleeve, frame), src (gap | errors | missed | loop | measure | test |
           factory | twin), effect, value, kind, evidence, status, samples.
  effect   block_entry | size_mult | min_edge   -> these can only make the bot do LESS: kind = 'tighten'
           gate_relax | weight_mult | target    -> these can make it do more or differently: kind = 'expand'
           report                               -> nothing automatic: a finding a person should read (kind = 'report')
  The kind is decided by this table and the value alone (classify), never by judgement: a size factor above 1 is 'expand', and a
  weight multiplier is 'expand' even when it is below 1 (taking weight from a bearish part raises exposure).
  samples  one number per event, positive when applying the lesson would have HELPED at that event (a loss avoided, a gain let
           through), each with its time and its own id, so an event is never counted twice and the evidence after a date can be told
           from the evidence before it.
Life:  proposed -> (evidence: n >= min_n and t >= the bar for the number of lessons tried, measure.t_required)
           mode a: a tightening lesson is in force at once (status active); an expanding one runs in shadow first
           mode c: every lesson runs in shadow first                      (the default after the upgrade: real money as in 9.9.23)
       shadow -> ready, on the events AFTER it entered shadow only: enough of them, enough days, t over the bar
       ready -> promoted ONLY by promote(id, by='user'): a click on the page. Nothing in this file promotes by itself.
       in force (active, promoted) and its own record turns significantly against it -> a proposal to retire; retiring is a click.
The mode is chosen with a click (no phrase). A lesson never touches a sale or an exit, never stops the account, and the executor's
override 'lessons' lifts every block. V0.11 (S0-20, lessons.core_exempt, default on): a lesson never touches the core either. The core is
V7's tested route, not a learnable sleeve: '*' means the four other sleeves, and a block, size or min_edge lesson on the core is kept and
listed but never in the plan (V0.10: a '*' min_edge lesson with no measured edge blocked V7's own core buys).
The executor only reads plan(): entry blocks, size factors (0..1), the few rule gates a promoted lesson may lift (gapaudit.RELAXABLE),
weight multipliers for the consensus (after promotion) and which measured targets are promoted.
"Not twice": a new failure of a signature whose lesson is already in force raises repeat.count and an alert."""
import os, json, time, math

TIGHTEN = ('block_entry', 'size_mult', 'min_edge')
EXPAND = ('gate_relax', 'weight_mult', 'target')
STATUS_HE = dict(proposed='הוצע', shadow='בצל', ready='מוכן לקידום', active='בתוקף (מצב a)', promoted='בתוקף (קידמת)', retired='פרש', advice='לקריאה')
KIND_HE = dict(tighten='מהדק', expand='מרחיב', report='דיווח')
SRC_HE = dict(gap='פער ביצוע', errors='טעויות עסקה', missed='פספוסים', loop='מעגל', measure='מדידה', test='בדיקות', factory='מפעל', twin='תאום נמדד', opps='הזדמנויות')
DEF = dict(mode='c', min_n=30, shadow_min_n=20, shadow_min_days=14, max_samples=3000, block_share_alert=.5, core_exempt=True, load_failclosed=True,
           t_cases=True, t_min_n=5, sd_floor_rel=.5)        # V0.11 stage 1 (FB-5): the evidence counts independent cases (cases()), with a floor and a minimum
NONCORE = ('bid', 'swing', 'harvest', 'lab')      # V0.11 (S0-20): what '*' means while core_exempt is on (never the core: V7's own route)
RELAXABLE = ('event_window', 'rule_a1_core0', 'rule_a2_cap', 'rule_d1_surprise')        # the same four as gapaudit.RELAXABLE (the test holds them equal)
SLEEVES = ('core', 'bid', 'swing', 'harvest', 'lab', '*')


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)             # the same bar as measure.t_required / superaudit.t_required


def classify(effect, value=None):
    """tighten / expand / report, from the effect and its value alone"""
    if effect == 'block_entry' or effect == 'min_edge': return 'tighten'
    if effect == 'size_mult':
        try: return 'tighten' if 0. <= float(value) <= 1. else 'expand'
        except Exception: return 'expand'
    if effect in EXPAND: return 'expand'
    return 'report'


def stats(vals):
    """n, mean and t of a list of numbers (t = None with fewer than 2, or no spread)"""
    v = [float(x) for x in vals if x is not None and x == x]; n = len(v)
    if not n: return dict(n=0, mean=None, t=None)
    m = sum(v) / n
    if n < 2: return dict(n=n, mean=m, t=None)
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    return dict(n=n, mean=m, t=(m / (sd / math.sqrt(n)) if sd > 0 else None))


def case_of(L, eid, rec):
    """V0.11 stage 1 (FB-5, lessons.t_cases): the independent case a stored sample belongs to, read from the sample's id and its source,
    so the lessons already on disk are judged the same way without being fed again:
      errors  (a track's closed lots, id name:track:t0:t1): the lots one sale closed (the same exit minute t1) are one case; V0.10 counted
              each lot of one sale as its own event, so ten lots of one exit made ten nearly equal samples and a t of 24;
      measure (id tf:usd:since:n, one cumulative mean a day): every day's mean of the same window is the same window again: one case;
      gap     (one block a bar): the blocks of one gate in the same hour are one market moment: one case;
      the rest (twins, ...): each sample is its own case."""
    src = L.get('src'); e = str(eid)
    if src == 'errors' and str(L.get('key') or '').startswith('errors:') and L.get('effect') == 'size_mult' and len(e) > 17 and e[-17] == ':': return 'x:' + e[-16:]
    if src == 'measure' and ':' in e: return e.rsplit(':', 1)[0]
    if src == 'gap':
        try: return 'h%d' % int(float(rec[0]) // 3600)
        except Exception: return e
    return e


def cases(items, min_n=5, sd_floor_rel=.5):
    """V0.11 stage 1 (FB-5): n, mean and t over INDEPENDENT cases. items: [(time, benefit, case)]. A case's value is the mean of its
    samples; n is the number of cases; t is None under min_n cases (V0.10: t=-62.35 on n=3); the spread used is at least sd_floor_rel times
    the mean absolute case value (a standard error floor: a run of equal outcomes is not infinite evidence); and t is never stronger than
    the naive t over the single samples (stats(), V0.10's number), so cutting the double counting can only remove evidence, never add a
    pass. mean and t carry the same sign by construction, and the text of a lesson is written from them (Loop._say)."""
    raw = stats([b for t, b, c in items]); g = {}
    for t, b, c in items:
        if b is None or b != b: continue
        g.setdefault(c, []).append(float(b))
    v = [sum(x) / len(x) for x in g.values()]; n = len(v)
    if not n: return dict(n=0, mean=None, t=None, n_samples=raw['n'])
    m = sum(v) / n
    if n < max(2, int(min_n)) or raw['t'] is None: return dict(n=n, mean=m, t=None, n_samples=raw['n'])
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)); sd = max(sd, float(sd_floor_rel) * sum(abs(x) for x in v) / n)
    if sd <= 0: return dict(n=n, mean=m, t=None, n_samples=raw['n'])
    t = m / (sd / math.sqrt(n)); t = math.copysign(min(abs(t), abs(raw['t'])), t) if t else 0.
    return dict(n=n, mean=m, t=t, n_samples=raw['n'])


def _feed(fn):
    """a feed reads another module's report: whatever it is given, it never raises into the daily job; what went wrong is kept for the page"""
    def run(self, *a, **k):
        try: return fn(self, *a, **k)
        except Exception as e:
            self.st.setdefault('feed_errors', []).append(dict(t=round(self.clock()), feed=fn.__name__, error=f'{type(e).__name__}: {e}'[:200])); self.st['feed_errors'] = self.st['feed_errors'][-20:]; return 0
    run.__name__ = fn.__name__; run.__doc__ = fn.__doc__; return run


class Loop:
    def __init__(self, home, cfg=None, clock=time.time):
        self.home = home; self.cfg = dict(DEF); self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF and v is not None}); self.clock = clock
        self.path = os.path.join(home, 'state', 'lessons', 'lessons.json'); self.st = self._load()

    # ---------- persistence
    def _load(self):
        # V0.11 (S0-15): a lessons.json that exists and cannot be read is not 'no lessons': load_error says so (the engine then blocks the
        # entries of the sleeves other than the core, with a message), and the file is copied aside before the next save writes over it
        # B5 fix round (lessons.load_failclosed, default on): all of this is behind the switch (off = V0.10: an empty state in silence, and the
        # next save wrote over the file); the file is read again at each plan() until it reads (_retry_load), and save() never writes over it
        self.load_error = None
        try: s = json.load(open(self.path, encoding='utf-8'))
        except FileNotFoundError: s = {}
        except Exception as e:
            s = {}; self.load_error = f'{type(e).__name__}: {e}'[:200]
            if not self.cfg.get('load_failclosed', True): self.load_error = None
            else:
                try:
                    with open(self.path, 'rb') as f_, open(self.path + '.bad-' + time.strftime('%Y%m%d%H%M%S', time.gmtime()), 'wb') as g_: g_.write(f_.read())
                except Exception: pass
        s.setdefault('mode', self.cfg['mode'] if self.cfg['mode'] in ('a', 'c') else 'c'); s.setdefault('lessons', {}); s.setdefault('seq', 0); s.setdefault('log', []); s.setdefault('alerts', []); s.setdefault('mode_by', 'ברירת מחדל')
        return s

    def _retry_load(self):
        """V0.11 (B5 fix round, lessons.load_failclosed): while lessons.json could not be read when the loop was made, it is read again (at
        each plan(), so the engine sees it within a minute). Once it reads (repaired, a lock gone, or deleted: a fresh start), its state
        replaces the empty one and load_error ends. B5 read it once: a repaired file kept the sleeves other than the core blocked until a
        restart, and the next save wrote the empty state over it (after a restart the lessons were gone, with no alert)."""
        if not getattr(self, 'load_error', None) or not self.cfg.get('load_failclosed', True): return False
        try:
            with open(self.path, encoding='utf-8') as f_: s = json.load(f_)
        except FileNotFoundError: s = {}
        except Exception as e: self.load_error = f'{type(e).__name__}: {e}'[:200]; return False
        if not isinstance(s, dict): self.load_error = f'not an object ({type(s).__name__})'; return False
        for k_, v_ in (('mode', self.cfg['mode'] if self.cfg['mode'] in ('a', 'c') else 'c'), ('lessons', {}), ('seq', 0), ('log', []), ('alerts', []), ('mode_by', 'ברירת מחדל')): s.setdefault(k_, v_)
        self.st = s; self.load_error = None; return True

    def save(self):
        # V0.11 (B5 fix round, lessons.load_failclosed): never written over a lessons.json that could not be read (the lessons in it would be gone
        # after a restart, with no alert); the empty state of this run is not kept. A deleted file is written again.
        if getattr(self, 'load_error', None) and self.cfg.get('load_failclosed', True) and os.path.exists(self.path): return False
        os.makedirs(os.path.dirname(self.path), exist_ok=True); self.st['log'] = self.st['log'][-400:]; self.st['alerts'] = self.st['alerts'][-100:]
        with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False, default=str)
        os.replace(self.path + '.tmp', self.path)

    def _log(self, lid, what, by='loop'):
        self.st['log'].append(dict(t=round(self.clock()), id=lid, what=what, by=by))

    def _alert(self, lid, text):
        self.st['alerts'].append(dict(t=round(self.clock()), id=lid, text=text, seen=False))

    # ---------- the user's three clicks (and nothing else changes a lesson into real money)
    def set_mode(self, mode, by='user'):
        """a: a tightening lesson is in force as soon as its evidence passes; an expanding one runs in shadow. c: every lesson runs in
        shadow first. Chosen with a click; no phrase. Only the user chooses."""
        if mode not in ('a', 'c'): return dict(ok=False, error='מצב לא מוכר: a או c')
        if by != 'user' and not (by == 'authority' and getattr(self, 'authority_on', False) == (mode == 'a')):
            return dict(ok=False, error='רק המשתמש בוחר את המצב')         # V0.02: or the authority the user turned on (a), and its turning off (c)
        old = self.st['mode']; self.st['mode'] = mode; self.st['mode_by'] = 'בחרת' if by == 'user' else 'הסמכות שהפעלת'; self.st['mode_at'] = round(self.clock()); self._log('', f'מצב הלקחים: {old} -> {mode}', by)
        self._apply_mode(); self.save(); return dict(ok=True, mode=mode)

    def promote(self, lid, by=None):
        """ready (or shadow, at the user's own risk) -> promoted. Only by='user': a click on the page.
        V0.02: or by='authority', while the authority the user turned on is on, and only a lesson that finished its shadow (ready)."""
        if by != 'user' and not (by == 'authority' and getattr(self, 'authority_on', False)): return dict(ok=False, error='קידום לקח הוא רק בלחיצה של המשתמש')
        L = self.st['lessons'].get(lid)
        if by == 'authority' and (not L or L.get('status') != 'ready'): return dict(ok=False, error='הסמכות מקדמת רק לקח שסיים את הצל (מוכן)')
        if not L: return dict(ok=False, error='אין לקח כזה')
        if L['kind'] == 'report': return dict(ok=False, error='זה דיווח לקריאה: אין לו השפעה שאפשר לקדם')
        if L['status'] not in ('ready', 'shadow', 'active'): return dict(ok=False, error=f"אי אפשר לקדם לקח במצב '{STATUS_HE.get(L['status'], L['status'])}'")
        early = L['status'] == 'shadow'; L.update(status='promoted', promoted_at=round(self.clock()), promoted_early=early, in_force_since=L.get('in_force_since') or round(self.clock()), retire_proposed=None)
        self._log(lid, ('קודם על ידי הסמכות שהפעלת' if by == 'authority' else 'קודם בלחיצה') + (' לפני שסיים את הצל (החלטה שלך)' if early else ''), by); self.save(); return dict(ok=True, lesson=self.row(L))

    def off(self, lid, by=None):
        """retire a lesson (any status). Only the user. It is kept for the record and is not proposed again until on()."""
        if by != 'user': return dict(ok=False, error='כיבוי לקח הוא רק בלחיצה של המשתמש')
        L = self.st['lessons'].get(lid)
        if not L: return dict(ok=False, error='אין לקח כזה')
        L.update(status='retired', retired_at=round(self.clock()), retire_proposed=None); self._log(lid, 'כובה בלחיצה', by); self.save(); return dict(ok=True, lesson=self.row(L))

    def on(self, lid, by=None):
        """a retired lesson goes back to 'proposed' and is judged again from its evidence"""
        if by != 'user': return dict(ok=False, error='רק המשתמש מחזיר לקח')
        L = self.st['lessons'].get(lid)
        if not L or L['status'] != 'retired': return dict(ok=False, error='אין לקח כבוי כזה')
        L.update(status='advice' if L['kind'] == 'report' else 'proposed', shadow_since=None, in_force_since=None); self._log(lid, 'הוחזר לבדיקה', by); self.save(); return dict(ok=True, lesson=self.row(L))

    def seen(self):
        for a in self.st['alerts']: a['seen'] = True
        self.save(); return dict(ok=True)

    # ---------- observing
    def observe(self, src, key, effect, value=None, sleeve='*', text='', samples=None, tf=None, code=None, events=None, fail=None, say=None):
        """One finding of one source. key is the signature: the same key is the same lesson. samples: [(event id, time, benefit)], benefit
        positive when applying the lesson would have helped at that event; an event id is counted once, ever. fail: ids of new FAILURES
        of this signature (for 'not twice'); by default the samples with a positive benefit (the lesson would have helped = it failed
        again without it, or despite it)."""
        key = str(key); L = next((x for x in self.st['lessons'].values() if x['key'] == key), None); now = round(self.clock()); kind = classify(effect, value)
        if say and self.cfg.get('t_cases', True): text = str(say.get('label') or text)       # V0.11 stage 1 (FB-5): no claim before the numbers (_say)
        if L is None:
            self.st['seq'] += 1; lid = f"L{self.st['seq']}"
            L = dict(id=lid, key=key, src=src, effect=effect, value=value, kind=kind, sleeve=sleeve if sleeve in SLEEVES else '*', tf=tf, code=code, text=str(text)[:300], status='advice' if kind == 'report' else 'proposed', created=now,
                     samples={}, evidence=dict(n=0, mean=None, t=None), shadow=dict(n=0, mean=None, t=None, days=0.), repeat=dict(count=0, last=None), events=[], seen=0, shadow_since=None, in_force_since=None)
            self.st['lessons'][lid] = L; self._log(lid, f"לקח חדש מ{SRC_HE.get(src, src)}: {L['text']}")
        elif L['status'] != 'retired':
            L.update(text=str(text)[:300] or L['text'])
            if L['status'] in ('proposed', 'advice'): L.update(effect=effect, value=value, kind=kind)       # a lesson in shadow or in force keeps the effect it was judged with
        if say and self.cfg.get('t_cases', True) and L['status'] != 'retired': L['say'] = dict(say)          # V0.11 stage 1 (FB-5): what the text is made of
        L['seen'] = int(L.get('seen') or 0) + 1; L['last_seen'] = now; new = []
        for s in samples or []:
            try: eid = str(s[0]); t = float(s[1]); b = float(s[2])
            except Exception: continue
            if b != b or eid in L['samples']: continue
            L['samples'][eid] = [round(t, 1), round(b, 8)]; new.append((eid, t, b))
        if len(L['samples']) > self.cfg['max_samples']:
            for k in sorted(L['samples'], key=lambda k: L['samples'][k][0])[:len(L['samples']) - self.cfg['max_samples']]: L['samples'].pop(k)
        if self.cfg.get('t_cases', True) and L.get('say') and L['status'] != 'retired': L['evidence'] = self._ev(L); L['text'] = self._say(L)[:300]     # V0.11 stage 1 (FB-5)
        for e in events or []:
            if e not in L['events']: L['events'].append(e)
        L['events'] = L['events'][-50:]
        # not twice: a new failure of this signature while its lesson is already in force
        if L['status'] in ('active', 'promoted'):
            since = float(L.get('in_force_since') or 0); fails = [x for x in (fail if fail is not None else [e for e, t, b in new if b > 0 and t > since])]
            if fails:
                L['repeat']['count'] += len(fails); L['repeat']['last'] = now
                self._alert(L['id'], f"חזרה על טעות שכבר יש לה לקח בתוקף ({L['id']}: {L['text'][:80]}): {len(fails)} מקרים חדשים, סך הכול {L['repeat']['count']}")
        return L['id']

    # ---------- the daily cycle
    def _ev(self, L, since=None):
        if self.cfg.get('t_cases', True):          # V0.11 stage 1 (FB-5): independent cases, a standard error floor, no t on a few cases
            v = [(r[0], r[1], case_of(L, e, r)) for e, r in L['samples'].items() if since is None or r[0] > since]
            s = cases(v, self.cfg.get('t_min_n', 5), self.cfg.get('sd_floor_rel', .5)); tt = [x[0] for x in v]
            days = (max(tt) - min(tt)) / 86400. if len(v) > 1 else 0.
            return dict(n=s['n'], mean=None if s['mean'] is None else round(s['mean'], 6), t=None if s['t'] is None else round(s['t'], 2), days=round(days, 1), n_samples=s['n_samples'])
        v = [(t, b) for t, b in L['samples'].values() if since is None or t > since]; s = stats([b for t, b in v])
        days = (max(t for t, b in v) - min(t for t, b in v)) / 86400. if len(v) > 1 else 0.
        return dict(n=s['n'], mean=None if s['mean'] is None else round(s['mean'], 6), t=None if s['t'] is None else round(s['t'], 2), days=round(days, 1))

    def _say(self, L):
        """V0.11 stage 1 (FB-5, lessons.t_cases): the text of a lesson whose words make a claim about its numbers (the errors feed: "the
        closed lots lose on average"), written from the same evidence the page shows next to it (n cases, mean benefit, t), so the words, the
        sign and the t always agree. V0.10 wrote "lose on average" whatever the lots did, while the page showed a mean of +3.41% and t 24.36.
        The benefit of a size lesson is minus the lot's result: a positive mean = the lots lost, and halving the buys would have helped."""
        sy = L.get('say') or {}
        if sy.get('kind') != 'errors': return L.get('text')
        ev = L.get('evidence') or {}; n = int(ev.get('n') or 0); m = ev.get('mean'); t = ev.get('t'); ns = ev.get('n_samples')
        lab = str(sy.get('label') or ''); cause = str(sy.get('cause') or '')
        if not n or m is None: return f"{lab}: אין עדיין מנות סגורות למדידה"
        q = f"{n} מקרים בלתי תלויים" + (f" מתוך {ns} מנות" if ns and ns != n else '') + (f", t {t:.2f}" if t is not None else f", מעט מדי מקרים ל-t (צריך {int(self.cfg.get('t_min_n', 5))})")
        if m > 0: return f"{lab}: המנות שנסגרו מפסידות בממוצע {m * 100:.2f}% ({q})" + (f" (הסיבה הגדולה: {cause})" if cause else '')
        if m < 0: return f"{lab}: המנות שנסגרו מרוויחות בממוצע {-m * 100:.2f}% ({q}): הקטנת הקניות לא הייתה עוזרת"
        return f"{lab}: המנות שנסגרו בלי רווח ובלי הפסד בממוצע ({q})"

    # V0.11 stage 2 (S2E fix round, O24(a)): given by the engine: the mode of enforce.demote_by_owner, and the gap ledger. A tightening lesson that mode a puts in force lowers risk by itself: when the
    # authority set the mode (not the owner's own choice of it on the lessons page) it goes through his switch. 'on': the lesson stays in shadow, and once it is ready the authority proposes it
    demote_fn = None; note_fn = None
    def _auto_on(self, L):
        """may mode a put this tightening lesson in force now"""
        if self.st.get('mode_by') != 'הסמכות שהפעלת' or self.demote_fn is None: return True
        try: m = self.demote_fn()
        except Exception: m = 'off'
        if m == 'shadow' and self.note_fn: self.note_fn('demote_auto', f"לקח מהדק {L.get('id')} נכנס לתוקף לבד במצב a שהסמכות הפעילה", 'lesson:' + str(L.get('id')))
        return m != 'on'

    def _apply_mode(self):
        """mode a puts every tightening lesson whose evidence passed in force; mode c takes back the ones mode a put there (a lesson the
        user promoted stays promoted in both modes)"""
        now = round(self.clock())
        for L in self.st['lessons'].values():
            if L['kind'] != 'tighten': continue
            if self.st['mode'] == 'a' and L['status'] in ('shadow', 'ready') and L.get('passed') and self._auto_on(L):
                L.update(status='active', in_force_since=now); self._log(L['id'], 'מצב a: לקח מהדק נכנס לתוקף')
            elif self.st['mode'] == 'c' and L['status'] == 'active':
                L.update(status='ready' if L.get('shadow_passed') else 'shadow', in_force_since=None, shadow_since=L.get('shadow_since') or now); self._log(L['id'], 'מצב c: הלקח חזר לצל (לא קודם בלחיצה)')

    def cycle(self, block_share=None):
        """Once a day: judge the evidence, move lessons along their life, raise the alerts. Never promotes."""
        now = round(self.clock()); Ls = list(self.st['lessons'].values()); judged = [L for L in Ls if L['kind'] != 'report' and L['status'] != 'retired']
        tried = sum(1 for L in judged if len(L['samples']) >= self.cfg['min_n']); bar = t_required(max(tried, 1)); self.st['bar'] = bar; self.st['tried'] = tried
        for L in judged:
            ev = self._ev(L); L['evidence'] = ev; L['passed'] = bool(ev['n'] >= self.cfg['min_n'] and ev['t'] is not None and ev['t'] >= bar)
            if self.cfg.get('t_cases', True) and L.get('say'): L['text'] = self._say(L)[:300]          # V0.11 stage 1 (FB-5): the words follow the numbers
            if L['status'] == 'proposed' and L['passed']:
                if self.st['mode'] == 'a' and L['kind'] == 'tighten' and self._auto_on(L): L.update(status='active', in_force_since=now, shadow_since=now); self._log(L['id'], f"הראיות עברו (n={ev['n']}, t={ev['t']} מול {bar}); מצב a: לקח מהדק בתוקף מיד")
                else: L.update(status='shadow', shadow_since=now); self._log(L['id'], f"הראיות עברו (n={ev['n']}, t={ev['t']} מול {bar}); הלקח רץ בצל ונמדד")
            if L.get('shadow_since'):
                sh = self._ev(L, since=float(L['shadow_since'])); sh['days'] = round((now - float(L['shadow_since'])) / 86400., 1); L['shadow'] = sh
                L['shadow_passed'] = bool(sh['n'] >= self.cfg['shadow_min_n'] and sh['days'] >= self.cfg['shadow_min_days'] and sh['t'] is not None and sh['t'] >= bar)
                if L['status'] == 'shadow' and L['shadow_passed']: L['status'] = 'ready'; self._log(L['id'], f"הצל עבר (n={sh['n']}, {sh['days']} ימים, t={sh['t']}): מוכן לקידום בלחיצה"); self._alert(L['id'], f"לקח {L['id']} מוכן לקידום: {L['text'][:90]}")
                elif L['status'] == 'ready' and not L['shadow_passed']: L['status'] = 'shadow'; self._log(L['id'], 'הצל כבר לא עובר את הרף: חזר לצל')
                if L['status'] in ('active', 'promoted') and sh['n'] >= self.cfg['shadow_min_n'] and sh['t'] is not None and sh['t'] <= -bar and not L.get('retire_proposed'):
                    L['retire_proposed'] = f"מאז שהוא נמדד הלקח מזיק באופן מובהק (n={sh['n']}, t={sh['t']})"; self._log(L['id'], 'הצעת פרישה: ' + L['retire_proposed']); self._alert(L['id'], f"לקח {L['id']} בתוקף ומזיק: מוצע לכבות אותו ({L['retire_proposed']})")
        self._apply_mode()
        if block_share is not None:
            self.st['block_share'] = round(float(block_share), 4)
            if float(block_share) > float(self.cfg['block_share_alert']): self._alert('', f"לקחים בתוקף חסמו כניסות ב-{float(block_share) * 100:.0f}% מהזמן בשבוע האחרון (מעל {float(self.cfg['block_share_alert']) * 100:.0f}%): כדאי לבדוק אותם בדף הלקחים")
        self.st['cycled'] = now; self.save(); return self.view()

    # ---------- the feeds: one per source, each one safe to call with anything
    @_feed
    def feed_gap(self, v):
        """the gate ledger and the opportunity attribution (gapaudit.build). A rule gate that may be lifted gets a lesson whose samples
        are the what-ifs of its blocks; a gate that costs money and may NOT be lifted is a report; so is 'no part proposed an entry'."""
        n = 0
        if not v or not v.get('ok'): return 0
        for r in (v.get('ledger') or {}).get('rows') or []:
            code = r.get('code'); sm = [(f"{code}:{int(x[0])}", x[0], x[1]) for x in (v.get('samples') or {}).get(code) or []]
            if code in RELAXABLE:
                self.observe('gap', f'gap:{code}', 'gate_relax', code, '*', f"השער \"{r.get('he')}\": מה שהיה קורה בלי החסימה שלו (שווי {r.get('value_usd')}$ על {r.get('graded')} חסימות)", samples=sm, code=code); n += 1
            elif r.get('verdict') == 'השער עולה כסף':
                self.observe('gap', f'gap:{code}', 'report', None, '*', f"השער \"{r.get('he')}\" עולה כסף באופן מובהק ({r.get('value_usd')}$, t={r.get('t')}) ואי אפשר להרים אותו בלקח: שינוי שלו הוא בהגדרות", code=code); n += 1
            if code in ('lesson_block', 'lesson_size') and r.get('verdict') == 'השער עולה כסף':
                for L in self.st['lessons'].values():
                    if L['status'] in ('active', 'promoted') and L['kind'] == 'tighten' and not L.get('retire_proposed'):
                        L['retire_proposed'] = f"פנקס השערים: החסימות של הלקחים עולות כסף באופן מובהק ({r.get('value_usd')}$, t={r.get('t')})"; self._alert(L['id'], f"לקח {L['id']}: מוצע לכבות ({L['retire_proposed']})")
        st = ((v.get('opportunities') or {}).get('by_stage') or {}); tot = (v.get('opportunities') or {}).get('n') or 0
        if tot and (st.get('no_signal') or {}).get('n', 0) > .5 * tot:
            self.observe('gap', 'gap:no_signal', 'report', None, '*', f"ב-{st['no_signal']['n']} מתוך {tot} העליות שמעל עלות סבב אף חלק לא הציע כניסה: הפער הוא של המודלים, לא של שער"); n += 1
        for s_, eff in (('exit_early', 'target'), ('exit_late', 'target')):
            if (st.get(s_) or {}).get('n', 0) >= 3: self.observe('gap', f'gap:{s_}', 'report', None, '*', f"{st[s_]['n']} עליות נתפסו ונעזבו {'מוקדם' if s_ == 'exit_early' else 'מאוחר'} מדי (אבדו {st[s_]['lost_usd']}$ על 100$): היעד הנמדד רץ לצד הקבוע על הנייר"); n += 1
        return n

    @_feed
    def feed_errors(self, v):
        """the trade errors (errors.build). The condition must be known BEFORE the trade, so the evidence is every recent closed lot of
        the track (not only the losing ones): when the track's lots lose on average, its new buys get smaller. The dominant cause is text."""
        n = 0
        for name, t in ((v or {}).get('trades') or {}).items():
            rows = t.get('last') or []
            if not rows: continue
            by = {}
            for r in rows:
                tr = str(r.get('track') or '').lower(); sl = tr if tr in SLEEVES else '*'; by.setdefault(sl, []).append(r)
            cause = ((t.get('by_cause') or [{}])[0] or {}).get('title') or ''
            for sl, rs in by.items():
                sm = [(f"{name}:{r.get('track')}:{r.get('t0')}:{r.get('t1')}", _ts(r.get('t1')), -float(r.get('net_pct') or 0.) / 100.) for r in rs if r.get('t1')]
                self.observe('errors', f'errors:{name}:{sl}', 'size_mult', .5, sl, f"{t.get('label') or name}, מסלול {sl}: המנות שנסגרו מפסידות בממוצע" + (f" (הסיבה הגדולה: {cause})" if cause else ''), samples=sm,
                             events=[f"errors/{name}"], say=dict(kind='errors', label=f"{t.get('label') or name}, מסלול {sl}", cause=cause)); n += 1
        for x in ((v or {}).get('where') if isinstance((v or {}).get('where'), list) else []):
            if x.get('significant'): self.observe('errors', f"errors:where:{x.get('what')}:{x.get('state')}", 'report', None, '*', f"{x.get('what')}: הטעות גדולה ב-{x.get('worse_pct')}% ב{x.get('state')} (t {x.get('t')}, n {x.get('n')})"); n += 1
        for c in ((v or {}).get('execution') or {}).get('causes') or []:
            self.observe('errors', f"errors:exec:{c.get('code')}", 'report', None, '*', f"ביצוע: {c.get('title')} ({c.get('size')})"); n += 1
        return n

    @_feed
    def feed_measure(self, g):
        """measure.grade: a proposal that was called alive and did not hold on the candles since. The entries of that frame need a
        positive measured edge again (min_edge 0): a tightening lesson."""
        n = 0
        for r in (g or {}).get('rows') or []:
            if r.get('holds') is False:
                self.observe('measure', f"measure:{r.get('tf')}:{int(r.get('usd') or 0)}", 'min_edge', 0., '*', f"האחוז הנמדד של {r.get('tf')} ({r.get('p')}%) לא מחזיק מאז שנכתב: {r.get('mean_net')}% נטו על {r.get('n')} נרות (הובטח {r.get('promised')}%)",
                             samples=[(f"{r.get('tf')}:{r.get('usd')}:{(g or {}).get('since')}:{r.get('n')}", self.clock(), -float(r.get('mean_net') or 0.) / 100.)], tf=r.get('tf')); n += 1
        return n

    @_feed
    def feed_twins(self, live_status):
        """the measured targets beside the fixed ones on paper (livebot: swing_paper_meas beside swing_paper, the harvest's shadow_meas
        beside its shadow). Each closed measured trade is a sample: its result less the mean result of the fixed twin's trades."""
        n = 0; st = live_status or {}
        for sl, a, b in (('swing', 'swing_paper_meas', 'swing_paper'),):
            A = [x for x in ((st.get(a) or {}).get('trades') or []) if x.get('pnl_pct') is not None]; B = [x for x in ((st.get(b) or {}).get('trades') or []) if x.get('pnl_pct') is not None]
            if A:
                base = sum(float(x['pnl_pct']) for x in B) / len(B) / 100. if B else 0.
                self.observe('twin', f'twin:target:{sl}', 'target', sl, sl, f"תנודה קצרה: היעד, העצירה והזמן הנמדדים לצד הקבועים (5% / 5% / 7 ימים) על הנייר", samples=[(f"{a}:{x.get('t')}", float(x.get('t') or 0), float(x['pnl_pct']) / 100. - base) for x in A]); n += 1
        hv = st.get('harvest') or {}; A = ((hv.get('shadow_meas') or {}).get('closed') or []); B = ((hv.get('shadow') or {}).get('closed') or [])
        if A:
            base = sum(float(x.get('pnl') or 0.) for x in B) / len(B) if B else 0.
            self.observe('twin', 'twin:target:harvest', 'target', 'harvest', 'harvest', 'קציר טווח: יעד המינימום הנמדד לצד היעד של הכלל על הנייר', samples=[(f"hvm:{x.get('id')}:{x.get('t1')}", _ts(x.get('t1')), float(x.get('pnl') or 0.) - base) for x in A]); n += 1
        return n

    @_feed
    def feed_reports(self, src, rows):
        """findings with no automatic effect (the loop's verdicts, the factory's failed ideas, failed tests, the opportunity audit): each
        is kept with its signature, so the same one coming back is seen as the same one. rows: [(key, text)]"""
        n = 0
        for k, text in rows or []:
            if k and text: self.observe(src, f'{src}:{k}', 'report', None, '*', text); n += 1
        return n

    # ---------- what the executor and the engine read
    def in_force(self): return [L for L in self.st['lessons'].values() if L['status'] in ('active', 'promoted')]

    def plan(self, stamp=None):
        """The part of the engine's plan the executor reads (livebot._lessons). Tightening lessons in force give entry blocks and size
        factors; expanding ones count ONLY when promoted (a click): the rule gates they lift, the consensus weights, the measured
        targets. min_edge is resolved here against the confidence stamp: a sleeve whose measured net edge is not above the lesson's
        minimum gets an entry block. enforce is False when nothing is in force, so the executor does exactly what 9.9.23 did."""
        if getattr(self, 'load_error', None): self._retry_load()          # V0.11 (B5 fix round): a lessons.json that could not be read is read again
        blocks = []; size = {}; relax = []; weights = {}; targets = {}; ids = []; edge = {}; cx = bool(self.cfg.get('core_exempt', True))
        for L in self.in_force():
            e = L['effect']; v = L.get('value'); sl = L.get('sleeve') or '*'
            if cx and L['kind'] == 'tighten' and sl == 'core': continue        # V0.11 (S0-20): kept and listed, never in the core's plan
            if L['kind'] == 'tighten':
                if e == 'block_entry': blocks.append(dict(id=L['id'], sleeve=sl, why=L['text'][:120])); ids.append(L['id'])
                elif e == 'size_mult':
                    try: f = min(1., max(0., float(v)))
                    except Exception: continue
                    size[sl] = min(size.get(sl, 1.), f); ids.append(L['id'])
                elif e == 'min_edge':
                    try: m = float(v or 0.)
                    except Exception: m = 0.
                    edge[sl] = max(edge.get(sl, m), m); ids.append(L['id'])
                    for s_ in ([sl] if sl != '*' else (list(NONCORE) if cx else ['core', 'bid', 'swing', 'harvest', 'lab'])):
                        en = _stamp_edge(stamp, s_)
                        if en is None or en <= m: blocks.append(dict(id=L['id'], sleeve=s_, why=f"אין יתרון נטו נמדד מעל {m:g}% במסלול הזה ({'אין אחוז בר-מימוש' if en is None else f'{en}%'})"))
            elif L['kind'] == 'expand' and L['status'] == 'promoted':
                if e == 'gate_relax' and v in RELAXABLE: relax.append(v); ids.append(L['id'])
                elif e == 'weight_mult' and isinstance(v, dict):
                    for k, m in v.items():
                        try: weights[str(k)] = max(0., float(m))
                        except Exception: pass
                    ids.append(L['id'])
                elif e == 'target' and v in SLEEVES: targets[v] = True; ids.append(L['id'])
        if cx:      # V0.11 (S0-20): a '*' block or size factor is one per sleeve but the core (the executor matches '*' for the core too)
            blocks = [dict(b, sleeve=s_) for b in blocks for s_ in ((NONCORE) if b['sleeve'] == '*' else (b['sleeve'],))]
            for d_, agg_ in ((size, min), (edge, max)):
                if '*' in d_:
                    f_ = d_.pop('*')
                    for s_ in NONCORE: d_[s_] = agg_(d_.get(s_, f_), f_)
        return dict(mode=self.st['mode'], enforce=bool(blocks or size or relax), blocks=blocks, size=size, min_edge=edge, relax=sorted(set(relax)), weights=weights, targets=targets, ids=sorted(set(ids), key=lambda x: int(x[1:])),
                    at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())))

    # ---------- for the page and the export
    def row(self, L):
        return dict({k: L.get(k) for k in ('id', 'key', 'src', 'effect', 'value', 'kind', 'sleeve', 'tf', 'code', 'text', 'status', 'created', 'last_seen', 'seen', 'evidence', 'shadow', 'repeat', 'passed', 'shadow_passed', 'shadow_since', 'in_force_since',
                                           'promoted_at', 'promoted_early', 'retire_proposed', 'retired_at')}, events=(L.get('events') or [])[-10:], n_samples=len(L.get('samples') or {}), status_he=STATUS_HE.get(L['status'], L['status']),
                    kind_he=KIND_HE.get(L['kind'], L['kind']), src_he=SRC_HE.get(L['src'], L['src']), in_force=L['status'] in ('active', 'promoted'),
                    can_promote=L['kind'] != 'report' and L['status'] in ('ready', 'shadow', 'active'), can_off=L['status'] != 'retired')

    def view(self):
        Ls = sorted(self.st['lessons'].values(), key=lambda L: (('promoted', 'active', 'ready', 'shadow', 'proposed', 'advice', 'retired').index(L['status']), -int(L.get('last_seen') or 0)))
        cnt = {}
        for L in Ls: cnt[L['status']] = cnt.get(L['status'], 0) + 1
        return dict(ok=True, mode=self.st['mode'], mode_by=self.st.get('mode_by'), mode_he=dict(a='a: לקח מהדק חל מיד (גם בכסף אמיתי); לקח מרחיב רץ קודם בצל', c='c: כל לקח רץ קודם בצל ונמדד')[self.st['mode']], bar=self.st.get('bar'), tried=self.st.get('tried'),
                    cycled=self.st.get('cycled'), lessons=[self.row(L) for L in Ls], counts=cnt, in_force=len(self.in_force()), repeats=sum(int((L.get('repeat') or {}).get('count') or 0) for L in Ls),
                    alerts=[a for a in self.st['alerts'] if not a.get('seen')][-20:], log=self.st['log'][-60:], feed_errors=self.st.get('feed_errors') or [], plan=self.plan(), block_share=self.st.get('block_share'), status_he=STATUS_HE, cfg=self.cfg,
                    note='קידום לקח לכסף אמיתי הוא רק בלחיצה שלך. לקח לא נוגע במכירות וביציאות, לא עוצר את הבוט, ואפשר לעקוף אותו ב"ביטול חסימה" בדף החשבון או לכבות אותו כאן.')


def _ts(x):
    """a time written as text or as a number -> epoch seconds (0 when it cannot be read)"""
    try: return float(x)
    except Exception: pass
    try:
        import datetime as dt
        return dt.datetime.strptime(str(x)[:16], '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception: return 0.


def _stamp_edge(stamp, sleeve, size='100'):
    """the measured net edge (%) the stamp carries for a sleeve at the reference order size, or None"""
    try: return ((((stamp or {}).get('by_sleeve') or {}).get(sleeve) or {}).get('by_size') or {}).get(size, {}).get('edge_net')
    except Exception: return None


def load_view(home):
    try: return Loop(home).view()
    except Exception as e: return dict(ok=False, why=f'{type(e).__name__}: {e}'[:200])


def digest(v):
    if not v or not v.get('ok'): return ['מעגל הטעויות עוד לא רץ']
    c = v.get('counts') or {}
    L = [f"מעגל הטעויות, מצב {v.get('mode')}: {v.get('in_force')} לקחים בתוקף, {c.get('ready', 0)} מוכנים לקידום, {c.get('shadow', 0)} בצל, {c.get('proposed', 0)} הוצעו, {c.get('advice', 0)} לקריאה; חזרות על טעות שיש לה לקח: {v.get('repeats')}"]
    for x in (v.get('lessons') or [])[:6]: L.append(f"{x['id']} [{x['status_he']}, {x['kind_he']}] {x['text'][:110]} (n={x['evidence'].get('n')}, t={x['evidence'].get('t')})")
    return L
