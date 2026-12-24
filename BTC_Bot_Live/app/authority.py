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
frozen); with expand_auto no proposal is stored, shown or approvable (V0.10 had none)."""
import time
import pandas as pd

LIMITS = dict(max_dd_pct=20., max_day_loss_pct=5., strike_days=3, expand_auto=False)      # V0.11 (S0-21): expand_auto True = V0.10 (raises by itself)
PROPOSAL_HE = dict(ai='סמכות למוח ה-AI על יעד הליבה', follow='הליבה עוקבת אחרי האלוף של הלולאה', experiment='ניסוי בכסף קטן מהמפעל', lesson='קידום לקח מרחיב')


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
                               'תוצע לך עם כפתור אישור, ותיכנס לתוקף 24 שעות אחרי האישור.'))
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
                acts.append(self._act('frozen', f"הסמכות קפואה: {A['frozen']['why']}. אין הגדלות ואין קידומים עד שתשחרר בדף; הקטנת סיכון ממשיכה."))
        if equity is not None and float(equity) >= 10 and (self.loop.st.get('envelope') or {}).get('on'):
            E = self.loop.st['envelope']; E['total_usd'] = E['per_family_usd'] = round(float(equity), 2); E['max_day_loss_usd'] = round(float(equity) * self.lim['max_day_loss_pct'] / 100, 2)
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
                        # V0.11 (S0-05, live.safety.hv_release_v2): the free cash itself moves (bot.hv_release_cash); V0.10 set the budget to
                        # max(budget - cash, 0), so a harvest in profit kept the profit and each later day 'moved' it again
                        if r1.get('ok') and cut >= .01: r2 = b.hv_release_cash(cut) if _rel_v2(b) else b.set_harvest(budget=max(bi - cut, 0.))
                        ok = bool(r1.get('ok'))
                        if ok: D[n] = day; S[n] = 0; self.loop.st.setdefault('loop_paused', {})[n] = day
                        acts.append(self._act('demote', f"קציר טווח ({n}) הושהה: המבחן שלו לא מחזיק {int(self.lim['strike_days'])} ימים ({rc}), והעמידה שלו מול V7 t={hv_t:.2f}. "
                                                        f"המנות הפתוחות נשארות עם פקודות המכירה; {cut:.2f}$ פנויים עוברים לליבה." if ok else f"השהיית הקציר ({n}) נכשלה: {r1.get('error')}",
                                              done=ok, account=n))
                    elif bad: acts.append(self._act('strike', f"קציר טווח ({n}): המבחן לא מחזיק היום ({rc}), t={hv_t:.2f} מול V7. יום {S[n]} מתוך {int(self.lim['strike_days'])} לפני השהיה.", done=False, push=False, account=n))
                elif mode == 'paused' and n in D:
                    cut = _hv_cut(b); bi = float(((h.get('real') or {}).get('budget_in')) or 0.)
                    if cut >= .01:                                       # a lot sold since: its cash goes to the core too
                        r2 = b.hv_release_cash(cut) if _rel_v2(b) else b.set_harvest(budget=max(bi - cut, 0.))
                        if r2.get('ok'): acts.append(self._act('release_cash', f'קציר טווח ({n}): {cut:.2f}$ ממנה שנמכרה עוברים לליבה', push=False, account=n))
            except Exception as e: acts.append(self._act('error', f'{n}: {type(e).__name__}: {str(e)[:120]}', done=False, push=False))
        # 3. while not frozen: the lessons that finished their shadow, and the AI when the loop calls it a candidate
        # V0.11 (S0-21): without expand_auto an expanding lesson and the AI's authority are proposals (props), approved by the user's click
        xa = bool(self.lim.get('expand_auto')); props = {}
        if not A.get('frozen'):
            if lessons is not None:
                for lid, L in list((lessons.st.get('lessons') or {}).items()):
                    if L.get('status') == 'ready' and L.get('kind') != 'report':
                        if not xa and L.get('kind') != 'tighten':
                            props['lesson:' + str(lid)] = dict(id=lid, text=f"לקח {lid} מוכן לקידום, והוא מרחיב ({str(L.get('text'))[:120]}): הקידום שלו צריך את האישור שלך (בתוקף 24 שעות אחרי האישור)"); continue
                        r = lessons.promote(lid, by='authority')
                        if r.get('ok'): acts.append(self._act('promote_lesson', f"לקח {lid} קודם: {str(L.get('text'))[:140]}"))
            if aib is not None and (vv.get('ai') or {}).get('verdict') == 'מועמד לקידום' and not (aib.st.get('authority') or {}).get('on') and not xa:
                props['ai'] = dict(text='הלולאה קוראת למוח ה-AI מועמד; הסמכות שלו על יעד הליבה צריכה את האישור שלך (בתוקף 24 שעות אחרי האישור)')
            elif aib is not None and (vv.get('ai') or {}).get('verdict') == 'מועמד לקידום' and not (aib.st.get('authority') or {}).get('on'):
                try:
                    from aibrain import CONFIRM_AI
                    r = aib.set_authority(True, confirm=CONFIRM_AI, loop_verdict='מועמד לקידום')
                    if r.get('ok'): A['ai_by_authority'] = True; acts.append(self._act('ai_on', 'מוח ה-AI מועמד בלולאה: הסמכות שלו על יעד הליבה הופעלה (כל המנעולים שלו נשארים)'))
                except Exception: pass
        # 4. connect: the families that have no way to real money of their own (V0.02, section 5)
        try: acts += self._connect(vv, day, routes or {}, bool(A.get('frozen')), first, props=props)
        except Exception as e: acts.append(self._act('error', f'connect: {type(e).__name__}: {str(e)[:120]}', done=False, push=False))
        if not xa: acts += self._propose(props, day)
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
            o = old.get(k) or {}; p = dict(p, kind=k, since=o.get('since') or day, told=o.get('told'), he=PROPOSAL_HE.get(k.split(':')[0], k))
            try: due = p['told'] is None or (pd.Timestamp(day) - pd.Timestamp(p['told'])).days >= 7
            except Exception: due = p['told'] != day
            if due: p['told'] = day; acts.append(self._act(k.split(':')[0] + '_proposed', p['text'], done=False, proposal=k))
            new[k] = p
        A['proposals'] = new; return acts

    def apply(self, kind, args=None, lessons=None, routes=None, day=None):
        """V0.11 (S0-21): the user approved a proposal and the governance delay passed (the engine's gov_tick; at once when the delay is off).
        Checked again now: the authority on and not frozen, and the proposal still holds (the same family still the loop's champion, the
        same idea still a candidate, the lesson still ready). The AI's authority is not here: its approval is the AI page's own request."""
        A = self.A; a = args or {}; day = day or time.strftime('%Y-%m-%d', time.gmtime(self.clock())); vv = self.loop.st.get('verdicts') or {}
        if not A.get('on'): return dict(ok=False, error='הסמכות כבויה, ולכן ההצעה לא הופעלה')
        if A.get('frozen'): return dict(ok=False, error='הסמכות קפואה: אין הגדלות עד שתשחרר בדף')
        if kind == 'follow':
            C = A.get('champion'); r = dict(ok=True)
            if C:                                      # a champion of V0.10 (no approval): its next steps
                if a.get('f') and C.get('f') != a.get('f'): return dict(ok=False, error=f"הליבה כבר עוקבת אחרי {C.get('f')}")
                if (vv.get(C['f']) or {}).get('verdict') != 'מועמד לקידום': return dict(ok=False, error=f"{C['f']} כבר לא מועמד בלולאה")
                C['approved'] = True; act = self._act('follow_on', f"אישרת: הליבה ממשיכה לעקוב אחרי {C['f']}, צעד כל שבוע (עד 25% שינוי ביום)")
            else:
                ch = self.loop.champion() if hasattr(self.loop, 'champion') else None
                if not ch or (a.get('f') and ch[0] != a.get('f')): return dict(ok=False, error=f"{a.get('f') or 'המשפחה'} כבר לא האלוף של הלולאה" + (f" (עכשיו: {ch[0]})" if ch else ''))
                A['champion'] = dict(f=ch[0], t=round(ch[1], 2), step=1, since=day, off=0, approved=True)
                act = self._act('follow_on', f"אישרת: {ch[0]} מועמד בלולאה (t={ch[1]:.2f} מול V7): יעד הליבה זז 25% מהדרך אל היעד שלו, ועוד צעד כל שבוע (עד 25% שינוי ביום)")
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
        else: return dict(ok=False, error='הצעה לא מוכרת')
        (A.get('proposals') or {}).pop(kind, None); self.loop.save(); return dict(r, action=act)

    def _connect(self, vv, day, routes, frozen, first, props=None):
        """core_follow: the loop's best candidate without a route drives the core's target (the engine applies it: champion_target);
        V8 (core_conservative), a factory idea (the small-money experiment) and the hourly harvest variants (the real harvest takes
        their gate) by their own routes. A new one only when not frozen; one that is no longer a candidate for 14 days is undone."""
        A = self.A; acts = []; cand = {f for f, v in vv.items() if v.get('verdict') == 'מועמד לקידום'}
        xa = bool(self.lim.get('expand_auto')); own = props is None; props = {} if own else props      # V0.11 (S0-21)
        def age(d0):
            try: return (pd.Timestamp(day) - pd.Timestamp(d0)).days
            except Exception: return 0
        # the champion (core_follow): one step of 25%, 50%, 100% of the way from V7's target to its own, a week apart
        C = A.get('champion'); ch = self.loop.champion() if hasattr(self.loop, 'champion') else None
        if C:
            if C['f'] in cand:
                C['off'] = 0
                if not frozen and age(C['since']) >= 7 and int(C['step']) < 3 and (xa or C.get('approved')): C.update(step=int(C['step']) + 1, since=day); acts.append(self._act('follow_step', f"הליבה עוקבת אחרי {C['f']}: שלב {C['step']} מתוך 3"))
                elif not frozen and int(C['step']) < 3 and not xa and not C.get('approved'):      # V0.11 (S0-21): a champion of V0.10 stays where it is until you approve its next steps
                    props['follow'] = dict(f=C['f'], t=C.get('t'), text=f"הליבה עוקבת אחרי {C['f']} (שלב {C['step']} מתוך 3) מגרסה קודמת, בלי אישור שלך: הוא נשאר בשלב הזה. לאשר את השלבים הבאים? (בתוקף 24 שעות אחרי האישור)")
            elif first:
                C['off'] = int(C.get('off') or 0) + 1
                if C['off'] >= 14: A['champion'] = None; acts.append(self._act('follow_off', f"{C['f']} כבר לא מועמד 14 ימים: יעד הליבה חוזר ל-V7"))
        elif ch and not frozen and not xa:             # V0.11 (S0-21): a proposal; the champion (approved=True) comes from apply()
            props['follow'] = dict(f=ch[0], t=round(ch[1], 2), text=f"{ch[0]} מועמד בלולאה (t={ch[1]:.2f} מול V7): לאשר שהליבה תעקוב אחריו? 25% מהדרך בשבוע הראשון, עד 25% שינוי ביום (בתוקף 24 שעות אחרי האישור)")
        elif ch and not frozen:
            A['champion'] = dict(f=ch[0], t=round(ch[1], 2), step=1, since=day, off=0)
            acts.append(self._act('follow_on', f"{ch[0]} מועמד בלולאה (t={ch[1]:.2f} מול V7): יעד הליבה זז 25% מהדרך אל היעד שלו, ועוד צעד כל שבוע (עד 25% שינוי ביום)"))
        # V8, the conservative core
        if routes.get('core_mode'):
            if 'v7v' in cand and not A.get('cons') and not frozen:
                r = routes['core_mode']('conservative')
                if r.get('ok'): A['cons'] = dict(since=day, off=0); acts.append(self._act('cons_on', 'V8 (ליבה שמרנית) מועמד בלולאה: הליבה עברה למצב השמרני'))
            elif A.get('cons') and 'v7v' not in cand and first:
                A['cons']['off'] = int(A['cons'].get('off') or 0) + 1
                if A['cons']['off'] >= 14:
                    r = routes['core_mode']('v7'); A['cons'] = None; acts.append(self._act('cons_off', 'V8 כבר לא מועמד 14 ימים: הליבה חזרה ל-V7', done=bool(r.get('ok'))))
        # a factory idea: the small-money experiment, a quarter of the envelope (10$ at least)
        if routes.get('experiment') and not frozen and not A.get('experiment'):
            for f in sorted(x for x in cand if x.startswith('fx_')):
                bud = max(10., round(float((self.loop.st.get('envelope') or {}).get('per_family_usd') or 0.) * .25, 2))
                if not xa: props['experiment'] = dict(f=f, budget=bud, text=f"{f} מועמד בלולאה: לאשר ניסוי בכסף קטן, {bud:.2f}$ (תקרת הפסד 20%)? (בתוקף 24 שעות אחרי האישור)"); break
                r = routes['experiment'](f[3:], bud)
                if r.get('ok'): A['experiment'] = dict(f=f, since=day, budget=bud); acts.append(self._act('experiment', f"{f} מועמד בלולאה: ניסוי בכסף קטן, {bud:.2f}$ (תקרת הפסד 20%)")); break
                acts.append(self._act('experiment_blocked', f"{f} מועמד, אבל הניסוי לא התחיל: {r.get('error')}", done=False, push=False)); break
        # V0.03 (9.9.3.C5.12): the allocator's and the market state's enforcement in real money, while the loop calls the allocator a candidate
        if routes.get('gates'):
            if 'alloc' in cand and not A.get('gates') and not frozen:
                r = routes['gates'](True)
                if r.get('ok'): A['gates'] = dict(since=day, off=0); acts.append(self._act('gates_on', 'המקצה מועמד בלולאה: האכיפה של המקצה ושל מצב השוק נדלקה בכסף האמיתי (רק מקטינה או חוסמת כניסות)'))
            elif A.get('gates'):
                if 'alloc' in cand: A['gates']['off'] = 0; routes['gates'](True)
                elif first:
                    A['gates']['off'] = int(A['gates'].get('off') or 0) + 1
                    if A['gates']['off'] >= 14: routes['gates'](False); A['gates'] = None; acts.append(self._act('gates_off', 'המקצה כבר לא מועמד 14 ימים: האכיפה כבתה'))
                else: routes['gates'](True)                                 # after a restart the switches come back from the authority's state
        # the hourly harvest variants: the real harvest takes the variant's gate
        hv = next((f for f in ('hv_h_dir4e', 'hv_h_dir4') if f in cand), None)
        if hv and not frozen and A.get('hv_variant') != hv: A['hv_variant'] = hv; A['hv_off'] = 0; acts.append(self._act('hv_variant', f"{hv} מועמד בלולאה: קציר הטווח האמיתי קונה רק כשהשער של {hv} פתוח"))
        elif A.get('hv_variant') and A['hv_variant'] not in cand and first:
            A['hv_off'] = int(A.get('hv_off') or 0) + 1
            if A['hv_off'] >= 14: acts.append(self._act('hv_variant_off', f"{A['hv_variant']} כבר לא מועמד 14 ימים: הקציר חוזר לשער הרגיל")); A['hv_variant'] = None
        if own and not xa: acts += self._propose(props, day, scope=('follow', 'experiment'))
        elif own: A.pop('proposals', None)          # V0.11 (B6 fix round): expand_auto = V0.10: none stored
        return acts

    def champion_target(self, v7_target, exposure_of, now=None):
        """the real core's target when a champion leads: V7's target moved step x (its exposure - V7's), at most 0.25 from the target the
        day before (as AUTH_SAFE.max_step of the AI brain); None when there is none, the authority is off or frozen, or no exposure is known."""
        A = self.A; C = A.get('champion')
        if not A.get('on') or A.get('frozen') or not C or v7_target is None: return None
        ex = exposure_of(C['f'])
        if ex is None: return None
        steps = (.25, .5, 1.); share = steps[max(0, min(2, int(C['step']) - 1))]
        rp = (((getattr(self.loop, 'st', None) or {}).get('verdicts') or {}).get(C['f']) or {}).get('l4', {}).get('ramp')
        if rp is not None and getattr(self.loop, 'cfg', {}).get('rules_l4'): share = min(share, float(rp))      # V0.06: rules L4's capital ramp (10%, 25%, 50% of the way)
        raw = float(v7_target) + share * (float(ex) - float(v7_target)); day = time.strftime('%Y-%m-%d', time.gmtime(now if now is not None else self.clock()))
        if C.get('applied_day') != day: C['base'] = float(C['applied']) if C.get('applied') is not None else float(v7_target); C['applied_day'] = day
        tgt = max(0., min(1., max(C['base'] - .25, min(C['base'] + .25, raw)))); C['applied'] = round(tgt, 4)
        return dict(target=round(tgt, 4), family=C['f'], step=int(C['step']), share=share, exposure=round(float(ex), 4), v7=round(float(v7_target), 4), raw=round(raw, 4))

    def harvest_gate(self, gate, dir_gate):
        """the real harvest's gate when an hourly variant leads: its own gate and the variant's (dir_gate(variant) -> bool or None)"""
        A = self.A
        if not A.get('on') or not A.get('hv_variant'): return gate
        g = dir_gate(A['hv_variant'])
        return bool(gate) and bool(g) if g is not None else gate

    def view(self):
        A = dict(self.A); A['actions'] = (A.get('actions') or [])[-10:][::-1]; A['limits'] = self.lim
        if not self.lim.get('expand_auto'): A['reduce_only'] = True; A['proposals'] = list((A.get('proposals') or {}).values())      # V0.11 (S0-21)
        else: A.pop('proposals', None)          # B6 fix round: expand_auto = V0.10: no proposal on the card (one stored before is not approvable)
        return A
