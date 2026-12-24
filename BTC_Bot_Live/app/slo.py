"""V0.11 stage 2, batch S2D (B5, X3): what the bot promises, how a broken promise is told, and what a spent budget freezes.

Three kinds of promise (Google SRE's multi-window multi-burn-rate alerts work only for a series with many events a day):
  a daily decision   each decision of V7ns executed within one lot inside its window (monitors.decision_late, M10(d)): one event a day, so
                     every miss is told at once, never through a burn rate. Suspended (the daily digest only) while the owner's stop holds
                     or real money is off;
  the plan each bar  the share of 5-minute bars whose plan the executor applied within 60 s (288 a day): the only series with a burn rate;
  integrity          the first event blocks (the stage-0 stops do) and is told.
What reaches the phone at once (a page) is a symptom on a short list (PAGE); everything else waits for one message a day (the digest). A line
leaves the digest only when its message was delivered; the readiness page shows the lines of the last 14 days, delivered or not.
Six pages a year are budgeted by design. A page over the budget still goes out, and says so: the budget is never exceeded silently, and an
alarm is never swallowed. A page that fired twice with nobody acting on it is marked "fix or remove". The minute-by-minute tracking of the
target never pages (D10.2).
A spent budget freezes what RAISES risk (a request to raise a limit, a new rule, a ramp), never an order: enforce.slo_freeze, default shadow.
Pure functions and one small state file (state/slo_state.json). It places, changes and cancels nothing. Stdlib only."""
import json, os, threading, time

BURN_PAGE = ((3600., 300., 14.4), (6 * 3600., 1800., 6.))        # (long window s, short window s, burn rate)
BURN_TICKET = ((3 * 86400., 6 * 3600., 1.),)
WEEKS4 = 28 * 86400.
# what may page: the symptoms of design X3 (c). A kind that is not here goes to the digest
PAGE = dict(decision='החלטה יומית שלא בוצעה', integrity='שלמות הספרים', exit_late='יציאה שלא יצאה בזמן', exit_blocked='יציאה שחסומה בבורסה', venue_risk='הבורסה (L2/L3)', foreign='פעילות שאינה שלך בחשבון',
            drill='תרגיל שנכשל', plan_burn='התוכנית לא מגיעה למבצע', halt='עצירה', loss='הפסד', money='נתיב הכסף', engine='תקלה במנוע', data='נתונים שעומדים להיאבד')
DESIGNED = dict(decision=1., integrity=.5, exit_late=1., exit_blocked=.5, venue_risk=.5, foreign=.5, drill=.25, plan_burn=.5, halt=.25, loss=.25, money=.25, engine=.25, data=.25)      # pages a year by design (they sum to 6)
DIGEST_DAYS = 14             # how long a line is kept (the readiness page), delivered or not
DIGEST_ROWS = 200            # the lines of one day; more are counted, not dropped in silence
DIGEST_MSG = (25, 3600)      # a message: this many lines and characters (Telegram takes 4096); the rest goes out the day after


def burn(rows, now, budget, windows=BURN_PAGE, min_bad=3, bar_s=300.):
    """rows: [(time, events, bad events)] oldest first. The windows whose share of bad events is at least rate x budget in the long AND in the
    short window, with at least min_bad bad events in the short one (one late bar is never an alarm). budget: the allowed bad share."""
    out = []
    if not budget or budget <= 0: return out
    def share(w):
        n = b = 0
        for t, k, x in reversed(rows):
            if float(t) <= now - w: break
            n += k; b += x
        return n, b
    for L, S, rate in windows:
        nl, bl = share(L); ns, bs = share(S)
        if not nl or not ns or bs < min_bad: continue
        if nl * bar_s < .5 * L and nl * bar_s < 6 * 3600.: continue           # a window that is mostly empty (just started) is no rate
        if bl / nl >= rate * budget - 1e-12 and bs / ns >= rate * budget - 1e-12: out.append(dict(long_s=L, short_s=S, rate=rate, bad=bl, n=nl, burn=round(bl / nl / budget, 1)))
    return out


class Slo:
    def __init__(self, path, page=None, tell=None, clock=time.time, log=None, param=None):
        """page(kind, text): the outbox (kept until delivered); tell(text): the plain message of the digest: True when it was delivered, anything
        else = not known yet (delivered() is called when it was); param(key) -> a number of policy.PARAMS"""
        self.path = path; self.page_ = page or (lambda k, t: None); self.tell = tell or (lambda t: True); self.clock = clock; self.log = log or (lambda *a: None)
        self.param = param or (lambda k: DEFAULTS[k]); self.lock = threading.RLock(); self.st = dict(pages=[], digest={}, bars=[], hours={}, idle={}, incidents=[], frozen={}, told={}, weekly={}, first=None)
        try:
            o = json.load(open(path, encoding='utf-8'))
            if isinstance(o, dict): self.st.update({k: v for k, v in o.items() if k in self.st and type(v) in (type(self.st[k]), float, int, type(None))})
        except Exception: pass

    def _save(self):
        try:
            tmp = f'{self.path}.tmp{os.getpid()}'; os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception as e: self.log('slo save', type(e).__name__)

    # ---------------------------------------------------------------- pages
    def page(self, kind, key, text, send=True):
        """one incident (its key) told at once. The same key again within a day is counted on it. A kind that may not page goes to the digest.
        send=False: the message already went out by its own path (a stage-1 critical alert): only counted here."""
        now = float(self.clock())
        with self.lock:
            if kind not in PAGE: self.note(kind, key, text); return dict(sent=False, digest=True)
            P = self.st['pages']; same = [p for p in P if p['key'] == str(key)]
            if same and now - float(same[-1]['last']) < 86400.: same[-1]['n'] += 1; same[-1]['last'] = now; self._save(); return dict(sent=False, repeat=True, page=same[-1])
            P[:] = [p for p in P if now - float(p['t']) < 365.25 * 86400.]
            over = len([p for p in P if not p.get('drill')]) >= int(self.param('slo.pages_year')); again = bool(same) and not same[-1].get('acted')
            p = dict(t=now, last=now, day=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now)), kind=kind, key=str(key), text=str(text)[:300], n=1, over=over, again=again, acted=None); P.append(p); self._save()
        nt = (f"\n(התראה {len(P)} ב-12 חודשים, מעל התקציב של {int(self.param('slo.pages_year'))}: אחת מהן צריכה תיקון או הסרה)" if over else '') + ('\n(הופעלה פעם שנייה בלי טיפול: לתקן או להסיר)' if again else ''); t = str(text) + nt
        if send: self.page_(kind, t)
        return dict(sent=bool(send), over=over, again=again, page=p, text=t, note=nt)

    def act(self, key, note=''):
        """the owner dealt with an incident (its button): its pages are answered, its freeze ends, its postmortem has an action"""
        with self.lock:
            n = 0; now = float(self.clock())
            for p in self.st['pages']:
                if p['key'] == str(key) and not p.get('acted'): p['acted'] = now; p['note'] = str(note)[:300]; n += 1
            for i in self.st['incidents']:
                if i['key'] == str(key) and not i.get('action') and str(note).strip(): i['action'] = str(note)[:300]; n += 1
            if self.st['frozen'].pop(str(key), None): n += 1
            self._save(); return n

    # ---------------------------------------------------------------- the daily digest
    def note(self, kind, key, text):
        """a line of today's digest; the same key again only raises its count (a line that already went out begins again)"""
        d = self._day()
        with self.lock: self._line(d, kind, key, text); self._save()

    def _day(self, back=0): return time.strftime('%Y-%m-%d', time.gmtime(float(self.clock()) - back * 86400.))

    def _line(self, d, kind, key, text):
        D = self.st['digest'].setdefault(d, []); r = next((x for x in D if x['key'] == str(key)), None)
        if r is None and len(D) >= DIGEST_ROWS: kind, key, text = 'slo', '_more', 'שורות נוספות ביום הזה (הפירוט ביומן)'; r = next((x for x in D if x['key'] == key), None)
        if r: r['n'] = 1 if r.pop('sent', None) else r['n'] + 1; r['text'] = str(text)[:240]
        else: D.append(dict(kind=str(kind), key=str(key), text=str(text)[:240], n=1))
        for x in [x for x in self.st['digest'] if x <= self._day(DIGEST_DAYS)]: self.st['digest'].pop(x)

    def waiting(self, before=None, kind=None):
        """[(key, text, how many, [days])] of the lines nobody was told yet, the oldest first, one for each key (its newest text)"""
        out = {}
        with self.lock:
            for d in sorted(self.st['digest']):
                if before is not None and d >= before: continue
                for r in self.st['digest'][d]:
                    if r.get('sent') or kind is not None and r['kind'] != kind: continue
                    x = out.setdefault(r['key'], [r['key'], r['text'], 0, []]); x[1] = r['text']; x[2] += int(r['n']); x[3].append(d)
        return [tuple(x) for x in out.values()]

    def delivered(self, rows=None, day=None):
        """the message that carried these lines (waiting()'s; None: the last digest's) arrived: they leave the digest and stay on the page.
        day: the digest's day (an answer about an older message says nothing about the last one)"""
        with self.lock:
            f = self.st['told'].get('flight') or [None, []]; n = 0; now = round(float(self.clock()))
            if rows is None and day is not None and f[0] != day: return 0
            F = [[x[0], x[3]] for x in rows] if rows is not None else self.st['told'].pop('flight', [None, []])[1]
            for k, D in F:
                for d in D:
                    for r in self.st['digest'].get(d) or []:
                        if r['key'] == k and not r.get('sent'): r['sent'] = now; n += 1
            self._save(); return n

    def lines(self, days=DIGEST_DAYS):
        """the lines of the last days for the readiness page, the newest day first: delivered or not"""
        with self.lock: return [dict(day=d, kind=r['kind'], text=r['text'], n=r['n'], sent=r.get('sent')) for d in sorted((x for x in self.st['digest'] if x > self._day(days)), reverse=True) for r in self.st['digest'][d]]

    def flush(self, extra=()):
        """the digest of the days before today, at most one message a day, only when there is something to say; returns its text or None. A line
        leaves the digest when the message was delivered; one that was not (no channel, a failure, no room in this message) is in the next one.
        extra: [(kind, key, text)] read from the records of the day before (would-deny counts, tracking, automatic resumes)"""
        today = self._day()
        with self.lock:
            if self.st['told'].get('digest') == today: return None
            self.st['told']['digest'] = today; self.st['told'].pop('flight', None)
            for k, y, x in extra: self._line(self._day(1), k, y, x)
            R = self.waiting(today); L = []; n = 0
            for k, x, c, D in R:
                s = f'• {x}' + (f' (×{c})' if c > 1 else '')
                if len(L) >= DIGEST_MSG[0] or n + len(s) + 1 > DIGEST_MSG[1]: break
                L.append(s); n += len(s) + 1
            if L: self.st['told']['flight'] = [today, [[k, D] for k, _, _, D in R[:len(L)]]]
            self._save()
        if not L: return None
        t = '🗒 סיכום יומי (לא דחוף, בלי צורך לפעול מיד):\n' + '\n'.join(L) + (f'\nועוד {len(R) - len(L)} שורות בדף המוכנות; הן יישלחו בסיכום הבא' if len(R) > len(L) else '')
        if self.tell(t) is True: self.delivered()
        return t

    # ---------------------------------------------------------------- the plan applied on each bar
    def bar(self, t, ok, live=True, bar_s=300.):
        """one closed bar of a real-money account: was its plan applied in time. live=False (real money off, the owner's stop): counted on its
        own (idle) and never told; it spends no error budget, opens no incident and freezes nothing, so nothing of it is left when
        trading goes on. Returns what it raised: [('page'|'digest', key, text)]"""
        t = float(t); bad = 0 if ok else 1; out = []
        with self.lock:
            B = self.st['bars']; B.append([t, 1, bad, 1 if live else 0]); self.st['bars'] = B = [b for b in B if b[0] > t - 7 * 3600.]
            h = str(int(t // 3600)); r = self.st['hours' if live else 'idle'].setdefault(h, [0, 0]); r[0] += 1; r[1] += bad
            for H in (self.st['hours'], self.st['idle']):
                for k in [k for k in H if float(k) * 3600. < t - WEEKS4 - 3600.]: H.pop(k)
            self.st['first'] = self.st['first'] or t; n28, b28 = self.month(t); tgt = 1. - float(self.param('slo.plan_applied_target')); base = b28 / n28 if n28 else 0.
            if not live: self._save(); return out
            I = self.st['incidents']; o = next((i for i in reversed(I) if i.get('open')), None)
            if o is not None and t - o['last'] > 2.5 * bar_s: o['open'] = False; o = None
            if bad:
                if o is None: o = dict(key=f"bars-{int(t)}", t=t, last=t, bad=0, open=True, action=None); I.append(o)
                o['bad'] += 1; o['last'] = t
            I[:] = [i for i in I if i.get('open') or i.get('need') or t - i['last'] < WEEKS4][-40:]
            if o is not None and not o.get('need') and o['bad'] > float(self.param('slo.postmortem_share')) * tgt * 8064:
                o['need'] = True; out.append(('digest', o['key'], f"אירוע אחד ({o['bad']} נרות בלי תוכנית בזמן) אכל יותר מחמישית מתקציב 4 השבועות: צריך סיכום קצר עם פעולה (בדף הבקרה)"))
            if bad:
                rows = [(b[0], b[1], b[2]) for b in B if b[3]]; mb = int(self.param('slo.min_bad'))
                days = (t - float(self.st['first'])) / 86400.
                # the budget is the fixed target (slo.plan_applied_target; the design: measured first, then fixed). It never follows what happened
                # lately: a target that learns from an outage, or from a stop, silences the next page. On a computer that is always a little slow the
                # summary gives its measured share, and the owner sets the target by it. No page in the first three days of record
                if days >= 3 and burn(rows, t, max(tgt, 1e-9), BURN_PAGE, mb, bar_s): out.append(('page', 'plan_burn', f"התוכנית לא מגיעה למבצע: {sum(b[2] for b in B if b[0] > t - 1800.)} מתוך 6 הנרות האחרונים לא יושמו תוך דקה"))
                elif burn([(float(k) * 3600. + 3599., v[0], v[1]) for k, v in sorted(self.st['hours'].items(), key=lambda z: float(z[0]))], t + 3600., max(tgt, 1e-9), BURN_TICKET, mb, bar_s):
                    out.append(('digest', 'plan_ticket', f"התוכנית יושמה בזמן ב-{100. * (1 - base):.1f}% מהנרות ב-4 השבועות (היעד {100. * (1 - tgt):.1f}%)"))
            self._save()
        for how, key, text in out:
            if how == 'page': self.page('plan_burn', key, text)
            else: self.note('slo', key, text)
        return out

    def month(self, now=None):
        """(bars, bars not applied in time) of the last four weeks"""
        now = float(self.clock()) if now is None else now; r = [v for k, v in self.st['hours'].items() if float(k) * 3600. > now - WEEKS4]
        return sum(x[0] for x in r), sum(x[1] for x in r)

    # ---------------------------------------------------------------- the error budget
    def integrity(self, key, text):
        """an integrity breach (a cause of livebot.INTEGRITY, the one list the alerts use too): the budget is gone at once, until the owner deals with it (act). In the shadow record too"""
        with self.lock:
            o = self.st['frozen'].get(str(key)) or {}; now = float(self.clock())
            self.st['frozen'][str(key)] = dict(t=o.get('t') or now, last=now, n=int(o.get('n') or 0) + 1, why=str(text)[:200]); self._save()

    def freeze(self, now=None):
        """why what raises risk is (or would be) frozen: a list of reasons, empty when it is not"""
        now = float(self.clock()) if now is None else now; out = [f"שלמות: {v['why']}" for v in self.st['frozen'].values()]; n, b = self.month(now); tgt = 1. - float(self.param('slo.plan_applied_target'))
        if n >= 288 and b > tgt * max(n, 8064): out.append(f"תקציב השגיאות של 4 השבועות נגמר: {b} נרות בלי תוכנית בזמן, מותר {tgt * 8064:.0f}")
        out += [f"אירוע מ-{time.strftime('%Y-%m-%d', time.gmtime(i['t']))} ({i['bad']} נרות) מחכה לסיכום עם פעולה" for i in self.st['incidents'] if i.get('need') and not i.get('action')]
        return out

    def rates(self, now=None):
        """once a week, for the page: how often each alarm fired in the last year against its design, and the pages nobody acted on twice"""
        now = float(self.clock()) if now is None else now; P = [p for p in self.st['pages'] if now - float(p['t']) < 365.25 * 86400.]
        yrs = max(min((now - min([float(p['t']) for p in P] + [float(self.st['first'] or now)])) / (365.25 * 86400.), 1.), 7 / 365.25)
        k = {x: sum(1 for p in P if p['kind'] == x) for x in PAGE}
        return dict(pages=len(P), budget=int(self.param('slo.pages_year')), rows=[dict(kind=x, he=PAGE[x], n=k[x], per_year=round(k[x] / yrs, 1), designed=DESIGNED[x], high=bool(k[x] >= 2 and k[x] / yrs > 2 * DESIGNED[x])) for x in PAGE],
                    fix=[p['key'] for p in P if p.get('again')])

    def view(self):
        now = float(self.clock()); n, b = self.month(now)
        with self.lock:
            return dict(pages=[dict(p) for p in self.st['pages'][-12:]][::-1], rates=self.rates(now), freeze=self.freeze(now), month=dict(bars=n, late=b, pct=round(100. * (1 - b / n), 2) if n else None, target=100. * float(self.param('slo.plan_applied_target'))),
                        frozen=[dict(v, key=k) for k, v in self.st['frozen'].items()], digest=self.lines(1)[:25], incidents=[dict(i) for i in self.st['incidents'] if i.get('need')][-5:])


def heartbeat_ok(decision_age, step_ages, limit=900., step_limit=300.):
    """may the outside watcher be told "alive": the decision is fresh AND the executor of every real-money account finished a good step
    lately (step_ok, stamped at most every 30 s). A real-money account with no stamp is not alive. No real-money account: the decision alone."""
    if decision_age is None or decision_age > limit: return False
    return all(a is not None and a <= step_limit for a in step_ages)


DEFAULTS = {'slo.pages_year': 6, 'slo.plan_applied_target': .995, 'slo.min_bad': 3, 'slo.postmortem_share': .2, 'slo.step_ok_s': 300.}
