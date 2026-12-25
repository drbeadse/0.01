#!/usr/bin/env python3
"""V0.02: the authority. The user's request (12.12): "give the system authority to improve the real money and the range harvest
toward the goal", chosen as: full, inside an envelope of the whole account, frozen at a 20% drawdown.

One click turns it on (the page asks once; no phrase, as the user chose for the lessons), one click turns all of it off at once.
What it may do, and only this:
  lower   a real sleeve whose own test does not hold at today's price (route_check, R3 for the harvest) on 3 days in a row, while the
          loop's standing against V7 is negative (t < 0), is paused: its open lots keep their sell orders, its resting buy is
          cancelled, and its free cash goes back to the account, where the core of V7 takes it (core_resize_on_budget). Every day after
          that, cash a sold lot brings back is freed the same way. Allowed also while frozen: it only takes risk away.
  raise   the loop's own ladder (loop.py, level 2), inside the envelope, in steps of 25%, 50% and 100%, only for a family the loop
          calls a candidate whose route's test holds today, and never a route the user did not confirm once (unchanged rules; the
          authority stands in for the level-2 phrase).
  lessons the error loop in mode a (a tightening lesson is in force at once); a lesson that finished its shadow ("ready") is promoted.
  AI      when the loop calls the AI family a candidate, its authority over the core target is turned on (every lock of AUTH_SAFE stays).
  core    the champion (core_follow, loop.py): set by the engine from the loop's candidates, inside this authority only.
Freeze  a drawdown of 20% from the account's peak (time-weighted, deposits and withdrawals left out) or a loss of 5% in one day freezes
        every raise, promotion and new authority; lowering goes on. Only the user's click lifts it.
Every action is written to the loop's decisions (family 'authority'), sent as a message, and shown on the live and loop pages.
Nothing here places an order; each action goes through the account's own setters, with all their checks.

V0.11 (S0-21, LIMITS expand_auto False = engine_safety.authority_reduce_only on, the default): the authority acts by itself only where it
lowers risk or undoes its own change: the pause of a harvest and its cash to the core, the freeze, V8's conservative core, a harvest
variant's gate (an AND), the allocator's and the market state's enforcement (they only shrink or block entries), the lessons in mode a and
the promotion of a TIGHTENING lesson (never the core after S0-20), and every undo. What raises risk or moves real money away from V7 is a
PROPOSAL (recorded, sent once, on the card with an approve button): the AI brain's authority over the core (V0.10 gave it with the AI's
consent phrase it supplied itself, outside the 24-hour governance delay), the champion the core follows, the factory's small-money
experiment, and the promotion of an EXPANDING lesson (a rule gate lifted). The user's click goes through the governance delay (24 hours,
cancellable) and apply() checks again when it comes due. set(True) and release() no longer raise the loop's ladder to level 2 (that is the
user's own click on the loop page). A champion or an AI authority turned on before stays on. expand_auto True = V0.10 exactly.
B6 fix round: a ladder at level 2 that the authority itself set before (V0.10's set(True) or release()) goes back to level 1 at the next
daily (_ladder_own; a level 2 the user confirmed on the loop page stays); the AI's authority approved on this card belongs to the authority
(the engine: turning it off cancels a waiting approval and turns an applied one off, and it is not applied while the authority is off or
frozen); with expand_auto no proposal is stored, shown or approvable (V0.10 had none).
V0.11 stage 2 (S2E fix round, O24(a)): every act of the authority on real money goes through the owner's two switches, by its direction in
proposals.AUTO: enforce.raise_by_owner for what can raise exposure, a budget or a variant's risk (a mixed or unknown direction counts as a
raise), enforce.demote_by_owner for what lowers it. 'off' = as above; 'shadow' = as above, and the gap ledger keeps what would have waited;
'on' = not done: one row on the list of proposals until the owner answers (_auto, _do, apply). The freeze and the setters' own locks never wait."""
import copy, time
import pandas as pd

LIMITS = dict(max_dd_pct=20., max_day_loss_pct=5., strike_days=3, expand_auto=False)      # V0.11 (S0-21): expand_auto True = V0.10 (raises by itself)
PROPOSAL_HE = dict(ai='סמכות למוח ה-AI על יעד הליבה', follow='הליבה עוקבת אחרי האלוף של הלולאה', experiment='ניסוי בכסף קטן מהמפעל', lesson='קידום לקח מרחיב',
                   # V0.11 stage 2 (S2E fix round): the acts that the two switches turn into proposals
                   follow_step='הליבה עולה שלב במעקב אחרי האלוף', follow_off='הליבה מפסיקה לעקוב אחרי האלוף', cons_on='הליבה עוברת למצב השמרני (V8)', cons_off='הליבה חוזרת מהמצב השמרני ל-V7',
                   gates_on='האכיפה של המקצה ושל מצב השוק נדלקת', gates_off='האכיפה של המקצה ושל מצב השוק נכבית', hv_variant='הקציר לוקח את השער של הגרסה השעתית', hv_variant_off='הקציר חוזר לשער הרגיל',
                   release_cash='הכסף הפנוי של הקציר עובר לליבה')
NEXT_ERR = 'מי שיוביל את הליבה אחרי הסיום השתנה מאז האישור, ולכן הוא לא חל. השורה ברשימת ההצעות מראה את המספרים של עכשיו'          # V0.11 last checks (S2E-E3)
OFF_DAYS = 14          # a family that is no longer a candidate for this many days: what was turned on for it is undone
REJECT_DAYS = 28       # the owner's no: the same act is not proposed again for this many days (as LiveBot.auto_pause)


# ---- V0.11 stage 2 (S2E second fix round, S2E-R1): a lead over the real core that has ended
def lead_end(X, v7):
    """THE rule of a lead that has ended (the AI's authority once the loop's verdict is no longer 'candidate'; the champion once it was no candidate for OFF_DAYS days), from the moment its end is
    due and until the end is in force or the family is a candidate again: the family decides nothing any more, and the core's target is min(V7's own target now, the last target that was applied
    when the end became due). It holds while the proposal waits, during the 24 hours after the owner's yes, after his no, after a restart, and in a bar whose V7 target is not known (S0-14).
    X: the record of the end, dict(level=that last target, now=what this gave last). V7 moves the core under the level at any time, down and up again to the level. v7 None (not known): the last
    target holds and never rises. None only when nothing at all is known"""
    l, n = X.get('level'), X.get('now')
    if v7 is None: t = n if n is not None else l
    else: t = float(v7) if l is None else min(float(l), float(v7))
    if t is not None: X['now'] = round(float(t), 4)
    return t


def lead_day(X, day, t):
    """the decision id of a target of lead_end: one a day, and a new one inside the day when the target falls (the core takes a target once per id): down at once, up with the next day's decision.
    None without V7's day: the core then keeps the target it has"""
    if day is None or t is None: return None
    if X.get('day') != day or X.get('low') is None or float(t) < float(X['low']) - 1e-9: X.update(day=day, low=round(float(t), 4))
    return f"{day}~end{round(float(X['low']) * 1e4)}"


def lead_to(v7, nxt=None):
    """V0.11 last checks (S2E-E3): the highest target the core comes to once the lead has ended: V7's own, or of the one who leads then (nxt: dict(key, he, now=its target in the first step, full=where its
    ramp ends, ramp), from the engine's lead_after). None: not known"""
    if nxt is None or nxt.get('key') == 'v7': return None if v7 is None else float(v7)
    return None if nxt.get('now') is None or nxt.get('full') is None else max(float(nxt['now']), float(nxt['full']))


def lead_dir(X, v7, nxt=None):
    """which way the end of a held lead moves the core now: 'lower' only when the level it holds is above the target of who leads after it (V7, or nxt) and that one is not above what the core holds
    now (nothing rises); under it, equal or not known: 'raise'"""
    l = X.get('level'); to = lead_to(v7, nxt)
    if X.get('led') is False: return 'raise'          # it did not lead the core: what its end moves is not known
    return 'lower' if l is not None and v7 is not None and to is not None and float(l) > to + 1e-9 and to <= float(v7) + 1e-9 else 'raise'


def lead_he(X, v7):
    """what the row on the list, the push and the weekly digest say of a lead that ended, in numbers: what the core holds, what V7 wants now, and that the family decides nothing any more"""
    p = lambda x: 'לא ידוע' if x is None else f'{float(x) * 100:.0f}%'; l = X.get('level'); t = X.get('now') if v7 is None else v7 if l is None else min(float(l), float(v7))
    return f"הוא לא מחליט יותר כלום על הליבה. הליבה מחזיקה {p(t)}, {'היעד של V7 לא ידוע עכשיו' if v7 is None else f'V7 רוצה עכשיו {p(v7)}'}, והיעד האחרון שהוחל לפני הסיום היה {p(l)}. עד שהסיום ייכנס לתוקף הליבה מחזיקה את הנמוך מבין היעד של V7 והיעד האחרון הזה, ולכן היא יכולה להישאר מתחת ל-V7 כל עוד אין תשובה."


def lead_ask(d, X, v7, nxt=None):
    """what the owner's yes does now, by the direction. V0.11 last checks (S2E-E3): with who leads the core after it when that is not V7, its target now, and the rise to that target with its ramp"""
    p = lambda x: f'{float(x) * 100:.0f}%'; l = X.get('level'); to = lead_to(v7, nxt); own = nxt is None or nxt.get('key') == 'v7'
    who = '' if own else f"אחרי הסיום {nxt['he']} מוביל את הליבה, והיעד שלו {'לא ידוע עכשיו' if to is None else 'עכשיו ' + p(nxt['full'])}. "
    if d == 'lower': return who + 'הסיום לא מעלה את החשיפה עכשיו, ולכן אישור חל מיד.'
    up = 0. if l is None or v7 is None or to is None else to - min(float(l), float(v7)); how = ''
    if up > 1e-9 and not own: how = f" (מ-{p(min(float(l), float(v7)))} ל-{p(to)}" + (f": {p(nxt['now'])} בצעד הראשון, ואחר כך {nxt['ramp']}" if float(nxt['now']) < float(nxt['full']) - 1e-9 else '') + ')'
    return who + f"הסיום {f'מעלה את החשיפה עכשיו ב-{up * 100:.0f} נקודות{how}' if up > 1e-9 else 'יכול להעלות את החשיפה'}, ולכן אישור נכנס לתוקף אחרי 24 שעות." + ('' if own else str(nxt.get('note') or ''))


def t_of(v):
    """the loop's standing of a family against V7: the full verdict's t, else the interim one, else the starting point's from history"""
    v = v or {}
    for k in ('vs_bench', 'interim', 'start'):
        x = v.get(k)
        if isinstance(x, dict) and x.get('t') is not None:
            try: return float(x['t'])
            except Exception: pass
    return None


def _rel_v2(b):
    """V0.11 (S0-05): the account moves the harvest's free cash itself (live.safety.hv_release_v2 on, and a LiveBot that has hv_release_cash)"""
    try: return bool(hasattr(b, 'hv_release_cash') and b.safe('hv_release_v2', True))
    except Exception: return False


def _hv_cut(b):
    """V0.11 (B4 fix round): the harvest's cash that can move to the core now (bot.hv_reserved(booked=True): a partly filled sell's dollars
    reach its cash only with its lot's close; one_free_usd off: V0.10's hv_reserved). V0.11 stage 2 (S2E): 0 while it is held (the owner moved the
    harvest to shadow, or enforce.hv_move_cash on): it moves only by the owner's release"""
    if getattr(b, '_hv_keep', None) is not None and b._hv_keep(): return 0.
    try: return b.hv_reserved(booked=True)
    except TypeError: return b.hv_reserved()


class Authority:
    def __init__(self, loop, notify=None, log=None, clock=time.time, limits=None):
        self.loop = loop; self.notify = notify or (lambda t: None); self.log = log or (lambda *a: None); self.clock = clock
        self.lim = dict(LIMITS, **(limits or {}))

    # V0.11 stage 2 (S2E fix round): given by the engine (auth_sync): the account's mode of one enforce switch, and its gap ledger. None: 'off', nothing written
    mode_fn = None; note_fn = None
    next_fn = None           # V0.11 last checks (S2E-E3): the engine's (V7's target) -> who leads the core after the champion's end (lead_after); None: V7
    level_fn = None          # S2E second fix round (S2E-R1): the engine's (route, own record) -> (the last target that was applied, whether this family led the core at all); None: the own record

    def _mode(self, d):
        """'off', 'shadow' or 'on' of the switch of a direction: 'lower' = enforce.demote_by_owner, anything else = enforce.raise_by_owner"""
        try: m = self.mode_fn('demote_by_owner' if d == 'lower' else 'raise_by_owner') if self.mode_fn else 'off'
        except Exception: m = 'off'
        return m if m in ('shadow', 'on') else 'off'

    def _xa(self):
        """may the authority raise by itself: expand_auto (V0.10), and not while enforce.raise_by_owner is 'on'"""
        return bool(self.lim.get('expand_auto')) and self._mode('raise') != 'on'

    def asks(self):
        """has the authority proposals for the owner: always without expand_auto, else only while one of the two switches is 'on'"""
        return not self.lim.get('expand_auto') or 'on' in (self._mode('raise'), self._mode('lower'))

    def _note(self, code, text, kind):
        try: self.note_fn and self.note_fn(code, text, kind)
        except Exception: pass

    def _auto(self, kind, d, text, do, props, **k):
        """S2E fix round (O24(a)): one act of the authority on real money, in the direction d ('lower' or 'raise') by its switch: 'off' = do() as before; 'shadow' = do(), and the gap ledger keeps
        that with the switch 'on' it would have waited; 'on' = not done: the proposal `kind` in props, held while the reason for it holds. Returns the actions done (do() gives one, or None)"""
        m = self._mode(d)
        if m == 'on':
            if d != 'lower' and self.A.get('frozen'): return []          # frozen: nothing that raises is offered (apply() would refuse it)
            props[kind] = dict(k, text=text, dir=d); self._note('demote_wait' if d == 'lower' else 'raise_wait', 'הסמכות: ' + text, kind); return []
        a = do()
        if a and a.get('done') and m == 'shadow': self._note('demote_auto' if d == 'lower' else 'raise_auto', 'הסמכות: ' + str(a.get('text')), kind)
        return [a] if a else []

    @property
    def A(self):
        return self.loop.st.setdefault('authority', dict(on=False, at=None, peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[]))

    def _ts(self): return time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock()))

    def _act(self, action, text, done=True, push=True, **k):
        a = dict(t=self._ts(), family='authority', action=action, done=done, text=text, **k); A = self.A
        A['actions'] = (A.get('actions') or [])[-49:] + [a]
        with self.loop.lock: self.loop.st['decisions'].append(a); self.loop.st['decisions'] = self.loop.st['decisions'][-300:]
        if push: self.notify('סמכות: ' + text)
        self.log('authority', action, text); return a

    # ---- the click
    def set(self, on, equity=None, lessons=None, aib=None):
        """on=True with the account's equity now: the envelope (the whole account, 20% drawdown, 5% a day), the ladder's level 2 (V0.11:
        only with expand_auto; the authority no longer raises the ladder by itself), the lessons in mode a. on=False: all of it off at once
        (nothing is sold by that)."""
        from loop import ENV_CONFIRM, AUTO_CONFIRM
        A = self.A
        if on:
            eq = float(equity or 0.)
            if eq < 10: return dict(ok=False, error='צריך שווי של 10$ לפחות בחשבון האמיתי כדי לקבוע מעטפת')
            r = self.loop.set_envelope(True, total_usd=round(eq, 2), per_family_usd=round(eq, 2), max_day_loss_usd=round(eq * self.lim['max_day_loss_pct'] / 100, 2),
                                       max_dd_pct=self.lim['max_dd_pct'], allowed=['harvest'], confirm=ENV_CONFIRM)
            if not r.get('ok'): return r
            if self.lim.get('expand_auto'):          # V0.11 (S0-21): level 2 (raises by itself) is the user's own click on the loop page
                r = self.loop.set_autonomy(2, confirm=AUTO_CONFIRM)
                if not r.get('ok'): return r
            if lessons is not None:
                lessons.authority_on = True
                try: lessons.set_mode('a', by='authority')
                except Exception: pass
            A.update(on=True, at=self._ts(), peak=None, prev=None, last_day=None, frozen=None, strikes={}, equity_at_on=round(eq, 2))
            # V0.11 (B6 fix round): an 'on' without expand_auto did not set the ladder (_ladder_own tells the two apart); with it, V0.10's state
            if self.lim.get('expand_auto'): A.pop('on_reduce_only', None)
            else: A['on_reduce_only'] = True
            self._act('on', f'הסמכות פעילה: מעטפת של כל החשבון ({eq:.2f}$), עצירה בירידה של {self.lim["max_dd_pct"]:g}% מהשיא או {self.lim["max_day_loss_pct"]:g}% ביום. '
                            + ('מסלול שהמבחן שלו לא מחזיק 3 ימים והוא מאחורי V7 יושהה והכסף שלו יעבור לליבה; מועמד בלולאה יעלה בהדרגה; לקחים מוכנים יקודמו.' if self.lim.get('expand_auto') else
                               'מסלול שהמבחן שלו לא מחזיק 3 ימים והוא מאחורי V7 יושהה והכסף שלו יעבור לליבה; לקחים מהדקים מוכנים יקודמו. כל הגדלה (מוח AI, הליבה עוקבת אחרי מועמד, ניסוי, לקח מרחיב) '
                               'תוצע לך עם כפתור אישור, ותיכנס לתוקף 24 שעות אחרי האישור.')
                            + (' גם הורדת סיכון של הסמכות היא הצעה שמחכה לתשובה שלך (demote_by_owner).' if self._mode('lower') == 'on' else ''))
        else:
            self.loop.set_autonomy(0); self.loop.set_envelope(False)
            if lessons is not None:
                lessons.authority_on = False
                try: lessons.set_mode('c', by='authority')
                except Exception: pass
            if A.get('ai_by_authority') and aib is not None:
                try: aib.set_authority(False)
                except Exception: pass
            A.update(on=False, at=self._ts(), frozen=None, ai_by_authority=False); A.pop('proposals', None); A.pop('on_reduce_only', None)      # V0.11 (S0-21): its proposals go with it
            self._act('off', 'הסמכות כובתה: המעטפת, סולם האוטונומיה ומצב a של הלקחים כבויים. שום דבר לא נמכר בגלל זה; מסלול שהושהה נשאר מושהה עד שתחזיר אותו.')
        self.loop.save(); return dict(ok=True, authority=self.view())

    def release(self):
        """the user lifts a freeze"""
        from loop import AUTO_CONFIRM
        A = self.A
        if not A.get('frozen'): return dict(ok=False, error='הסמכות לא קפואה')
        A['frozen'] = None; A['peak'] = None
        if A.get('on') and self.lim.get('expand_auto'): self.loop.set_autonomy(2, confirm=AUTO_CONFIRM)      # V0.11 (S0-21): not by itself
        self._act('release', 'שחררת את ההקפאה: הסמכות חוזרת לפעול, והשיא נמדד מעכשיו', **({} if self.lim.get('expand_auto') else dict(reduce_only=True)))      # B6 fix round: this release set no ladder
        self.loop.save(); return dict(ok=True, authority=self.view())

    # ---- once a day, after the loop's verdicts
    def daily(self, bots, day, ratio=None, equity=None, lessons=None, aib=None, route_ok=None, routes=None):
        """bots: {name: LiveBot}; ratio: the real account's time-weighted growth (LiveBot.perf_ratio); route_ok(route): True or why not."""
        A = self.A
        if not A.get('on'):
            if A.get('gates') and (routes or {}).get('gates'):              # V0.03: the authority is off: the enforcement it turned on goes off too
                (routes or {})['gates'](False); A['gates'] = None; self.loop.save()
            return []
        acts = []; vv = self.loop.st.get('verdicts') or {}; first = A.get('last_day') != day
        # 0. V0.11 (B6 fix round, without expand_auto): the loop's ladder at level 2 that the authority itself set goes back to level 1
        if not self.lim.get('expand_auto'):
            try: acts += self._ladder_own()
            except Exception as e: acts.append(self._act('error', f'ladder: {type(e).__name__}: {str(e)[:120]}', done=False, push=False))
        # 1. the freeze: a drawdown from the peak, or one day's loss
        if ratio is not None and first:
            r = float(ratio); pk = max(float(A.get('peak') or r), r); dd = (1 - r / pk) * 100 if pk > 0 else 0.; prev = A.get('prev')
            dl = (r / float(prev) - 1) * 100 if prev else 0.; A.update(peak=pk, prev=r, dd_pct=round(dd, 2), day_pct=round(dl, 2))
            if not A.get('frozen') and (dd >= self.lim['max_dd_pct'] or dl <= -self.lim['max_day_loss_pct']):
                A['frozen'] = dict(t=self._ts(), why=f'ירידה של {dd:.1f}% מהשיא' if dd >= self.lim['max_dd_pct'] else f'הפסד של {-dl:.1f}% ביום')
                self.loop.st.setdefault('autonomy', {})['level'] = 0          # no raise while frozen (the envelope stays on: the loop's level 1 still lowers)
                acts.append(self._act('frozen', f"הסמכות קפואה: {A['frozen']['why']}. אין הגדלות ואין קידומים עד שתשחרר בדף; הקטנת סיכון ממשיכה." + (' האלוף מחזיק את הליבה מתחת ליעד של V7, והיא נשארת שם עד שתשחרר או תכבה את הסמכות (raise_by_owner).' if self._mode('raise') == 'on' and A.get('champion') and self._follow_dir(A['champion']) == 'raise' and A['champion'].get('applied') is not None else '')))
        if equity is not None and float(equity) >= 10 and (self.loop.st.get('envelope') or {}).get('on'):
            E = self.loop.st['envelope']; E['total_usd'] = E['per_family_usd'] = round(float(equity), 2); E['max_day_loss_usd'] = round(float(equity) * self.lim['max_day_loss_pct'] / 100, 2)
        xa = self._xa(); props = {}          # the proposals of this pass (V0.11, S0-21; S2E fix round: and the acts that wait for the owner)
        # 2. lower: a real harvest whose test does not hold today and that stands behind V7
        hv_t = t_of(vv.get('hv_shadow'))
        for n, b in (bots or {}).items():
            try:
                h = b.st.get('harvest') or {}; mode = h.get('mode'); S = A.setdefault('strikes', {}); D = A.setdefault('demoted', {})
                if mode == 'real':
                    rc = route_ok('harvest') if route_ok else True
                    bad = rc is not True and hv_t is not None and hv_t < 0
                    if first: S[n] = int(S.get(n) or 0) + 1 if bad else 0
                    if bad and S[n] >= int(self.lim['strike_days']):
                        r1 = b.auto_pause('authority', f'המבחן שלו לא מחזיק {int(self.lim["strike_days"])} ימים ({rc}), t={hv_t:.2f} מול V7') if hasattr(b, 'auto_pause') else b.set_harvest('paused')
                        if r1.get('code') == 'demote_wait':          # V0.11 stage 2 (S2E, enforce.demote_by_owner on): a proposal on the rules page waits for the owner; said there once, not a failure to repeat on every pass
                            if first: acts.append(self._act('demote_wait', f"קציר טווח ({n}): המבחן שלו לא מחזיק {S[n]} ימים ({rc}). ההצעה להשהות אותו ממתינה לתשובה שלך, ושום דבר לא השתנה.", done=False, push=False, account=n))
                            continue
                        cut = _hv_cut(b); bi = float(((h.get('real') or {}).get('budget_in')) or 0.); r2 = None
                        if self._mode('raise') == 'on': self._cash_ask(n, b, cut, props); cut = 0.          # V0.11 stage 2 (S2E fix round): dollars that become the core's raise its exposure
                        # V0.11 (S0-05, live.safety.hv_release_v2): the free cash itself moves (bot.hv_release_cash); V0.10 set the budget to
                        # max(budget - cash, 0), so a harvest in profit kept the profit and each later day 'moved' it again
                        if r1.get('ok') and cut >= .01:
                            r2 = b.hv_release_cash(cut) if _rel_v2(b) else b.set_harvest(budget=max(bi - cut, 0.))
                            if self._mode('raise') == 'shadow' and r2.get('ok'): self._note('raise_auto', f'הסמכות: {cut:.2f}$ של הקציר ({n}) עברו לליבה', 'release_cash')
                        ok = bool(r1.get('ok'))
                        if ok: D[n] = day; S[n] = 0; self.loop.st.setdefault('loop_paused', {})[n] = day
                        acts.append(self._act('demote', f"קציר טווח ({n}) הושהה: המבחן שלו לא מחזיק {int(self.lim['strike_days'])} ימים ({rc}), והעמידה שלו מול V7 t={hv_t:.2f}. "
                                                        f"המנות הפתוחות נשארות עם פקודות המכירה; " + (f"{cut:.2f}$ פנויים עוברים לליבה." if self._mode('raise') != 'on' else 'הסמכות לא מעבירה את הכסף הפנוי שלו לליבה (raise_by_owner).') if ok else f"השהיית הקציר ({n}) נכשלה: {r1.get('error')}",
                                              done=ok, account=n))
                    elif bad: acts.append(self._act('strike', f"קציר טווח ({n}): המבחן לא מחזיק היום ({rc}), t={hv_t:.2f} מול V7. יום {S[n]} מתוך {int(self.lim['strike_days'])} לפני השהיה.", done=False, push=False, account=n))
                elif mode == 'paused' and n in D:
                    cut = _hv_cut(b); bi = float(((h.get('real') or {}).get('budget_in')) or 0.)
                    if cut >= .01 and self._mode('raise') == 'on': self._cash_ask(n, b, cut, props)          # V0.11 stage 2 (S2E fix round)
                    elif cut >= .01:                                       # a lot sold since: its cash goes to the core too
                        r2 = b.hv_release_cash(cut) if _rel_v2(b) else b.set_harvest(budget=max(bi - cut, 0.))
                        if r2.get('ok'):
                            acts.append(self._act('release_cash', f'קציר טווח ({n}): {cut:.2f}$ ממנה שנמכרה עוברים לליבה', push=False, account=n))
                            if self._mode('raise') == 'shadow': self._note('raise_auto', 'הסמכות: ' + acts[-1]['text'], 'release_cash')
            except Exception as e: acts.append(self._act('error', f'{n}: {type(e).__name__}: {str(e)[:120]}', done=False, push=False))
        # 3. while not frozen: the lessons that finished their shadow, and the AI when the loop calls it a candidate
        # V0.11 (S0-21): without expand_auto an expanding lesson and the AI's authority are proposals (props), approved by the user's click
        if not A.get('frozen'):
            if lessons is not None:
                for lid, L in list((lessons.st.get('lessons') or {}).items()):
                    if L.get('status') == 'ready' and L.get('kind') != 'report':
                        if not xa and L.get('kind') != 'tighten':
                            props['lesson:' + str(lid)] = dict(id=lid, text=f"לקח {lid} מוכן לקידום, והוא מרחיב ({str(L.get('text'))[:120]}): הקידום שלו צריך את האישור שלך (בתוקף 24 שעות אחרי האישור)"); continue
                        d_ = 'lower' if L.get('kind') == 'tighten' else 'raise'
                        acts += self._auto('lesson:' + str(lid), d_, f"לקח {lid} מוכן לקידום ({'מהדק' if d_ == 'lower' else 'מרחיב'}): {str(L.get('text'))[:120]}", lambda lid=lid, L=L: self._act('promote_lesson', f"לקח {lid} קודם: {str(L.get('text'))[:140]}") if lessons.promote(lid, by='authority').get('ok') else None, props, id=lid)
            if aib is not None and (vv.get('ai') or {}).get('verdict') == 'מועמד לקידום' and not (aib.st.get('authority') or {}).get('on') and not xa:
                props['ai'] = dict(text='הלולאה קוראת למוח ה-AI מועמד; הסמכות שלו על יעד הליבה צריכה את האישור שלך (בתוקף 24 שעות אחרי האישור)')
            elif aib is not None and (vv.get('ai') or {}).get('verdict') == 'מועמד לקידום' and not (aib.st.get('authority') or {}).get('on'):
                try:
                    from aibrain import CONFIRM_AI
                    r = aib.set_authority(True, confirm=CONFIRM_AI, loop_verdict='מועמד לקידום')
                    if r.get('ok'):
                        A['ai_by_authority'] = True; acts.append(self._act('ai_on', 'מוח ה-AI מועמד בלולאה: הסמכות שלו על יעד הליבה הופעלה (כל המנעולים שלו נשארים)'))
                        if self._mode('raise') == 'shadow': self._note('raise_auto', 'הסמכות: ' + acts[-1]['text'], 'ai')          # (S2E fix round: 'on' is a proposal above, _xa)
                except Exception: pass
        # 4. connect: the families that have no way to real money of their own (V0.02, section 5)
        try: acts += self._connect(vv, day, routes or {}, bool(A.get('frozen')), first, props=props)
        except Exception as e: acts.append(self._act('error', f'connect: {type(e).__name__}: {str(e)[:120]}', done=False, push=False))
        if self.asks(): acts += self._propose(props, day)
        else: A.pop('proposals', None)          # V0.11 (B6 fix round): expand_auto = V0.10: no proposals stored (B6 left an empty {})
        A['last_day'] = day; self.loop.save(); return acts

    @staticmethod
    def _tmin(s):
        """'%Y-%m-%d %H:%M' (local, as _ts and the loop write their times) in seconds, or None"""
        try: return time.mktime(time.strptime(str(s), '%Y-%m-%d %H:%M'))
        except Exception: return None

    def _ladder_own(self):
        """V0.11 (B6 fix round, S0-21; daily, without expand_auto): the loop's ladder at level 2 that the authority itself set goes back to
        level 1. V0.10's set(True) and release() raised it with the phrase they supplied, and an install upgraded with the authority on kept
        it: the loop went on raising the harvest by itself, which since S0-21 is the user's own click on the loop page. Level 1 keeps the
        envelope, so the loop still lowers by itself, and nothing is sold. The authority set it when the ladder's confirmed_at is the minute
        (within 60 s) of the authority's 'on' (A['at'], unless that 'on' was made without expand_auto: on_reduce_only) or of a 'release' made
        with expand_auto (a release without it is marked reduce_only). A level 2 the user confirmed on the loop page at another time stays;
        one with no confirmation time at all is no click of the user's (set_autonomy always writes it) and goes back too."""
        if not self.ladder_by_authority(): return []
        r = self.loop.set_autonomy(1); ok = bool(r.get('ok'))
        return [self._act('ladder_down', 'סולם האוטונומיה של הלולאה חזר לרמה 1: את רמה 2 (הלולאה מעלה את הקציר לבד) הפעילה הסמכות בגרסה קודמת, בלי לחיצה שלך, '
                                         'ומעכשיו הסמכות לא מגדילה סיכון לבד. הלולאה ממשיכה להקטין סיכון לבד בתוך המעטפת, ושום דבר לא נמכר. כדי שהלולאה תעלה לבד, הפעל רמה 2 בדף הלולאה.'
                                         if ok else f"החזרת סולם האוטונומיה לרמה 1 נכשלה: {r.get('error')}", done=ok)]

    def ladder_by_authority(self):
        """V0.11 (MB1A fix round, T3): True when the loop's ladder is at level 2 and the authority itself set it (_ladder_own's test, read only:
        the renewal list is built at the first start, before the daily that lowers it, and must not read it as the owner's approval)"""
        au = self.loop.st.get('autonomy') or {}
        if int(au.get('level') or 0) < 2: return False
        ca = self._tmin(au.get('confirmed_at'))
        if ca is None: return True
        A = self.A; ts = [A.get('at')] if A.get('at') and not A.get('on_reduce_only') else []
        for a in list(A.get('actions') or []) + [d for d in (self.loop.st.get('decisions') or []) if isinstance(d, dict) and d.get('family') == 'authority']:
            if a.get('action') == 'release' and not a.get('reduce_only'): ts.append(a.get('t'))
        return any(t is not None and abs(t - ca) <= 60 for t in map(self._tmin, ts))

    def ai_approved(self):
        """V0.11 (B6 fix round): the AI's authority the user approved on this card (the engine: authority_approve, gov_tick) belongs to the
        authority: set(False) turns it off with the rest, as one it turned on itself (V0.10)."""
        A = self.A; A['ai_by_authority'] = True; (A.get('proposals') or {}).pop('ai', None)
        self._act('ai_on', 'אישרת: הסמכות של מוח ה-AI על יעד הליבה הופעלה (כל המנעולים שלו נשארים); כיבוי הסמכות מכבה גם אותה', push=False); self.loop.save()

    # ---- V0.11 (S0-21): proposals, and the user's approval of one
    def _propose(self, props, day, scope=None):
        """props: {kind: dict(text, ...)} that hold today. A new one is recorded and sent; one still open is told again after 7 days; one
        that no longer holds (no longer a candidate, frozen, given) leaves the list. scope: the kinds this call answers for (None: all)."""
        A = self.A; old = A.get('proposals') or {}; acts = []
        new = {k: v for k, v in old.items() if scope is not None and k.split(':')[0] not in scope}
        for k, p in props.items():
            if self._rejected(k, day): continue          # V0.11 stage 2 (S2E fix round): his no holds for REJECT_DAYS
            o = old.get(k) or {}; p = dict(p, kind=k, since=o.get('since') or day, told=o.get('told'), he='קידום לקח מהדק' if k.startswith('lesson:') and p.get('dir') == 'lower' else PROPOSAL_HE.get(k.split(':')[0], k))
            try: due = p['told'] is None or (pd.Timestamp(day) - pd.Timestamp(p['told'])).days >= 7
            except Exception: due = p['told'] != day
            if k == 'follow_off' and p['told'] is not None: due = False          # S2E second fix round: said once when it starts; the weekly digest repeats it while it waits
            if due: p['told'] = day; acts.append(self._act(k.split(':')[0] + '_proposed', p['text'], done=False, proposal=k))
            new[k] = p
        A['proposals'] = new; return acts

    def _age(self, day, d0):
        try: return (pd.Timestamp(day) - pd.Timestamp(d0)).days
        except Exception: return 0

    def _rejected(self, kind, day):
        x = (self.A.get('rejected') or {}).get(kind); return x is not None and self._age(day, x) < REJECT_DAYS

    def reject(self, kind, day=None):
        """S2E fix round: the owner's no to a proposal of the authority: it leaves the list, nothing changes, and the same act is not proposed again for 28 days"""
        A = self.A; P = A.get('proposals') or {}
        if kind not in P: return dict(ok=False, error='אין הצעה כזו של הסמכות עכשיו')
        p = P.pop(kind); R = A.setdefault('rejected', {}); R[kind] = day or time.strftime('%Y-%m-%d', time.gmtime(self.clock())); A['rejected'] = dict(list(R.items())[-60:])
        self._act('rejected', f"דחית: {p.get('he') or kind}. לא יוצע שוב {REJECT_DAYS} ימים", push=False, proposal=kind); self.loop.save(); return dict(ok=True)

    def _cash_ask(self, n, b, cut, props):
        """S2E fix round (enforce.raise_by_owner on): the authority does not move the harvest's cash to the core by itself. While the account's own release (V0.09, live.safety.hv_release, under
        enforce.hv_move_cash) moves it, there is nothing to ask; with that release off, one proposal for the account"""
        try: own = bool(b.safe('hv_release', True))
        except Exception: own = False
        if cut >= .01 and not own and not self.A.get('frozen'): props[f'release_cash:{n}'] = dict(dir='raise', acct=n, usd=round(cut, 2), text=f'קציר טווח ({n}): {cut:.2f}$ פנויים של הקציר המושהה. להעביר אותם לליבה? (בתוקף 24 שעות אחרי האישור)')

    def _follow_dir(self, C):
        """which way ending the champion's lead moves the core: 'lower' only when it holds the core above V7's own target now; below it, or not known: 'raise'"""
        nxt = self._next(C)          # V0.11 last checks (S2E-E3): against who leads after it, which is not always V7
        if nxt and str(nxt.get('key')).startswith('ai'): return 'raise'          # (the AI leads the core now, and after it: what this end would move later is not known)
        return lead_dir(C['end'] if isinstance(C.get('end'), dict) else dict(level=C.get('applied')), C.get('v7'), nxt)          # (S2E second fix round: 'end': it ended, and is held)

    def _next(self, C):
        """who leads the core once the champion's lead has ended (the engine's lead_after, S2E-E3); None: V7, or not known here"""
        try: return self.next_fn(C.get('v7')) if self.next_fn else None
        except Exception as e: self.log('authority', 'next lead', repr(e)[:160]); return dict(key='?', he='מי שיוביל אחריו', now=None, full=None, ramp='')

    def peek(self, v7_target, exposure_of):
        """V0.11 last checks (S2E-E3): what champion_target gives now, by the same code on a copy: nothing here or on the disk changes"""
        from types import SimpleNamespace as NS
        X = copy.copy(self); st = getattr(self.loop, 'st', None) or {}; X.loop = NS(st=dict(authority=copy.deepcopy(self.A), verdicts=st.get('verdicts')), cfg=getattr(self.loop, 'cfg', {}), save=lambda: None)
        X.next_fn = X.note_fn = None; X.log = lambda *a: None
        return X.champion_target(v7_target, exposure_of)

    def _ended(self, C):
        """S2E second fix round (S2E-R1): has the champion's lead ended: it has not been a candidate for OFF_DAYS days. Then C['end'] is the record of lead_end, with the last target of it that was
        applied; written to disk when it is made, so a restart keeps it. None while it leads (a candidate again: the record goes)"""
        if int(C.get('off') or 0) < OFF_DAYS: C.pop('end', None); return None
        if not isinstance(C.get('end'), dict):
            l, led = C.get('applied'), True
            try:
                if self.level_fn: l, led = self.level_fn('champion', l)
            except Exception as e: self.log('authority', 'lead level', repr(e)[:160])
            C['end'] = dict(level=None if l is None else round(float(l), 4), since=time.strftime('%Y-%m-%d', time.gmtime(self.clock())), **({} if led else dict(led=False)))
            try: self.loop.save()
            except Exception as e: self.log('authority', 'lead end not saved', repr(e)[:160])
        return C['end']

    def _off_text(self, C, d):
        """the text of the champion's end, with the numbers of now"""
        E = C.get('end') if isinstance(C.get('end'), dict) else None; h = f"{C.get('f')} כבר לא מועמד {int(C.get('off') or 0)} ימים"
        if E is None: return h + f": {'להחזיר את יעד הליבה ל-V7' if str((self._next(C) or {}).get('key') or 'v7') == 'v7' else 'להפסיק לעקוב אחריו'}? {'זה מוריד את החשיפה עכשיו' if d == 'lower' else 'זה יכול להעלות את החשיפה, ולכן בתוקף 24 שעות אחרי האישור'}"
        if E.get('led') is False: return h + '. הוא לא מוביל את הליבה עכשיו (מוח ה-AI מוביל), ולא יוביל אותה גם אחרי שהמוח יפסיק. להפסיק לעקוב אחריו? בתוקף 24 שעות אחרי האישור.'
        nxt = self._next(C); l_ = E.get('level')
        if nxt and str(nxt.get('key')).startswith('ai'): return h + f". {nxt['he']} מוביל עכשיו את הליבה{'' if nxt.get('full') is None else ' (היעד שלו ' + format(float(nxt['full']) * 100, '.0f') + '%)'}, וימשיך להוביל אותה גם אחרי הסיום. אם הוא יפסיק: בלי הסיום הליבה מחזיקה את הנמוך מבין היעד של V7 והיעד האחרון של האלוף{'' if l_ is None else ' (' + format(float(l_) * 100, '.0f') + '%)'}, ואחרי הסיום את היעד של V7. להפסיק לעקוב אחריו? בתוקף 24 שעות אחרי האישור."
        return h + ', ולכן ' + lead_he(E, C.get('v7')) + (' להחזיר את יעד הליבה ל-V7? ' if nxt is None or nxt.get('key') == 'v7' else ' להפסיק לעקוב אחריו? ') + lead_ask(d, E, C.get('v7'), nxt)

    def _off_row(self, C):
        """S2E second fix round (S2E-R3): the row of the champion's end follows V7 on every bar, as the AI's row does: its direction and its numbers"""
        p = (self.A.get('proposals') or {}).get('follow_off')
        if p: d = self._follow_dir(C); p.update(dir=d, text=self._off_text(C, d))

    def held(self):
        """the champion's lead that ended and is held for the owner's answer: dict(he, text) for the weekly digest; None: there is none"""
        A = self.A; C = A.get('champion') or {}
        if not A.get('on') or not isinstance(C.get('end'), dict): return None
        return dict(he=f"הליבה עקבה אחרי {C.get('f')}", text=self._off_text(C, self._follow_dir(C)))

    def act_dir(self, kind, args=None, lessons=None, routes=None):
        """S2E second fix round (S2E-R3): the direction, now, of an act of the authority whose direction depends on the state ('split' in proposals.AUTO), asked again at the owner's click and when his
        yes comes into force; None: the act has one direction only. Not known: a raise"""
        A = self.A; a = args or {}
        if kind == 'follow_off': C = A.get('champion') or {}; return self._follow_dir(C) if C else 'raise'
        if kind == 'hv_variant': w = A.get('hv_variant'); return 'raise' if w and w != a.get('f') else 'lower'
        if kind == 'cons_on': return self._cons_dir(routes)
        if kind.startswith('lesson:'):
            L = ((lessons.st.get('lessons') or {}) if lessons is not None else {}).get(kind.split(':', 1)[1]) or {}; return 'lower' if L.get('kind') == 'tighten' else 'raise'
        return None

    @staticmethod
    def _cons_dir(routes):
        """V8's conservative core only lowers V7's target; put in place of an experiment that runs the core it may be more than the experiment holds: a raise"""
        f = (routes or {}).get('core_now')
        try: return 'raise' if f and f() == 'experiment' else 'lower'
        except Exception: return 'raise'

    def recheck(self, kind, lessons=None, routes=None):
        """S2E second fix round (S2E-R3): the row of an act whose direction depends on the state, corrected to the direction of now (its direction and its text). Returns the direction of now"""
        p = (self.A.get('proposals') or {}).get(kind); d = self.act_dir(kind, p, lessons, routes)
        if d is None or p is None: return d if d is not None else (p or {}).get('dir')
        if kind == 'follow_off': self._off_row(self.A.get('champion') or {})
        elif p.get('dir') != d:
            p['dir'] = d
            if kind == 'hv_variant': p['text'] = self._hv_text(p.get('f'), self.A.get('hv_variant'))
            elif kind == 'cons_on': p['text'] = self._cons_text(d)
            else: p['text'] = f"לקח {kind.split(':', 1)[1]}: הכיוון שלו השתנה, ועכשיו הוא {'מהדק (חל מיד אחרי אישור)' if d == 'lower' else 'מרחיב (בתוקף 24 שעות אחרי האישור)'}"
        return d

    @staticmethod
    def _hv_text(hv, w):
        return f"{hv} מועמד בלולאה: שהקציר האמיתי יקנה רק כשהשער שלו פתוח{f', במקום השער של {w}? (בתוקף 24 שעות אחרי האישור)' if w else '? הוא רק מוריד קניות'}"

    @staticmethod
    def _cons_text(d):
        return 'V8 (ליבה שמרנית) מועמד בלולאה: להעביר את הליבה למצב השמרני? ' + ('הוא רק מקטין את החשיפה' if d == 'lower' else 'עכשיו רץ ניסוי בליבה, והמצב השמרני בא במקומו: זה יכול להעלות את החשיפה (בתוקף 24 שעות אחרי האישור)')

    def _do(self, kind, day, routes, f=None, yes=''):
        """S2E fix round: each act of _connect on real money, in one place: _connect does it by itself (or proposes it, _auto), apply() after the owner's yes. Returns its action, or None when
        the account refused it (self._why says why)"""
        A = self.A; C = A.get('champion') or {}; self._why = None
        def route(name, v):
            r = routes[name](v); self._why = r.get('error'); return bool(r.get('ok'))
        if kind == 'follow_step': C.update(step=int(C['step']) + 1, since=day); return self._act(kind, f"{yes}הליבה עוקבת אחרי {C['f']}: שלב {C['step']} מתוך 3")
        if kind == 'follow_off': A['champion'] = None; return self._act(kind, f"{yes}{C.get('f')} כבר לא מועמד {OFF_DAYS} ימים: יעד הליבה חוזר ל-V7")
        if kind == 'cons_on':
            if not route('core_mode', 'conservative'): return None
            A['cons'] = dict(since=day, off=0); return self._act(kind, yes + 'V8 (ליבה שמרנית) מועמד בלולאה: הליבה עברה למצב השמרני')
        if kind == 'cons_off': ok = route('core_mode', 'v7'); A['cons'] = None; return self._act(kind, f'{yes}V8 כבר לא מועמד {OFF_DAYS} ימים: הליבה חזרה ל-V7', done=ok)
        if kind == 'gates_on':
            if not route('gates', True): return None
            A['gates'] = dict(since=day, off=0); return self._act(kind, yes + 'המקצה מועמד בלולאה: האכיפה של המקצה ושל מצב השוק נדלקה בכסף האמיתי (רק מקטינה או חוסמת כניסות)')
        if kind == 'gates_off': routes['gates'](False); A['gates'] = None; return self._act(kind, f'{yes}המקצה כבר לא מועמד {OFF_DAYS} ימים: האכיפה כבתה')
        if kind == 'hv_variant': A['hv_variant'] = f; A['hv_off'] = 0; return self._act(kind, f"{yes}{f} מועמד בלולאה: קציר הטווח האמיתי קונה רק כשהשער של {f} פתוח")
        a = self._act(kind, f"{yes}{A['hv_variant']} כבר לא מועמד {OFF_DAYS} ימים: הקציר חוזר לשער הרגיל"); A['hv_variant'] = None; return a          # hv_variant_off

    def _holds(self, kind, a, cand, day):
        """S2E fix round: does the reason for a proposed act of _connect still hold now (asked again when the owner's yes comes into force)? None, or why not"""
        A = self.A; C = A.get('champion') or {}; gone = 'הסיבה להצעה כבר לא מתקיימת'
        if kind == 'follow_step': return None if C and C.get('f') == a.get('f') and C['f'] in cand and int(C.get('step') or 0) + 1 == int(a.get('step') or 0) <= 3 and self._age(day, C.get('since')) >= 7 else gone
        if kind == 'follow_off': return None if C and C.get('f') == a.get('f') and C['f'] not in cand and int(C.get('off') or 0) >= OFF_DAYS else gone          # (S2E second fix round: a family that led again since is another end)
        if kind == 'cons_on': return None if 'v7v' in cand and not A.get('cons') else gone
        if kind == 'cons_off': return None if A.get('cons') and 'v7v' not in cand else gone
        if kind == 'gates_on': return None if 'alloc' in cand and not A.get('gates') else gone
        if kind == 'gates_off': return None if A.get('gates') and 'alloc' not in cand else gone
        if kind == 'hv_variant': return None if a.get('f') in cand and A.get('hv_variant') != a.get('f') else gone
        return None if A.get('hv_variant') and A['hv_variant'] not in cand else gone          # hv_variant_off

    def apply(self, kind, args=None, lessons=None, routes=None, day=None):
        """V0.11 (S0-21): the user approved a proposal and the governance delay passed (the engine's gov_tick; at once when the delay is off).
        Checked again now: the authority on and not frozen, and the proposal still holds (the same family still the loop's champion, the
        same idea still a candidate, the lesson still ready). The AI's authority is not here: its approval is the AI page's own request."""
        A = self.A; a = args or {}; day = day or time.strftime('%Y-%m-%d', time.gmtime(self.clock())); vv = self.loop.st.get('verdicts') or {}
        if not A.get('on'): return dict(ok=False, error='הסמכות כבויה, ולכן ההצעה לא הופעלה')
        d_ = self.act_dir(kind, a, lessons, routes)          # S2E second fix round (S2E-R3): the direction of now, not the one the row had when it was made
        if kind == 'follow_off' and d_ == 'raise' and a.get('next') and (n_ := self._next(A.get('champion') or {}) or dict(key='v7')).get('key') != a['next']:
            return dict(ok=False, code='next', error=NEXT_ERR)          # V0.11 last checks (S2E-E3): he approved a rise to the target of another one
        if d_ == 'raise' and a.get('dir') == 'lower': return dict(ok=False, code='dir', dir='raise', error='בינתיים הפעולה הזו מעלה את החשיפה, ולכן היא לא חלה מיד')
        if d_ is not None: a = dict(a, dir=d_)
        if A.get('frozen') and a.get('dir') != 'lower': return dict(ok=False, error='הסמכות קפואה: אין הגדלות עד שתשחרר בדף')          # (S2E fix round: a lowering act is allowed while frozen, as before)
        if kind == 'follow':
            C = A.get('champion'); r = dict(ok=True)
            if C:                                      # a champion of V0.10 (no approval): its next steps
                if a.get('f') and C.get('f') != a.get('f'): return dict(ok=False, error=f"הליבה כבר עוקבת אחרי {C.get('f')}")
                if (vv.get(C['f']) or {}).get('verdict') != 'מועמד לקידום': return dict(ok=False, error=f"{C['f']} כבר לא מועמד בלולאה")
                C['approved'] = True; act = self._act('follow_on', f"אישרת: הליבה ממשיכה לעקוב אחרי {C['f']}, {self._next_he('צעד כל שבוע')} (עד 25% שינוי ביום)")
            else:
                ch = self.loop.champion() if hasattr(self.loop, 'champion') else None
                if not ch or (a.get('f') and ch[0] != a.get('f')): return dict(ok=False, error=f"{a.get('f') or 'המשפחה'} כבר לא האלוף של הלולאה" + (f" (עכשיו: {ch[0]})" if ch else ''))
                A['champion'] = dict(f=ch[0], t=round(ch[1], 2), step=1, since=day, off=0, approved=True)
                act = self._act('follow_on', f"אישרת: {ch[0]} מועמד בלולאה (t={ch[1]:.2f} מול V7): יעד הליבה זז 25% מהדרך אל היעד שלו, {self._next_he()} (עד 25% שינוי ביום)")
        elif kind == 'experiment':
            f = str(a.get('f') or '')
            if not f.startswith('fx_') or (vv.get(f) or {}).get('verdict') != 'מועמד לקידום': return dict(ok=False, error=f'{f} כבר לא מועמד בלולאה')
            if A.get('experiment'): return dict(ok=False, error='כבר רץ ניסוי של הסמכות')
            if not (routes or {}).get('experiment'): return dict(ok=False, error='אין דרך להפעיל ניסוי בחשבון')
            bud = max(10., round(float((self.loop.st.get('envelope') or {}).get('per_family_usd') or 0.) * .25, 2))
            r = (routes or {})['experiment'](f[3:], bud)
            if not r.get('ok'): return r
            A['experiment'] = dict(f=f, since=day, budget=bud); act = self._act('experiment', f"אישרת: {f} מועמד בלולאה: ניסוי בכסף קטן, {bud:.2f}$ (תקרת הפסד 20%)")
        elif kind.startswith('lesson:'):
            lid = kind.split(':', 1)[1]; L = ((lessons.st.get('lessons') or {}) if lessons is not None else {}).get(lid)
            if not L or L.get('status') != 'ready': return dict(ok=False, error=f'לקח {lid} כבר לא מוכן לקידום')
            r = lessons.promote(lid, by='user')
            if not r.get('ok'): return r
            act = self._act('promote_lesson', f"אישרת: לקח {lid} קודם: {str(L.get('text'))[:140]}")
        elif kind.startswith('release_cash:'):          # V0.11 stage 2 (S2E fix round)
            if not (routes or {}).get('release'): return dict(ok=False, error='אין דרך להעביר את הכסף')
            r = (routes or {})['release'](str(a.get('acct') or kind.split(':', 1)[1]), float(a.get('usd') or 0.))
            if not r.get('ok'): return r
            act = self._act('release_cash', f"אישרת: {float(r.get('usd') or 0.):.2f}$ של הקציר ({a.get('acct') or 'main'}) עברו לליבה")
        elif kind in ('follow_step', 'follow_off', 'cons_on', 'cons_off', 'gates_on', 'gates_off', 'hv_variant', 'hv_variant_off'):          # V0.11 stage 2 (S2E fix round)
            why = self._holds(kind, a, {f for f, v in vv.items() if v.get('verdict') == 'מועמד לקידום'}, day)
            if why: return dict(ok=False, error=why)
            if kind.startswith(('cons', 'gates')) and not (routes or {}).get('core_mode' if kind.startswith('cons') else 'gates'): return dict(ok=False, error='אין חשבון')
            act = self._do(kind, day, routes or {}, f=a.get('f'), yes='אישרת: '); r = dict(ok=bool(act and act.get('done')), **({} if act and act.get('done') else {'error': self._why or 'החשבון לא קיבל את השינוי'}))
            if not r['ok']: return r
        else: return dict(ok=False, error='הצעה לא מוכרת')
        (A.get('proposals') or {}).pop(kind, None); self.loop.save(); return dict(r, action=act)

    def _next_he(self, each='ועוד צעד כל שבוע'):
        """the champion's next steps, by the switch as it is"""
        return each if self._mode('raise') != 'on' else 'וכל שלב נוסף הוא הצעה נפרדת שמחכה לאישור שלך'

    def _connect(self, vv, day, routes, frozen, first, props=None):
        """core_follow: the loop's best candidate without a route drives the core's target (the engine applies it: champion_target);
        V8 (core_conservative), a factory idea (the small-money experiment) and the hourly harvest variants (the real harvest takes
        their gate) by their own routes. A new one only when not frozen; one that is no longer a candidate for 14 days is undone."""
        A = self.A; acts = []; cand = {f for f, v in vv.items() if v.get('verdict') == 'מועמד לקידום'}
        xa = self._xa(); own = props is None; props = {} if own else props      # V0.11 (S0-21)
        def do(kind, f=None): return lambda: self._do(kind, day, routes, f=f)          # V0.11 stage 2 (S2E fix round): done by itself, or proposed, by the act's direction (_auto)
        # the champion (core_follow): one step of 25%, 50%, 100% of the way from V7's target to its own, a week apart
        C = A.get('champion'); ch = self.loop.champion() if hasattr(self.loop, 'champion') else None
        if C:
            if C['f'] in cand:
                C['off'] = 0; C.pop('end', None)
                if not frozen and self._age(day, C['since']) >= 7 and int(C['step']) < 3 and (xa or C.get('approved')):
                    acts += self._auto('follow_step', 'raise', f"הליבה עוקבת אחרי {C['f']} (שלב {C['step']} מתוך 3) כבר שבוע והוא עדיין מועמד: לעלות לשלב {int(C['step']) + 1}? (בתוקף 24 שעות אחרי האישור)", do('follow_step'), props, f=C['f'], step=int(C['step']) + 1)
                elif not frozen and int(C['step']) < 3 and not xa and not C.get('approved'):      # V0.11 (S0-21): a champion of V0.10 stays where it is until you approve its next steps
                    props['follow'] = dict(f=C['f'], t=C.get('t'), text=f"הליבה עוקבת אחרי {C['f']} (שלב {C['step']} מתוך 3) מגרסה קודמת, בלי אישור שלך: הוא נשאר בשלב הזה. לאשר את השלבים הבאים? (בתוקף 24 שעות אחרי האישור)")
            else:
                if first: C['off'] = int(C.get('off') or 0) + 1
                if int(C.get('off') or 0) >= OFF_DAYS:
                    # S2E second fix round (S2E-R1): when its end waits for the owner it decides nothing from now on (champion_target, lead_end). One that is held already goes on waiting while
                    # raise_by_owner is on, also in a moment when V7 is under its level: ended by itself then, the core would later rise with V7 above that level without his answer
                    d_ = self._follow_dir(C); held_ = isinstance(C.get('end'), dict) and self._mode('raise') == 'on'
                    if held_ or self._mode(d_) == 'on':
                        self._ended(C); d_ = self._follow_dir(C); self._note('demote_wait' if d_ == 'lower' else 'raise_wait', 'הסמכות: ' + self._off_text(C, d_), 'follow_off')
                        if d_ == 'lower' or not frozen: props['follow_off'] = dict(f=C['f'], text=self._off_text(C, d_), dir=d_)          # (frozen: nothing that raises is offered)
                    else: acts += self._auto('follow_off', d_, self._off_text(C, d_), do('follow_off'), props, f=C['f'])
        elif ch and not frozen and not xa:             # V0.11 (S0-21): a proposal; the champion (approved=True) comes from apply()
            props['follow'] = dict(f=ch[0], t=round(ch[1], 2), text=f"{ch[0]} מועמד בלולאה (t={ch[1]:.2f} מול V7): לאשר שהליבה תעקוב אחריו? 25% מהדרך בשבוע הראשון, עד 25% שינוי ביום (בתוקף 24 שעות אחרי האישור)")
        elif ch and not frozen:
            A['champion'] = dict(f=ch[0], t=round(ch[1], 2), step=1, since=day, off=0)
            acts.append(self._act('follow_on', f"{ch[0]} מועמד בלולאה (t={ch[1]:.2f} מול V7): יעד הליבה זז 25% מהדרך אל היעד שלו, ועוד צעד כל שבוע (עד 25% שינוי ביום)"))
            if self._mode('raise') == 'shadow': self._note('raise_auto', 'הסמכות: ' + acts[-1]['text'], 'follow')
        # V8, the conservative core
        if routes.get('core_mode'):
            if 'v7v' in cand and not A.get('cons') and not frozen:
                d_ = self._cons_dir(routes); acts += self._auto('cons_on', d_, self._cons_text(d_), do('cons_on'), props)          # (S2E second fix round: a raise while an experiment runs the core)
            elif A.get('cons') and 'v7v' in cand and self._mode('raise') == 'on': A['cons']['off'] = 0          # a candidate again: the days are counted from the start (a proposal says "for N days")
            elif A.get('cons') and 'v7v' not in cand:
                if first: A['cons']['off'] = int(A['cons'].get('off') or 0) + 1
                if int(A['cons'].get('off') or 0) >= OFF_DAYS: acts += self._auto('cons_off', 'raise', f"V8 כבר לא מועמד {A['cons']['off']} ימים: להחזיר את הליבה מהמצב השמרני ליעד המלא של V7? (בתוקף 24 שעות אחרי האישור)", do('cons_off'), props)
        # a factory idea: the small-money experiment, a quarter of the envelope (10$ at least)
        if routes.get('experiment') and not frozen and not A.get('experiment'):
            for f in sorted(x for x in cand if x.startswith('fx_')):
                bud = max(10., round(float((self.loop.st.get('envelope') or {}).get('per_family_usd') or 0.) * .25, 2))
                if not xa: props['experiment'] = dict(f=f, budget=bud, text=f"{f} מועמד בלולאה: לאשר ניסוי בכסף קטן, {bud:.2f}$ (תקרת הפסד 20%)? (בתוקף 24 שעות אחרי האישור)"); break
                r = routes['experiment'](f[3:], bud)
                if r.get('ok'):
                    A['experiment'] = dict(f=f, since=day, budget=bud); acts.append(self._act('experiment', f"{f} מועמד בלולאה: ניסוי בכסף קטן, {bud:.2f}$ (תקרת הפסד 20%)"))
                    if self._mode('raise') == 'shadow': self._note('raise_auto', 'הסמכות: ' + acts[-1]['text'], 'experiment')
                    break
                acts.append(self._act('experiment_blocked', f"{f} מועמד, אבל הניסוי לא התחיל: {r.get('error')}", done=False, push=False)); break
        # V0.03 (9.9.3.C5.12): the allocator's and the market state's enforcement in real money, while the loop calls the allocator a candidate
        if routes.get('gates'):
            if 'alloc' in cand and not A.get('gates') and not frozen:
                acts += self._auto('gates_on', 'lower', 'המקצה מועמד בלולאה: להדליק את האכיפה של המקצה ושל מצב השוק בכסף האמיתי? היא רק מקטינה או חוסמת כניסות', do('gates_on'), props)
            elif A.get('gates'):
                if 'alloc' in cand: A['gates']['off'] = 0; routes['gates'](True)
                else:
                    if first: A['gates']['off'] = int(A['gates'].get('off') or 0) + 1
                    due_ = int(A['gates'].get('off') or 0) >= OFF_DAYS
                    if due_: acts += self._auto('gates_off', 'raise', f"המקצה כבר לא מועמד {A['gates']['off']} ימים: לכבות את האכיפה שלו ושל מצב השוק? כניסות שהיא מקטינה או חוסמת יחזרו (בתוקף 24 שעות אחרי האישור)", do('gates_off'), props)
                    if A.get('gates') and (due_ or not first): routes['gates'](True)                                 # after a restart the switches come back from the authority's state (S2E fix round: and stay while the proposal waits)
        # the hourly harvest variants: the real harvest takes the variant's gate
        hv = next((f for f in ('hv_h_dir4e', 'hv_h_dir4') if f in cand), None)
        if hv and not frozen and A.get('hv_variant') != hv:
            w_ = A.get('hv_variant')          # S2E fix round: the first gate only takes buys away (an AND); another gate in its place may let through what the first one stopped: a raise
            acts += self._auto('hv_variant', 'raise' if w_ else 'lower', self._hv_text(hv, w_), do('hv_variant', hv), props, f=hv)
        elif A.get('hv_variant') and A['hv_variant'] in cand and self._mode('raise') == 'on': A['hv_off'] = 0
        elif A.get('hv_variant') and A['hv_variant'] not in cand:
            if first: A['hv_off'] = int(A.get('hv_off') or 0) + 1
            if int(A.get('hv_off') or 0) >= OFF_DAYS: acts += self._auto('hv_variant_off', 'raise', f"{A['hv_variant']} כבר לא מועמד {A['hv_off']} ימים: להחזיר את הקציר לשער הרגיל? הוא ייתן יותר קניות (בתוקף 24 שעות אחרי האישור)", do('hv_variant_off'), props)
        if own and self.asks(): acts += self._propose(props, day, scope=('follow', 'experiment', 'follow_step', 'follow_off', 'cons_on', 'cons_off', 'gates_on', 'gates_off', 'hv_variant', 'hv_variant_off'))
        elif own: A.pop('proposals', None)          # V0.11 (B6 fix round): expand_auto = V0.10: none stored
        return acts

    def champion_target(self, v7_target, exposure_of, now=None):
        """the real core's target when a champion leads: V7's target moved step x (its exposure - V7's), at most 0.25 from the target the
        day before (as AUTH_SAFE.max_step of the AI brain); None when there is none, the authority is off or frozen, or no exposure is known
        (S2E fix round: in the last two the lead may be held below V7, _lead_held). S2E second fix round (S2E-R1): once its lead has ended (_ended) its exposure is not asked at all: lead_end"""
        A = self.A; C = A.get('champion')
        if not A.get('on') or not C: return None
        E = self._ended(C)
        if E is not None:
            C['v7'] = None if v7_target is None else round(float(v7_target), 4)          # V0.11 last checks (S2E-E6): not known is None, never the last one that was: the row says so, and his yes waits 24 hours
            t = None if E.get('led') is False else lead_end(E, v7_target); self._off_row(C)
            if t is None: return None
            C['applied'] = round(float(t), 4); C['applied_day'] = time.strftime('%Y-%m-%d', time.gmtime(now if now is not None else self.clock())); C['base'] = C['applied']          # (a candidate again: its ramp starts from what the core holds)
            return dict(target=round(float(t), 4), family=C['f'], step=int(C['step']), share=0., exposure=None, v7=None if v7_target is None else round(float(v7_target), 4), raw=round(float(t), 4), held=True, ended=True, level=E.get('level'), end=E)
        if v7_target is None: C['v7'] = None; return None
        ex = None if A.get('frozen') else exposure_of(C['f'])
        if ex is None: return self._lead_held(C, v7_target)
        steps = (.25, .5, 1.); share = steps[max(0, min(2, int(C['step']) - 1))]
        rp = (((getattr(self.loop, 'st', None) or {}).get('verdicts') or {}).get(C['f']) or {}).get('l4', {}).get('ramp')
        if rp is not None and getattr(self.loop, 'cfg', {}).get('rules_l4'): share = min(share, float(rp))      # V0.06: rules L4's capital ramp (10%, 25%, 50% of the way)
        raw = float(v7_target) + share * (float(ex) - float(v7_target)); day = time.strftime('%Y-%m-%d', time.gmtime(now if now is not None else self.clock()))
        C['v7'] = round(float(v7_target), 4)          # V0.11 stage 2 (S2E fix round): what the core would hold without the champion (_follow_dir)
        if C.get('applied_day') != day: C['base'] = float(C['applied']) if C.get('applied') is not None else float(v7_target); C['applied_day'] = day
        tgt = max(0., min(1., max(C['base'] - .25, min(C['base'] + .25, raw)))); C['applied'] = round(tgt, 4)
        return dict(target=round(tgt, 4), family=C['f'], step=int(C['step']), share=share, exposure=round(float(ex), 4), v7=round(float(v7_target), 4), raw=round(raw, 4))

    def _lead_held(self, C, v7_target):
        """S2E fix round (enforce.raise_by_owner on): the freeze, or a bar with no exposure of the champion, ends its lead by itself, and a core that it holds below V7 would then buy up to V7: an
        automatic raise. It keeps the champion's last target until its lead is back, or the owner releases the freeze or turns the authority off. Never above V7's own target. Else None, as before"""
        a = C.get('applied')
        if self._mode('raise') != 'on' or a is None or float(a) >= float(v7_target) - 1e-9: return None
        return dict(target=round(float(a), 4), family=C['f'], step=int(C['step']), share=0., exposure=None, v7=round(float(v7_target), 4), raw=round(float(a), 4), held=True)

    def harvest_gate(self, gate, dir_gate):
        """the real harvest's gate when an hourly variant leads: its own gate and the variant's (dir_gate(variant) -> bool or None)"""
        A = self.A
        if not A.get('on') or not A.get('hv_variant'): return gate
        g = dir_gate(A['hv_variant'])
        return bool(gate) and bool(g) if g is not None else gate

    def view(self):
        A = dict(self.A); A['actions'] = (A.get('actions') or [])[-10:][::-1]; A['limits'] = self.lim
        if not self.lim.get('expand_auto'): A['reduce_only'] = True      # V0.11 (S0-21)
        if self.asks(): A['proposals'] = list((A.get('proposals') or {}).values())
        else: A.pop('proposals', None)          # B6 fix round: expand_auto = V0.10: no proposal on the card (one stored before is not approvable)
        return A
