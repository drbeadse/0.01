#!/usr/bin/env python3
"""V0.11 stage 2, batch S2A (M2 of the rule-enforcement design): the one pre-trade gate.

check(order, ctx) is a pure function: no network, no clock of its own (ctx['now']), no file access. LiveBot._send is the one sender that
reaches the venue; LiveBot._place asks this gate for every strategy order right before the order is written to the books (after stage 0's
own halt, pause and orderly-exit lines, which stay where they are and keep deciding exactly as before: they are check 1's stage-0 holds),
and the test orders (the Trade-permission test, the order-type probe, the execution check) ask it inside _send. The checks, in order (the
first denial wins; every code is registered in gapaudit.GATES):

  1  state       the trading state (M3, enforce.states): G_HALTED / G_REDUCING for risk-adding orders, only while the states are 'on';
                 in 'shadow' the state is a record and denies nothing (it is listed with the would-deny records)
  2  plan        G_PLAN_STALE: the plan older than plan_max_age_s, or a strategy order serving a decision other than its sleeve's
                 current one (a stale target: D8.1's decision-id match); G_PLAN_PART: a safety part of the plan (dq, risk, state) failed,
                 stale or missing for the core (S0-13), the sleeve's own parts verdict for the other sleeves (S0-15: never the core)
  3  safety      G_SAFETY_INPUT: any raise, None, NaN/inf, a stale or 'not ready' value, or a missing / malformed / empty decision key of a
                 deployed safety input (D9.5 with its hardened decision keys); an exception while building ctx is the same
  4  exch        G_EXCH_MIN / G_TYPE: precision and the exchange minimum exactly as stage 0 sizes them (Limits.ok at the order's own price),
                 no raw Market order for risk-adding orders (an exit is re-priced, never denied)
  5  side_size   G_SIDE / G_SIZE: plan-bounded side and size per sleeve (D8.1): a buy needs explained - P_risk > 0 and its quantity
                 <= explained - P_risk + 1 lot + the stage-0 rounding rules; a sell is classified by direction first (an exit moves its
                 sleeve toward the plan's target or closes an existing lot; any other strategy sell is G_SIDE); an exit above its bound
                 is cut to the bound (G_SIZE logged) and is never denied whole
  6  inflight    the two projections (D8.2): P_risk = filled + the rest of every open buy (sent, acknowledged, unknown, resting, partly
                 filled; stop-buys at full size; no credit for unfilled sells), P_exit = filled - the rest of every open sell (stop-sells
                 at full size). An order that passes only when the recently final orders' late fills are left out waits (G_SETTLE:
                 a late fill can still come within settle_s of a final status, the gap study's E18). Cancel-on-cut (D8.2's owner
                 note): resting buys of a sleeve whose P_risk is above its explained quantity + 1 lot are listed for cancelling
  7  budget      G_SLEEVE_BUDGET: P_risk of the sleeve x price <= its approved budget + 1 lot (only for sleeves whose budget is given)
  8  cash        G_CASH: usable USD (S0-06's one_free_usd figure) >= notional x (1 + fee)
  9  exposure    G_EXPOSURE_CAP: the account's room under the owner's exposure cap (the Risk Authority's max_buy_usd: risk.py's own rule,
                 an unset cap is no cap) less what is in flight against it: every open buy of the bot, and the BTC bought since that room
                 was computed (the room itself is the cap less the BTC value only: open orders are not in it)
  10 dup_intent  (S2C, M8, enforce.intent_ids: D8.4) G_DUP_INTENT: the order's intent (sleeve, decision, leg) already has an attempt that can still
                 fill: one that is not final, or a lost one its sleeve still holds for (S0-10); or the order carries no intent id
  11 collar      (S2B, M4, enforce.collar: D10.4 arm C on the three-source median, O7) G_COLLAR_TOUCH: a buy above the CEX.IO ask x e^w1;
                 G_COLLAR_REF: a buy above the reference x e^w2, the CEX.IO mid more than w2 from the reference, a stop whose limit is more than
                 w2 from its own trigger or that would trigger at once; G_VELOCITY: a move of more than 2% in 5 minutes on CEX.IO alone (a
                 glitch: every risk-adding order) or on CEX.IO and a second venue (a real jump: the sleeves' buys, for a cool-off; never the core);
                 G_STALE_QUOTE: the venue ladder's L1a or L1b. One-sided: a buy far below the market cannot fill at a bad price and passes. An
                 exit is never denied: what it would be re-priced to is a note. Bitstamp alone is evaluated beside as a shadow variant; an order
                 judged with one outside source only is marked (collar_weak: a CEX.IO-only offset shows at half its size there), never held for it
  12 flow        (S2B, M5, enforce.flow_brake) G_FLOW: the send-versus-confirm brake is tripped (D9.6) or the day's turnover cap is passed;
                 G_CONSERVATION: the order's intent would pass filled + live quantity <= intended + 1 lot, its child count k, or the 10-minute
                 notional window (D8.3). Exit attempts feed none of them
                 (S2B, M6, enforce.headroom) G_HEADROOM, with check 9: an exposure (books + open buys at full size) within the largest single
                 order of a cap set below the physical limit (the owner's cap for the account and, less the harvest's budget, for the core; the
                 harvest's own budget; D8.6) and beyond what the plan explains by more than 1 lot, or (the harvest's budget, a hard cap) its
                 exposure + the order above it; n/a with check 9
  13 venue       G_OPEN_CAP / G_RATE: at most 20 active orders (an exit at the cap names the oldest resting risk-adding order to cancel
                 first and is not denied); points used this minute + the call's cost within this process's share (risk-adding) or the
                 budget less the cancel reserve (exits)
  14 clock       G_CLOCK: the PC clock more than clock_deny_s from the exchange's (risk-adding only); more than clock_alert_s is a note
  15 envelope    (S2C, M9, enforce.envelope) G_ENVELOPE: the plan carries no decision of the envelope, or a core buy goes beyond the target it gave (more than
                 the explained quantity scaled to it + 1 lot); G_NO_APPROVAL: the same beyond the target because the route has no approval of the
                 owner in force, or a buy of a sleeve whose route has none
  16 pair        G_PAIR: any pair other than BTC-USD, always

A check whose providing mechanism is absent from the switch registry in this build, or set 'off', or whose stage-0 item is missing, or
that this build has not built (NOT_BUILT), is 'n/a' (ctx['na'] names them, decided from the registry and the build by na_checks(), never
from an input's value); so is a check whose own sub-switch (enforce.gate.<check>) is off. A part of a check can be n/a on its own: the
parts verdict of check 2 while stage 0's plan_parts_gate is off (its freshness and the decision-id match stay), the headroom of check 9,
the shared per-key points counter of check 13 (not built: the points this process used are counted, the guardian's and the engine's
calls on the same key are not seen). A code whose check is n/a is never a finding: _out() drops it, wherever it was raised. Once a
provider is deployed, its missing input denies (check 3). LiveBot._send is the one sender of the spot orders; the margin account's
positions (margin.py, the legacy API with its own switches) do not pass this gate. Exits, protective orders and the owner's emergency sale skip every check except the pair,
the venue's physical limits and the exchange's plain minimum; manual (page) and test orders skip the plan checks (2, 5, 7) and test orders
are capped at about 1.1 x the exchange minimum. The gate never creates, enlarges or flips an order and never raises a buy's price."""
import math

LOT = 0.00026                 # CEX.IO's BTC minimum order: "1 lot" of the design (PREREG 2.6)
QSTEP = 1e-8
TOL = 1e-12
PAIR = 'BTC-USD'
CHECKS = ('state', 'plan', 'safety', 'exch', 'side_size', 'inflight', 'budget', 'cash', 'exposure', 'dup_intent', 'collar', 'flow', 'venue', 'clock',
          'envelope', 'pair')


class Reason(tuple):
    """V0.11 S2B second fix round: one reason of an answer: the pair (code, why), as every reader of the gate unpacks it, and with it the check that
    raised it (check, one of CHECKS) and the enforce key of the mechanism behind that check (prov, None for the gate's own checks). These two decide
    which switches a reason answers to (effective()); its code is a label for the record and never decides a switch: G_SAFETY_INPUT is raised by
    every check whose input is missing, and until this round it always answered to gate.safety, so a check in shadow could hold a real order."""
    def __new__(cls, code, why, check, prov=None):
        r = super().__new__(cls, (code, why)); r.check = check; r.prov = prov
        return r

    def __getnewargs__(self): return (self[0], self[1], self.check, self.prov)


# the mechanism each check needs besides the gate itself (an enforce key) and the stage-0 item it reuses (a live.safety switch): n/a when the
# key is not declared in the registry of this build or is 'off', or the stage-0 switch is off (the item is then as if not merged)
PROVIDER = dict(state='states', dup_intent='intent_ids', collar='collar', flow='flow_brake', envelope='envelope', headroom='headroom')
STAGE0 = dict(cash='one_free_usd', exch='fit_min', plan_parts='plan_parts_gate')      # plan_parts: only the parts verdict of check 2 (its freshness and the decision id need no stage-0 item)
# what this build has not built (decided from the build, never from an input's value): check 7's own mapping of the sleeve budgets (a sleeve's
# budget is a hard cap of check 9's headroom part meanwhile), and the per-key points counter shared by every process that uses the key
NOT_BUILT = dict(budget='sleeve_budgets', points_shared='shared_points_counter')
# V0.11 S2B: the mechanism a code's label belongs to (the fault registry's coverage and the documents). Which switches a reason answers to is
# decided by the reason's own check and mechanism (Reason.check, Reason.prov), never by this table
CODE_PROVIDER = dict(G_COLLAR_TOUCH='collar', G_COLLAR_REF='collar', G_VELOCITY='collar', G_STALE_QUOTE='collar', G_FLOW='flow_brake', G_CONSERVATION='flow_brake', G_HEADROOM='headroom',
                     G_DUP_INTENT='intent_ids', G_ENVELOPE='envelope', G_NO_APPROVAL='envelope')          # V0.11 S2C (M8, M9)
# the parameters of this batch (policy.PARAMS declares them, every one 'uncalibrated' until PREREG fixes it)
P = dict(settle_s=30., open_cap=20, points_total=150., points_reserve=25., points_exec=110., order_cost=1., clock_deny_s=15., clock_alert_s=5., test_cap_x=1.1,
         min_buffer=1.1, order_cap_x=1.5)
SLEEVES_OWNER = ('liq', 'manual')          # the owner's own orders (the emergency sale, the page's orders)
SLEEVES_TEST = ('test', 'drill')
HE = dict(
    G_HALTED='מצב המסחר: עצור (רק יציאות)', G_REDUCING='מצב המסחר: הקטנה בלבד (אין סיכון חדש)',
    G_PLAN_STALE='התוכנית ישנה, או שהפקודה משרתת החלטה קודמת של המסלול (יעד ישן)', G_PLAN_PART='חלק בטיחות של התוכנית נכשל, ישן או חסר',
    G_MANIFEST='הקוד או ההגדרות שרצים לא אושרו', G_SAFETY_INPUT='קלט בטיחות חסר, ישן, לא מספר או שגוי: אין סיכון חדש',
    G_EXCH_MIN='מתחת למינימום של הבורסה', G_TYPE='סוג פקודה לא מותר (פקודת שוק גולמית)',
    G_SIDE='כיוון הפקודה לא תואם את התוכנית (קנייה שהתהפכה, מכירה מיעד ישן או מכירה כשהתוכנית קונה)', G_SIZE='גודל הפקודה מעבר למה שהתוכנית מסבירה',
    G_SETTLE='ממתין: פקודה שהסתיימה זה עתה עוד יכולה להראות מילוי מאוחר', G_CUT='היעד ירד: קניות ממתינות מעבר ליעד מבוטלות',
    G_SLEEVE_BUDGET='מעבר לתקציב המאושר של המסלול', G_CASH='אין מספיק דולרים פנויים (כולל עמלה)', G_EXPOSURE_CAP='מעבר לתקרת החשיפה לביטקוין',
    G_DUP_INTENT='כפילות: לכוונה הזו כבר יש פקודה חיה', G_COLLAR_TOUCH='מחוץ לרצועת המחיר', G_COLLAR_REF='מחוץ לרצועת מחיר הייחוס',
    G_VELOCITY='המחיר זז מהר מדי', G_STALE_QUOTE='המחיר מהבורסה ישן', G_FLOW='בלם הזרימה', G_CONSERVATION='שימור זרימת הפקודות',
    G_OPEN_CAP='20 פקודות פעילות בבורסה', G_RATE='תקציב הקריאות לבורסה לדקה', G_CLOCK='שעון המחשב רחוק משעון הבורסה',
    G_ENVELOPE='היעד לא עבר את המעטפת', G_NO_APPROVAL='אין רשומת אישור בתוקף למסלול', G_PAIR='צמד שאינו BTC-USD')


def _num(x):
    """a finite float, else None (None, bool, NaN, inf and text that is not a number are not numbers here)"""
    if x is None or isinstance(x, bool): return None
    try: v = float(x)
    except Exception: return None
    return v if math.isfinite(v) else None


def na_checks(enforce, declared, stage0=None):
    """the checks (and parts of checks) that are n/a in this build: their provider (an enforce key) is not declared in the switch
    registry or is 'off', or the stage-0 item they reuse is switched off, or this build has not built them (NOT_BUILT). enforce: the
    config's enforce section; declared: the enforce keys of policy.ENFORCE; stage0: {live.safety key: value}. Decided from the registry
    and the build only, never from an input's value."""
    out = {}; e = enforce or {}; s0 = stage0 or {}
    for c, k in PROVIDER.items():
        if k not in (declared or ()): out[c] = 'provider_absent:' + k
        elif str(e.get(k, 'off')) == 'off': out[c] = 'provider_off:' + k
    for c, k in STAGE0.items():
        if k in s0 and s0[k] is False: out[c] = 'stage0_off:' + k
    for c, k in NOT_BUILT.items(): out.setdefault(c, 'not_built:' + k)
    return out


def sub_mode(gate, sub):
    """the effective mode of one check: the weaker of the gate's and its own sub-switch (off < shadow < on)"""
    r = dict(off=0, shadow=1, on=2)
    a = r.get(str(gate), 0); b = r.get(str(sub), 1)
    return ('off', 'shadow', 'on')[min(a, b)]


def effective(mode, check, prov=None):
    """V0.11 S2B second fix round: the effective mode of a check: the weakest of its whole chain of switches, the gate (enforce.gate), the check's own
    sub-switch (enforce.gate.<check>) and, for a mechanism with a key of its own, that key (enforce.<prov>). mode: a function key -> 'off' |
    'shadow' | 'on'. Returns (the effective mode, the keys of the chain that hold it there; [] when it is 'on')."""
    ks = ['gate', 'gate.' + str(check)] + ([str(prov)] if prov else []); r = dict(off=0, shadow=1, on=2); v = [r.get(str(mode(k)), 0) for k in ks]; w = min(v)
    return ('off', 'shadow', 'on')[w], [k for k, x in zip(ks, v) if x == w and w < 2]


def who(reason):
    """whose finding a reason is, for the counts and the records: its check, or the part of a check with a provider of its own ('headroom', in check 9)"""
    p = getattr(reason, 'prov', None)
    return next((c for c, k in PROVIDER.items() if p and k == p), None) or getattr(reason, 'check', None) or 'safety'


# ---------------------------------------------------------------- D9.5: safety computations fail closed (hardened decision keys)
NOT_READY = object()


def failclosed(fn, max_age_s, now, key=None, kind='num'):
    """one safety computation: fn() -> (value, as_of). Any exception, None, NaN/inf, NOT_READY, a malformed answer, a result older than
    max_age_s, or (key given) a value that is not a dict with that key present in the right type (kind 'bool': a bool; 'num': a finite
    number; 'dict': a non-empty dict) fails. Returns (ok, value, why). Never raises."""
    try:
        r = fn() if callable(fn) else fn
    except Exception as e:
        return False, None, f'raise:{type(e).__name__}'
    try:
        if r is NOT_READY or r is None: return False, None, 'not_ready' if r is NOT_READY else 'none'
        try: v, as_of = r
        except Exception: return False, None, 'malformed'
        if v is NOT_READY: return False, None, 'not_ready'
        if v is None: return False, None, 'none'
        if key is not None:
            if not isinstance(v, dict) or not v: return False, None, 'empty' if isinstance(v, dict) else 'malformed'
            if key not in v: return False, None, f'missing:{key}'
            x = v[key]
            if kind == 'bool' and not isinstance(x, bool): return False, None, f'bad:{key}'
            if kind == 'num' and _num(x) is None: return False, None, f'bad:{key}'
            if kind == 'dict' and (not isinstance(x, dict) or not x): return False, None, f'bad:{key}'
            for kk, vv in v.items():
                if isinstance(vv, float) and not math.isfinite(vv): return False, None, f'nan:{kk}'
        elif isinstance(v, dict):
            if not v: return False, None, 'empty'
            for kk, vv in v.items():
                if isinstance(vv, float) and not math.isfinite(vv): return False, None, f'nan:{kk}'
        elif not isinstance(v, bool) and _num(v) is None: return False, None, 'nan'
        a = _num(as_of)
        if a is None or float(now) - a > float(max_age_s): return False, None, 'stale'
        return True, v, None
    except Exception as e:
        return False, None, f'error:{type(e).__name__}'


def safety(inputs, now):
    """check 3 over the deployed safety inputs: inputs = {name: dict(fn, max_age_s, key, kind)}; returns [(name, why)] of the failures"""
    out = []
    for n, spec in sorted((inputs or {}).items()):
        try:
            ok, _, why = failclosed(spec.get('fn'), spec.get('max_age_s', 900.), now, spec.get('key'), spec.get('kind', 'num'))
        except Exception as e:
            ok, why = False, f'error:{type(e).__name__}'
        if not ok: out.append((n, why))
    return out


# ---------------------------------------------------------------- D8.2: the in-flight projections
def _rest(o):
    q = _num(o.get('qty')) or 0.; f = _num(o.get('filled')) or 0.
    return max(q - f, 0.)


def _open(o, now, settle_s, hi):
    """is the order still in flight? Not final (sent, acknowledged, unknown, resting, partly filled) always; final within settle_s of its
    final status only in the 'hi' view (a late fill can still come); a rejected order never (nothing reached the book)"""
    if not o.get('final'): return True
    if not hi or o.get('status') == 'rejected': return False
    ft = _num(o.get('final_t'))
    return ft is not None and float(now) - ft < float(settle_s)


def p_risk(sleeve, ctx, hi=True):
    """P_risk of a sleeve: its filled BTC (the books) + the unfilled rest of every open buy of it, stop-buys at full size. No credit for
    unfilled sells (a resting take-profit or a sell chase being cancelled counts as held until it fills)."""
    now = ctx.get('now'); st = float(ctx.get('settle_s', P['settle_s']))
    held = _num((ctx.get('books') or {}).get(sleeve)) or 0.
    add = 0.
    for o in ctx.get('orders') or ():
        if o.get('sleeve') != sleeve or o.get('side') != 'buy' or o.get('external'): continue
        if _open(o, now, st, hi): add += (_num(o.get('qty')) or 0.) if o.get('stop') else _rest(o)
    return held + add


def p_exit(sleeve, ctx):
    """P_exit of a sleeve: its filled BTC less the rest of every open sell of it, resting stop-sells at full size (a new exit never offers
    BTC that is already offered)"""
    held = _num((ctx.get('books') or {}).get(sleeve)) or 0.
    sub = 0.
    for o in ctx.get('orders') or ():
        if o.get('sleeve') != sleeve or o.get('side') != 'sell' or o.get('external') or o.get('final'): continue
        sub += (_num(o.get('qty')) or 0.) if o.get('stop') else _rest(o)
    return held - sub


def account_risk(ctx, hi=True):
    """the account's P_risk: every sleeve's books + every open buy (the exposure cap's count)"""
    sl = set((ctx.get('books') or {}).keys()) | {o.get('sleeve') for o in ctx.get('orders') or () if o.get('side') == 'buy'}
    return sum(p_risk(s, ctx, hi) for s in sl if s)


def min_qty(px, lim):
    """the exchange minimum in BTC at price px (Limits' own rule: max(base_min, quote_min / px))"""
    L = lim or {}
    bm = _num(L.get('base_min')) or LOT; qm = _num(L.get('quote_min')) or 10.
    return max(bm, qm / px) if px else bm


def _round_allow(gap_abs, qty, px, side, held, lim, min_buffer):
    """the stage-0 rounding the size bound allows on top of 1 lot: the venue's quantity step; from half the minimum, one minimum-size
    order (min x min_buffer x 1.02, livebot._core 8.0 / V0.06); a sell of everything the sleeve holds when the rest would be under 1.5
    minimum orders"""
    step = _num((lim or {}).get('lot')) or QSTEP; a = step
    if px:
        mq = min_qty(px, lim)
        if gap_abs >= .5 * mq - TOL and qty <= mq * float(min_buffer) * 1.02 + step: a = max(a, qty - gap_abs)
        if side == 'sell' and held is not None and abs(qty - held) <= step + TOL and (held - gap_abs) * px < 1.5 * mq * float(min_buffer) * px + TOL: a = max(a, qty - gap_abs)
    return a


def cut_list(sleeve, ctx):
    """cancel-on-cut (D8.2's owner note): the resting buys of a sleeve to cancel, newest first, until P_risk <= explained + 1 lot. Empty
    when the sleeve has no explained quantity, or is within it. The explained quantity here is E['cut'] when given: what the size check
    credits the sleeve's resting orders, i.e. the larger of the target at the current price and the decision-time target of each live
    chase of the current decision. A target is cut by a decision, not by the price moving under an order that was sized right: with the
    current price alone, a rise while a core buy rests would cancel the core's own legitimate order, which the chase then places again."""
    E = (ctx.get('explained') or {}).get(sleeve)
    if not E or _num(E.get('buy')) is None: return []
    tgt = float(E['buy']) if _num(E.get('cut')) is None else max(float(E['buy']), float(E['cut']))
    lot = float(ctx.get('lot1', LOT)); over = p_risk(sleeve, ctx, hi=False) - (tgt + lot)
    if over <= TOL: return []
    rs = sorted([o for o in ctx.get('orders') or () if o.get('sleeve') == sleeve and o.get('side') == 'buy' and not o.get('final') and not o.get('external')],
                key=lambda o: -(_num(o.get('placed')) or 0.))
    out = []
    for o in rs:
        if over <= TOL: break
        out.append(o.get('cid')); over -= (_num(o.get('qty')) or 0.) if o.get('stop') else _rest(o)
    return out


def stop_breach(ctx):
    """the stop-sell invariant: the sum of resting stop-sells <= the exchange's free BTC (CEX.IO stops lock no balance, so a stop beyond it
    would be refused at its trigger). Returns the newest stop-sell's cid to cut or cancel, or None"""
    fb = _num(ctx.get('free_btc'))
    if fb is None: return None
    stops = sorted([o for o in ctx.get('orders') or () if o.get('side') == 'sell' and o.get('stop') and not o.get('final') and not o.get('external')],
                   key=lambda o: _num(o.get('placed')) or 0.)
    tot = sum(_num(o.get('qty')) or 0. for o in stops)
    return stops[-1].get('cid') if stops and tot > fb + QSTEP else None


# ---------------------------------------------------------------- the gate
def classify(order, ctx):
    """'owner' (the emergency sale, the page's orders), 'test', 'risk' (a strategy buy) or 'sell' (a strategy sell, classified by check 5)"""
    s = order.get('sleeve')
    if s in SLEEVES_OWNER: return 'owner'
    if s in SLEEVES_TEST: return 'test'
    return 'risk' if order.get('side') == 'buy' else 'sell'


def check(order, ctx):
    """the verdict for one order about to be sent. Returns dict(allow, verdict ('allow' | 'deny' | 'wait' | 'cut'), code, why, codes
    [Reason (code, why)] (every reason found, the first decides), waits, na [checks], kind, risk_adding, exit, qty (the bound an exit is cut to, else
    None), cancel_first (the cid an exit at the open-order cap cancels first), notes [Reason] (records that deny nothing)).
    Never raises. V0.11 S2B second fix round: a check that raises is that check's own missing input (G_SAFETY_INPUT under its own switches; a note
    for a sell) and every other check is still asked: the answer is worked out again without it, so a fault inside a check that only watches
    neither holds the order (through gate.safety) nor hides what an enforced check finds. An error outside every check denies a risk-adding
    order under gate.safety and lets any other order go."""
    bad = {}
    while True:
        at = [None]
        try: return _check(order, ctx, at, bad)
        except Exception as e:
            why = f'שגיאה בשער ({type(e).__name__})'
            if at[0] is None or at[0] in bad: break
            bad[at[0]] = why
    ra = (order or {}).get('side') == 'buy' and (order or {}).get('sleeve') not in SLEEVES_OWNER; R_ = Reason('G_SAFETY_INPUT', why, 'safety')
    return dict(allow=not ra, verdict='deny' if ra else 'allow', code='G_SAFETY_INPUT' if ra else None, why=why, codes=[R_] if ra else [], waits=[], na=[],
                kind='error', risk_adding=ra, exit=False, qty=None, cancel_first=None, notes=[] if ra else [R_])


# V0.11 S2B third fix round: what each check reads of the context's first part. A context whose building failed (ctx_error) is gate.safety's finding alone,
# so a check whose own input was not reached is not asked for this order (a cash check without the free dollars, a plan check without the plan's age)
CTX_NEEDS = dict(plan=('plan_age_s', 'parts_bad'), side_size=('orders', 'books', 'explained', 'enabled'), inflight=('orders', 'books', 'explained'), budget=('orders', 'books', 'explained'), cash=('free_usd',),
                 exposure=('inputs',), clock=('inputs',))


def _check(order, ctx, at, bad):
    """at: [the (check, mechanism) being asked now]; bad: {(check, mechanism): why} of the checks that raised in this answer (check())"""
    o = order or {}; c = ctx or {}; now = float(c.get('now') or 0.); na = dict(c.get('na') or {})
    lim = c.get('lim') or {}; lot = float(c.get('lot1', LOT)); step = _num(lim.get('lot')) or QSTEP
    side = o.get('side'); sl = o.get('sleeve'); q = _num(o.get('qty')); kind = classify(o, c)
    px = _num(o.get('price')) or _num(c.get('px'))
    codes = []; notes = []; cut = None; cancel_first = None; wait = []
    ra = side == 'buy'                       # a buy is risk-adding on a spot account (the owner's page buys and test buys too)
    is_exit = False

    # every reason names the check that raised it, and the enforce key of its mechanism when it has one (the switches it answers to)
    def deny(ck, code, why, prov=None): codes.append(Reason(code, why, ck, prov))

    def note(ck, code, why, prov=None): notes.append(Reason(code, why, ck, prov))

    def hold(ck, code, why, prov=None): wait.append(Reason(code, why, ck, prov))

    def asked(ck, prov=None):
        """is this check asked for this order? Not when it is n/a (its provider, its sub-switch or a stage-0 item is off); not when it raised a moment
        ago in this same answer: then that is its own missing input, under its own switches (a sell is never denied for it)"""
        if ck in na: return False
        if c.get('ctx_error') and any(k_ not in c for k_ in CTX_NEEDS.get(ck, ())): return False          # the context failed before this check's input was read: gate.safety's alone
        at[0] = (ck, prov)
        if (ck, prov) not in bad: return True
        (deny if ra else note)(ck, 'G_SAFETY_INPUT', bad[(ck, prov)], prov)
        return False

    # 16 pair (always, every order)
    if str(o.get('pair') or PAIR) != PAIR: deny('pair', 'G_PAIR', f"צמד {o.get('pair')}")
    if q is None or q <= 0:
        deny('safety', 'G_SAFETY_INPUT', 'כמות לא חוקית')
        return _out(codes, notes, na, kind, ra, False, None, None, wait)
    # 3 safety inputs fail closed: every risk-adding order needs its context and a price; a strategy buy also every deployed safety input
    # (the owner's page buys and the test orders have no plan, so the plan's safety inputs do not apply to them: M2 check 5)
    if ra and asked('safety'):
        if c.get('ctx_error'): deny('safety', 'G_SAFETY_INPUT', 'בניית ההקשר נכשלה: ' + str(c['ctx_error'])[:80])
        if px is None: deny('safety', 'G_SAFETY_INPUT', 'אין מחיר ייחוס')
        if kind == 'risk':
            for n_, why_ in safety(c.get('inputs'), now): deny('safety', 'G_SAFETY_INPUT', f'{n_}: {why_}')
    # 4 exchange rules: precision and the exchange's plain minimum at the order's own price (stage 0's Limits.ok, reused verbatim)
    if asked('exch'):
        if q is not None and abs(round(q / step) * step - q) > step * 1e-6 + TOL: deny('exch', 'G_EXCH_MIN', 'כמות לא בדיוק של הבורסה')
        bm = _num(lim.get('base_min')); qm = _num(lim.get('quote_min'))
        if px is not None and bm is not None and qm is not None and not (q >= bm - 1e-12 and q * px >= qm - 1e-9):
            if ra or kind in ('sell', 'owner', 'test'): deny('exch', 'G_EXCH_MIN', f'{q:.8f} BTC מתחת למינימום')
        if str(o.get('otype') or 'Limit').lower() == 'market':
            if ra: deny('exch', 'G_TYPE', 'פקודת שוק גולמית')
            else: note('exch', 'G_TYPE', 'פקודת שוק של יציאה: הייתה הופכת ללימיט IOC')
    # the owner's own orders: the pair, the plain minimum and the venue's physical limits only (the emergency sale skips everything else)
    if kind == 'owner' and not ra:
        if asked('venue'): _venue(o, c, kind, ra, deny, note)
        return _out(codes, notes, na, kind, ra, False, None, None, wait)
    # test and drill orders: capped at about 1.1 x the exchange minimum (the tests size at x 1.05 and x 1.1 of it)
    if kind == 'test' and px and asked('side_size'):
        mu = max(_num(lim.get('quote_min')) or 10., (_num(lim.get('base_min')) or LOT) * px)
        if q * px > float(c.get('test_cap_x', P['test_cap_x'])) * mu * 1.01 + 1e-9: deny('side_size', 'G_SIZE', f'פקודת בדיקה {q * px:.2f}$ מעל {P["test_cap_x"]:g} x המינימום')
    # 1 state (M3): denies only while enforce.states is 'on' (this batch reserves 'on': a record only)
    stx = c.get('state') or {}
    if ra and kind != 'test' and asked('state', 'states') and stx.get('state') in ('HALTED', 'REDUCING', 'STOPPED'):
        code_ = 'G_HALTED' if stx['state'] in ('HALTED', 'STOPPED') else 'G_REDUCING'
        if stx.get('enforced'): deny('state', code_, str(stx.get('why') or stx['state']), 'states')
        else: note('state', code_, 'מצב המסחר (רישום בלבד): ' + str(stx.get('why') or stx['state']), 'states')
    E = (c.get('explained') or {}).get(sl) if kind in ('risk', 'sell') else None
    # 2 plan completeness and freshness (strategy orders only; a risk-adding one for freshness and the parts)
    if kind in ('risk', 'sell') and asked('plan'):
        if ra:
            age = _num(c.get('plan_age_s')); mx = _num(c.get('plan_max_age_s'))
            if age is None: deny('plan', 'G_PLAN_STALE', 'אין תוכנית')
            elif mx is not None and mx > 0 and age > mx: deny('plan', 'G_PLAN_STALE', f'התוכנית בת {age / 60:.0f} דקות')
            if 'plan_parts' not in na:              # the parts verdict alone waits for stage 0's plan_parts_gate (S0-13, S0-15)
                for k_, v_ in sorted((c.get('parts_bad') or {}).items()):
                    if part_blocks(k_, sl, c): deny('plan', 'G_PLAN_PART', f'{k_}: {v_}')
        if E is not None and E.get('decision') is not None and o.get('decision') is not None and str(o['decision']) != str(E['decision']):
            deny('plan', 'G_PLAN_STALE', f"יעד ישן: החלטה {o['decision']} במקום {E['decision']}")
    # 5 / 6: plan-bounded side and size on the in-flight projections
    if kind == 'risk' and asked('side_size'):
        en_ = c.get('enabled')
        if isinstance(en_, dict) and not en_.get(sl, False):
            deny('side_size', 'G_SIDE', f'{sl}: למסלול אין תוכנית מאושרת ופעילה (כלל ישן שהופעל מחדש)')
        elif E is None: note('side_size', 'gate_na', f'{sl}: אין כמות מוסברת בגרסה הזו')
        elif _num(E.get('buy')) is None: deny('side_size', 'G_SIDE', f'{sl}: אין יעד (אין פקודת ליבה)')
        else:
            tgt = float(E['buy']); lo_ = p_risk(sl, c, hi=False)
            for r in _buy_reasons(q, tgt, lo_, px, lim, lot, c): deny('side_size', 'G_SIDE' if r == 'side' else 'G_SIZE', f'{sl}: יעד {tgt:.8f} BTC, מוחזק ובדרך {lo_:.8f}, פקודה {q:.8f}')
            mo = _num(E.get('max_order'))
            if mo is not None and q > float(c.get('order_cap_x', P['order_cap_x'])) * mo + step + TOL: deny('side_size', 'G_SIZE', f'{sl}: מעל {P["order_cap_x"]:g} x הפקודה הגדולה שהתוכנית מסבירה')
    if kind == 'risk' and asked('inflight') and E is not None and _num(E.get('buy')) is not None:
        # V0.11 S2A second fix round: the settle wait is check 6's (gate.inflight), not the size check's: whatever gate.side_size says, it waits for an
        # order that only just ended (S2B second fix round: asked on its own, also beside a size check that found something else)
        r_hi = _buy_reasons(q, float(E['buy']), p_risk(sl, c, hi=True), px, lim, lot, c); r_lo = _buy_reasons(q, float(E['buy']), p_risk(sl, c, hi=False), px, lim, lot, c)
        if r_hi and not r_lo: hold('inflight', 'G_SETTLE', f'{sl}: ' + ', '.join(r_hi))
    if kind == 'sell':
        # V0.11 S2B second fix round: whether a sell is an exit is asked whatever gate.side_size says (switched off, no sell was an exit, so check 13
        # treated it otherwise than in shadow); the reasons and the cut are that check's. A sell that cannot be classified counts as an exit
        sz_ = asked('side_size'); at[0] = ('side_size', None)
        if at[0] in bad: is_exit = True
        elif c.get('ctx_error') or not isinstance(c.get('books'), dict):
            # V0.11 S2B third fix round: a sell is judged on lots only when the books were read. An error in building the context left them out, they
            # were read as 0 held, and an exit was denied as 'a sell with no open lot' for as long as the error lasted. It goes, whole
            is_exit = True; note('safety', 'gate_ctx', 'הספרים לא נקראו: היציאה לא נבדקת מול המנה' + (f" ({str(c['ctx_error'])[:80]})" if c.get('ctx_error') else ''))
        else:
            pe = p_exit(sl, c); held = _num((c.get('books') or {}).get(sl)) or 0.
            free = _num(c.get('bot_free_btc'))
            if E is not None:
                tgt = _num(E.get('sell'))
                if tgt is None: deny('side_size', 'G_SIDE', f'{sl}: אין יעד: אין פקודת ליבה')
                elif pe <= tgt + step: deny('side_size', 'G_SIDE', f'{sl}: מכירה כשהיעד ({tgt:.8f}) לא מתחת למוחזק ({pe:.8f})')
                else:
                    is_exit = True; gap = pe - tgt
                    b = min(gap + lot + _round_allow(gap, q, px, 'sell', held, lim, c.get('min_buffer', P['min_buffer'])), max(pe, 0.))
                    if free is not None: b = min(b, max(free, 0.))
                    if q > b + TOL: cut = max(math.floor(b / step + 1e-9) * step, 0.); note('side_size', 'G_SIZE', f'{sl}: יציאה נחתכת ל-{cut:.8f} BTC (במקום {q:.8f})')
            else:
                # a sleeve with no explained quantity in this build: an exit closes (part of) its lot
                if pe <= step: deny('side_size', 'G_SIDE', f'{sl}: מכירה בלי מנה פתוחה')
                else:
                    is_exit = True; b = max(pe, 0.)
                    if free is not None: b = min(b, max(free, 0.))
                    if q > b + step + TOL: cut = max(math.floor(b / step + 1e-9) * step, 0.); note('side_size', 'G_SIZE', f'{sl}: יציאה נחתכת ל-{cut:.8f} BTC (במקום {q:.8f})')
            if not sz_: cut = None
    if is_exit:
        # exits skip every check below except the venue's physical limits; the collar only notes the re-price it would give (never a denial)
        if asked('collar', 'collar') and isinstance(c.get('collar'), dict):
            for n1_, n2_ in collar(o, c['collar'], False, True, sl, kind, now)[1]: note('collar', n1_, n2_, 'collar')
        if asked('venue'): cancel_first = _venue(o, c, 'exit', False, deny, note)
        return _out(codes, notes, na, kind, False, True, cut, cancel_first, wait)
    if not ra:
        if asked('venue'): _venue(o, c, kind, ra, deny, note)
        return _out(codes, notes, na, kind, ra, False, None, None, wait)
    # 7 sleeve budget
    if kind == 'risk' and asked('budget') and E is not None and _num(E.get('budget')) is not None and px:
        if (p_risk(sl, c, hi=False) + q) * px > float(E['budget']) + lot * px + 1e-9: deny('budget', 'G_SLEEVE_BUDGET', f"{sl}: תקציב {float(E['budget']):.2f}$")
    # 8 cash
    if asked('cash') and px:
        fu = _num(c.get('free_usd'))
        if fu is None: deny('cash', 'G_SAFETY_INPUT', 'הדולרים הפנויים לא ידועים')
        elif q * px * (1 + float(c.get('fee') or 0.)) > fu + 1e-6: deny('cash', 'G_CASH', f'צריך {q * px:.2f}$ ועוד עמלה, פנויים {fu:.2f}$')
    # 9 hard exposure cap (an unset cap is no cap: risk.py's own rule)
    if asked('exposure') and px:
        room = c.get('cap_room_usd')
        # V0.11 S2B third fix round: an owner's cap is set and its amount for this money is missing or old (LiveBot._cap_miss): this check's own missing input
        if c.get('cap_missing') and kind != 'test': deny('exposure', 'G_SAFETY_INPUT', str(c['cap_missing'])[:120])
        elif room is not None:
            r_ = _num(room)
            if r_ is None: deny('exposure', 'G_SAFETY_INPUT', 'תקרת החשיפה לא מספר')
            elif q * px + float(c.get('cap_inflight_usd') or 0.) > r_ + lot * px + 1e-6: deny('exposure', 'G_EXPOSURE_CAP', f'מקום מתחת לתקרה {r_:.2f}$')
    # 9 (S2B, M6): the headroom under the caps set below the physical limit, per sleeve (D8.6); part of check 9 (n/a with it)
    if 'headroom' not in na and asked('exposure', 'headroom') and px:
        if c.get('cap_missing') and kind != 'test': deny('exposure', 'G_SAFETY_INPUT', str(c['cap_missing'])[:120], 'headroom')
        elif isinstance(c.get('headroom'), dict):
            for code_, why_ in headroom(o, c['headroom'], sl, q, px): deny('exposure', code_, why_, 'headroom')
        else: deny('exposure', 'G_SAFETY_INPUT', 'המרווח מתחת לתקרה פעיל ואין לו הקשר', 'headroom')
    # 10 (S2C, M8): the intent's own attempts (the books' write-ahead record of each one). A deployed provider without its context fails closed, under
    # this check's own code: the switch that decides is the one of the check that raised the reason, never gate.safety's
    if kind == 'risk' and asked('dup_intent', 'intent_ids'):
        I_ = c.get('intent')
        if not isinstance(I_, dict) or not I_.get('id'): deny('dup_intent', 'G_DUP_INTENT', 'אין מזהה כוונה לפקודה', 'intent_ids')
        elif I_.get('live'): deny('dup_intent', 'G_DUP_INTENT', f"{I_['id']}: כבר יש ניסיון חי ({I_['live'][0]})", 'intent_ids')
    # 11 (S2B, M4): the collar; 12 (S2B, M5): the flow brake, the turnover cap and conservation. A deployed mechanism without its context fails
    # closed for a risk-adding order (check 3's rule), and that denial follows the mechanism's own switches like its other codes
    variant = []
    if asked('collar', 'collar'):
        if isinstance(c.get('collar'), dict):
            cc_, n_, variant = collar(o, c['collar'], True, False, sl, kind, now)
            for code_, why_ in n_: note('collar', code_, why_, 'collar')
            for code_, why_ in cc_: deny('collar', code_, why_, 'collar')
        else: deny('collar', 'G_SAFETY_INPUT', 'רצועת המחיר פעילה ואין לה הקשר', 'collar')
    if asked('flow', 'flow_brake'):
        if isinstance(c.get('flow'), dict):
            fc_, fw_ = flow(o, c['flow'], q, px)
            for code_, why_ in fc_: deny('flow', code_, why_, 'flow_brake')
            for code_, why_ in fw_: hold('flow', code_, why_, 'flow_brake')
        else: deny('flow', 'G_SAFETY_INPUT', 'בלם הזרימה פעיל ואין לו הקשר', 'flow_brake')
    # 15 (S2C, M9): the envelope and the approvals of the real-money routes
    if kind == 'risk' and asked('envelope', 'envelope'):
        V_ = c.get('env')
        if not isinstance(V_, dict): deny('envelope', 'G_ENVELOPE', 'התוכנית בלי החלטה של המעטפת', 'envelope')
        elif 'route' in V_:
            r_ = V_['route'] if isinstance(V_['route'], dict) else {}
            if not r_.get('ok'): deny('envelope', 'G_NO_APPROVAL', f"{sl}: {r_.get('why') or 'no_approval'}", 'envelope')
        elif sl == 'core':
            t_, e_ = _num(V_.get('target')), _num(V_.get('env_t'))
            if e_ is None: deny('envelope', 'G_ENVELOPE', 'המעטפת לא נתנה יעד להחלטה הזו', 'envelope')
            elif t_ is not None and t_ > e_ + 1e-9 and E is not None and _num(E.get('buy')) is not None:
                b_ = float(E['buy']) * e_ / t_                       # the explained quantity at the envelope's target
                if p_risk(sl, c, hi=False) + q > b_ + lot + _round_allow(max(b_ - p_risk(sl, c, hi=False), 0.), q, px, 'buy', None, lim, c.get('min_buffer', P['min_buffer'])) + TOL:
                    deny('envelope', 'G_NO_APPROVAL' if V_.get('noap') else 'G_ENVELOPE', f"{sl}: יעד {t_ * 100:.0f}% מעבר ליעד של המעטפת {e_ * 100:.0f}% ({str(V_.get('why') or '')[:90]})", 'envelope')
    if variant: note('collar', 'collar_bs', ', '.join(sorted(set(variant))), 'collar')
    # 13 venue limits; 14 clock
    if asked('venue'): _venue(o, c, kind, ra, deny, note)
    if asked('clock'):
        off = c.get('clock_off_s')
        if off == 'unknown': note('clock', 'G_CLOCK', 'הפרש השעון מהבורסה עוד לא נמדד (שעון המחשב נבדק גם בבדיקת איכות הנתונים של שלב 0)')
        elif _num(off) is not None:
            if abs(float(off)) > float(c.get('clock_deny_s', P['clock_deny_s'])): deny('clock', 'G_CLOCK', f'הפרש {float(off):+.1f} שניות')
            elif abs(float(off)) > float(c.get('clock_alert_s', P['clock_alert_s'])): note('clock', 'G_CLOCK', f'הפרש {float(off):+.1f} שניות (אזהרה)')
    return _out(codes, notes, na, kind, ra, False, None, None, wait)


def part_blocks(part, sleeve, ctx):
    """check 2 consumes stage 0's verdicts (S0-13, S0-15), it does not re-derive them: the safety parts dq, risk and state bind every sleeve,
    the core included; lessons bind every sleeve but the core (S0-15 "never the core"); the lab's targets bind the lab; the allocator binds the
    sleeves other than the core only while it is enforced (S0-15 caps them at 0); the stamp and the realizable record bind nothing"""
    if part in ('dq', 'risk', 'state'): return True
    if sleeve == 'core': return False
    if part == 'lessons': return True
    if part == 'lab': return sleeve == 'lab'
    if part == 'alloc': return bool((ctx or {}).get('alloc_enforced'))
    return False


# the check a code's label belongs to (its layer in the gap ledger, the fault registry). A reason's own check is Reason.check: this table decides no switch
CODE_CHECK = dict(G_HALTED='state', G_REDUCING='state', G_PLAN_STALE='plan', G_PLAN_PART='plan', G_MANIFEST='plan', G_SAFETY_INPUT='safety', G_EXCH_MIN='exch', G_TYPE='exch',
                  G_SIDE='side_size', G_SIZE='side_size', G_SETTLE='inflight', G_CUT='inflight', G_STOP_INV='inflight', G_SLEEVE_BUDGET='budget', G_CASH='cash',
                  G_EXPOSURE_CAP='exposure', G_DUP_INTENT='dup_intent', G_COLLAR_TOUCH='collar', G_COLLAR_REF='collar', G_VELOCITY='collar', G_STALE_QUOTE='collar',
                  G_FLOW='flow', G_CONSERVATION='flow', G_OPEN_CAP='venue', G_RATE='venue', G_CLOCK='clock', G_ENVELOPE='envelope', G_NO_APPROVAL='envelope', G_PAIR='pair')
HE['G_STOP_INV'] = 'עצירות מכירה מעבר לביטקוין הפנוי בבורסה'
# the fault registry (D4): every order-level fault class the design names, the check that catches it and its code. tools/ci/gapreg.py checks
# that each one has a check of this gate, and lists as uncovered the ones whose check is n/a in this build (its provider is not built yet).
# over_budget: check 7's own mapping of the sleeve budgets (G_SLEEVE_BUDGET) is not built (NOT_BUILT); a sleeve's budget is caught as a hard
# cap by the headroom part of check 9 (G_HEADROOM, enforce.headroom), so that is the check the registry names for it.
FAULTS = dict(size10=('side_size', 'G_SIZE'), signflip_buy=('side_size', 'G_SIDE'), signflip_sell=('side_size', 'G_SIDE'), stale_target=('plan', 'G_PLAN_STALE'),
              dup_inflight=('inflight', 'G_SIZE'), dup_settled=('side_size', 'G_SIDE'), old_rule=('side_size', 'G_SIDE'), safety_input=('safety', 'G_SAFETY_INPUT'),
              plan_stale=('plan', 'G_PLAN_STALE'), plan_part_failed=('plan', 'G_PLAN_PART'), below_min=('exch', 'G_EXCH_MIN'), raw_market=('exch', 'G_TYPE'),
              over_budget=('exposure', 'G_HEADROOM'), no_cash=('cash', 'G_CASH'), over_cap=('exposure', 'G_EXPOSURE_CAP'), target_cut_resting=('inflight', 'G_CUT'),
              stop_over_free=('inflight', 'G_STOP_INV'), late_fill_after_cancel=('inflight', 'G_SETTLE'), open_cap=('venue', 'G_OPEN_CAP'), points=('venue', 'G_RATE'),
              clock_skew=('clock', 'G_CLOCK'), other_pair=('pair', 'G_PAIR'), state_reducing=('state', 'G_REDUCING'),
              dup_intent_after_restart=('dup_intent', 'G_DUP_INTENT'), price_off_band=('collar', 'G_COLLAR_REF'), stale_quote=('collar', 'G_STALE_QUOTE'),
              flow_runaway=('flow', 'G_FLOW'), unapproved_route=('envelope', 'G_NO_APPROVAL'), envelope_breach=('envelope', 'G_ENVELOPE'))


def _buy_reasons(q, tgt, cur, px, lim, lot, c):
    gap = tgt - cur; r = []; step = _num((lim or {}).get('lot')) or QSTEP
    if gap <= step: r.append('side')
    if q > max(gap, 0.) + lot + _round_allow(max(gap, 0.), q, px, 'buy', None, lim, c.get('min_buffer', P['min_buffer'])) + TOL: r.append('size')
    return r


def _venue(o, c, kind, ra, deny, note):
    """13: at most 20 active orders (an exit at the cap names the oldest resting risk-adding order to cancel first); points this minute"""
    first = None
    n = c.get('open_n')
    if _num(n) is not None and int(n) >= int(c.get('open_cap', P['open_cap'])):
        if kind == 'exit':
            rs = sorted([x for x in c.get('orders') or () if x.get('side') == 'buy' and not x.get('final') and not x.get('external') and not x.get('lost') and x.get('sleeve') not in SLEEVES_OWNER],
                        key=lambda x: _num(x.get('placed')) or 0.)
            if rs: first = rs[0].get('cid'); note('venue', 'G_OPEN_CAP', 'יציאה ב-20 פקודות: הפקודה המוסיפה סיכון הוותיקה בוטלה קודם')
            else: deny('venue', 'G_OPEN_CAP', 'יציאה חסומה פיזית: 20 פקודות פעילות ואף אחת לא מוסיפה סיכון')
        elif ra: deny('venue', 'G_OPEN_CAP', f'{int(n)} פקודות פעילות')
    used = _num(c.get('points_used'))
    if used is not None:
        cost = float(c.get('order_cost', P['order_cost']))
        cap_ = float(c.get('points_exec', P['points_exec'])) if ra else float(c.get('points_total', P['points_total']))
        if kind == 'exit' and first is not None: cap_ += float(c.get('points_reserve', P['points_reserve']))      # the cancel-then-send at the cap may use the reserve
        if used + cost > cap_ + 1e-9:
            if ra: deny('venue', 'G_RATE', f'{used:.0f} נקודות בדקה הזו (חלק המבצע {cap_:.0f})')
            else: note('venue', 'G_RATE', f'{used:.0f} נקודות בדקה הזו: יציאה ממתינה לדקה הבאה')
    return first


# ================================================================ V0.11 stage 2, batch S2B (B3): the collar (M4), the flow brake and conservation (M5),
# the headroom (M6). Pure functions on the context the executor builds (refprice.context, LiveBot._flow_ctx, LiveBot._headroom_ctx).
HE.update(G_HEADROOM='מרווח מתחת לתקרה: החשיפה (כולל קניות פתוחות) בתוך הפקודה הגדולה מהתקרה, ומעבר למה שהתוכנית מסבירה')
HE_NOTE = dict(collar_bs='רצועת המחיר, גרסת Bitstamp לבד', collar_weak='רצועת המחיר נבדקה מול ייחוס חלקי')          # notes beside an answer: never a denial, so never a gate of the ledger (HE is)
CODE_CHECK['G_HEADROOM'] = 'exposure'
FAULTS.update(touch_off=('collar', 'G_COLLAR_TOUCH'), unit_error_x10=('collar', 'G_COLLAR_REF'), cex_only_spike=('collar', 'G_VELOCITY'), resend_storm=('flow', 'G_FLOW'),
              ack_loss=('flow', 'G_FLOW'), fills_not_fed_back=('flow', 'G_CONSERVATION'), unexplained_near_cap=('exposure', 'G_HEADROOM'))


def collar(o, C, ra, is_exit, sleeve=None, kind=None, now=None):
    """check 11 for one order on the collar context C (refprice.context). Returns (codes, notes, variant): codes deny a risk-adding order, notes
    deny nothing (an exit's re-price, the core under a real jump), variant = the codes Bitstamp alone would have given (the shadow variant, O7)."""
    codes, notes, variant = [], [], []
    if not isinstance(C, dict): return codes, notes, variant
    if not C.get('ok'):
        if ra: codes.append(('G_SAFETY_INPUT', 'רצועת המחיר: ' + str(C.get('why') or 'קלט חסר')))
        elif is_exit: notes.append(('G_COLLAR_REF', 'יציאה בלי רצועה (' + str(C.get('why') or 'קלט חסר') + '): יצאה כמו בשלב 0'))
        return codes, notes, variant
    px = _num(o.get('price')); tick = float(C.get('tick') or .1)
    bid, ask, mid, ref, w1, w2 = float(C['bid']), float(C['ask']), float(C['mid']), float(C['ref']), float(C['w1']), float(C['w2'])
    l1 = C.get('l1') or {}
    if ra:
        if px is not None and px > 0:
            if px > ask * math.exp(w1) + tick: codes.append(('G_COLLAR_TOUCH', f'קנייה ב-{px:,.1f} מעל הקצה {ask:,.1f} × {math.exp(w1):.4f}'))
            if px > ref * math.exp(w2) + tick: codes.append(('G_COLLAR_REF', f'קנייה ב-{px:,.1f} מעל הייחוס {ref:,.1f} × {math.exp(w2):.4f}'))
            stp = _num(o.get('stop_px'))
            if stp is not None and (abs(math.log(px / stp)) > w2 or stp <= ask): codes.append(('G_COLLAR_REF', f'עצירת קנייה ב-{stp:,.1f} (לימיט {px:,.1f}): מחוץ לרצועה או מופעלת מיד'))
        dm = abs(math.log(mid / ref))
        if dm > w2: codes.append(('G_COLLAR_REF', f'האמצע של CEX.IO רחוק {dm * 1e4:.0f} נ״ב מהייחוס (רצועה {w2 * 1e4:.0f} נ״ב)'))
        vt = float(C.get('vel_thr') or math.log1p(.02)); vo = float(C.get('vel_ref') or 0.); vm = float(C.get('vel_mid') or 0.)
        cool = _num(C.get('cool_until')); n_ = _num(now if now is not None else C.get('now')) or 0.
        jump = vm > vt and vo > vt                     # M4: the CEX.IO move seen on a second venue too is a real jump, on CEX.IO alone a glitch
        if jump or (cool is not None and n_ < cool):
            if sleeve == 'core': notes.append(('G_VELOCITY', f'קפיצה אמיתית ({max(vm, vo) * 100:.1f}% ב-5 דקות בשתי זירות): הליבה לא מעוכבת'))
            else: codes.append(('G_VELOCITY', f'קפיצה אמיתית ({max(vm, vo) * 100:.1f}% ב-5 דקות בשתי זירות): קניות המסלולים ממתינות'))
        elif vm > vt: codes.append(('G_VELOCITY', f'CEX.IO לבד זז {vm * 100:.1f}% ב-5 דקות (תקלה בזירה)'))
        if l1.get('l1a') or l1.get('l1b'): codes.append(('G_STALE_QUOTE', 'L1a: מחיר ישן עם פער' if l1.get('l1a') else 'L1b: פער שעתי מול שתי הזירות'))
        if C.get('n_src') == 2:                          # V0.11 S2B fix round: only one outside source: the order is marked, so the shadow counts are read right
            x1_ = _num(C.get('bs')) or _num(C.get('bna'))
            if x1_: notes.append(('collar_weak', f"מקור חיצוני אחד ({'Bitstamp' if _num(C.get('bs')) else 'Binance'}): האמצע של CEX.IO רחוק ממנו {abs(math.log(mid / x1_)) * 1e4:.0f} נ״ב, ומהייחוס {dm * 1e4:.0f} (רצועה {w2 * 1e4:.0f})"))
        rb = _num(C.get('ref_bs')); w2b = _num(C.get('w2_bs'))
        if rb is not None and w2b is not None:
            if px is not None and px > rb * math.exp(w2b) + tick: variant.append('G_COLLAR_REF')
            if abs(math.log(mid / rb)) > w2b: variant.append('G_COLLAR_REF')
    elif is_exit:
        lo = max(bid * math.exp(-w1), ref * math.exp(-w2))
        if px is not None and px < lo - tick: notes.append(('G_COLLAR_REF', f'יציאה ב-{px:,.1f} מתחת לגבול הרצועה {lo:,.1f}: הייתה יוצאת כלימיט IOC בגבול (לא נחסמת)'))
        if l1.get('l1a') or l1.get('l1b'): notes.append(('G_STALE_QUOTE', 'יציאה תחת מחיר ישן: הייתה יוצאת מיד כלימיט IOC ברצועת הייחוס (לא מעוכבת)'))
    return codes, notes, variant


def flow(o, F, q, px):
    """check 12 for one risk-adding order on the flow context F (LiveBot._flow_ctx): the brake (D9.6), the day's turnover cap (M5 c) and the
    order's intent's conservation (D8.3, M5 b). Exits never come here. Returns (codes, waits): a breach only while a final child of the intent
    has not settled (a late fill can still come) is a wait, not a denial (D8.3's 'wait')."""
    out = []
    t = F.get('tripped')
    if t: out.append(('G_FLOW', 'בלם הזרימה: ' + str(t.get('why') if isinstance(t, dict) else t)))
    tu = F.get('turnover') or {}
    if _num(tu.get('cap')) is not None and px and float(tu.get('used') or 0.) + float(q) * float(px) > float(tu['cap']) + 1e-6:
        out.append(('G_FLOW', f"מחזור יומי {float(tu.get('used') or 0.) + float(q) * float(px):.0f}$ מעל התקרה {float(tu['cap']):.0f}$"))
    cs = F.get('cons'); waits = []
    if isinstance(cs, dict) and _num(cs.get('intended')) is not None:
        lot = float(cs.get('lot') or LOT)
        if float(cs.get('used') or 0.) + float(q) > float(cs['intended']) + lot + 1e-9:
            out.append(('G_CONSERVATION', f"הכוונה {cs.get('id')}: מולא + חי {float(cs.get('used') or 0.):.8f} + {float(q):.8f} מעל {float(cs['intended']):.8f} + מנה"))
        elif _num(cs.get('used_hi')) is not None and float(cs['used_hi']) + float(q) > float(cs['intended']) + lot + 1e-9:
            waits.append(('G_SETTLE', f"הכוונה {cs.get('id')}: פקודה שהסתיימה זה עתה עוד יכולה להראות מילוי מאוחר (שימור הזרימה)"))
        if int(cs.get('children') or 0) + 1 > int(cs.get('k') or 10 ** 6):
            out.append(('G_CONSERVATION', f"הכוונה {cs.get('id')}: {int(cs.get('children') or 0) + 1} פקודות-בת, מעל {int(cs.get('k'))}"))
        if px and _num(cs.get('win_plan')) is not None:
            lim_ = float(cs['win_plan']) + lot * float(px) + 1e-6
            if float(cs.get('win_used') or 0.) + float(q) * float(px) > lim_:
                out.append(('G_CONSERVATION', f"שווי ב-10 הדקות {float(cs.get('win_used') or 0.) + float(q) * float(px):.0f}$ מעל המתוכנן {float(cs['win_plan']):.0f}$ + מנה"))
            elif _num(cs.get('win_used_hi')) is not None and float(cs['win_used_hi']) + float(q) * float(px) > lim_ and not waits:
                waits.append(('G_SETTLE', 'שווי ב-10 הדקות: פקודה שהסתיימה זה עתה עוד יכולה להראות מילוי מאוחר (שימור הזרימה)'))
    return out, waits


def headroom(o, H, sleeve, q=None, px=None):
    """the headroom part of check 9 (M6, D8.6 split per sleeve): for each cap of the order's sleeve (its share of the owner's cap below 100%: the
    cap less the harvest's budget; its own budget; the account's cap for every order) the headroom: exposure (the books + every open buy at
    full size, whenever it was sent) >= the cap itself - the largest single order there while it is beyond the plan's explained exposure by
    more than 1 lot (a plan that sits at a cap by design is no breach, however the price drifts: LiveBot._explained); and, for
    a cap marked hard (a sleeve's own budget: check 7 is n/a until the sleeve budgets are mapped), in-flight exposure + the order above it (+ 1
    lot). The account's own hard part is check 9 (G_EXPOSURE_CAP). Each sleeve's resting buys count against its own share only, so a resting
    range bid never takes the core's room (D8.6)."""
    out = []; lot = float(H.get('lot_usd') or 0.); ou = (float(q) * float(px)) if (q is not None and px) else 0.
    for nm in (H.get('of') or {}).get(sleeve, ()):
        x = (H.get('caps') or {}).get(nm) or {}
        cap = _num(x.get('cap_usd')); mo = float(x.get('mo_usd') or 0.); ex = float(x.get('exp_usd') or 0.); ep = x.get('expl_usd')
        if cap is None: continue
        if x.get('hard') and ex + ou > cap + lot + 1e-9:
            out.append(('G_HEADROOM', f'{nm}: חשיפה {ex:.0f}$ ועוד הפקודה {ou:.0f}$ מעל התקרה {cap:.0f}$'))
        elif ex >= cap - mo - 1e-9 and (ep is None or ex > float(ep) + lot + 1e-9):
            out.append(('G_HEADROOM', f'{nm}: חשיפה {ex:.0f}$ מול תקרה {cap:.0f}$ פחות הפקודה הגדולה {mo:.0f}$' + ('' if ep is None else f', מוסבר {float(ep):.0f}$')))
    return out


class FlowBrake:
    """D9.6 (patents_formal-H11V): the send-versus-confirm flow brake, an observer of the order flow. One cycle a minute: what the bot sent (new
    risk-adding orders and cancels; never an exit) and what the venue confirmed (acks of orders and of cancels). EWMAs with half-life h cycles:
    ratio  E_send / E_conf > r while E_send >= s_min (silent ack loss, cancels answered by an error);
    co-movement  the EWMA of unmatched messages per cycle > theta: sends still unacked after ack_wait cycles (every cycle they stay so),
           cancels of an order already final or answered by an error, fill messages beyond their order's quantity (an echo, weight 1/alpha),
           new orders no intent explains, live orders beyond the active intents.
    State is a plain dict (persisted with the books). halted: the first trip (t, cycle, why) until reset()."""

    def __init__(self, h=5., r=2., s_min=.3, theta=.5, ack_wait=1, state=None):
        self.a = 1. - 2. ** (-1. / float(h)); self.r = float(r); self.s_min = float(s_min); self.theta = float(theta); self.ack_wait = int(ack_wait)
        self.s = state if isinstance(state, dict) else {}
        for k, v in (('Es', 0.), ('Ec', 0.), ('Eu', 0.), ('c', 0), ('pending', {}), ('halted', None)): self.s.setdefault(k, v)

    def cycle(self, t, sent_orders, sent_cancels, acks, cancel_acks, bad_cancels, echo_fills, live_orders, intents, unexplained=0):
        S = self.s; S['c'] = int(S['c']) + 1; c = S['c']; P_ = S['pending']
        for cid in sent_orders: P_[str(cid)] = c
        for cid in acks: P_.pop(str(cid), None)
        late = sum(1 for c0 in P_.values() if c - int(c0) >= self.ack_wait)
        s = len(sent_orders) + int(sent_cancels); k = len(acks) + int(cancel_acks); a = self.a
        u = late + int(bad_cancels) + float(echo_fills) / a + int(unexplained) + max(0, int(live_orders) - int(intents))
        S['Es'] = (1 - a) * S['Es'] + a * s; S['Ec'] = (1 - a) * S['Ec'] + a * k; S['Eu'] = (1 - a) * S['Eu'] + a * u
        why = None
        if S['Es'] >= self.s_min and S['Es'] > self.r * max(S['Ec'], 1e-9): why = 'ratio'
        elif S['Eu'] > self.theta: why = 'comovement'
        if why and S['halted'] is None: S['halted'] = [float(t or 0.), c, why]
        for x in [x for x, c0 in P_.items() if c - int(c0) > 240]: P_.pop(x, None)     # a send unacked for 4 hours is no longer a message in flight
        return why

    def idle(self, n):
        """n cycles with no event (closed form while no send waits for its ack)"""
        n = int(n)
        if n <= 0: return
        if self.s['pending']:
            for _ in range(min(n, 300)): self.cycle(None, [], 0, [], 0, 0, 0, 0, 0)
            return
        f = (1 - self.a) ** n; self.s['Es'] *= f; self.s['Ec'] *= f; self.s['Eu'] *= f; self.s['c'] = int(self.s['c']) + n

    def reset(self):
        self.s.update(Es=0., Ec=0., Eu=0., halted=None, pending={})


def counted(ch, now, settle_s=30.):
    """M5 (b) / D8.3: what one child of an intent counts: a final child its filled quantity once settle_s has passed since its final status (a late
    fill can still come before that), every other child (sent, acknowledged, unknown, resting, partly filled) at full size"""
    q = _num(ch.get('qty')) or 0.; f = _num(ch.get('filled')) or 0.; ft = _num(ch.get('final_t'))
    if ch.get('final') and (ft is None or float(now) - ft >= float(settle_s) - 1e-9): return f
    return max(q, f)


def k_children(wait_h, retries=2, slices=1, post_resend=1, slack=2):
    """M5 (b): the child count a decision's chase can make, derived from the code path: the first order, six 15-minute re-prices, hourly re-prices
    until wait_h (chase_max_hours), the 5 IOC tries, the retries after a reject (_core_retry), the slices and the post-only re-sends; slack on top"""
    w = max(float(wait_h or 0.), 0.)
    return int(1 + 6 + math.ceil(max(w * 60. - 90., 0.) / 60.) + 5 + int(retries) + max(int(slices), 1) - 1 + int(post_resend) + int(slack))


def _out(codes, notes, na, kind, ra, is_exit, cut, first, wait):
    # a reason of a check that is n/a (its provider absent or off, its own sub-switch off, not built) is never a finding, wherever it was raised:
    # 'off' means not evaluated, so nothing of that check is denied, recorded as a would-deny or noted
    live_ = lambda xs: [x for x in xs if x.check not in na]
    wait = live_(wait)
    r = _out0(live_(codes), live_(notes), na, kind, ra, is_exit, cut, first, wait)
    # V0.11 S2B fix round: the waits travel beside the denials. The verdict names the first denial, but which reasons act is decided one by
    # one (enforced() below): a would-deny of a mechanism in shadow must not hide a wait that an 'on' check asks for
    r['waits'] = list(wait) if (ra and not is_exit) else []
    return r


def enforced(g, on):
    """what an answer of check() enforces, decided per reason (0.3-2: a mechanism in shadow changes no order). on(reason): is this reason's own
    chain of switches 'on' (effective(): the gate, the sub-switch of the check that raised it, its mechanism's own key). An enforced denial denies;
    without one an enforced wait still waits, whatever a mechanism that only watches found beside it; every other reason is recorded and acts on
    nothing. Returns (verdict, reason): 'deny' or 'wait' with the reason that decided it, or (None, None) when nothing is enforced (the order goes)."""
    if g.get('allow'): return None, None
    waits = g.get('waits') or []
    den = [x for x in g.get('codes') or [] if g.get('verdict') != 'wait']
    for v, xs in (('deny', den), ('wait', waits)):
        for r in xs:
            if on(r): return v, r
    return None, None


def _out0(codes, notes, na, kind, ra, is_exit, cut, first, wait):
    # an exit is never denied (a physical block of the venue is the one exception: no risk-adding order left to cancel at 20 orders)
    if is_exit:
        hard = [x for x in codes if x[0] in ('G_PAIR', 'G_OPEN_CAP')]
        allow = not hard
        verdict = 'deny' if hard else ('cut' if cut is not None else 'allow')
        return dict(allow=allow, verdict=verdict, code=hard[0][0] if hard else None, why=hard[0][1] if hard else None, codes=hard, na=sorted(na), kind='exit', risk_adding=False, exit=True,
                    qty=cut, cancel_first=first, notes=notes + [x for x in codes if x not in hard])
    if not ra:
        hard = [x for x in codes if x[0] in ('G_PAIR', 'G_SIDE', 'G_SIZE', 'G_EXCH_MIN', 'G_OPEN_CAP')]
        allow = not hard
        return dict(allow=allow, verdict='allow' if allow else 'deny', code=hard[0][0] if hard else None, why=hard[0][1] if hard else None, codes=hard, na=sorted(na), kind=kind,
                    risk_adding=False, exit=False, qty=None, cancel_first=None, notes=notes + [x for x in codes if x not in hard])
    if codes:
        return dict(allow=False, verdict='deny', code=codes[0][0], why=codes[0][1], codes=codes, na=sorted(na), kind=kind, risk_adding=True, exit=False, qty=None, cancel_first=None, notes=notes)
    if wait:
        return dict(allow=False, verdict='wait', code=wait[0][0], why=wait[0][1], codes=wait, na=sorted(na), kind=kind, risk_adding=True, exit=False, qty=None, cancel_first=None, notes=notes)
    return dict(allow=True, verdict='allow', code=None, why=None, codes=[], na=sorted(na), kind=kind, risk_adding=True, exit=False, qty=None, cancel_first=None, notes=notes)
