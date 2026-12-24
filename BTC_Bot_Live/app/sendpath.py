#!/usr/bin/env python3
"""V0.11 stage 2, batch S2C (M8 of the rule-enforcement design; research D8.4): the pure part of the crash-consistent send path. The
executor's own part (the write-ahead record, the lookups, the start-up rebuild) is in livebot.py; nothing here reads the network, a clock or
a file.

The venue's de-duplication of a clientOrderId lasts "a reasonable period of time" (trade.cex.io/docs) and is never relied on: a crash at
any line of send, ack, fill, cancel or restart must create neither a second exposure nor an order nobody knows, also when the venue
de-duplicates nothing.

  intents    one intent = (sleeve, decision, leg), derived from what the books already hold (the plan's decision day, the range buy's window,
             the harvest's lot number, the swing's signal time, a chase's id), so a restart derives the same one. Its attempts (every order
             sent for it) are kept with their ids and send times in the books, in the same write that precedes each send
  ids        bl + two letters of the sleeve + the SEND time in ms (13 digits) + the intent's digest (4) + the attempt number (2): 23
             characters. The 13-digit slot is the send time and nothing else: the readers of an id with no record in the books (another
             copy's order, an orphan, a leftover) know only that time. enforce.intent_ids 'shadow': the current ids go out and this one is
             computed beside each; 'on': this one goes out
  transit    D8.4 holds only while no order reaches the venue more than transit_s after it was sent. What bounds it is the venue: CEX.IO
             refuses an order whose own 'timestamp' field is more than 30 seconds old (trade.cex.io/docs), and every request of the client
             carries the time it was made. transit_s (60) is that window plus room for a clock that is off
  verdict    what a lookup says of one attempt: found; absent (every query was answered, none shows it, and it was made transit_s or more
             after the last moment the attempt can have left this computer); pending (asked too early); unknown (a query failed: nothing is
             decided, and no timeout alone ever closes an order)
  exits      an exit never waits for a lost predecessor beyond n_unknown_exit_s: exit_qty() sizes its one resend
  FSM        the order's states and their legal transitions (FIX OrdStatus, and the bot-only 'sent', 'unknown', 'lost' and 'absent'); an
             illegal one is an alarm (enforce.order_fsm), never a denial."""
import hashlib, math, re

PRE = 'bl'
CID_RE = re.compile(r'^(bl[a-z]{2})(\d{13})(\d{4})(\d{2})$')
STRATEGY = ('core', 'bid', 'swing', 'lab', 'harvest')          # the sleeves whose orders are intents of the plan (not the emergency sale, the page's orders, the tests)
CHASED = ('core', 'lab')                                          # sleeves with one trade at a time: any buy of theirs that is not final is this trade's predecessor
TOL = 1e-12


# ---------------------------------------------------------------- intents and ids
def key(sleeve, decision, leg):
    """the intent id: sleeve | decision | leg (text; '|' never comes from the parts)"""
    c = lambda x: str(x).replace('|', '/')
    return f'{c(sleeve)}|{c(decision)}|{c(leg)}'


def digest(iid): return int(hashlib.sha256(str(iid).encode('utf-8')).hexdigest()[:12], 16) % 10000


def make_cid(pre, t, iid, epoch):
    """the id of one attempt: pre ('bl' + two letters), the send time t (seconds) in ms, the intent's digest, the attempt number (mod 100)"""
    return f'{pre}{int(float(t) * 1000):013d}{digest(iid):04d}{int(epoch) % 100:02d}'


def parse_cid(cid):
    """dict(pre, t, digest, epoch) of an id of this form, else None (an id of the current form has two random digits after the time)"""
    m = CID_RE.match(str(cid or ''))
    return dict(pre=m.group(1), t=int(m.group(2)) / 1000., digest=int(m.group(3)), epoch=int(m.group(4))) if m else None


def add_attempt(book, iid, cid, t, qty, side, keep=300, keep_s=8 * 86400.):
    """one attempt of an intent written into the intents table (part of the books). Returns its number (0, 1, ...). Old intents leave the table
    when it is long (never one touched within keep_s)."""
    I = book.setdefault(iid, dict(side=side, t0=round(float(t), 3), att=[]))
    ep = len(I['att']) + int(I.get('cut') or 0); I['att'].append([cid, round(float(t), 3), float(qty)]); I['t'] = round(float(t), 3)
    if len(I['att']) > 60: I['cut'] = int(I.get('cut') or 0) + len(I['att']) - 60; del I['att'][:-60]
    if len(book) > keep:
        for k in sorted(book, key=lambda k: float(book[k].get('t') or 0.))[:len(book) - keep]:
            if float(t) - float(book[k].get('t') or 0.) > keep_s: book.pop(k, None)
    return ep


def drop_attempt(book, iid, cid):
    """an attempt that was never sent (the local call budget ran out, the books could not be written) is no attempt"""
    I = book.get(iid)
    if not I: return
    I['att'] = [a for a in I.get('att') or [] if a[0] != cid]
    if not I['att'] and not I.get('cut'): book.pop(iid, None)


def live_attempts(book, iid, orders, held=None):
    """the attempts of an intent that can still fill: their record is not final, or it is a lost one the sleeve still holds for (held(rec)).
    orders: the books' records by id"""
    out = []
    for a in (book.get(iid) or {}).get('att') or []:
        r = (orders or {}).get(a[0])
        if isinstance(r, dict) and (not r.get('final') or (held is not None and held(r))): out.append(a[0])
    return out


# ---------------------------------------------------------------- the lookup's verdict
def verdict(found, answered, now, t_last, transit_s):
    """one attempt after its lookups: 'found' | 'absent' | 'pending' | 'unknown'. answered: every query needed (by id, or the open and the finished
    orders) was answered; t_last: the last moment the attempt can have left this computer (the end of the send call; for an order of an
    earlier run, this run's start)"""
    if found: return 'found'
    if not answered: return 'unknown'
    try: age = float(now) - float(t_last)
    except (TypeError, ValueError): return 'pending'
    return 'absent' if age >= float(transit_s) - 1e-9 else 'pending'


def unsettled(rec, now, settle_s):
    """a final order that can still show a late fill: cancelled or expired with a rest, and not read again settle_s after its final status was
    first seen (E18: the fill happened before the cancel, its record says so later). None, or the seconds left"""
    if not rec.get('final') or rec.get('settled') or rec.get('status') not in ('cancelled', 'expired'): return None
    if float(rec.get('qty') or 0.) - float(rec.get('filled') or 0.) <= 1e-9: return None
    ft = rec.get('final_t')
    if ft is None: return None                         # final before this switch, or from an older version: nothing to wait for
    return max(float(settle_s) - (float(now) - float(ft)), 0.)


# the gate's reasons (M2) that are about this moment, not about the order: a buy they hold is asked again, and its chance is not used (livebot._waits)
PASSING = ('G_SETTLE', 'G_PLAN_STALE', 'G_PLAN_PART', 'G_SAFETY_INPUT', 'G_STALE_QUOTE', 'G_VELOCITY', 'G_RATE', 'G_OPEN_CAP', 'G_CLOCK', 'G_FLOW', 'G_DUP_INTENT')


def settle_wait(n):
    """seconds between the n-th unanswered settle read of an order and the next one: the first three at every step, then 20, 40 and 60 s apart,
    after thirty five minutes apart (V0.11 S2C fix round: a budget of 200 points a minute is shared with the exits' own sends)"""
    n = int(n or 0); return 0. if n < 3 else 300. if n >= 30 else (20., 40., 60.)[min(n - 3, 2)]


# ---------------------------------------------------------------- the forced resend of a lost exit
def exit_evidence(books_btc, ex_total, ex_hold, known_hold, tol=0.):
    """what a balance read taken after a lost exit was sent says about it: the BTC the books hold and the exchange no longer has (it filled) plus
    the BTC locked there by no order the books know (it rests)"""
    gone = max(float(books_btc) - float(ex_total), 0.); rests = max(float(ex_hold) - float(known_hold), 0.)
    x = gone + rests
    return x if x > float(tol) else 0.


def share(ev, mine, others, tol):
    """how much of the evidence is this exit's own lost sale, when other lost sales can explain it too. The sales whose sizes add up to it decide: all of
    it when only sets with this one match, none when only sets without it do; otherwise what is left after the others explained their part
    (an exit is held back only by what cannot be another's)"""
    ev = float(ev); mine = float(mine); O = [float(x) for x in others if float(x) > 0][:10]
    if ev <= 0 or not O: return max(ev, 0.)
    with_, without = False, False
    for m in range(1 << len(O)):
        s = sum(x for i, x in enumerate(O) if m >> i & 1)
        if abs(s - ev) <= tol: without = True
        if abs(s + mine - ev) <= tol: with_ = True
    if with_ and not without: return min(mine, ev)
    if without and not with_: return 0.
    return max(ev - sum(O), 0.)


def exit_qty(rest, p_exit, bot_free, evidence):
    """the size of an exit's resend while its predecessor is not found: what the exit still needs after what the balance shows the predecessor
    already did, at most the sleeve's BTC no open sell offers (P_exit, the unknown predecessor left out) and at most the bot's own free
    BTC (the owner's manual lot is never in it). Never more than asked, never negative"""
    return max(min(float(rest) - max(float(evidence), 0.), float(p_exit), float(bot_free)), 0.)


# ---------------------------------------------------------------- the order's states
# prev -> the statuses that may follow. 'sent': written to the books, its request may have gone out; 'unknown': no answer; 'open': acknowledged
# (NEW, PARTIALLY_FILLED, a pending cancel); 'lost': not found, it may still show up; 'absent': confirmed not at the exchange (verdict)
END = ('filled', 'cancelled', 'expired', 'rejected')
FSM = dict(
    sent=('sent', 'unknown', 'open', 'lost', 'absent') + END,
    unknown=('unknown', 'open', 'lost', 'absent') + END,
    open=('open',) + END,
    lost=('lost', 'open', 'absent', 'filled', 'cancelled', 'expired', 'rejected'),
    filled=('filled',), cancelled=('cancelled',), expired=('expired',), rejected=('rejected',),
    absent=('absent',))
HE = dict(sent='נשלחה', unknown='בלי תשובה', open='פתוחה', filled='בוצעה', cancelled='בוטלה', expired='פג תוקף', rejected='נדחתה', lost='לא נמצאה', absent='אושר שלא הגיעה לבורסה')


def fsm(prev, cur, qty=None):
    """the alarms of one order between two looks: prev and cur are (status, filled). [(kind, text)], [] = legal.
    'illegal': a status that may not follow; 'late_fill': more was filled after a final status; 'overfill': more than the order's quantity;
    'regress': the filled quantity went down"""
    out = []; s0, f0 = str(prev[0]), float(prev[1] or 0.); s1, f1 = str(cur[0]), float(cur[1] or 0.)
    he = lambda s: HE.get(s, s)
    if s0 in FSM and s1 in FSM:
        if s1 not in FSM[s0]: out.append(('illegal', f'{he(s0)} → {he(s1)}'))
        elif s0 == 'open' and s1 == 'rejected' and f0 > TOL: out.append(('illegal', f'{he(s0)} (מולאה חלקית) → {he(s1)}'))
    elif s0 != s1 and s0 in END: out.append(('illegal', f'{he(s0)} → {he(s1)}'))
    if f1 < f0 - 1e-9: out.append(('regress', f'הכמות שמולאה ירדה מ-{f0:.8f} ל-{f1:.8f}'))
    if f1 > f0 + 1e-9 and s0 in END: out.append(('late_fill', f'מילוי מאוחר של {f1 - f0:.8f} BTC אחרי "{he(s0)}"'))
    if qty is not None and f1 > float(qty) + 1e-8: out.append(('overfill', f'מולאו {f1:.8f} BTC מתוך {float(qty):.8f}'))
    return out
