#!/usr/bin/env python3
"""V0.11 stage 2, batch S2A (M10 of the rule-enforcement design): the temporal monitors, the "exits were never blocked" watchdog and the
level-triggered reconcile (D9.3). Small state machines over the executor's own books, run once a step (LiveBot._monitors_step); every
finding is an alert and a record, never an order, a cancel or a denial (enforce.post_trade, 'shadow' by default; its REDUCING action waits
for calibration, so 'on' is not a value of this build).

  terminal       every risk-adding order reaches a final state within terminal_h hours; an order that rests by design (the harvest
                 ladder's buys, the range buy) within terminal_h hours of its own expiry                    (mon_terminal)
  buy_after_halt no bot buy is sent after the owner's stop (STOPPED) until a resume                          (mon_buy_after_halt)
  decision       every core decision is executed to within one lot of its target inside its window (the chase's waiting time + the IOC
                 phase + the 6 h cap); suspended while the owner's stop holds or real money is off            (mon_decision_late)
  exit watchdog  exits were never blocked, with the same bounds as the 0.3-3 property (so the two can never disagree): the books want an
                 exit and no first attempt is sent within 2 steps; no attempt is live within N_exit minutes + 2 steps while the exit is
                 unfilled; the exit is not complete within T_exit + N_exit minutes of its first marketable attempt; the maker-first
                 phase of a non-urgent chase lasts longer than the chase's own waiting time (chase_max_hours). A physical reason
                 (below the minimum while not selling everything, no free BTC, 20 orders with none risk-adding, the points budget, no
                 readable books, what is left is the owner's BTC) is no page; a stage-0 hold that M2's check 1 keeps (the owner's stop, a
                 HALT_BLOCK halt, the orderly exit, a pause while the collar is not on) is recorded as such, never skipped (mon_exit_blocked).
                 An attempt is an order, not a moment: the caller tells which orders are new by their ids (never by comparing clock
                 reads), an order that rests is an attempt that was sent, "2 steps" are steps that ran (not 2 x poll_sec on a slow
                 computer), and the clocks stand still while a physical reason or a stage-0 hold applies
  attempts       more exit attempts than the cadence explains (1 + T_exit / N_exit per exit intent) is an alert   (mon_exit_attempts)
  reconcile      D9.3: desired (the core target in BTC + every typed reservation) minus venue truth (the exchange's BTC + the rest of the
                 open buys - the rest of the open sells); a gap of more than recon_lots lots for recon_cycles steps that no order works
                 toward is an alert (lost events); reconcile_plan() is the level-triggered rule itself           (mon_recon)
Pure functions and plain-dict state: no network, no clock of its own, no file access."""
import math

LOT = 0.00026
TOL = 1e-12
P = dict(n_exit_min=5., t_exit_min=60., terminal_h=6., recon_lots=1., recon_cycles=2, decision_cap_h=6., plan_s=300.)      # plan_s: one plan period (the engine's plan comes every bar, at most five minutes)


def _f(x, d=None):
    try:
        v = float(x); return v if math.isfinite(v) else d
    except Exception: return d


def min_qty(px, base_min=LOT, quote_min=10.):
    return max(float(base_min), float(quote_min) / float(px)) if px else float(base_min)


# ---------------------------------------------------------------- the exit watchdog (0.3-3 bounds)
def exit_check(W, now, step_s, wanted, live, new_attempt, marketable, done, physical=None, hold=None, n_exit_min=None, t_exit_min=None, maker_age_s=None, maker_s=None, old=False):
    """one step of the watchdog for one exit (W: its plain-dict state, kept by the caller). wanted: the books want this exit now; live: an
    attempt of it rests or is in flight at the venue; new_attempt: an attempt was sent since the last step (True, or how many: the caller
    counts orders by their ids, never by comparing clock reads); marketable: that attempt (or the live one) crosses (an urgent exit, the IOC
    phase of a chase, a re-price); done: the exit is complete. physical: a physical reason (no page); hold: the stage-0 hold that keeps it
    (recorded, not a page while it holds). maker_age_s / maker_s: how long the exit's non-urgent chase has been in its maker-first phase,
    and the chase's own bound for it (chase_max_hours); None when there is no such chase or no bound (limit-only is the owner's choice).
    Returns a list of findings [(kind, why)], kind 'page' or 'held'.
    A live attempt is an attempt that was sent (an order resting since before the watch began counts as the first attempt; old: every live one was
    sent before this exit was sized: it counts from the exit's second step, so the last order of the exit before it, which ends in the step where
    this one starts, is not this one's attempt); "2 steps"
    are steps that ran: the step counters beside the times, so a slow step (longer than poll_sec) is never read as two; while a physical
    reason or a stage-0 hold applies the clocks stand still (the time under it is not the exit's)."""
    ne = float(n_exit_min if n_exit_min is not None else P['n_exit_min']) * 60.; te = float(t_exit_min if t_exit_min is not None else P['t_exit_min']) * 60.
    out = []; now = float(now); st = float(step_s)
    if not wanted or done:
        if W.get('t_want') is not None: W.clear()
        return out
    fresh = W.get('t_want') is None
    if fresh: W.update(t_want=now, t_first=None, t_mkt=None, t_live=None, paged=[], attempts=0, n_want=0, n_idle=0, t_prev=now)
    else: W['n_want'] = int(W.get('n_want') or 0) + 1; W['n_idle'] = int(W.get('n_idle') or 0) + 1
    dt = max(now - float(W.get('t_prev') if W.get('t_prev') is not None else now), 0.); W['t_prev'] = now
    n_new = (1 if new_attempt else 0) if isinstance(new_attempt, bool) else max(int(new_attempt or 0), 0)
    if n_new: W['attempts'] = int(W.get('attempts') or 0) + n_new
    if (n_new or (live and not (old and fresh))) and W.get('t_first') is None: W['t_first'] = now; W['attempts'] = max(int(W.get('attempts') or 0), 1)
    if live or n_new: W['t_live'] = now; W['n_idle'] = 0
    if marketable and W.get('t_mkt') is None and (live or n_new): W['t_mkt'] = now
    if physical or hold:
        if W.get('t_first') is None: W['t_want'] = now; W['n_want'] = 0
        else:
            W['t_live'] = now; W['n_idle'] = 0
            if W.get('t_mkt') is not None: W['t_mkt'] = min(float(W['t_mkt']) + dt, now)
        if hold and not physical: out.append(('held', f'יציאה מוחזקת בידי שלב 0: {hold}'))
        return out
    paged = W.setdefault('paged', [])
    if W.get('t_first') is None and int(W.get('n_want') or 0) > 2 and now - W['t_want'] > 2 * st + 1e-6 and 'first' not in paged:
        paged.append('first'); out.append(('page', f'יציאה רצויה ולא נשלח ניסיון ראשון תוך 2 צעדים ({now - W["t_want"]:.0f} שניות)'))
    if W.get('t_first') is not None and not live and not n_new and int(W.get('n_idle') or 0) > 2 and now - float(W.get('t_live') or W['t_first']) > ne + 2 * st + 1e-6 and 'live' not in paged:
        paged.append('live'); out.append(('page', f'אין ניסיון חי של יציאה שלא התמלאה כבר {(now - float(W.get("t_live") or W["t_first"])) / 60:.0f} דקות'))
    if W.get('t_mkt') is not None and now - W['t_mkt'] > te + ne + 1e-6 and 'complete' not in paged:
        paged.append('complete'); out.append(('page', f'יציאה לא הושלמה {(now - W["t_mkt"]) / 60:.0f} דקות אחרי הניסיון הראשון במחיר מיידי'))
    if maker_age_s is not None and maker_s is not None and float(maker_age_s) > float(maker_s) + ne + 2 * st + 1e-6 and 'maker' not in paged:
        paged.append('maker'); out.append(('page', f'המרדף של היציאה ממתין כלימיט כבר {float(maker_age_s) / 3600:.1f} שעות, יותר מזמן ההמתנה שלו ({float(maker_s) / 3600:.1f} שעות)'))
    return out


def exit_property(timeline, step_s, n_exit_min=None, t_exit_min=None, maker_s=None):
    """the 0.3-3 property itself, on a whole timeline (a reference, written apart from the watchdog): [(t, wanted, live, new, marketable,
    done, physical, hold[, maker_age_s])]. True when every exit had its first attempt within 2 steps (a live attempt is one that was
    sent), a live attempt at least every N_exit minutes + 2 steps, completed within T_exit + N_exit minutes of its first marketable
    attempt, and no chase of it stayed in its maker-first phase beyond maker_s (the chase's own chase_max_hours; None = no bound),
    outside physical reasons and stage-0 holds (the time under them is not counted). Steps are counted as they ran: the k-th entry is
    the k-th step."""
    ne = float(n_exit_min if n_exit_min is not None else P['n_exit_min']) * 60.; te = float(t_exit_min if t_exit_min is not None else P['t_exit_min']) * 60.
    st = float(step_s); start = None; first = None; last_live = None; mkt = None; k0 = ki = 0; prev = None
    for k, row in enumerate(timeline):
        (t, wanted, live, new, marketable, done, physical, hold) = row[:8]; mage = row[8] if len(row) > 8 else None
        t = float(t)
        if not wanted or done: start = first = last_live = mkt = prev = None; continue
        if start is None: start = t; k0 = ki = k; prev = t
        d = max(t - prev, 0.); prev = t
        if (new or live) and first is None: first = t
        if live or new: last_live = t; ki = k
        if marketable and mkt is None and (live or new): mkt = t
        if physical or hold:
            if first is None: start = t; k0 = k
            else:
                last_live = t; ki = k
                if mkt is not None: mkt = min(mkt + d, t)
            continue
        if first is None and k - k0 > 2 and t - start > 2 * st + 1e-6: return False
        if first is not None and not live and not new and k - ki > 2 and t - (last_live or first) > ne + 2 * st + 1e-6: return False
        if mkt is not None and t - mkt > te + ne + 1e-6: return False
        if mage is not None and maker_s is not None and float(mage) > float(maker_s) + ne + 2 * st + 1e-6: return False
    return True


# ---------------------------------------------------------------- the target the core is held to (V0.11 S2A, second fix round)
NO_TRADE = ('on_target', 'band', 'no_flip', 'small', 'nothing_to_sell')      # the core's own answers that end in no trade (livebot._core)


def core_ref(D, S, now, pending=False, want_now=None, plan_s=None):
    """The target the exit watchdog, the decision monitor and the reconcile hold the core to now, or None (no target is known).
    S: the core's own record of its last sizing (LiveBot._core_sized: what it wanted, what its order leaves it with, its answer, its time);
    D: the monitor's record of the plan's decision (day, tgt, want; day None while an experiment's own rule runs the core). The core sizes itself
    again inside a day (a deposit, cash the harvest gives back or takes, a lower capital cap or risk dial, its own hourly look), so the target
    of the day's decision is not its target any more. The rule: the core's own record, when it serves the plan's decision (the same day and
    target) and is not older than the monitor's own reading of it; else the plan's target. The core owes a sizing (pending) and has not
    come to one for longer than a plan period (it raises, it waits for a cancel that never comes): the plan's target, read again at each
    step (want_now(): what the core would size to now), so an exit the owner caused in such a time is seen too. D is updated in place
    ('owed', 're')."""
    ps = float(plan_s if plan_s is not None else P['plan_s']); exp = bool(D.get('exp'))
    S = S if isinstance(S, dict) and _f(S.get('t')) is not None and (S.get('mode') == 'experiment') == exp else None
    sid = None if S is None else S.get('t'); O = D.get('owed')
    if not pending: D.pop('owed', None)
    elif not isinstance(O, dict) or O.get('s') != sid: D['owed'] = dict(t=float(now), s=sid)
    elif float(now) - float(O['t']) > ps and want_now is not None:
        w = want_now()
        if w is not None: D.update(want=round(float(w), 8), re=float(now), src='plan')
    if S is not None and (exp or (S.get('day') == D.get('day') and S.get('tgt') == D.get('tgt'))) and (D.get('re') is None or float(S['t']) > float(D['re'])):
        return dict(src='core', t=S['t'], ans=S.get('ans'), want=_f(S.get('want')), to=_f(S.get('to')), why=S.get('why'))
    return None if D.get('want') is None else dict(src='plan', t=None, ans=None, want=float(D['want']), to=float(D['want']), why=None)


def core_exit(ref, cb, lot, tol, done=None):
    """does the core want an exit now: (wanted, how much BTC is left to sell, done). Against the plan's target: the core's own answer to it now
    (ref['ans'], ref['to']) is to sell; without that answer, more than its band (or a lot) above it. Against the core's own sizing: only when its answer was to sell, from that moment until what is left of that sale is under the
    exchange's minimum (the chase's own end); once reached it is done for good (done: the sizing's time), so a price that moves later
    cannot reopen it. An answer 'no trade' (its band, no-flip, the minimum) or a buy wants no exit."""
    if ref is None: return False, 0., done
    if ref['src'] == 'plan':
        # V0.11 S2A third fix round: with the core's own answer to that target (LiveBot._core_answer: its band, no-flip, rounding), only when it is to sell
        if ref.get('ans') is None: x = float(cb) - ref['want']; return x > float(tol), x, done
        return (ref['ans'] == 'sell', float(cb) - ref['to'], done) if ref['ans'] == 'sell' else (False, 0., done)
    if ref['ans'] != 'sell' or ref['to'] is None: return False, 0., done
    x = float(cb) - ref['to']
    if x <= float(lot) * (1 + 1e-6): done = ref['t']
    return done != ref['t'], x, done


def core_gap(ref, cb):
    """how far the core is from executing its decision (BTC, + = to buy): nothing after its own 'no trade'; what its order left out, for an order;
    else (a buy that waits or was cut by a risk limit, the plan's target) the whole gap to the target"""
    if ref is None or ref['ans'] in NO_TRADE: return 0.
    return (ref['to'] if ref['ans'] in ('buy', 'sell') and ref['to'] is not None else ref['want']) - float(cb)


def attempts_alert(n_attempts, t_exit_min=None, n_exit_min=None, forced=0):
    """more attempts than the cadence explains: 1 + T_exit / N_exit per exit intent, or more than one forced resend (an alert, never a denial)"""
    ne = float(n_exit_min if n_exit_min is not None else P['n_exit_min']); te = float(t_exit_min if t_exit_min is not None else P['t_exit_min'])
    return int(n_attempts) > 1 + int(math.ceil(te / ne)) or int(forced) > 1


# ---------------------------------------------------------------- D9.3: the level-triggered reconcile
def reconcile_plan(target_frac, reservations, truth, px, base_min=LOT, quote_min=10., stale_cycles=None, ages=None):
    """the level-triggered rule (D9.3): act on desired minus venue truth, never on the executor's own event bookkeeping.
    desired = the typed reservations (BTC the sleeves hold by design, e.g. the harvest's open lots) + target_frac x the rest of equity / px;
    actual  = venue BTC + the rest of the open buys - the rest of the open sells (read from the venue's open-order list, not from acks);
    cancels first: an open order whose side disagrees with the gap (and, with stale_cycles, a resting order older than stale_cycles cycles:
    D9.3's reprice / time-out rule for resting orders, so the venue-only error cannot stay large); then at most one order for the gap. A sell
    never exceeds the BTC the core owns above the reservations and the open sells. truth = dict(btc, usd, open=[dict(cid, side, qty, filled)]).
    Returns dict(cancel, send, gap, desired, actual, venue_err)."""
    btc = float(truth['btc']); usd = float(truth['usd']); opn = truth.get('open') or []
    res = sum(max(0., float(v)) for v in (reservations or {}).values())
    eq = usd + btc * px; core_eq = max(0., eq - res * px)
    desired = res + max(0., float(target_frac)) * core_eq / px
    inflight = sum((float(o['qty']) - float(o['filled'])) * (1 if o['side'] == 'buy' else -1) for o in opn)
    actual = btc + inflight; gap = desired - actual; mq = min_qty(px, base_min, quote_min)
    cancel = [o['cid'] for o in opn if (o['side'] == 'buy' and gap < -mq / 2) or (o['side'] == 'sell' and gap > mq / 2)]
    stale = []
    if stale_cycles is not None and ages and not cancel:
        # the time-out rule: a resting order older than stale_cycles cycles is replaced (cancelled, and the gap re-sent at the touch in the same
        # cycle), so the venue-only error cannot stay large while the in-flight-inclusive error stays within 1 lot
        stale = [o for o in opn if int((ages or {}).get(o['cid'], 0)) >= int(stale_cycles)]
        if stale:
            sc = {o['cid'] for o in stale}; opn = [o for o in opn if o['cid'] not in sc]; cancel = sorted(sc)
            inflight = sum((float(o['qty']) - float(o['filled'])) * (1 if o['side'] == 'buy' else -1) for o in opn)
            actual = btc + inflight; gap = desired - actual
    send = None
    if not cancel or stale:
        if gap >= mq - TOL: send = dict(side='buy', qty=math.floor(gap / 1e-8 + 1e-9) * 1e-8)
        elif gap <= -(mq - TOL):
            held = sum(float(o['qty']) - float(o['filled']) for o in opn if o['side'] == 'sell')
            q = math.floor(min(-gap, max(0., btc - res - held)) / 1e-8 + 1e-9) * 1e-8
            if q >= mq - TOL: send = dict(side='sell', qty=q)
    return dict(cancel=cancel, send=send, gap=gap, desired=desired, actual=actual, venue_err=abs(btc - desired))


def recon_step(R, gap_btc, working, lot, cycles=None, lots=None):
    """the monitor's side of D9.3 in the bot: R is its plain-dict state; gap_btc the in-flight-inclusive gap (desired - actual) this step;
    working: an order of the bot works toward the gap now. Returns a finding (why) once per episode, or None."""
    n_ = int(cycles if cycles is not None else P['recon_cycles']); k_ = float(lots if lots is not None else P['recon_lots'])
    if abs(float(gap_btc)) <= k_ * float(lot) + TOL or working:
        R['n'] = 0; R['told'] = False; return None
    R['n'] = int(R.get('n') or 0) + 1
    if R['n'] >= n_ and not R.get('told'):
        R['told'] = True; return f'הרצוי שונה ממה שיש בבורסה ב-{gap_btc:+.8f} BTC כבר {R["n"]} צעדים, ואין פקודה שפועלת לסגור את הפער'
    return None


# ---------------------------------------------------------------- the temporal monitors over the books
def terminal_late(orders, now, terminal_h=None, told=None):
    """risk-adding orders (bot buys) not final within terminal_h hours: [(cid, age_h)] (each once: told is the set already said). The
    clock of an order that rests by design (no chase behind it, it does not cross, GTC or GTD: the harvest ladder's buys, the range buy)
    starts at its own expiry: a GTD order still open terminal_h hours after the exchange should have ended it is late; a GTC order of
    that kind has no end of its own and is not this monitor's (resting(orders) counts them for the page). Every other buy (a chase's
    child, an order that crosses) is late terminal_h hours after it was sent."""
    T = float(terminal_h if terminal_h is not None else P['terminal_h']) * 3600.; out = []
    for cid, r in (orders or {}).items():
        if not isinstance(r, dict) or r.get('side') != 'buy' or r.get('final') or r.get('external') or r.get('sleeve') in ('liq', 'manual', 'test'): continue
        t0 = _f(r.get('placed'))
        if rests_by_design(r):
            t0 = _f(r.get('expire_at'))
            if t0 is None: continue
        age = float(now) - float(t0 if t0 is not None else now)
        if age > T and (told is None or cid not in told): out.append((cid, round(age / 3600., 2)))
    return out


def rests_by_design(r):
    """an order that waits for its price by design: no chase re-prices it, it does not cross, and it is good till cancelled or till its date"""
    return bool(isinstance(r, dict) and not r.get('chase') and r.get('rest') is True and r.get('tif') in ('GTC', 'GTD'))


def resting(orders):
    """how many bot buys rest by design now (not final): the count the page shows beside the terminal monitor"""
    return sum(1 for r in (orders or {}).values() if isinstance(r, dict) and r.get('side') == 'buy' and not r.get('final') and not r.get('external') and rests_by_design(r))


def buys_after_stop(orders, stop_t, resume_t=None):
    """bot buys sent after the owner's stop and before a resume: [cid]"""
    if stop_t is None: return []
    return sorted(cid for cid, r in (orders or {}).items() if isinstance(r, dict) and r.get('side') == 'buy' and not r.get('external') and r.get('sleeve') not in ('liq', 'manual', 'test')
                  and float(r.get('placed') or 0) > float(stop_t) and (resume_t is None or float(r.get('placed') or 0) < float(resume_t)))


def decision_late(D, now, gap_btc, lot, window_s, suspended=False):
    """the per-decision SLI (X3(b)): D is the decision's plain-dict state (t: when the decision began); the core is within one lot of its
    target by the end of its window, else one finding. While suspended (the owner's stop, real money off) the miss is for the daily digest."""
    if D.get('t') is None or D.get('told'): return None
    if abs(float(gap_btc)) <= float(lot) + TOL: D['met'] = True; return None
    if float(now) - float(D['t']) > float(window_s) and not D.get('met'):
        D['told'] = True
        return ('digest' if suspended else 'alert', f'החלטת הליבה לא בוצעה בחלון שלה ({window_s / 3600:.1f} שעות): חסר {gap_btc:+.8f} BTC')
    return None


# ================================================================ V0.11 stage 2, batch S2C (T5): the harm e-process of one deviation from V7ns
# PREREG-2 O1(b): the unknown-variance t e-process of Wang and Ramdas on the deviation's daily result against V7ns (y = the harm: minus the excess, a
# fraction of the account), one-sided. log M = 0.5 log(c / (n + c)) - (n / 2) log(1 - S^2 / ((n + c) V)), S = sum y, V = sum y^2, c = 100. An alarm
# from day n_min on when M >= 1/alpha and S > 0: under no harm the chance that it ever alarms is at most alpha, however often it is looked at. Only
# days on which the deviation held something or traded count. No CUSUM: D6.5 tested them and none was proposed (design T5's text names one).
# An alarm is held until the owner answers it (accept: the route is demoted; dismiss: the count starts again): it never restarts by itself, and its
# silence is evidence of nothing.
HARM = dict(c=100., alpha=.05, n_min=28, pages_year=6)


def harm_logm(n, S, V, c=100.):
    if n <= 0 or V <= 0: return 0.
    x = 1. - S * S / ((n + c) * V)
    return .5 * math.log(c / (n + c)) - n / 2. * math.log(x) if x > 0 else float('inf')


class HarmE:
    """the e-process on a plain-dict state (kept in the books): update(y) one active day; alarm is held in st['alarm'] until answer()"""
    def __init__(self, st, c=None, alpha=None, n_min=None):
        self.st = st; self.c = float(c if c is not None else HARM['c']); self.alpha = float(alpha if alpha is not None else HARM['alpha']); self.n_min = int(n_min if n_min is not None else HARM['n_min'])
        for k, v in (('n', 0), ('S', 0.), ('V', 0.), ('alarm', None)): st.setdefault(k, v)

    @property
    def logm(self): return harm_logm(int(self.st['n']), float(self.st['S']), float(self.st['V']), self.c)

    def update(self, y, day=None):
        """one active day's harm. Returns True when the alarm goes off on this day"""
        y = _f(y)
        if y is None: return False
        s = self.st; s['n'] = int(s['n']) + 1; s['S'] = float(s['S']) + y; s['V'] = float(s['V']) + y * y; s['logm'] = round(min(self.logm, 1e6), 6)
        if s['alarm'] is not None or s['n'] < self.n_min or s['S'] <= 0 or self.logm < math.log(1. / self.alpha): return False
        s['alarm'] = dict(day=day, n=s['n'], e=round(math.exp(min(self.logm, 50.)), 2), mean=s['S'] / s['n']); return True

    def answer(self):
        """the owner answered the alarm: the count starts again from nothing"""
        self.st.update(n=0, S=0., V=0., alarm=None, logm=0.)


def page_budget(pages, now, per_year=6):
    """may one more page go out (all the harm monitors share it): pages = the times of the pages sent; the old ones leave the list"""
    pages[:] = [t for t in pages if float(now) - float(t) < 365.25 * 86400.]
    if len(pages) >= int(per_year): return False
    pages.append(round(float(now), 1)); return True
