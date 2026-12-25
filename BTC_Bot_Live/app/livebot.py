#!/usr/bin/env python3
"""Real-money executor for CEX.IO Spot Trading (version 7.0).

What it trades, all decided by the research of rounds 1-7 and fixed in advance:
  core   the frozen V7 core target, traded only when the target changes (round 7: drift trades add nothing)
  bid    the frozen V7 panic range buy, only when yesterday's funding is below its trailing-year median (round 7, user's choice)
  swing  the short-swing method (long, 5% target and stop, up to 7 days, probability >= 65%), entered by a limit 1% below,
         using cash nothing else needs (user's choice: real money)
  short  CEX.IO Spot cannot short. The short window of V7 is tracked on paper for both routes (margin, Broker CFD) with their
         costs; the bot alerts when to open and close. Automatic margin shorts exist only as an experimental switch.
Execution: non-urgent trades rest as a limit at the best price, re-priced every 15 minutes; after 4 hours a marketable limit
(automatic mode) or keep chasing (limit-only mode). Urgent exits (swing stop, liquidation) use a marketable limit at once.
Guards: halt on balance mismatch, unknown orders or a manual stop; pause on API failure, price mismatch or the daily order cap;
stop new entries (exits allowed) when the account falls below the expectation floor (guard_curve.json).
Modes: off, shadow (paper fills on live CEX.IO prices, no orders), live (real orders). Live needs keys, a passed connection
test and a typed confirmation."""
import re, json, os, time, math, threading, traceback, random, csv, calendar, copy
import cexapi as CX
import harvest as HV
import execution as EXE


def _consent(kind, given):
    """V0.03: approvals without typing (consent.py): a click, or a one-time ticket for a critical action; the old phrase still works"""
    try:
        import consent as CNSN; return CNSN.ok(kind, given)
    except Exception: return False


def _consent_err(kind):
    try:
        import consent as CNSN; return CNSN.err(kind)
    except Exception: return 'צריך אישור'

PAIR = 'BTC-USD'
CONFIRM = 'אני מאשר מסחר בכסף אמיתי'
DEF = dict(mode='off', account_id='', limit_only=False, poll_sec=10, chase_minutes=15, chase_max_hours=4, max_orders_per_day=30,
           divergence_alert_pct=3., reconcile_tolerance_pct=1., price_check_pct=2., shadow_usd=100., swing_discount=.01, swing_entry_hours=24,
           sleeves=dict(core=True, bid=True, swing=True, lab=True), short=dict(broker_rollover_day_pct=.06, margin_rollover_day_pct=.12, margin_live=False), adopt_external=True,
           # 7.8: risk and the router
           risk_dial=1., max_equity_usd=0., max_order_usd=0., reprice_minutes=None, event_guard=dict(on=False, before_min=30, after_min=30),
           use_post_only=True, use_exchange_stop=True, stop_arm_pct=1.5, lab_trial_share=.10, lab_rules=[],
           exec_split=False,   # 9.9: a core order above 25% of the book within 0.1% is cut to that size (the next cycle sends the rest); off by default
           # 9.9.2 (audit, stage 0): safety fixes, each one can be turned off here to get the 9.9.1 behaviour back
           safety=dict(cancel_verify=True,        # a cancel is retried until the exchange shows the order final; a repeated halt sends the cancels again
                       lost_watch=True,           # an order 'lost' from view gets a cancel by its id and is looked for again for 24 hours
                       plan_max_age_s=900,        # no new non-urgent order when the engine's plan is older than this (0 = off)
                       px_max_age_s=120,          # no new non-urgent order when the live Bitstamp reference price is older than this (0 = off)
                       resume_needs_kind=True,    # 'resume' without a kind lifts only manual/expect halts; balance/unknown need their phrase
                       swing_needs_confirm=True,  # the swing sleeve enters only after its own phrase (exits always run)
                       swing_max_share=.10,       # and with at most this share of the account
                       lab_share_cap=.20,         # the sum of all lab rules' trial shares is at most this share of the account
                       lab_needs_confirm=True,    # adding a lab rule to real money needs its phrase
                       keep_pending_on_pause=True,  # a core trade blocked by a pause is tried again when the pause ends (9.9.1 dropped it for the day)
                       tp_residual=True,          # a swing target order cut by max_order_usd gets another target order for the rest
                       keep_external=True,        # halts and mode changes do not cancel orders you placed on the website
                       # 9.9.3 (audit stages 0b/1, batch C1): correctness fixes, on by default; each one off brings 9.9.2 back
                       mode_halt_pending=True,    # a mode change refused because a cancel is not confirmed stops trading at once and completes by itself once the exchange confirms
                       lost_cancel_backoff=True,  # a 'lost' order gets its cancel at most once a minute, then less often (1, 2, 4 ... 60 minutes); 'all cancelled' only when no lost order is unresolved
                       halt_flag_by_kind=True,    # the early stop flag is cleared only by the halt of the same kind (a step's own 'expect' halt no longer clears a pressed stop)
                       bid_window_pause_retry=True,  # a range-buy window that opens during a short pause is tried again when the pause ends (9.9.2 skipped the day)
                       hv_partial_reconcile=True,  # a partly filled harvest order counts in the balance check, so a partial fill never halts the account
                       hv_merge_small=True,       # a harvest lot below the exchange minimum moves to the core (it can never be sold alone)
                       hv_budget_fix=True,        # raising the harvest budget counts its unspent cash once; a cut cannot go below what rests on the book
                       liq_harvest=True,          # the emergency sale closes the harvest lots and turns the harvest off, and sells BTC whose hold was released late
                       hv_autofix_confirm=True,   # the 8.2.1 core-books fix needs the same mismatch on two balance reads and a core that holds BTC; its message at most once a day
                       hv_cash_cap=True,          # the harvest's cash claim is never more than the dollars on the exchange; refused harvest buys back off 10 minutes
                       flow_known_fills=True,     # deposit/withdrawal detection subtracts the bot's own fills at their fill prices and needs two balance reads
                       fresh_start_flows=True,    # a fresh live start begins with no flows (the old ones are kept as flows_prev)
                       late_fee=True,             # a fee the exchange reports a poll after the fill is still booked (lot cost, journal, costs)
                       hv_partial_closed=True,    # a harvest lot sold in parts keeps every part in its closed record
                       flows_in_guards=True,      # the expectation floor and the twin divergence measure returns without deposits and withdrawals
                       swing_real=False,          # the swing sleeve trades real money only with this True AND its phrase; otherwise live entries are tracked on paper
                       lookup_window=True,        # an order looked up in the archive: from its exchange create time, or 7 days before it was first seen when adopted
                       fee_pair_known=True,       # with one declared fee rate (no maker/taker pair from the exchange) a live fill is not labelled maker or taker
                       unique_cid=True,           # a new order or chase id is drawn again while it equals one already held (9.9.2: two orders in one millisecond could share an id 1 time in 90)
                       # 9.9.3 batch C5 (audit v2 stages 5.1/5.2, adaptive C): the engine's new plan fields, read defensively
                       risk_gate=True,            # plan['risk'] (the Risk Authority): an entry block and a smaller size for new buys; never more, never a sale
                       net_orders=True,           # V0.03: two sleeves crossing the book in opposite directions in one cycle: the later one is held
                       alloc_gate=True,           # plan['alloc'] sleeve caps, applied only when the engine marks them enforced (allocator.enforce, default off)
                       state_exec=True,           # plan['state'] execution settings, applied only when the engine marks them enforced (state.enforce, default off)
                       # 9.9.3 batch C7 (review of 9.9.3): fixes of the 9.9.3 safety layer itself, on by default; each one off = 9.9.3 before C7
                       dq_clock_entry_only=True,  # a plan blocked only because the PC clock is off stops new entries (buys), not sales and exits; stale candles still pause everything
                       exit_keep_stops=True,      # the orderly exit (Ctrl+C, upgrade, restore) leaves the bot's Stop Limit orders on the exchange (they protect while the bot is off)
                       exit_keep_tp=True,         # ... and the resting take-profit sells of the harvest, swing and range sleeves
                       exit_hold_s=120,           # from the orderly exit's cancels on, no new order (but the emergency sale) for this many seconds, until the process ends
                       halt_cancel_max_gap_s=30,  # under a blocking halt a visible order whose cancel keeps failing is retried at least this often (lost orders keep their backoff)
                       cancel_notsent_nofail=True,  # a cancel the local rate budget did not send is not counted as a failed cancel
                       # 9.9.5: a second copy of the bot on the same exchange account (another folder or PC with the same keys)
                       twin_guard=True,           # an unknown order with the bot's prefix sent after this copy started is left alone, and this copy stops
                       twin_slack_s=120,          # ... counted only when sent more than this many seconds after this copy started (clock differences)
                       div_rebase=True,           # the gap to the paper twin leaves out the twin's jump when the on-chain data changed on purpose
                       # 9.9.24: the gate ledger, the error loop and the confidence stamp. Each one off = 9.9.23
                       gate_codes=True,           # every skip, pause and size cut is also written with its gate code to blocks/YYYY-MM.jsonl (a record: it changes no order)
                       lessons_gate=True,         # plan['lessons'] (lessons.py): an entry block or a smaller size for new buys, never more and never a sale; empty until a lesson is in force
                       stamp_orders=True,         # plan['stamp'] (stamp.py): the confidence stamp is kept with each order's record (a record: it changes no order)
                       meas_paper=True,           # measured targets (measure.py) run beside the fixed ones on paper; real money takes them only after a lesson the user promoted
                       # 9.9.24 (the real account, 8-9.12): the harvest's buys were sent and cancelled every ~80 seconds. Each one off = 9.9.23
                       hv_n_sticky=True,          # the harvest's number of lots changes only when the price leaves a 0.5% band (near the boundary it flipped 3<->4 lots, so the size changed by a third)
                       hv_cap_keep=True,          # a resting harvest buy is not cancelled for a re-price that the daily order cap would not let it send again
                       # V0.02. Each one off = V0.01
                       fee_measured=True,         # the fee is what the balance shows was taken: each fill checked against the next balance read; maker and taker apart
                       fee_min_fills=2,           # verified fills needed before a measured maker (or taker) rate replaces the declared one
                       post_only_rest=True,       # resting orders (harvest, range buy, swing) go post-only once the order-type test showed the exchange takes the flag
                       churn_alert=True,          # a warning when a sleeve cancels 6 or more orders in an hour with no fill (8-11.12: the harvest did 39 a day)
                       cancel_log=True,           # every cancel of the bot with its reason in <account>/cancels.csv
                       alloc_warn=True),          # setting a harvest budget that leaves the core below what it needs to trade answers with a warning
           # 9.9.3: strategy-rule hooks, all off; values are decided by the pre-registered tests (PREREG_rules_v993.md)
           rules=dict(bid_no_buy_core0=False,     # A1: no new range buy on a day whose confirmed V7 core target is 0
                      bid_cap_share=0.,           # A2: the range buy is at most this share of the account value (0 = off)
                      surprise_bid_scale=1.))     # D1: for 24 hours after plan['surprise'] (a 4-hour move below R53's 5% level) new range buys are this size (1 = off)
BREAKEVEN = {'broker': .12, 'margin': .10}   # % per day at which the V7 short stops adding money (round 7, 2022+)
HALT_BLOCK = ('manual', 'balance', 'unknown', 'twin')    # stop everything (9.9.5: 'twin' = another copy of the bot trades this account)
HALT_ENTRY = ('expect',)                          # no new entries, exits allowed
ENTRY_HALT_S = 1800                               # V0.06: an entry-only block (mode 'entry') ends 30 minutes after its cause was last seen
RB_LOOPS = ('executor',)                          # V0.11 S2A (M3, D9.2): the supervised loops the restart budget counts for an account: its own run()
# 9.9.15 (the user's decision, 2026-12-02): nothing the bot finds by itself stops trading. A halt the bot would raise by itself (books
# and exchange disagree, an order it did not send, another copy on the account, the expectation floor) is a WARNING the user can
# dismiss; every pause and every entry block can be overridden from the page. 'stop' (live.auto_halt or BOT_HALT_MODE) = 9.9.14.
HALT_AUTO = ('balance', 'unknown', 'twin', 'expect')
WARN_HE = dict(balance='היתרה בבורסה לא תואמת לספרי הבוט', unknown='פקודות פתוחות שהבוט לא שלח', twin='עותק נוסף של הבוט על אותו חשבון', expect='השווי מתחת לרצפת הציפייה')
WARN_RISK = dict(balance='הבוט ממשיך לסחור לפי ספרים שאולי לא נכונים: הוא עלול לקנות או למכור כמות שגויה.', unknown='הפקודות האלה נשארות בבורסה ויכולות להתמלא; הבוט לא מנהל אותן.',
                 twin='אם באמת רץ עותק שני, שניהם סוחרים על אותו כסף ועלולים לשלוח פקודות כפולות.', expect='הבוט ממשיך לפתוח כניסות חדשות למרות שהמציאות גרועה ממה שהמודל ציפה.')
OVERRIDES = dict(pause_api='הבורסה לא עונה', pause_feed='אין מחיר חי', pause_plan='התוכנית מהמנוע ישנה', pause_dq='איכות הנתונים', pause_price='מחיר CEX.IO רחוק מ-Bitstamp', pause_daycap='תקרת הפקודות היומית',
                 risk='רשות הסיכון חוסמת כניסות', dq_entry='שעון המחשב לא מדויק', sync='מצב הפקודות בבורסה לא אושר', hv_stop='תקרת ההפסד של קציר הטווח', lessons='לקח ממעגל הטעויות חוסם כניסות',
                 pause_guards='בדיקות הבטיחות של הצעד נכשלו')      # V0.11 (S0-16, safety.guards_failclosed)
SLEEVE_HE = {'core': 'ליבה', 'bid': 'קניית טווח', 'swing': 'תנודה קצרה', 'test': 'בדיקה', 'liq': 'מכירת חירום', 'manual': 'ידני', 'lab': 'כלל מהמעבדה', 'harvest': 'קציר טווח', 'stale': 'פקודה ישנה של הבוט'}
HV_CONFIRM = 'אני מאשר קציר טווח בכסף אמיתי'
# V0.10: the reason codes of set_harvest / hv_real_why refusals (the answer's 'code'), so a caller decides by the code and not by matching the
# Hebrew text. HV_CLEARS: the reasons that can clear by themselves within minutes (the dollars are still in the core's chase or BTC, the
# exchange minimum moved with the price); the 24-hour governance tries a due request again while one of them holds (governance.retry_min).
HV_CODES = ('bad_mode', 'not_live', 'need_confirm', 'no_budget', 'bad_budget', 'no_room', 'no_free', 'cut_max', 'below_min', 'bad_value')     # V0.11: + bad_value (live.safety.hv_bad_value)
HV_CLEARS = frozenset(('no_room', 'no_free', 'below_min'))
EXP_CAP = 'תקרת ההפסד'          # why an experiment ended by itself (st['experiment']['stopped'])
EXP_CONFIRM = 'אני מאשר ניסוי בכסף קטן'                                  # 9.9: the small-money experiment (factory.py), its own phrase
SWING_CONFIRM = 'אני מאשר תנודה קצרה בכסף אמיתי'                         # 9.9.2: the swing sleeve's own phrase
LAB_CONFIRM = 'אני מאשר כללי מעבדה בכסף אמיתי'                             # 9.9.2: adding a lab rule to real money
RESUME_CONFIRM = 'אני בדקתי את היתרה ומאשר להמשיך'                          # 9.9.2: lifting a balance or unknown-order halt
HALT_HARD = ('balance', 'unknown', 'twin')
DIV_RAW_MAX_S = 900                                                       # 9.9.5 (div_rebase): the gap the jump is measured against is at most this old
TWIN_CONFIRM = 'סגרתי את העותק השני של הבוט'                                 # 9.9.5: lifting a 'twin' halt (another copy traded this account)
HV_DEF = dict(mode='off', budget=0., max_loss_pct=50., confirmed=False, shadow=None, real=None, buy=None, stop_buys=None, events=[], since=None, shadow_budget=100.)


def _f(x, d=None):
    try: return float(x)
    except Exception: return d


def _num(x):
    """a finite number, else None: NaN, infinity, a boolean and text that is no number are not one"""
    if isinstance(x, bool): return None
    try: v = float(x)
    except (TypeError, ValueError, OverflowError): return None
    return v if math.isfinite(v) else None


def floor_to(x, step): return math.floor(x / step + 1e-9) * step if step > 0 else x
def ceil_to(x, step): return math.ceil(x / step - 1e-9) * step if step > 0 else x


class Limits:
    def __init__(self, info=None, learned=None):
        i = info or {}; l = learned or {}
        # 9.9.23: a minimum the exchange itself named when it refused an order counts above the one it publishes (real account, 4.12: published 0.0002 BTC, enforced 0.00023)
        self.base_min = max(_f(i.get('baseMin'), .0001), _f(l.get('baseMin'), 0.)); self.quote_min = max(_f(i.get('quoteMin'), 10.), _f(l.get('quoteMin'), 0.)); self.lot = _f(i.get('baseLotSize'), 1e-8) or 1e-8
        pp = int(_f(i.get('pricePrecision'), 1)); self.tick = 10 ** (-pp); self.pp = pp; self.bp = int(_f(i.get('basePrecision'), 8))
        self.raw = {k: i.get(k) for k in ('baseMin', 'quoteMin', 'baseLotSize', 'pricePrecision', 'basePrecision')}
        if l.get('baseMin') or l.get('quoteMin'): self.raw['learned'] = {k: l.get(k) for k in ('baseMin', 'quoteMin') if l.get(k)}

    def qty(self, q): return round(floor_to(max(q, 0.), self.lot), self.bp)
    def px_buy(self, p): return round(floor_to(p, self.tick), self.pp)
    def px_sell(self, p): return round(ceil_to(p, self.tick), self.pp)
    def ok(self, q, p): return q >= self.base_min - 1e-12 and q * p >= self.quote_min - 1e-9
    def min_usd(self, p): return max(self.quote_min, self.base_min * p)


# ---------------------------------------------------------------- venues
def _put_back(d, was):
    """V0.11 stage 2 (S2C, event_order): dict d becomes equal to was, in place: a nested dict that is still there is put back in place too"""
    for k in [k for k in d if k not in was]: del d[k]
    for k, v in was.items():
        x = d.get(k)
        if x is v and k in d: continue
        if isinstance(x, dict) and isinstance(v, dict): _put_back(x, v)
        elif isinstance(x, list) and isinstance(v, list): x[:] = v
        else: d[k] = v


def norm_status(s):
    s = (s or '').upper()
    if s in ('NEW', 'PENDING_NEW', 'PARTIALLY_FILLED', 'PENDING_CANCEL'): return 'open'
    if s == 'FILLED': return 'filled'
    if s in ('CANCELLED', 'CANCELED'): return 'cancelled'
    if s == 'EXPIRED': return 'expired'
    if s == 'REJECTED': return 'rejected'
    return s.lower() or 'unknown'


LIMITS_REFRESH_S = 6 * 3600; LEARNED_KEEP_S = 30 * 86400


class RealVenue:
    kind = 'live'

    def __init__(self, api, account, cached_limits=None, ref_price=None):
        self.api = api; self.account = account; self._lim = None; self.cached = cached_limits; self.ref_price = ref_price or (lambda: None)
        self.learned = {}          # 9.9.23: minimums learned from the exchange's own refusals (kept in the bot's state)
        self.gtd = None            # 7.2: None = not tried yet, True = the exchange takes GTD, False = it refused GTD (orders go as GTC and the bot cancels them at expiry)

    def limits(self):
        stale = self._lim is not None and time.time() - getattr(self, '_lim_t', 0.) > LIMITS_REFRESH_S         # 9.9.23: read again every 6 hours (it was read once per run)
        if self._lim is None or stale or (getattr(self, '_lim_fallback', False) and time.time() - self._lim_t > 600):
            for k in [k for k, v in list(self.learned.items()) if k.endswith('_t') and time.time() - float(v or 0) > LEARNED_KEEP_S]: self.learned.pop(k, None); self.learned.pop(k[:-2], None)
            try: self._lim = Limits(self.api.pairs().get(PAIR), self.learned); self._lim_fallback = False; self._lim_t = time.time()
            except Exception:
                # 7.1: the pair's limits change rarely; use the last ones read, else CEX.IO's documented BTC-USD values, and read again in 10 minutes
                if self._lim is None or not stale: self._lim = Limits(self.cached, self.learned) if self.cached else Limits(None, self.learned); self._lim_fallback = True
                self._lim_t = time.time() if self._lim_fallback else self._lim_t + 600
        return self._lim

    def learn_min(self, note):
        """9.9.23: the exchange refused an order and named its minimum. Returns (field, old, new) when that minimum is above the one in use."""
        m = re.search(r'minOrderAmountCcy([12])\s+check failed.*?less than\s+minOrderAmountCcy\1\s+([0-9.]+)', str(note or ''))
        if not m: return None
        k = 'baseMin' if m.group(1) == '1' else 'quoteMin'; new = _f(m.group(2), 0.); lim = self.limits(); old = lim.base_min if k == 'baseMin' else lim.quote_min
        if not (new > old * (1 + 1e-9)) or new > old * 20: return None                # not higher, or not believable
        self.learned[k] = new; self.learned[k + '_t'] = time.time(); self._lim = None; return k, old, new

    fee_known = None           # 9.9.3: True when the exchange gave a separate maker and taker rate, False when it gave one rate only
    lookup_fix = False         # 9.9.3: set by LiveBot (safety.lookup_window); off = the 9.9.2 archive window

    def fee(self):
        """(maker, taker). 9.9.3: the account's fee answer is read once; if it carries a maker and a taker rate both are used. With one
        rate (all that is known of CEX.IO's get_my_current_fee: tradingFee.<pair>.percent) both are that rate and fee_known is False,
        so a fill is not called maker or taker by its fee (9.9.2 compared every fill with the same rate and called them all maker)."""
        x = None
        if hasattr(self.api, 'prv'): x = ((((self.api.prv('get_my_current_fee', {'pairs': [PAIR]}) or {}).get('tradingFee') or {}).get(PAIR)) or {})
        if isinstance(x, dict):
            pick = lambda *ks: next((_f(x.get(k_)) for k_ in ks if _f(x.get(k_)) is not None), None)
            mk, tk = pick('makerPercent', 'maker', 'makerFee', 'percentMaker'), pick('takerPercent', 'taker', 'takerFee', 'percentTaker')
            if mk is not None and tk is not None: self.fee_known = True; return (mk / 100., tk / 100.)
            p_ = pick('percent')
            if p_ is not None: self.fee_known = False; return (p_ / 100., p_ / 100.)
        p = self.api.fee(PAIR); self.fee_known = False if p is not None else None
        return (p, p) if p is not None else (.0025, .0025)

    def quote(self):
        # 7.1: ticker through the key's own budget, then the order book; never invented
        err = None
        try:
            t = self.api.ticker(PAIR); b, a, l = _f(t.get('bestBid')), _f(t.get('bestAsk')), _f(t.get('last') or t.get('lastTradePrice'))
            if b and a: return dict(bid=b, ask=a, last=l or (a + b) / 2, mid=(a + b) / 2, t=time.time(), src='ticker')
        except CX.CexError as e:
            err = e
            if e.http == 401: raise
        try:
            k = self.api.book(PAIR); bb = k.get('bids') or []; aa = k.get('asks') or []
            if bb and aa:
                b, a = _f(bb[0][0]), _f(aa[0][0]); return dict(bid=b, ask=a, last=(a + b) / 2, mid=(a + b) / 2, t=time.time(), src='book')
        except CX.CexError as e: err = e
        raise err or CX.CexError('no price from CEX.IO', retry=True)

    def balances(self):
        d = self.api.balances(self.account); out = {}
        for c in ('USD', 'BTC'):
            x = d.get(c) or {}; out[c] = dict(total=_f(x.get('balance'), 0.), hold=_f(x.get('balanceOnHold'), 0.))
        return out

    @staticmethod
    def _o(x):
        return dict(cid=x.get('clientOrderId'), oid=x.get('orderId'), side=(x.get('side') or '').lower(), type=x.get('orderType'), status=norm_status(x.get('status')), raw_status=x.get('status'), qty=_f(x.get('requestedAmountCcy1') or x.get('amountCcy1')),
                    filled=_f(x.get('executedAmountCcy1'), 0.) or 0., quote=_f(x.get('executedAmountCcy2'), 0.) or 0., avg=_f(x.get('averagePrice')), fee=_f(x.get('feeAmount'), 0.) or 0.,
                    fee_ccy=x.get('feeCurrency'), price=_f(x.get('price')), reject=x.get('rejectReason') or x.get('orderRejectReason'), expire=CX.parse_expire(x.get('expireTime')),
                    created=RealVenue._created(x),
                    fee_raw={k: x.get(k) for k in x if 'fee' in str(k).lower() or 'commission' in str(k).lower()} or None)      # V0.06: every fee field as the exchange sent it (a promo fee balance shows here)

    @staticmethod
    def _created(x):
        """9.9.3: the exchange's own create time of an order (seconds, the exchange's clock), when the answer has one."""
        for k_ in ('serverCreateTimestamp', 'clientCreateTimestamp', 'createdAt'):
            v = _f(x.get(k_))
            if v: return v / 1000. if v > 1e11 else v
        return None

    def place(self, cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        lim = self.limits(); q = f'{qty:.{lim.bp}f}'; p = None if price is None else f'{price:.{lim.pp}f}'
        fb = False
        if extra and 'stopPrice' in extra: extra = dict(extra, stopPrice=f"{float(extra['stopPrice']):.{lim.pp}f}")
        if tif == 'GTD' and self.gtd is False: tif, fb = 'GTC', True
        try:
            d = self.api.new_order(self.account, cid, side.upper(), otype, amount_base=q, price=p, tif=tif, expire_ms=expire_ms if tif == 'GTD' else None, comment='btc-bot-live', pair=PAIR, extra=extra)
            if tif == 'GTD': self.gtd = True
        except CX.CexError as e:
            if tif != 'GTD' or not e.expire_rejected: raise
            # 7.2: the exchange refused the expiry in both forms; the order goes as GTC and the bot cancels it itself at the expiry time
            self.gtd = False; fb = True
            d = self.api.new_order(self.account, cid, side.upper(), otype, amount_base=q, price=p, tif='GTC', expire_ms=None, comment='btc-bot-live', pair=PAIR, extra=extra)
        o = self._o(d); o['gtd_fallback'] = fb; return o

    def place_raw(self, cid, side, otype, amount_base, price, tif, extra=None):
        """V0.11 stage 2 (S2A, M2): the order-type probe's and the execution check's own request, byte for byte the api.new_order call they made
        directly until stage 1 (their formatted amount and price, no comment, the raw answer back). Reached only through LiveBot._send."""
        return self.api.new_order(self.account, cid, side, otype, amount_base=amount_base, price=price, tif=tif, extra=extra)

    def cancel(self, cid): self.api.cancel(cid)

    def open_orders(self): return [self._o(x) for x in (self.api.orders(self.account, archived=False, pair=PAIR) or [])]

    def all_open_orders(self):
        """8.0: every open order of the sub-account on every pair. 7.x asked only for BTC-USD, so an order on another pair (XRP-USD, say)
        that holds dollars was invisible, and the held money looked unexplained."""
        out = []
        for x in (self.api.orders(self.account, archived=False) or []):
            o = self._o(x); o['pair'] = x.get('pair') or (f"{x.get('currency1')}-{x.get('currency2')}" if x.get('currency1') else PAIR); out.append(o)
        return out

    def order(self, cid, since=None, created=None):
        # by clientOrderId first; if the exchange returns only open orders for that query, look in the archive of finished orders
        r = [x for x in (self.api.orders(self.account, client_id=cid) or []) if x.get('clientOrderId') == cid]
        if not r:
            if self.lookup_fix:
                # 9.9.3 (K11): the archive filter runs on the exchange's clock, so the PC time is moved by the measured offset, and the window
                # starts no later than the exchange's own create time of the order (an order never falls out of its own lookup)
                off = float(getattr(self.api, 'offset', 0.) or 0.)
                st_ = (since if since else time.time() - 7 * 86400) + off
                if created: st_ = min(st_, float(created))
                since_ms = int((st_ - 120) * 1000)
            else: since_ms = int(((since or time.time() - 7 * 86400) - 120) * 1000)
            r = [x for x in (self.api.orders(self.account, archived=True, pair=PAIR, since_ms=since_ms) or []) if x.get('clientOrderId') == cid]
        return self._o(r[0]) if r else None

    def health(self): return dict(calls=self.api.calls, fails=self.api.fails, consecutive_fails=self.api.consecutive_fails, last_error=self.api.last_error, budget_used=self.api.prv_bucket.last_minute(), secret_mode=self.api.secret_mode,
                                  gtd=self.gtd, expire_format=getattr(self.api, 'expire_mode', None))


class SimVenue:
    """Paper venue: live CEX.IO quotes (or a scripted path in tests), the account's fees, the pair's limits.
    Market and marketable orders fill at the touch; a resting limit fills once the price trades 0.02% through it."""
    kind = 'shadow'

    def __init__(self, quote_fn, limits, fm=.0025, ft=.0025, state=None, clock=time.time):
        self.qf = quote_fn; self.lim = limits; self.fm = fm; self.ft = ft; self.clock = clock
        s = state or {}; self.bal = s.get('bal') or {'USD': 100., 'BTC': 0.}; self.ords = s.get('ords') or {}; self.lo = None; self.hi = None
        self.fail_next = 0; self.calls = 0; self.fails = 0; self.consecutive_fails = 0; self.last_error = None

    def dump(self): return dict(bal=self.bal, ords={k: v for k, v in self.ords.items() if v['status'] == 'open' or self.clock() - v.get('t', 0) < 7 * 86400})
    def limits(self): return self.lim
    def fee(self): return (self.fm, self.ft)

    def _call(self):
        self.calls += 1
        if self.fail_next > 0:
            self.fail_next -= 1; self.fails += 1; self.consecutive_fails += 1; self.last_error = 'simulated failure'; raise CX.CexError('simulated failure', retry=True)
        self.consecutive_fails = 0

    def quote(self):
        self._call(); q = dict(self.qf()); q.setdefault('mid', (q['bid'] + q['ask']) / 2); q.setdefault('last', q['mid']); q.setdefault('t', self.clock())
        lo = min(q.get('low', q['last']), q['bid']); hi = max(q.get('high', q['last']), q['ask'])
        self.lo = lo if self.lo is None else min(self.lo, lo); self.hi = hi if self.hi is None else max(self.hi, hi); self._match(q); return q

    def _holds(self):
        hu = sum(o['qty'] * o['price'] * (1 + self.fm) - o['quote_spent'] for o in self.ords.values() if o['status'] == 'open' and o['side'] == 'buy')
        hb = sum(o['qty'] - o['filled'] for o in self.ords.values() if o['status'] == 'open' and o['side'] == 'sell'); return max(hu, 0.), max(hb, 0.)

    def balances(self):
        self._call(); hu, hb = self._holds()
        return {'USD': dict(total=self.bal['USD'], hold=hu), 'BTC': dict(total=self.bal['BTC'], hold=hb)}

    def _fill(self, o, qty, px, fee):
        if qty <= 0: return
        if o['side'] == 'buy': self.bal['USD'] -= qty * px * (1 + fee); self.bal['BTC'] += qty; o['quote_spent'] += qty * px * (1 + fee)
        else: self.bal['BTC'] -= qty; self.bal['USD'] += qty * px * (1 - fee)
        o['quote'] += qty * px; o['fee'] += qty * px * fee; o['avg'] = o['quote'] / (o['filled'] + qty); o['filled'] += qty
        if o['filled'] >= o['qty'] - 1e-12: o['status'] = 'filled'

    def place(self, cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        self._call(); side = side.lower(); q = self.qf(); now = self.clock(); extra = extra or {}
        if cid in self.ords: return dict(self.ords[cid])
        o = dict(cid=cid, side=side, type=otype, qty=qty, price=price, tif=tif, expire=expire_ms, status='open', filled=0., quote=0., avg=None, fee=0., quote_spent=0., t=now, reject=None,
                 stop=float(extra['stopPrice']) if extra.get('stopPrice') else None, armed=False)
        if extra.get('postOnly') and otype == 'Limit' and ((side == 'buy' and price >= q['ask']) or (side == 'sell' and price <= q['bid'])):
            o.update(status='rejected', reject='post-only order would take liquidity'); self.ords[cid] = o; return dict(o)
        ref = price if price is not None else (q['ask'] if side == 'buy' else q['bid'])
        hu, hb = self._holds()
        if side == 'buy' and qty * ref * (1 + max(self.fm, self.ft)) > self.bal['USD'] - hu + 1e-9: o.update(status='rejected', reject='Insufficient funds')
        if side == 'sell' and qty > self.bal['BTC'] - hb + 1e-12: o.update(status='rejected', reject='Insufficient funds')
        if not self.lim.ok(qty, ref): o.update(status='rejected', reject='below minimum order')
        self.ords[cid] = o
        if o['status'] == 'open' and o['stop']: return dict(o)              # a stop-limit waits for its trigger
        if o['status'] == 'open':
            cross = otype == 'Market' or (side == 'buy' and price >= q['ask']) or (side == 'sell' and price <= q['bid'])
            if cross:
                px = q['ask'] if side == 'buy' else q['bid']
                if otype != 'Market' and ((side == 'buy' and px > price) or (side == 'sell' and px < price)): px = price
                self._fill(o, o['qty'], px, self.ft)
                if o['status'] == 'open': o['status'] = 'cancelled'
            elif tif == 'IOC': o['status'] = 'cancelled'
        return dict(o)

    def cancel(self, cid):
        self._call(); o = self.ords.get(cid)
        if o and o['status'] == 'open': o['status'] = 'cancelled'

    def _match(self, q):
        now = self.clock()
        for o in self.ords.values():
            if o['status'] != 'open': continue
            if o.get('expire') and now * 1000 >= o['expire']: o['status'] = 'expired'; continue
            if o.get('stop') and not o.get('armed'):
                if (o['side'] == 'sell' and self.lo is not None and self.lo <= o['stop']) or (o['side'] == 'buy' and self.hi is not None and self.hi >= o['stop']): o['armed'] = True
                else: continue
                if (o['side'] == 'sell' and q['bid'] >= o['price']) or (o['side'] == 'buy' and q['ask'] <= o['price']):      # triggered: a limit that crosses now fills at the touch (taker)
                    self._fill(o, o['qty'] - o['filled'], q['bid'] if o['side'] == 'sell' else q['ask'], self.ft); continue
            if o['side'] == 'buy' and self.lo is not None and self.lo <= o['price'] * (1 - .0002): self._fill(o, o['qty'] - o['filled'], o['price'], self.fm)
            elif o['side'] == 'sell' and self.hi is not None and self.hi >= o['price'] * (1 + .0002): self._fill(o, o['qty'] - o['filled'], o['price'], self.fm)
        self.lo = q['bid']; self.hi = q['ask']

    def open_orders(self): self._call(); return [dict(o) for o in self.ords.values() if o['status'] == 'open']

    def order(self, cid, since=None, created=None):
        self._call(); o = self.ords.get(cid); return dict(o) if o else None

    def health(self): return dict(calls=self.calls, fails=self.fails, consecutive_fails=self.consecutive_fails, last_error=self.last_error, budget_used=None, secret_mode=None)


def _utc_min(t):          # a time in words, UTC to the minute; None stays None
    return None if t is None else time.strftime('%Y-%m-%d %H:%M', time.gmtime(float(t)))


def _utc_day(t): return None if t is None else time.strftime('%Y-%m-%d', time.gmtime(float(t)))


# ---------------------------------------------------------------- guard curve
def load_curve(path):
    try:
        g = json.load(open(path, encoding='utf-8')); return g
    except Exception: return None


def floor_at(curve, days):
    if not curve or days <= 0: return None
    xs = [c[0] for c in curve]; ys = [c[1] for c in curve]
    if days <= xs[0]: return ys[0]
    if days >= xs[-1]: return ys[-1]
    for i in range(1, len(xs)):
        if days <= xs[i]: w = (days - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[i - 1] + w * (ys[i] - ys[i - 1])
    return ys[-1]


# ---------------------------------------------------------------- the executor
def _median(x):
    x = sorted(x); n = len(x)
    return None if not n else (x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2)


FEE_TOL = .0005                     # V0.02: a window's balance agrees with the booked fills when it is off by at most 0.05% of their value (a 0.25% fee is 5x that)


def fee_measured(st, min_n=2):
    """V0.02: the fee as the account's balance showed it, maker and taker apart. A fill counts when its fee was checked against the
    balance (fee_verified: the dollars and bitcoin moved by exactly the booked amounts, or the missing part was booked as the fee) or
    when the exchange itself reported a fee above 0. Maker = an order that rested in the book when it was sent; taker = one that crossed.
    With fewer than min_n such fills of a kind, that kind keeps the declared rate (named as such)."""
    st = st or {}; dec = st.get('fees') or [.0025, .0025]; mk, tk = [], []
    for c in (st.get('costs') or [])[-200:]:
        if c.get('mode') != 'live' or c.get('fee_rate') is None: continue
        if not (c.get('fee_verified') or float(c.get('fee') or 0.) > 0): continue
        if c.get('rest') is True: mk.append(float(c['fee_rate']))
        elif c.get('rest') is False: tk.append(float(c['fee_rate']))
    ev = st.get('exec_verify') or {}; n_ev = 0
    if (ev.get('balance_check') or {}).get('ok'):
        # V0.08: the deliberate taker fills of the execution check, when their balance check held (a reported 0 is then a measured 0)
        for x in ev.get('steps') or []:
            if x.get('status') == 'filled' and x.get('rate') is not None: tk.append(float(x['rate'])); n_ev += 1
    m_ = _median(mk) if len(mk) >= int(min_n) else None; t_ = _median(tk) if len(tk) >= int(min_n) else None
    return dict(maker=float(dec[0]) if m_ is None else round(m_, 6), taker=float(dec[-1]) if t_ is None else round(t_, 6), n_maker=len(mk), n_taker=len(tk),
                maker_measured=m_ is not None, taker_measured=t_ is not None, declared=[float(dec[0]), float(dec[-1])],
                src_maker=f'נמדד מהיתרה ({len(mk)} מילויים)' if m_ is not None else ('הבורסה (מוצהר)' if st.get('fees') else 'ברירת מחדל 0.25%'),
                src_taker=(f'נמדד מהיתרה ({len(tk)} מילויים' + (f', {n_ev} מאימות הביצוע' if n_ev else '') + ')') if t_ is not None else ('הבורסה (מוצהר)' if st.get('fees') else 'ברירת מחדל 0.25%'), n_taker_verify=n_ev,
                check=st.get('fee_check'))


def fee_model_from(st, measured=False, min_n=2):
    """8.0: the fee the account really pays: the median fee rate of the last live fills (3 or more), else the fee the exchange
    declares, else 0.25%. The paper accounts use this too, so paper and real money pay the same.
    V0.02 (measured=True, safety.fee_measured): the maker rate checked against the balance (fee_measured), the taker rate apart; a fill
    whose fee read 0 and was never checked no longer counts (9.9.4: a 0 can be an unreported fee)."""
    if measured:
        F = fee_measured(st, min_n)
        return dict(rate=F['maker'], declared=F['declared'], observed=F['maker'] if F['maker_measured'] else None, fills=F['n_maker'], maker=F['maker'], taker=F['taker'],
                    taker_measured=F['taker_measured'], n_taker=F['n_taker'], source=F['src_maker'], source_taker=F['src_taker'], check=F['check'])
    st = st or {}; dec = st.get('fees') or [.0025, .0025]
    fr = sorted(c['fee_rate'] for c in (st.get('costs') or [])[-20:] if c.get('mode') == 'live' and c.get('fee_rate') is not None)
    obs = (fr[len(fr) // 2] if len(fr) % 2 else (fr[len(fr) // 2 - 1] + fr[len(fr) // 2]) / 2) if len(fr) >= 3 else None
    rate = obs if obs is not None else float(dec[0])
    return dict(rate=round(rate, 6), declared=[float(dec[0]), float(dec[1])], observed=None if obs is None else round(obs, 6), fills=len(fr),
                source='מילויים אמיתיים' if obs is not None else ('הבורסה' if st.get('fees') else 'ברירת מחדל 0.25%'))


# V0.06: the switches V0.06 added to cfg['safety'] (read with their default inline; listed here for the safety page and the docs)
V006_SAFE = dict(core_v006=(True, 'ליבה נאמנה ל-V7: רצועה, מינימום אפקטיבי, שארית, התראת צוק'), min_buffer=(1.1, 'מכפיל המינימום האפקטיבי של הליבה'),
                 core_band=(.02, 'רצועת הליבה (חלק מהשווי), כמו V7 הקפוא'), core_band_min_usd=(10., 'רצועת הליבה המינימלית בדולרים'),
                 cliff_alert_usd=(60., 'התראה יומית כשהשווי מתחת לזה'), chase_gtd=(True, 'פקודת ליבה ממתינה עם תפוגה בבורסה (GTD)'), chase_gtd_h=(2., 'שעות התפוגה'),
                 fill_piece_px=(True, 'מילוי חלקי: כל חלק במחיר שלו'), fee_daily=(True, 'קריאה יומית של העמלה המוצהרת'), kill_switch=(True, 'מתג עצירה אוטומטי'),
                 kill_orders_h=(12, 'פקודות בשעה שמפעילות את מתג העצירה'), kill_rejects_30m=(5, 'דחיות ב-30 דקות שמפעילות את מתג העצירה'),
                 orders_life=(True, 'יומן מחזור החיים של כל פקודה'), quote_policy=('current', "מדיניות הציטוט: current, או inside_peg (נרשמת בצל)"))
# V0.08: what the 13.12 start of V0.07 showed (it continued a folder idle for 14 days: it cancelled another install's resting sell as 'stale',
# booked fills of 3.12 that another bot had sold long before, and called the opening gap a withdrawal)
V008_SAFE = dict(stale_hold_s=(900, 'פקודה של הבוט שלא בספרים לא מבוטלת ב-15 הדקות הראשונות (אולי היא של עותק אחר)'),
                 old_fill_guard=(True, 'מילוי ישן של פקודה מלפני ההפעלה נרשם רק אם היתרה בבורסה מכילה אותו'), old_fill_h=(24, 'כמה שעות פקודה צריכה להיות ישנה כדי להיבדק כך'),
                 gap_flow=(True, 'פער ביתרה אחרי הפסקה ארוכה נרשם כ"פער פתיחה", לא כהפקדה או משיכה'), gap_flow_h=(12, 'שעות בלי קריאת יתרה שנחשבות הפסקה ארוכה'),
                 perf_restart_auto=(True, 'נקודת התחלה חדשה לביצועים אחרי המשך מתיקייה מסדרה אחרת או מתיקייה שלא פעלה 3 ימים'),
                 perf_restart_archive=(True, 'בנקודת התחלה חדשה: יומן השווי ורשומת התאום מתחילים מחדש (הישנים נשמרים בצד)'),
                 post_only_keep_verdict=(True, 'בדיקת סוגי הפקודות לא מבטלת ממצא של אימות הביצוע (post-only לא נאכף)'),
                 hv_test_gate=(True, 'קציר בכסף אמיתי: אין קניות חדשות כשהמבחן שנקבע מראש לא עובר במחיר של היום (המנות הפתוחות נשארות)'),
                 hv_px_market=(True, 'קציר: רמה מעל המחיר נקנית במחיר השוק, בגודל לפי מחיר השוק'),
                 hv_release=(True, 'הכסף הפנוי של קציר שלא יכול לקנות (מושהה שעה, או המבחן נכשל 24 שעות) חוזר לליבה של V7'),
                 hv_release_h=(24., 'שעות של מבחן נכשל לפני שהכסף חוזר לליבה'), hv_release_paused_h=(1., 'שעות של השהיה לפני שהכסף חוזר לליבה'),
                 cliff_names_harvest=(True, 'התראת הצוק אומרת שזה ההון של הליבה, וכמה שמור לקציר'))
V006_SAFE.update(V008_SAFE)          # the safety page and set_safety list them with V0.06's
# V0.10: while a request to turn the harvest to real money waits, the core frees the dollars it still lacks even under the V7 band (a shortfall
# under max(2% of the value, 10$) was never sold, so the request failed when it came due: "bigger than the free dollars")
V006_SAFE.update(hv_reserve_band=(True, 'בקשה ממתינה לקציר בכסף אמיתי: הליבה מפנה את הדולרים שחסרים לה גם מתחת לרצועה של V7'))
# V0.10: a core buy chase between two orders does not count against the dollars set aside for a waiting harvest request (its next order is
# sized without them), so the request is not refused when it comes due while the chase is between orders (free_usd)
V006_SAFE.update(hv_reserve_chase=(True, 'בקשה ממתינה לקציר בכסף אמיתי: קנייה של הליבה שבין שתי פקודות לא נספרת על חשבון הדולרים השמורים לבקשה'))
# V0.10: the dollars of a waiting request to turn the harvest to real money are set aside while it waits (hv_reserve: the core plans without
# them and sells BTC to free them, the other sleeves do not spend them). Off = V0.09: nothing is set aside (hv_reserve_band and
# hv_reserve_chase then do nothing either)
V006_SAFE.update(hv_reserve=(True, 'בקשה ממתינה לקציר בכסף אמיתי: היתרה שלה שמורה לה עד שהיא נכנסת לתוקף (הליבה לא משתמשת בה). כבוי = V0.09'))
# V0.10: the emergency sale of an account that is off (no venue to sell through) is refused before anything; off = V0.09 (the halt is added,
# then the sale fails)
V006_SAFE.update(liq_off_refuse=(True, 'מכירת חירום בחשבון כבוי נדחית לפני הכול (אין דרך למכור), בלי להוסיף עצירה. כבוי = V0.09'))
# V0.10: a lower risk dial or a lower capital cap sizes the core again at once; off = V0.09 (at the next daily decision)
V006_SAFE.update(risk_down_resize=(True, 'הורדת חוגת הסיכון או תקרת ההון מקטינה את הליבה מיד, לא בהחלטה היומית הבאה. כבוי = V0.09'))
# V0.11 (stage 0, what the V0.10 final verifier left open): hv_reserve_nolock: the engine's minute (gov_tick, in the heartbeat thread) takes
# the account's lock only when the dollars set aside for a harvest request change (V0.10 took every account's lock every minute, also with
# nothing waiting, so a slow step held the heartbeat); hv_bad_value: a max loss, depth or shadow budget that is not a number is refused with
# a sentence (code bad_value), also when a 24-hour request is made (V0.10: a bare 'ValueError', or a request that failed at due after 30
# minutes of retries with its dollars set aside). Off = V0.10.
V006_SAFE.update(hv_reserve_nolock=(True, 'הדקה של המנוע לוקחת את הנעילה של החשבון רק כשהדולרים השמורים לבקשת קציר משתנים. כבוי = V0.10'),
                 hv_bad_value=(True, 'תקרת הפסד, מספר רמות או יתרת צל שאינם מספר נדחים עם משפט (code bad_value), גם בבקשה של 24 שעות. כבוי = V0.10'))
# V0.11 (B0 fix round): hv_refuse_whole: a set_harvest that is refused (any code: bad_budget, no_free, cut_max, no_room, not_live, below_min, ...)
# or raises leaves the harvest as it was before the call; V0.10 had already set the values read before the refusal (the max loss, the depth,
# the paper budget and ladder, the budget, and the real ladder's cash), in memory, saved by the next step. The approval given (confirmed) and
# the events stay. Off = V0.10.
V006_SAFE.update(hv_refuse_whole=(True, 'בקשת קציר שנדחתה (מכל סיבה) לא משנה דבר: ערכים שנקראו לפני הדחייה (תקרת הפסד, רמות, יתרה, מזומן הסולם) חוזרים למה שהיו. כבוי = V0.10'))
# V0.11 (stage 0, batch B1: S0-01, S0-10, S0-17 of the audits). Each one off = V0.10 exactly.
# S0-17: state.json was written every step with no fsync and no older copy, and an unreadable file loaded as an empty account (mode off, no lots,
# no orders, no alert). state_fsync: the file is flushed to the disk before its rename; state_gens: state.json.1/.2 (one every state_gen_s
# seconds) and the loader falls back to them; state_unreadable_halt: when no copy can be read the account starts with a manual stop and a message.
# S0-01: an order was kept only in memory until the end of the step, so a crash after the send forgot it (its fill left BTC the books never knew).
# wal_place: the books are written before each real order is sent (a new buy is refused when they cannot be), and once after a start an order of
# the previous run that no sleeve points to is linked back to it, or cancelled; orphan_recover: a filled order of the bot the books never saw,
# sent just before the previous run stopped, is booked when a fresh balance shows exactly it; verify_books: the execution check's two test
# orders go through the books (their BTC is the core's if the sell-back fails).
# S0-10: an order not found for 120 s was declared lost and its sleeve bought again at once, so a late fill doubled the buy. lost_hold: no new
# buy of that sleeve for lost_hold_h hours while a lost buy is unresolved (sells and exits are never held); a lost order is looked up for
# lost_watch_days days (V0.10: 24 hours), and a late fill of the core makes the core trade back to its target.
V006_SAFE.update(state_fsync=(True, 'קובץ המצב נכתב לדיסק (fsync) לפני ההחלפה, כך שהפסקת חשמל לא משאירה קובץ ריק. כבוי = V0.10'),
                 state_gens=(True, 'שני עותקים קודמים של קובץ המצב (state.json.1/.2), והטעינה נופלת אליהם כשהקובץ לא קריא. כבוי = V0.10'),
                 state_gen_s=(300, 'כל כמה שניות נשמר עותק קודם של קובץ המצב'),
                 state_unreadable_halt=(True, 'כשאף עותק של קובץ המצב לא קריא: החשבון עולה עם עצירה ידנית והודעה, לא כחשבון ריק. כבוי = V0.10'),
                 wal_place=(True, 'הספרים נכתבים לדיסק לפני שליחת כל פקודה אמיתית, ואחרי הפעלה פקודה של הריצה הקודמת מחוברת חזרה למסלול שלה. כבוי = V0.10'),
                 orphan_recover=(True, 'מילוי של פקודת הבוט שלא נרשם לפני שהבוט נעצר נרשם בספרים, רק כשהיתרה בבורסה מראה בדיוק אותו. כבוי = V0.10'),
                 verify_books=(True, 'שתי פקודות הבדיקה של אימות הביצוע נרשמות בספרים (הביטקוין שלהן שייך לליבה). כבוי = V0.10'),
                 lost_hold=(True, 'קנייה שלא נמצאה בבורסה: המסלול לא קונה שוב עד שתתברר (עד lost_hold_h שעות); מכירות ויציאות לא נעצרות. כבוי = V0.10'),
                 lost_hold_h=(2.0, 'כמה שעות מסלול ממתין לקנייה שלא נמצאה לפני שהוא קונה שוב'),
                 lost_watch_days=(7, 'כמה ימים הבוט ממשיך לחפש פקודה שלא נמצאה (V0.10: יום אחד)'))
# V0.11 (B1 fix round). Off = the B1 fix without it; with the B1 switches off too, V0.10 exactly.
# state_gen_hold: after the books were read from an older copy (state.json.1/.2) with real money still on, the exchange's archive is read at the
# first step (B1 waited for the 120 s timer saved in that copy) and no new buy goes out until the backstop for own fills the books never saw
# (orphan_recover) has run, or state_gen_hold_min minutes passed (code state_fallback); sells and exits are never held. A chase read from the
# copy could otherwise send again an order whose replacement had filled after the copy was written (extra exposure until the backstop ran).
# lost_sell_book: a sale is never held while an earlier sale of the same lot is lost (an exit is never blocked), so both may fill; the fill that
# finds its lot already sold (or its sleeve's lot empty) is booked against the core, which then trades back to its target (B1 dropped that fill:
# the books held BTC the exchange no longer had).
V006_SAFE.update(state_gen_hold=(True, 'אחרי שהספרים נקראו מעותק קודם של קובץ המצב והכסף האמיתי נשאר פועל: היסטוריית הפקודות בבורסה נקראת בצעד הראשון, ואין קנייה חדשה עד שנבדקו מילויים שלא בספרים (עד state_gen_hold_min דקות). מכירות ויציאות לא נעצרות. כבוי = בלי ההמתנה'),
                 state_gen_hold_min=(30, 'כמה דקות לכל היותר קניות חדשות ממתינות אחרי טעינה מעותק קודם של קובץ המצב (state_gen_hold)'),
                 lost_sell_book=(True, 'מכירה שנשלחה שוב כי הקודמת לא נמצאה בבורסה, ושתיהן התמלאו: המילוי שלא מוצא את המנה שלו נרשם על הליבה (הספרים תואמים לבורסה) והליבה חוזרת ליעד. כבוי = המילוי לא נרשם, כמו V0.10'))
# V0.11 (stage 0, batch B2: S0-02, S0-07, S0-11 of the audits). Each one off = V0.10 exactly.
# S0-02: four places decided "may a new buy go out" with different halt filters; the harvest read every stored halt (an entry-only block that
# had ended 30 minutes after its cause stopped its buys for good, while the core bought again), ignored the kill switch, and entry-only halts
# were never removed. one_gate: one answer (_entry_gate) for blocked(), the skip messages and the harvest; prune_entry_halts: an entry-only
# block whose cause was not seen for 30 minutes leaves the list; expect_lift (off: stop mode is the user's choice that an automatic halt waits
# for him): a stop-mode expectation-floor halt is lifted after expect_lift_h hours with the value above the warning line.
# S0-07: the daily cap of 30 orders, meant for new exposure, refused V7's de-risking sells and every exit (its pause blocked every sleeve until
# midnight), the harvest's cap of 40 refused take-profit sells, and every re-price of one chase counted as a decision. daycap_sells_free: a sell
# is not refused by the buy cap or its pause (sells have their own cap, daycap_sell_x times the daily cap; 0 = none); the harvest's cap is for
# its buys; daycap_decisions: a chase counts once a day (its re-prices and immediate tries are neither counted nor refused; fix round: a re-send
# after the exchange refused the chase's order counts again, as in V0.10, so refusals stay bounded by the cap).
# S0-11: in warn mode a second bot on the same account was only a warning, so both sized their buys on one balance. twin_entry_always: another
# copy blocks new buys in every mode (sells and exits go on), until 30 minutes after its last NEW order (orders it left resting are no
# evidence), or "המשך מסחר". Fix round: the time rule for orders of the bot's prefix replaces the 9.9.5 'halted' rule in warn mode only (as in
# V0.10, where warn mode stored no halt); in stop mode, an order of the other copy sent after this copy started (or the engine's twins check)
# turns a stored entry-only twin block into the stop-mode halt, as V0.10's stop mode did with the same evidence.
V006_SAFE.update(one_gate=(True, 'שער אחד לקנייה חדשה בכל המסלולים: חסימת קניות שהסתיימה לא חוסמת את הקציר, ומתג העצירה חוסם גם אותו. כבוי = V0.10'),
                 prune_entry_halts=(True, 'חסימת קניות שהסיבה שלה לא נראתה 30 דקות יוצאת מרשימת העצירות, עם הודעה. כבוי = V0.10'),
                 expect_lift=(False, 'במצב stop: עצירת רצפת הציפייה מוסרת אחרי expect_lift_h שעות שהשווי מעל קו האזהרה (כבוי: ממתינה לך, כמו V0.10)'),
                 expect_lift_h=(1.0, 'כמה שעות השווי צריך להיות מעל קו האזהרה כדי שעצירת רצפת הציפייה תוסר (expect_lift)'),
                 daycap_sells_free=(True, 'תקרת הפקודות היומית חלה על קניות: מכירה (גם של V7 ושל יעד הקציר) לא נדחית בגללה. כבוי = V0.10'),
                 daycap_sell_x=(3.0, 'תקרה נפרדת למכירות: פי כמה מתקרת הפקודות היומית (0 = בלי תקרה למכירות)'),
                 daycap_decisions=(True, 'מרדף נספר פעם אחת ביום: תמחור מחדש וניסיון מיידי לא נספרים בתקרה היומית (שליחה מחדש אחרי שהבורסה דחתה נספרת). כבוי = V0.10'),
                 twin_entry_always=(True, 'עותק נוסף של הבוט על החשבון חוסם קניות חדשות בכל מצב, גם במצב אזהרה (מכירות ויציאות ממשיכות); במצב stop עדות חדשה לעותק הופכת את החסימה לעצירה. כבוי = V0.10'))
# V0.11 (stage 0, batch B2 fix round: what an adversarial check of B2 found). Each one off = V0.10 exactly.
# keep_sell_chases: an entry-only block (another copy in warn or entry mode, the kill switch) cancels the bot's buys and keeps its sells; until now
# it also dropped every chase, sells included: the resting sell of V7's de-risking or of an exit was no longer re-priced, and the core (pending) or
# the range-buy exit started a new sell for the same BTC, which the exchange refused (the first sell still held it), again and again. The sell's
# chase now stays. manual_sell_free: a manual sell from the page is refused only by a halt that stops everything, and a manual buy by an
# entry-only block only while it holds (30 minutes after its cause); V0.10 refused both for as long as any such block was stored.
# daycap_sell_rejects: sells may go past the daily cap (daycap_sells_free), but sells the exchange refused stay bounded as in V0.10: once that
# many were refused today (the daily cap; the harvest's own cap for its sells), no more sells but forced ones go out until midnight.
V006_SAFE.update(keep_sell_chases=(True, 'חסימת קניות (עותק נוסף, מתג העצירה) משאירה את המרדף של מכירה (הורדת חשיפה של V7, יציאה) פעיל ומתומחר מחדש, במקום להשאיר את הפקודה יתומה ולשלוח מכירה כפולה שנדחית. כבוי = V0.10'),
                 manual_sell_free=(True, 'מכירה ידנית מהדף נחסמת רק בעצירה מלאה; חסימת קניות חוסמת קנייה ידנית רק בזמן שהיא בתוקף. כבוי = V0.10 (כל עצירה שמורה חוסמת כל פקודה ידנית)'),
                 daycap_sell_rejects=(True, 'מכירות שהבורסה דחתה נשארות מוגבלות כמו ב-V0.10: אחרי שנדחו היום כמספר תקרת הפקודות היומית, לא נשלחות עוד מכירות (חוץ ממכירה כפויה) עד חצות. כבוי = בלי ההגבלה'))
# V0.11 (stage 0, batch B3: S0-03, S0-04, S0-08 of the audits). Each one off = V0.10 exactly.
# S0-03: the two places that start the books again from the exchange (a mode change, the emergency sale) forgot the manual lot: off -> live
# booked the user's kept BTC twice (core = all the BTC, plus the manual lot), and after "sell everything" the manual lot stayed with 0 BTC on the
# exchange; both a balance mismatch for good (in mode entry a buy block). manual_reset: the manual lot comes out of the core's share at a mode
# change (shadow keeps the live one aside and gives it back at the next live start), and after the emergency sale it is what the website's open
# sells still hold.
# S0-04: max_order_usd under the exchange minimum (set_risk took 1$) refused every order, stops and de-risking sells too. cap_min_floor: a sell is
# never cut under one minimum order and a forced sell is not cut at all; set_risk refuses such a cap; the harvest's resting buy is compared with
# the size the cap lets out (V0.10 cancelled and re-sent it every other step under a binding cap).
# S0-08: sleeves sized first and checked against the minimum later, at another price and without the fee. fit_min: the harvest's lot under the
# minimum at its own price is typed hv_no_cash (not exch_min every step) and its resting buy stays; the depth split never cuts under the
# minimum; a sleeve whose size is under the minimum is recorded as dormant (page, one message a day, code sleeve_dormant). bid_window_retry: a
# range buy refused or not sent is tried again in its window (up to 3 tries; V0.10 lost the whole day's window to one refusal).
# B3 fix round (the same switches): set_risk checks only a cap that changes (the page sends the stored one with every save, so a minimum that rose
# refused a lower dial too); a cut sell leaves no rest under one minimum order; a cap under one lot (cut to 0) no longer divides by zero in the
# harvest's resting-buy check; every live start ends the manual lot kept aside in shadow (the switch off too); a dormant record goes when its
# sleeve stops sizing buys (lab rules removed; the harvest off, paused, released; a sleeve off) or the mode changes, with one message a day kept
# apart; the harvest's pause stores its code with fit_min on (hv_release_v2 off too).
V006_SAFE.update(manual_reset=(True, 'החלפת מצב ומכירת חירום מתחילות את הספרים מהבורסה בלי לספור פעמיים את הביטקוין הידני שלך (וב"מכור הכול" לא משאירות אותו). כבוי = V0.10'),
                 cap_min_floor=(True, 'תקרת פקודה אחת (max_order_usd) לא חותכת מכירה מתחת למינימום של הבורסה (ולא משאירה שארית קטנה ממנו) ולא חותכת מכירה מאולצת; תקרה חדשה מתחת למינימום נדחית (תקרה שמורה שלא השתנתה לא חוסמת שמירה). כבוי = V0.10'),
                 fit_min=(True, 'גודל מתחת למינימום של הבורסה נבדק במחיר של הפקודה עם העמלה: קציר בלי מזומן למנה מסומן כך, ומסלול רדום מוצג (הודעה אחת ביום) עד שהוא קונה או מפסיק לנסות. כבוי = V0.10'),
                 bid_window_retry=(True, 'קניית טווח שנדחתה או לא נשלחה מנוסה שוב באותו חלון (עד 3 ניסיונות), במקום לאבד את החלון של היום. כבוי = V0.10'))
# V0.11 (stage 0, batch B4: S0-05, S0-06, S0-09, S0-12 of the audits). Each one off = V0.10 exactly.
# S0-05: the V0.09 release of a harvest that cannot buy moved money by setting the budget (a ladder in profit kept the profit, and every later
# hour "returned" it again and restarted the core's chase), and it fired only on the letters 'R3' in one Hebrew message. hv_release_v2: the
# free cash itself moves to the core (once), the budget never under what the open lots cost (the loss cap keeps its meaning), and it fires on
# the reason's gate code: paused, shadow or off with real lots after hv_release_paused_h hours; any lasting reason after hv_release_h hours (the
# loss cap, no cash for a lot, a lasting halt, the test) but not a full ladder, and a closed D gate or missing volatility only with hv_release_gate.
# S0-06: the free dollars of the other sleeves came from a balance read before this step's orders, counted a partly filled harvest buy's spent
# dollars twice, and counted the cash of a harvest in shadow with real lots as free. one_free_usd: one formula (the exchange's free dollars,
# less the harvest's true free cash, less a waiting request's dollars, less the buys sent since the last balance read, less the chases).
# S0-09: dollars were never reconciled, and any small dollar shortfall in a fill's window was booked as a hidden exchange fee. usd_reconcile:
# the dollars the books cannot explain add up (usd_drift; a warning once a day over max(0.25$, 0.2% of the value), never a block);
# hidden_fee_strict: a hidden fee only when the bitcoin side of the window matches and the fee it implies is plausible (1.25 x the taker rate).
# S0-12: the gap from the paper twin compared the whole account (the harvest's profit and its idle cash included) with V7 on all of it.
# div_core_only: once money outside V7 is seen, the gap uses the growth of V7's own part (the core and the range buy) from its positions.
V006_SAFE.update(hv_release_v2=(True, 'קציר שלא יכול לקנות: המזומן הפנוי עצמו עובר לליבה פעם אחת (גם הרווח), לפי קוד הסיבה ולא לפי המילים R3. כבוי = V0.10'),
                 hv_release_gate=(False, 'גם שער יומי סגור או חוסר בתנודתיות 24 שעות מחזירים את המזומן של הקציר לליבה (כבוי: הם מצב רגיל של סולם שעובד)'),
                 one_free_usd=(True, 'נוסחה אחת לדולרים הפנויים: כולל קניות שנשלחו אחרי קריאת היתרה, מילוי חלקי של הקציר פעם אחת, וקציר בצל עם מנות אמיתיות. כבוי = V0.10'),
                 usd_reconcile=(True, 'הדולרים בבורסה מושווים לספרים: פער שלא מוסבר נצבר (usd_drift) ומעל 0.25$ יש אזהרה פעם ביום (לא חוסם). כבוי = V0.10'),
                 hidden_fee_strict=(True, 'עמלה נסתרת נרשמת רק כשצד הביטקוין של החלון תואם והעמלה סבירה (עד פי 1.25 מעמלת ה-taker); אחרת היא פער דולרים. כבוי = V0.10'),
                 div_core_only=(True, 'הפער מול התאום על נייר נמדד על החלק של V7 בלבד (הליבה וקניית הטווח), בלי הרווח של הקציר או הכסף שלו. כבוי = V0.10'))
# V0.11 (stage 0, batch B5: S0-15, S0-16 of the audits). Each one off = V0.10 exactly.
# S0-15: the executor swallowed an error in a plan part with 'except: pass' and allowed the order: a lessons field it could not read gave no
# block, a size factor it could not read gave the full size, an enforced allocator cap it could not read gave no cap, and a fill whose cost
# record failed left no trace. plan_parts_gate: a lessons part the executor cannot read, or one the engine marks failed (plan parts.lessons),
# blocks new entries of the sleeves other than the core (code lessons_error; the 'lessons' override and lessons_gate still lift it); a size
# factor that is not a number is 0 for those sleeves; an enforced allocator cap that is not a number is a cap of 0 for those sleeves (the
# core keeps V7's size); a cost record that fails is counted (st costs_err, shown in status) with a message on the 1st and every 50th.
# S0-16: one exception in the guards (the books against the exchange, the freshness pauses) aborted every step: no harvest, no core, no
# chases, no save and no page, silently. guards_failclosed: the guards' exception pauses new orders (pause guards, code pause_guards; forced
# exits still go; sales only while the price, the plan's age and the data quality check out on their own: B5 fix round)
# and the step goes on to save and publish; the pause ends when the guards pass again (or when the switch is turned off). step_fail_alert_n: that many failed
# steps in a row (0 = never) send one message and mark status executor 'failing' (at most once an hour); the next good step says the money
# path works again. Every good step stamps <account folder>/step_ok (at most every 30 s), which the guardian watches (guardian.watch_executor),
# and st['applied'] records the last plan applied (its cycle id).
V006_SAFE.update(plan_parts_gate=(True, 'חלק של התוכנית שלא נקרא (לקחים, גודל, תקרת המקצה) לא מתיר את הפקודה: הוא חוסם כניסות חדשות במסלולים שאינם הליבה. כבוי = V0.10'),
                 guards_failclosed=(True, 'שגיאה בבדיקות הבטיחות של הצעד משהה פקודות חדשות (יציאות מאולצות ממשיכות; מכירות רק כשהמחיר, גיל התוכנית ואיכות הנתונים נבדקו) והצעד ממשיך לשמור ולהציג. כבוי = V0.10'),
                 step_fail_alert_n=(3, 'אחרי כמה צעדים כושלים ברצף נשלחת הודעה שנתיב הכסף לא עובד (0 = אף פעם)'))
# V0.11 (stage 0, batch B6: S0-20 of the audits). Off = V0.10 exactly.
# S0-20: a '*' lesson matched the core (a min_edge lesson with no measured edge, which is every frame today, kept V7's core buy waiting), and a
# '*' or 'core' size factor cut it. lessons_no_core: the executor's own guard for cached or older plans (the engine's lessons.core_exempt makes
# plans with no core lesson): a lesson never blocks or shrinks a core buy. Sales and exits were never touched.
V006_SAFE.update(lessons_no_core=(True, 'לקח לא חוסם ולא מקטין קנייה של הליבה של V7 (גם חסימה או מכפיל של "*" בתוכנית שמורה או ישנה). כבוי = V0.10'))
# V0.11 stage 1 (batch F2, FB-6): /control showed the swing sleeve "on" in real money (the approval, swing_ok) while /missed said paper only
# (safety.swing_real off). The money path (_swing) needs both: swing_state() is that one answer, and the live page and the status read it. A read.
V006_SAFE.update(swing_truth=(True, 'הדפים מראים אם התנודה הקצרה סוחרת בכסף אמיתי לפי מה שנתיב הכסף בודק (המתג safety.swing_real וגם האישור), לא לפי האישור לבדו. כבוי = שלב 0'))
# V0.11 stage 1 (batch F4). FB-19: the owner's PC showed execution -129 bp against a 30 bp model with a measured fee of 0% (6 fills). The cause,
# reproduced with constructed fills in tests/test_v011_f4.py: cost_report measured every fill against the mid when its order was SENT, so the
# harvest ladder's and the range buy's resting orders, which fill only when the price comes to their level, counted the level's distance
# (about -1.3%) as an execution gain; and the model took the declared taker fee (0.25%) while the measured maker fee was 0. exec_measure_v2:
# a resting order that is not part of a chase is a level order, measured against its own limit (its distance from the send mid is shown
# apart, as the level, never as cost); a send mid older than STALE_REF_S or taken from Bitstamp is not a benchmark (counted);
# the model is each fill's own measured fee (maker or taker, fee_measured) + 5 bp. A measurement: no order changes. Off = stage 0.
# FB-20: dollars held with no open order. usd_owners: every held or set-aside dollar of the account named with its owner (a bot order's
# sleeve, an order sent outside the bot, the harvest ladder's cash, a waiting request's reserve, a chase between orders, buys sent after the
# balance read); exchange-held dollars that no open order explains on two fresh reads in a row, or a reserve no waiting request asks for, are
# 'no owner' (one alert a day, code usd_no_owner in the block ledger). A record and an alert: nothing is blocked or changed. Off = stage 0.
# FB-16: the account-level loss stop (loss_stop: 'off' | 'shadow' | 'on'; shadow by default, 'on' only by the owner's click on the control
# page). It measures, on each fresh balance read, what the real-money sleeves (swing, harvest, lab) and the core's deviations from the plain
# V7ns target earned or lost (the result the plain V7ns account would not have had), and its drop from its own best point. Over
# max(loss_stop_min_usd, loss_stop_pct % of the account) it is breached: in shadow it records would-stop (code loss_stop_would, with the cost
# against V7ns) and changes nothing; 'on' denies new entries of those sleeves (code loss_stop; exits never) and lowers a core above the V7ns
# target to it (never raises one below it). The core itself is never stopped: a drawdown brake on V7ns costs about 14.5 CAGR points.
# F4 fix round: leaving 'on' and a reset while it enforces go through the engine's governance (loss_stop_route: the click, a reason, the wait of
# enforce.switch_gov); its limits are checked and clamped (LS_LIMITS); 'on' and breached stops every buy of its sleeves (_place, _ls_cancel_buys:
# resting buys cancelled, buy chases ended) and caps a core experiment at V7ns; the breach is a note (loss_stop_breach), not a blocked buy.
V006_SAFE.update(exec_measure_v2=(True, 'עלות הביצוע נמדדת נכון: פקודה שממתינה ברמה שלה (מדרגת קציר, קניית טווח) נמדדת מול המחיר שלה עצמה, לא מול האמצע כשנשלחה; מחיר ישן או מ-Bitstamp אינו בסיס; המודל הוא העמלה הנמדדת. מדידה בלבד. כבוי = שלב 0'),
                 usd_owners=(True, 'כל דולר מוחזק או שמור בחשבון מקבל בעלים (פקודה של מסלול, פקודה מחוץ לבוט, הקציר, בקשה ממתינה, מרדף); דולרים בלי בעלים בשתי קריאות רצופות: התראה. כבוי = שלב 0'),
                 loss_stop=('shadow', "עצירת הפסד בחשבון לשרוולים בכסף אמיתי ולסטיות מ-V7ns: 'shadow' רושם 'היה עוצר' עם העלות מול V7ns; 'on' רק בלחיצה שלך; 'off' = שלב 0"),
                 loss_stop_pct=(3., 'עצירת ההפסד: אחוז מהחשבון שהשרוולים והסטיות מ-V7ns רשאים לרדת מהשיא שלהם'),
                 loss_stop_min_usd=(1., 'עצירת ההפסד: לא פחות מסכום זה בדולרים'))
# V0.11 stage 1, batch H61 (the owner's decision, task 61): the harvest's R3 test gate (hv_test_gate, V0.08) measured on paper (hvgate.py).
# None of these sends, cancels, sizes, delays or denies a real order; each off = stage 0 exactly (no paper state, no record, no panel).
# hv_gate_ledger (on): while the gate is closed on the real ladder, a paper twin of that ladder buys on live prices with the measured fill
# model; each lot it buys is a skipped buy, written once to the block ledger as a what-would-have-happened record (code hv_test_would, priced
# by the gap audit), and the panel shows how many, their dollars, what they are worth now and the level the real ladder buys at when the
# test passes. hv_buy_shadow (shadow): two paper ladders started together, 'gated' (as real money) and 'buy' (keeps buying while R3 fails),
# loop families hv_r3_gated / hv_r3_buy, judged by rule G1 on the loop's fixed evaluation dates; if the gate costs money the engine writes a
# proposal for the owner (never applied). hv_soft_gate (shadow): a third paper ladder buys a quarter lot while R3 fails with t above -1.96
# and stops only at or under it (family hv_r3_soft, judged by G1, counted in the trial register); no 'on' value in this version: real money
# only through a proposal the owner approved.
# H61 fix round (the verifier's findings; paper and display only, real orders identical): an episode the ledger did not watch is closed as
# stale and a new one starts; the real ladder buying during it ends it; it ends only when the gate stays open hvgate.HOLD_S (R3 flaps) or at
# once when the harvest or the account leaves real money or hv_test_gate is off; closed_since comes from the block ledger; the twin stops
# where another gate of the real ladder stops (or holds its resting buy where the real one holds), keeps N as the real ladder does and takes
# the promoted minimum target; hv_test_would is kind 'would' in the gap audit; a damaged h['gate'] is repaired; a lot written before a crash
# is not written again; the hv_r3_* loop families are counted when first recorded (loop.FAM_OPT).
V006_SAFE.update(hv_gate_ledger=(True, 'פנקס שער המבחן של הקציר: כשהמבחן R3 סוגר את הקניות, תאום על נייר של הסולם האמיתי ממשיך לקנות; כל קנייה שדולגה נרשמת (hv_test_would) ומוצגת עם השווי שלה עכשיו והמדרגה הבאה אם המבחן יעבור. רישום ותצוגה בלבד. כבוי = שלב 0'),
                 hv_buy_shadow=('shadow', "קציר צל שקונה גם כשהמבחן R3 נכשל, ליד סולם צל עם השער, על מחירים חיים ומודל המילוי הנמדד; נשפט בתאריכי ההערכה הקבועים, ואם השער עולה כסף נכתבת הצעה לך (לא מופעלת לבד). 'off' = שלב 0"),
                 hv_soft_gate=('shadow', "שער מרוכך בצל: רבע מנה כשהמבחן R3 נכשל ו-t שלו לא שלילי מובהק, עצירה רק כשהוא שלילי מובהק (t עד ‎-1.96); נספר בניסיונות; כסף אמיתי רק בהצעה שאישרת. 'off' = שלב 0"))
# V0.11 stage 1 (integration): hv_room_cancelling (on: a fix that cannot deny an entry). The room check of a harvest request (_hv_budget_room)
# also counts the core's buys whose chase has ended but whose cancel the exchange has not confirmed yet (after a halt, "turn off all real money"
# or a mode change): for up to one step their dollars were neither free nor the core's, and a request made then was refused. Off = stage 0.
V006_SAFE.update(hv_room_cancelling=(True, 'בקשת קציר בכסף אמיתי: הדולרים של קנייה של הליבה שהביטול שלה עוד לא אושר מול הבורסה (אחרי עצירה, "כבה את כל הכסף האמיתי" או החלפת מצב) נספרים ככסף של הליבה, כך שבקשה בשניות שעד האישור לא נדחית. כבוי = שלב 0 (רק קנייה של מרדף פעיל)'))
# V0.11 stage 2, batch S2C (M8, found while its crash tests ran on the stage-1 executor; each is a bug fix that cannot deny an entry).
# event_order: rule 4 of the crash-consistent send path. What the exchange says of an order (a fill, a cancel, an end) is applied whole or not
# at all: when any part of it fails, the books go back to where they were, the event is kept as not applied (rec['ev_q']) and the next
# read of that order applies everything it says. Until now the filled amount was written first, so a failure after it (a harvest lot that could
# not be made, journal.csv open in Excel on Windows) lost the fill for good. A journal line that cannot be written waits in the books (journal_q)
# and is written later; it never stops the money path (a 'place' line that failed left the order without its chase, which sent another one).
# late_fill_book: a cancelled or expired order with an unfilled rest is read once more settle_s after its end (E18: a fill just before the cancel
# is shown later; a read that failed, did not find it or answered with an older state of it is asked again), and a fill that shows after an order's end goes where it belongs (a harvest buy: its lot; the range buy's or the swing's,
# whose sleeve has moved on: the core, which trades back to its target). net_hold_cycle: two opposite orders of one decision cycle: the later
# one is held for THIS cycle; the hold looked at the cycle the chase was born in, so a sell of the core born with another sleeve's crossing
# order was held for good (an exit blocked). old_fill_set: V0.08's guard on fills from before a start compared each with the balance alone, so a
# buy and a sale that both filled while the bot was off for more than a day were both left out of the books, and both were sent again; and with a
# balance read up to two minutes before, so a resting sale of the harvest from before the start that filled just now was left out, and sold again.
V006_SAFE.update(event_order=(True, 'מה שהבורסה אומרת על פקודה (מילוי, ביטול, סיום) נרשם בספרים בשלמותו או בכלל לא: כשחלק מהרישום נכשל הספרים חוזרים לאחור והאירוע נרשם שוב בקריאה הבאה; שורת יומן שלא נכתבה (הקובץ פתוח ב-Excel) ממתינה ולא עוצרת את המסחר. כבוי = שלב 1'),
                 late_fill_book=(True, 'פקודה שבוטלה או פגה עם שארית נקראת עוד פעם אחת 30 שניות אחרי הסיום, ומילוי שמופיע אחרי הסיום נרשם במקום הנכון (מנה של הקציר, או הליבה שחוזרת ליעד). כבוי = שלב 1'),
                 net_hold_cycle=(True, 'פקודה הפוכה לפקודה של מסלול אחר מוחזקת רק במחזור הנוכחי; עד עכשיו מכירה של הליבה שנולדה באותו מחזור עם קנייה של מסלול אחר הוחזקה לתמיד. כבוי = שלב 1'),
                 exp_end_v7ns=(True, 'ניסוי בכסף קטן שנגמר (עצרת אותו, הוא הורד, או שהמעטפת סירבה ליעד שלו) מחזיר את הליבה ליעד של V7 לאותו יום כבר בצעד הבא, בתוך התקציב של הניסוי בלבד; וכשמצב הליבה חוזר ל-V7 היעד מחושב מחדש. כבוי = ליבה שחזרה ל-V7 באותו יום שמרה את היעד של הניסוי, על כל החשבון, עד ההחלטה של מחר'),
                 liq_parts=(True, 'מכירת חירום: בכל צעד נמכר מה שהבורסה מראה כפנוי באותו רגע, בלי לחכות לביטול או לקריאה של שאר הפקודות; רק פקודה קודמת של המכירה עצמה שלא קיבלה תשובה עוצרת אותה, עד 2 דקות. ניסיון שהתמלא לא נספר בחמשת הניסיונות, והמכירה מוכרזת כגמורה רק כשאין עוד פקודה שיכולה לשחרר או לקנות ביטקוין. כבוי = שלב 1 (מחכה לכל הפקודות)'),
                 exit_cash_check=(True, 'מכירה שלא קיבלה תשובה והבורסה עונה עליה "לא נמצאה" כבר 10 דקות: הדולרים מחליטים קודם. כשהביטקוין שלה חסר בבורסה והדולרים עלו בערך במה שהיא הייתה מביאה, היא בוצעה: היא נרשמת לפי היתרה, עם אזהרה, ולא נשלחת מכירה שנייה (שהייתה נעשית מהביטקוין שלך). כשהדולרים לא מראים את זה בבירור המכירה השנייה יוצאת כמו קודם, עם אזהרה. כבוי = המכירה השנייה יוצאת בכל מקרה'),
                 chance_kept=(True, 'הזדמנות של מסלול (חלון קניית הטווח, אות של התנודה הקצרה, ניסיון של מכירת החירום) מנוצלת רק כשיצאה פקודה או כשהדחייה סופית, ולא כשהכניסה רק המתינה (הפקודות לא נקראו, השהיה קצרה, אין קריאות פנויות בדקה הזו, הספרים לא נשמרו); גיל האות של התנודה (3 שעות) נשאר, וכניסה שהזמן שלה עבר נרשמת עם הסכום. כבוי = שלב 1 (המתנה לבדיקה של פקודה קודמת לא מנצלת הזדמנות בכל מצב)'),
                 old_fill_set=(True, 'מילוי ישן (old_fill_guard) נבדק מול יתרה שנקראה אחריו, ויחד עם שאר הפקודות מלפני ההפעלה; עד עכשיו כל מילוי נבדק לבד ומול יתרה מלפני שניות, וקנייה ומכירה שבוצעו שתיהן כשהבוט היה כבוי יותר מיממה, או מכירה ישנה של הקציר שהתמלאה עכשיו, לא נרשמו ונשלחו שוב. כבוי = שלב 1'))
# V0.11 stage 2, batch S2B second fix round (M6, the owner's exposure cap): core_room_open_buys: the core's buy leaves room under the cap for the buys
# that already rest on the exchange (the harvest's ladder, a range buy, a swing), so the cap holds even when every one of them fills, and the gate's
# check 9, which counts them, does not deny the core's whole order. It only makes a cap the owner set hold: never a larger order, and without a cap
# (max_btc_exposure_pct 100 and max_btc_usd 0, the default) nothing changes. Off = the core asks for the whole room, as before.
V006_SAFE.update(core_room_open_buys=(True, 'תקרת חשיפה שקבעת: הקנייה של הליבה משאירה מקום לקניות שכבר מחכות בבורסה (סולם הקציר, קניית טווח), כך שהתקרה מתקיימת גם אם כולן יתמלאו. בלי תקרה אין שינוי. כבוי = הליבה מבקשת את כל המקום שנשאר'))
# V0.11 stage 2, the third independent check of S2A and S2B (its fix round), the owner's exposure cap. All three only make a cap the owner set hold: without a
# cap (max_btc_exposure_pct 100 and max_btc_usd 0, the default) every order is identical, and off = the behaviour before this round.
# cap_all_sleeves: one rule for every sleeve (_cap_room): a buy is sized to the cap less the BTC held now less every other buy of the bot that can still
# fill (resting, or lost and waiting; the core's own too), never counting the order it replaces; a resting buy that a later decision, or a fill of
# another sleeve, leaves above the cap is taken back and sent smaller in the same step (_cap_fit). Until this round only the core left room:
# a range buy sent after the core's order rested took the whole cap a second time.
# cap_core_first: inside the cap V7's core comes before V7's own range buy: the range buy gets what the core's target leaves (the third check's Q1).
# cap_unknown_waits: a cap that is set while its amount for this account is not known (no balance at the decision, a decision made for other money, none at
# all) is 'unknown', never 'no cap': no buy goes out until a decision with an amount, which is asked for at the next step; exits go on.
V006_SAFE.update(cap_all_sleeves=(True, 'תקרת חשיפה שקבעת, כלל אחד לכל המסלולים: כל קנייה (ליבה, קניית טווח, תנודה, קציר, מעבדה) היא לכל היותר התקרה פחות הביטקוין שמוחזק עכשיו ופחות כל קנייה אחרת של הבוט שעוד יכולה להתמלא. קנייה שכבר מחכה ונמצאת מעל התקרה מוקטנת באותו צעד. בלי תקרה אין שינוי. כבוי = רק הליבה משאירה מקום'),
                 cap_core_first=(True, 'בתוך תקרת החשיפה הליבה של V7 קודמת לקניית הטווח של V7: קניית הטווח מקבלת רק את מה שהיעד של הליבה משאיר, ומוקטנת כשהיעד עולה. בלי תקרה אין שינוי. כבוי = קניית טווח שכבר מחכה מקטינה את הליבה'),
                 cap_unknown_waits=(True, 'הגדרת תקרת חשיפה, אבל הסכום שלה לחשבון הזה עוד לא ידוע (היתרה לא נקראה, או שההחלטה נעשתה על כסף אחר, למשל על הנייר לפני המעבר לכסף אמיתי): אין קניות חדשות עד החלטה עם סכום, והבוט מבקש אותה כבר בצעד הבא. מכירות ויציאות ממשיכות. בלי תקרה אין שינוי. כבוי = כאילו אין תקרה עד ההחלטה הבאה'))
# cap_down_sells (issue 8): the owner's lower capital cap or dial is an exit order: the core is sized to the target it already keeps when the plan has none
# (up to 2 hours after a start in a new folder, before the first plan, while the on-chain hold cannot be read), for sells only.
# exit_pieces (issue 9): an exit that goes out in pieces (max_order_usd, exec_split) is not ended by its own filled pieces.
V006_SAFE.update(cap_down_sells=(True, 'הורדת תקרת ההון או חוגת הסיכון מקטינה את הליבה גם כשבתוכנית אין כרגע יעד של V7 (אחרי הפעלה, לפני התוכנית הראשונה, או כשההחזקה של יעד ה-on-chain לא נקראת): מוכרים לפי היעד שהליבה כבר מחזיקה. מכירות בלבד, אף פעם לא קונים בלי תוכנית. כבוי = ממתינים עד שתבוא תוכנית עם יעד'),
                 exit_pieces=(True, 'יציאה שיוצאת בחלקים (תקרת פקודה אחת או פיצול לפי עומק הספר): רק פקודה מיידית שלא התמלאה, או התמלאה בפחות מחצי, נספרת כאחד מחמשת הניסיונות, והיציאה ממשיכה עד סופה (לכל היותר הפקודות שנשלחו, החלקים שהשארית עדיין צריכה ועוד חמישה). קניות נספרות כמו קודם. כבוי = כל פקודה מיידית נספרת, גם כזאת שהתמלאה'))
# V0.11 stage 2, batch S2E (the owner's request, task 60): the two-way move of a module between real money and shadow, by the owner's click. On = the buttons are
# there; nothing changes without a click, so with no module moved every order is identical. A module already moved stays in shadow when the switch is turned off
# (turning a page's button off never sends money back to a module); moving one back is refused then too, until the switch is on again.
V006_SAFE.update(module_moves=(True, 'כפתורי "העבר לצל" ו"החזר לכסף אמיתי" לכל מסלול (ליבה, קניית טווח, קציר, תנודה, מעבדה) בדף הכללים. לצל: מיד. לכסף אמיתי: אחרי 24 שעות. בלי לחיצה שלך שום דבר לא זז; מסלול שכבר בצל נשאר בצל גם כשהמתג כבוי'))
# V0.11 stage 2, S2F fix round. dial_checked (issue 6): float() takes NaN, and min/max of a NaN gave the smallest dial, so one damaged number in the settings sold 95% of
# the core. div_perf_base (issue 1): after a new starting point the account's growth starts again and V7's paper twin's does not, so the gap paired two periods.
V006_SAFE.update(dial_checked=(True, 'חשיפה שמורה שאינה מספר תקין (קובץ הגדרות פגום) לא מוכרת את הליבה: הערך התקין האחרון ממשיך, או חשיפה מלאה כשלא היה ערך אחר, ואירוע אחד אומר את זה. כבוי = מספר פגום (NaN) נקרא כחשיפה 0.05'),
                 div_perf_base=(True, 'אחרי "נקודת התחלה חדשה לביצועים" הפער מול התאום על נייר נמדד מאותה נקודה בשני הצדדים (החשבון והתאום). כבוי = החשבון נמדד מהנקודה החדשה והתאום מתחילת החשבון'))
# S2F second fix round (S2F-N1). expect_perf_base: a new starting point begins the measured value again, while the expectation floors went on being read at the days since the
# account's real start, where they are lower: a fall that the first weeks of the curve would stop passed. Turning it on can stop entries, so it ships in shadow (a
# record and both floors on the pages); 'on' is the owner's click and holds at once, leaving 'on' waits the 24-hour governance (policy.LIVE_CUTS_ON).
V006_SAFE.update(expect_perf_base=('shadow', "אחרי נקודת התחלה חדשה לביצועים רצפות הציפייה (עצירה ואזהרה) נקראות לפי הימים מאותה נקודה, כמו השווי שנמדד מולן; הן גבוהות יותר ולכן עוצרות מוקדם יותר. 'shadow' רק רושם מתי זה היה עוצר ומציג את שתי הרצפות; 'on' חל מיד, חזרה ממנו אחרי 24 שעות; 'off' = הימים מתחילת החשבון בלבד. בלי נקודה חדשה אין הבדל"))
SETTLE_GIVE_UP = 300                                                    # V0.11 S2C fix round: the settle reads of one ended order before it is given up (30 in the first half hour, then one in five minutes: a day)
SHORT_HOLDS = ('dq_entry', 'sync_unconfirmed', 'cap_unknown', 'pause_feed', 'pause_plan', 'pause_api', 'pause_price', 'pause_dq', 'pause_guards')      # V0.11 S2C fix round (chance_kept): the entry gate's reasons that end by themselves within minutes
EV_TRIES = 12                       # V0.11 S2C (event_order): after so many failures in a row an event is applied as in stage 1
TX_SKIP = ('orders', 'events', 'journal_q')     # V0.11 S2C (event_order): what an event's rollback does not copy (its own order is copied alone; messages wait for the end)
CRIT_KIND = dict(halt='halt')                   # V0.11 F4 (FB-15): the pushes of real money that are critical events (the engine's outbox keeps them)
# V0.11 stage 2 (S2D fix round, X3 b): what counts as an integrity breach, in ONE place. An alert about one of these causes is an integrity alert
# (CRIT_CODE, CRIT_WARN below), and in every halt mode the first one freezes what raises risk until the owner's click (notify.breach -> slo.Slo.integrity;
# 'history' is raised by the engine: decisions of the past that changed)
INTEGRITY = dict(balance='הספרים והבורסה לא מסכימים', unknown='פקודה שהבוט לא שלח', twin='עותק נוסף של הבוט על החשבון', usd_drift='דולרים שהספרים לא מסבירים', history='החלטות קודמות השתנו')
CRIT_CODE = dict(dict.fromkeys(INTEGRITY, 'integrity'), hv_stop='loss', loss_stop='loss', usd_no_owner='owner', kill_switch='halt')
# V0.11 F4 fix round (FB-15): in warn mode (the owner's) an automatic halt is a warning (_warn), so these were plain pushes and, without Telegram,
# lost as in stage 0: the books against the exchange, an order the bot did not send, another copy, the value under the expectation floor
CRIT_WARN = dict(dict.fromkeys(INTEGRITY, 'integrity'), expect='loss')
STALE_REF_S = 120.                  # V0.11 F4 (FB-19): a send mid older than this is not a benchmark for the fill
LS_SLEEVES = ('swing', 'harvest', 'lab')        # V0.11 F4 (FB-16): the real-money sleeves the loss stop covers (the range buy is V7's own track)
CTL_SLEEVES = ('harvest', 'swing', 'lab', 'bid')      # V0.11 stage 2 (S2C, T1): the sleeves with a controller of their own (the core never stops for one)
MODULES = ('core', 'bid', 'harvest', 'swing', 'lab')      # V0.11 stage 2 (S2E): the modules the owner moves between real money and shadow (promote.RULES marks them: module=True; a test pins the two)
LS_LIMITS = dict(loss_stop_pct=(.1, 100.), loss_stop_min_usd=(0., 1e6))      # F4 fix round: the stop's limits (as policy.LIVE_NUM), checked and clamped
MOD_WHY = 'העברת את המסלול לצל: אין קניות חדשות בכסף אמיתי; היציאות שלו ממשיכות'          # V0.11 stage 2 (S2E)
MOD_J = 2          # V0.11 stage 2 (S2E second fix round): the audit journal's lines of the modules from this version on: every change of a mode or a budget has its line, so a last line that says real money is the last word
MOD_OPS = ('mod_shadow', 'mod_real', 'mod_release', 'mod_set')
HV_HELD = 'הכסף של הקציר שמור בצד: הוא עובר לליבה רק באישור שלך ("שחרר את הכסף של הקציר לליבה" בדף הכללים, 24 שעות)'          # V0.11 stage 2 (S2E)
BAD_VALUE = 'bad_value'          # the answer's code for a value outside its declaration (as policy.validate; not a gate code)
HV_TRANSIENT = ('hv_backoff', 'hv_daycap', 'sync_unconfirmed', 'lost_wait', 'lessons_error', 'cap_unknown', 'cap_room')      # V0.11 (S0-05): reasons that pass by themselves (no release); B5: a lessons part that failed is not the harvest's; the owner's cap: the core could not use the cash either
HV_DORMANT_END = frozenset(('hv_paused', 'hv_not_real', 'hv_stop', 'hv_all_lots'))      # V0.11 (B3 fix round, fit_min): the harvest stopped buying, or all its lots are open: its dormant record goes

# 7.8: the account limits the page sets (set_risk), each kept in its range; V0.11 stage 1 (MB1A fix round): the same bounds as policy.LIMITS (a test pins it)
RISK_BOUNDS = (('risk_dial', .05, 1.), ('max_equity_usd', 0., 1e9), ('max_order_usd', 0., 1e9), ('lab_trial_share', 0., .5), ('reprice_minutes', 1., 240.))


class LiveBot:
    def __init__(self, home, cfg=None, notify=None, log=None, clock=time.time, api_factory=None, sim_quote=None, name='main', label=None):
        # 7.8: several accounts. 'main' keeps the paths of earlier versions; another account has its own state folder and keys file
        self.name = name or 'main'; self.label = label or ('ראשי' if self.name == 'main' else self.name)
        self.home = home; self.dir = f'{home}/state/live' if self.name == 'main' else f'{home}/state/live_{self.name}'; os.makedirs(self.dir, exist_ok=True); os.makedirs(f'{home}/secrets', exist_ok=True)
        self.keys_file = f'{home}/secrets/cex_keys.json' if self.name == 'main' else f'{home}/secrets/cex_keys_{self.name}.json'; self.extra_targets = {}
        self.cfg = self._merge(DEF, cfg or {}); self.notify = notify or (lambda t: None); self.log = log or (lambda *a: None); self.clock = clock
        self.api_factory = api_factory or (lambda k, s: CX.CexSpot(k, s)); self.sim_quote = sim_quote
        self.lock = threading.RLock(); self.plan = None; self.venue = None; self.public = None; self.stop = False; self.depth_fn = None   # 9.9: side -> BTC within 0.1% (set by the engine from the recorder)
        self.curves = load_curve(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guard_curve.json'))
        self.st = self._load(); self._halt_now = None; self._streak = 0; self.plan_at = None; self._sync_ok = True
        for k_, x_ in (self.st.get('safety_set') or {}).items():      # V0.06: a switch the user set on the safety page (with its reason) outlives a restart
            self.cfg.setdefault('safety', {})[k_] = x_.get('v')
        for k_, v_ in (getattr(self, '_load_sw', None) or {}).items(): self.cfg.setdefault('safety', {})[k_] = v_      # V0.11 (S0-17 fix round): the page's load-time switches (safety_load.json)
        self._boot = clock(); self._my_cids = set(); self._twin_after = self._boot     # 9.9.5: this process's start and the order ids it sent (safety.twin_guard)
        # V0.11 (S0-01): what the books held when this process started (the previous run's last write, its orders and their fills)
        self._prev_saved_at = self.st.get('saved_at'); self._boot_cids = set(self.st.get('orders') or {}); self._booted = False; self._orphan_done = False
        if isinstance(self.st.get('headroom_pub'), dict): self.st['headroom_pub']['booted_t'] = None      # V0.11 S2B fix round (M6): that process's stamp, not this one's
        r0_ = getattr(self, '_restored', None) or {}; self._gen_hold_t = None
        if r0_.get('name') not in (None, 'state.json') and not r0_.get('forced_off') and self.st.get('mode') == 'live' and self.safe('state_gen_hold', True):
            # V0.11 (B1 fix round, safety.state_gen_hold): the books came from an older copy with real money on: the exchange's archive is read at the
            # first step (not when the copy's 120 s timer says) and new buys wait until the backstop for own fills has run (_gen_hold)
            self.st['_ext_scan'] = 0; self._gen_hold_t = self._boot
        self._boot_filled = {c_: float((r_ or {}).get('filled') or 0.) for c_, r_ in (self.st.get('orders') or {}).items()}
        # V0.11 stage 1 (MB1A, M7, enforce.guard_persist): the guard state restored before the first order (and before S0-01's relink at the
        # first step); M1 (enforce.registry): settings that fail their declaration are reported once (not changed)
        try: self._guard_boot()
        except Exception: self.log('live guard', traceback.format_exc()[-400:])
        try: self._registry_boot()
        except Exception: self.log('live registry', traceback.format_exc()[-300:])
        try: self._boot_notes()                      # V0.11 (S0-17): the books came from an older copy, or none could be read
        except Exception: pass
        try: self._ctl_boot()                        # V0.11 stage 2 (S2C, T1/T5): the owner's acts on a sleeve that these books do not have
        except Exception: self.log('live sleeve ctl', traceback.format_exc()[-300:])
        self.status = {}; self._need_bal = False; self.last_bal = None; self.last_quote = None; self._bal_t = 0; self._streak = 0
        self._bal_n = 0; self._bal_id = '%08x' % random.getrandbits(32)      # V0.11 (S0-06): one number per balance read of this process (_bal_key)
        if not self.st.get('flows_v80') and self.st.get('started_at') and os.path.exists(f'{self.dir}/equity.csv'):
            try: self.reconstruct_flows(); self.save()          # 8.0: also when trading is off (after an upgrade or a move), so the page is right at once
            except Exception: pass
        if self.safe('fee_measured', True):
            try:
                if self.fee_backfill() is not None: self.save()             # V0.02: once, the fills from before the balance check
            except Exception: pass
        try: self._build_venue()
        except Exception as e: self._event('error', f'לא ניתן להתחבר כרגע: {type(e).__name__}')

    # ---------- config, keys, persistence
    @staticmethod
    def _merge(a, b):
        o = json.loads(json.dumps(a))
        for k, v in (b or {}).items():
            if isinstance(v, dict) and isinstance(o.get(k), dict): o[k].update(v)
            else: o[k] = v
        return o

    def safe(self, k, d=None):
        """9.9.2: one safety switch of cfg['safety'] (see DEF)."""
        return (self.cfg.get('safety') or {}).get(k, d)

    # ---------- V0.11 stage 1, batch MB1A: the switch registry (M1), the persisted guard state (M7), the audit journal (T4)
    def _en(self, k):
        """one key of the 'enforce' section (policy.ENFORCE: off / shadow / on; a missing or unknown value is the declared default)"""
        try:
            import policy as PL; return PL.mode(self.cfg.get('enforce'), k)
        except Exception: return 'off'

    # ---------- V0.11 stage 1, batch P58 (the owner's decision, task 58): the minimum-move policy (minmove.py, config "move_policy")
    def _mm(self, kind, stage0):
        """one decision's threshold under the account's move_policy (given by the engine with the account's settings): minmove.use(). In off
        and shadow 'use' is stage0 itself; on / measured give the policy's floor. A policy that cannot be read is stage 0 (never a new floor).
        Fix round: in 'measured' the round trip is not under costs.py's (the taker fee and the slippage of a market buy, state/costs.json)."""
        try:
            import minmove as MM
            sec_ = self.cfg.get('move_policy'); cs_ = None
            if MM.mode(sec_) == 'measured':
                try:
                    import costs as CS_; cs_ = CS_.load(self.home)
                except Exception: cs_ = None
            return MM.use(kind, stage0, sec_, MM.measured_rt(self.fee_model(), cs_))
        except Exception: return dict(kind=kind, mode='off', use=stage0, stage0=stage0, policy=None, differs=False)

    def _mm_rec(self, kind, stage0, policy, key=None, every=None, ctx=None):
        """a shadow record of a decision the policy would take otherwise (<account folder>/minmove/YYYY-MM.jsonl). A record only."""
        try:
            import minmove as MM
            return MM.record(self.dir, kind, stage0, policy, key=key, every=every, ctx=ctx, now=self.clock())
        except Exception: return False

    def _audit(self, kind, data, fsync=False):
        """one line of the audit journal (auditlog.py, enforce.audit; off = stage 0, nothing written). A record: it never raises."""
        try:
            import auditlog as AL
            if AL.on(self.cfg.get('enforce')): return AL.append(self.home, kind, data, acct=self.name, fsync=fsync, t=self.clock())
        except Exception: pass
        return None

    def _alive(self, src):
        """a raiser of demands (the guardian, the engine) is alive: its own liveness stamp is fresh (tradestate.alive_by_files)"""
        f = getattr(self, 'alive_fn', None)
        if f is not None: return bool(f(src))
        import tradestate as TS
        return TS.alive_by_files(self.home, now=self.clock())(src)

    def _guard_boot(self):
        """M7: the 'guard_state' section of this account's state.json restored (tradestate.restore): the first start on a stage-0 file starts
        it with no cause (no REDUCING); a fallback to an older copy rebuilds it from the copy and the journal and adds guard_fallback, a
        would-transition record and an alert while the trading states (M3) are not built (S0-17's own path decides)."""
        if self._en('guard_persist') != 'on': return
        import tradestate as TS, auditlog as AL
        now = float(self.clock())
        jr = (lambda since: AL.entries(self.home, acct=self.name, since=since, kinds=('guard', 'state'))) if AL.on(self.cfg.get('enforce')) else (lambda since: [])
        g, how, notes = TS.restore(self.st, now, getattr(self, '_restored', None), getattr(self, '_unreadable', None), journal=jr, alive=self._alive)
        g['boots'] = int(g.get('boots') or 0) + 1; g['boot_t'] = round(now, 3)
        self.st['guard_state'] = g; self.st.setdefault('guard_since', round(now, 3))
        self._audit('guard', dict(op='boot', how=how, boots=g['boots'], notes=notes), fsync=True)
        if how == 'fallback':
            self.__dict__.setdefault('last_quote', None); lost_ = notes.get('lost') or []
            txt_ = ('מצב השומרים נבנה מחדש מעותק קודם של קובץ המצב ומהיומן (' + str(notes.get('ops') or 0) + ' רשומות)'
                    + (f"; עצירות שנרשמו אחרי העותק: {len(lost_)} ({', '.join(str(x.get('code') or x.get('text'))[:40] for x in lost_[:3])})" if lost_ else '')
                    + '. בשלב הזה זה רישום והתראה בלבד: היה עובר להקטנה בלבד עד אישורך (guard_fallback); הטעינה מהעותק ממשיכה כמו בשלב 0.')
            self._block('guard_fallback_would', txt_, sleeve='*', side='buy')
            self._event('warn', txt_, push=True)

    def _guard_step(self):
        """M7: at the start of every step, before any order: the new demands of the guardian and the engine applied to the guard section
        (each journaled), and its expiries and decay run. While M3 is not built a new cause is a would-transition record only."""
        g = self.st.get('guard_state')
        if not isinstance(g, dict): return
        import tradestate as TS
        now = float(self.clock())
        applied, refused = TS.apply_demands(g, self.dir, now)
        for a_ in applied:
            if a_.get('new'):
                self._audit('guard', {k: v for k, v in a_.items() if k != 'new'}, fsync=True)
                self._block('demand_would', f"(צל) דרישה של {a_.get('src')}: {a_.get('name')} ({a_.get('kind')}). {a_.get('why') or ''}"[:240], sleeve='*', side='buy')
        for r_ in refused: self._audit('guard', dict(op='refused', src=r_.get('src'), cause=r_.get('cause'), demand=r_.get('op'), why=r_.get('why')))
        for o_ in TS.advance(g, now, self._alive): self._audit('guard', o_, fsync=True)

    def guard_view(self):
        try:
            import tradestate as TS; return TS.summary(self.st.get('guard_state'))
        except Exception: return None

    def _registry_boot(self):
        """M1 (enforce.registry): the account's safety settings (config.json and the safety page's saved values) checked against their
        declaration once at the start; a value that fails it is reported (an event and a journal line) and left as it is: only a new
        value from the page is refused (set_safety)."""
        if self._en('registry') == 'off': return
        import policy as PL
        bad_ = PL.check_values('live.safety.', self.cfg.get('safety') or {})
        if not bad_: return
        self.st['bad_settings'] = [dict(key=k, value=v, code=c) for k, v, c, e in bad_][:20]
        self._audit('registry', dict(op='bad_values', bad=[dict(key=k, value=v, code=c) for k, v, c, e in bad_][:20]))
        # MB1A fix round: where to fix it: the rules page sets every declared value, numbers too (the control page's switch table has on/off buttons only)
        self._event('warn', 'הגדרות בטיחות עם ערך לא חוקי (נשארו כמו שהן; לתיקון: דף "כללים ואחוזים", ‎/rules, או config.json): ' + '; '.join(e for k, v, c, e in bad_[:4]))

    def keys(self):
        try: return json.load(open(self.keys_file, encoding='utf-8'))
        except Exception: return {}

    def save_keys(self, key=None, secret=None, account_id=None, legacy_uid=None, legacy_key=None, legacy_secret=None, margin_key=None, margin_secret=None):
        k = self.keys()
        for n, v in (('key', key), ('secret', secret), ('account_id', account_id), ('legacy_uid', legacy_uid), ('legacy_key', legacy_key), ('legacy_secret', legacy_secret), ('margin_key', margin_key), ('margin_secret', margin_secret)):
            if v is not None and str(v).strip() != '': k[n] = str(v).strip()
        p = self.keys_file; json.dump(k, open(p + '.tmp', 'w', encoding='utf-8')); os.replace(p + '.tmp', p)
        try: os.chmod(p, 0o600)
        except Exception: pass
        with self.lock: self.public = None; self._build_venue(); self.st['test'] = None; self.save(); self._publish(self.last_quote)
        return dict(ok=True, **self.key_info())

    def key_info(self):
        k = self.keys(); m = lambda s: (s[:4] + '…' + s[-2:]) if s and len(s) > 8 else ('מוגדר' if s else '')
        return dict(key=m(k.get('key', '')), secret=bool(k.get('secret')), account_id=k.get('account_id') or self.cfg.get('account_id') or '', legacy=bool(k.get('legacy_uid') and k.get('legacy_key') and k.get('legacy_secret')),
                    margin=m(k.get('margin_key', '')), margin_secret=bool(k.get('margin_secret')))

    def account(self): return self.keys().get('account_id') or self.cfg.get('account_id') or ''

    def real_balances(self):
        """V0.10: the real sub-account's balances for an approval window: the last read while live, else one read now with the keys (right
        after the keys are saved nothing has read them, and in shadow last_bal is the paper's; the window said 0$ while the account held dollars)."""
        if self.st.get('mode') == 'live' and self.last_bal: return self.last_bal
        k = self.keys()
        if not (k.get('key') and k.get('secret') and self.account()): return None
        return RealVenue(self.api_factory(k['key'], k['secret']), self.account(), self.st.get('limits')).balances()

    LOAD_SW = ('state_gens', 'state_unreadable_halt')

    def _lsafe(self, k, d=True):
        """V0.11 (S0-17 fix round): a switch read while the books are loaded. The safety page keeps its switches inside state.json (safety_set),
        applied only after the load, so a state_gens or state_unreadable_halt the page set is also kept in safety_load.json beside it and read
        here first (B1: turned off on the page, they still applied at the start; only config.json gave V0.10)."""
        x = getattr(self, '_load_sw', None) or {}
        return x[k] if k in x else self.safe(k, d)

    def _load_sw_save(self):
        """V0.11 (S0-17 fix round): the page's values of the load-time switches, beside the state file (written whole: a temporary file and a rename)"""
        x = {k: v.get('v') for k, v in (self.st.get('safety_set') or {}).items() if k in self.LOAD_SW and isinstance(v, dict)}
        p = f'{self.dir}/safety_load.json'
        with open(p + '.tmp', 'w', encoding='utf-8') as f_: json.dump(x, f_)
        os.replace(p + '.tmp', p); self._load_sw = x

    def _load(self):
        self._restored = None; self._bad_state = []; self._unreadable = None; self._load_sw = {}
        try:
            with open(f'{self.dir}/safety_load.json', encoding='utf-8') as f_: x_ = json.load(f_)
            if isinstance(x_, dict): self._load_sw = {k: x_[k] for k in self.LOAD_SW if isinstance(x_.get(k), bool)}
        except Exception: pass
        if self._lsafe('state_gens', True) or self._lsafe('state_unreadable_halt', True): s = self._load_gens()       # V0.11 (S0-17)
        else:
            try: s = json.load(open(f'{self.dir}/state.json', encoding='utf-8'))
            except Exception: s = {}
        s.setdefault('mode', 'off'); s.setdefault('limit_only', bool(self.cfg.get('limit_only'))); s.setdefault('halts', []); s.setdefault('pauses', {})
        s.setdefault('orders', {}); s.setdefault('chases', {}); s.setdefault('day', {}); s.setdefault('events', []); s.setdefault('test', None)
        s.setdefault('ext_seen', [])
        for ev in s['events']:                              # 7.3: an event time is always text (a number would break the page)
            if not isinstance(ev.get('t'), str):
                try: ev['t'] = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(float(ev.get('t') or 0)))
                except Exception: ev['t'] = str(ev.get('t'))
        for k, v in (('core', dict(btc=0., target=None, day=None, pending=False)), ('bid', dict(state='idle', lot=0., last_window=None)), ('swing', dict(state='idle', lot=0., last_at=None)), ('short', dict(window=False, since=None)), ('manual', dict(lot=0.)),
                     ('lab', dict(lots={}, targets={})), ('leftover', {}), ('costs', []), ('post_only', dict(sent=0, rejected=0, maker=0, taker=0)),
                     ('flows', []), ('holds', None), ('foreign_warned', []), ('harvest', dict(HV_DEF))):
            s.setdefault(k, v)
        return s

    def _load_gens(self):
        """V0.11 (S0-17, safety.state_gens / state_unreadable_halt): state.json, else its older copies state.json.1 and .2 (state_gens). A copy
        is good when it is JSON and a dict with 'mode' (fix round: a '{}' is no state this bot wrote). V0.10 read an unreadable state.json as {} (an empty account: mode off, no lots, no orders, no flows,
        and no word of it). A copy used because state.json was unreadable keeps its mode (the power-cut case; the orders sent after it are looked
        up on the exchange: orphan_recover); one used because state.json was missing, or one older than a restore (state/restored.json), starts
        with real money off. When files exist and none can be read: an empty account with a manual stop (state_unreadable_halt) and a message
        after the start; the unreadable files are kept, renamed state.json.bad-<time>, before anything is written."""
        names = ['state.json'] + (['state.json.1', 'state.json.2'] if self._lsafe('state_gens', True) else [])
        seen = []; rp_ = os.path.join(self.home, 'state', 'restored.json'); rid_ = self._restore_id(rp_)
        for n_ in names:
            f_ = f'{self.dir}/{n_}'
            if not os.path.exists(f_): continue
            seen.append(n_)
            try:
                with open(f_, encoding='utf-8') as fh_: x_ = json.load(fh_)
            except Exception: x_ = None
            if not isinstance(x_, dict) or 'mode' not in x_: self._bad_state.append(n_); continue        # fix round: '{}' is no state this bot wrote
            mt_ = os.path.getmtime(f_); miss_ = 'state.json' not in seen
            # a live file from before the last restore (its 'off' was not written). Fix round: by the restore's id the file carries (restore_seen,
            # written from the first start after it), so a clock moved back or a copy that does not keep file times cannot turn real money off;
            # the file times only for a file from before this check existed
            if rid_ is not None and 'restore_seen' in x_: after_restore = rid_ != '' and x_.get('restore_seen') != rid_
            else: after_restore = os.path.exists(rp_) and os.path.getmtime(rp_) > mt_
            if rid_ is not None: x_['restore_seen'] = rid_
            off_ = (after_restore or (miss_ and n_ != 'state.json')) and x_.get('mode') == 'live'
            if off_: x_['mode'] = 'off'; x_['resume_live'] = True
            if n_ != 'state.json':
                bad_mt = None
                try: bad_mt = os.path.getmtime(f'{self.dir}/state.json') if not miss_ else None
                except OSError: pass
                self._restored = dict(name=n_, t=mt_, missing=miss_, forced_off=off_, after_restore=after_restore, bad_mtime=bad_mt, saved_at=x_.get('saved_at'))
            elif off_: self._restored = dict(name=n_, t=mt_, missing=False, forced_off=True, after_restore=True, primary=True)
            return x_
        if seen and self._lsafe('state_unreadable_halt', True):
            self._unreadable = list(seen)
            why = ('קובץ המצב לא קריא (state_unreadable): ' + ', '.join(seen) + '. החשבון עלה כבוי ועצור, בלי ספרים. שחזר מגיבוי (דף גיבוי וייצוא) או בדוק את הקבצים; '
                   'הקבצים הפגומים נשמרו בשם state.json.bad-<זמן>.')
            return dict(halts=[dict(kind='manual', reason=why, t=self.clock())])
        return {}

    @staticmethod
    def _restore_id(rp):
        """V0.11 (S0-17 fix round): the id of the last restore (state/restored.json): '' = none, None = the file cannot be read"""
        if not os.path.exists(rp): return ''
        try:
            with open(rp, encoding='utf-8') as f_: r = json.load(f_)
            return str(r.get('id') or f"{r.get('applied')}|{r.get('backup_created')}")
        except Exception: return None

    def _boot_notes(self):
        """V0.11 (S0-17): what the start found, said once after the books are loaded (with a push)."""
        r = self._restored
        if r and r.get('primary'):
            self._event('fix', 'קובץ המצב במצב כסף אמיתי ישן מהשחזור האחרון (הכיבוי שלו לא נכתב): המסחר האמיתי כובה. הפעל מחדש כשאתה מוכן.', push=True); r = None
        if r:
            when_ = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(float(r['t'])))
            txt = (f"קובץ המצב {'חסר' if r.get('missing') else 'לא היה קריא'}: הספרים נקראו מהעותק {r['name']} מ-{when_} UTC. "
                   'פקודות שנשלחו אחריו נבדקות מול הבורסה (מילוי שהיתרה מראה נרשם).')
            if r.get('forced_off'): txt += ' המסחר האמיתי כובה' + (' (העותק ישן מהשחזור האחרון)' if r.get('after_restore') else '') + ': הפעל מחדש כשאתה מוכן.'
            elif getattr(self, '_gen_hold_t', None) is not None: txt += ' קניות חדשות ממתינות עד שהבדיקה הזו רצה (מכירות ממשיכות).'
            self._event('fix', txt, push=True)
        if self._unreadable: self._event('error', str(self.st['halts'][0].get('reason') if self.st.get('halts') else 'state_unreadable'), push=True)

    def _persist(self):
        """V0.11 (S0-17 and S0-01): the state file written as one durable step. state_fsync: the data reaches the disk (flush + fsync, and the
        folder entry on POSIX) before the rename, so a power cut leaves the old file or the new one, never an empty one (V0.10 renamed an
        unflushed file). state_gens: every state_gen_s seconds the current file becomes state.json.1 (and .1 becomes .2) by a hard link (a copy
        where links do not work), so state.json itself is never missing. orphan_recover: the write time is kept (saved_at). Unreadable files
        found at the start are renamed state.json.bad-<time> before the first write. Both switches off = V0.10's write exactly."""
        with self.lock:
            p = f'{self.dir}/state.json'; fs = bool(self.safe('state_fsync', True)); gens = bool(self.safe('state_gens', True))
            if self.safe('orphan_recover', True): self.st['saved_at'] = self.clock()
            g_ = self.st.get('guard_state')    # V0.11 stage 1 (MB1A, M7): the guard state is in this same write (the books, S0-01's write-ahead)
            if isinstance(g_, dict) and self._en('guard_persist') == 'on': g_['at'] = round(float(self.clock()), 3)      # fix round: off = a section left by an earlier run is kept as it is (stage 0)
            if not gens:                                  # turned off: no older copy is left behind to be loaded later as a stale fallback
                for g_ in (p + '.1', p + '.2'):
                    if os.path.exists(g_):
                        try: os.remove(g_)
                        except OSError: pass
            if not fs and not gens and not getattr(self, '_bad_state', None):
                json.dump(self.st, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(p + '.tmp', p); return
            bad_ = list(getattr(self, '_bad_state', None) or [])
            rot = gens and os.path.exists(p) and 'state.json' not in bad_ and self.clock() - float(self.st.get('_gen_t') or 0) >= float(self.safe('state_gen_s', 300) or 300)
            g0 = self.st.get('_gen_t')
            if rot: self.st['_gen_t'] = self.clock()
            try: data = json.dumps(self.st, ensure_ascii=False, default=str).encode('utf-8')      # serialised first: a failure leaves every file as it was
            except Exception:
                if rot: self.st['_gen_t'] = g0
                raise
            if bad_:
                stamp_ = time.strftime('%Y%m%d_%H%M%S', time.gmtime(self.clock()))
                for n_ in bad_:
                    try: os.replace(f'{self.dir}/{n_}', f'{self.dir}/{n_}.bad-{stamp_}')
                    except OSError: pass
                self._bad_state = []
            if rot:
                try:
                    if os.path.exists(p + '.1'): os.replace(p + '.1', p + '.2')
                    t1 = p + '.1.tmp'
                    if os.path.exists(t1): os.remove(t1)
                    try: os.link(p, t1)
                    except (OSError, AttributeError, NotImplementedError):
                        with open(p, 'rb') as a_, open(t1, 'wb') as b_: b_.write(a_.read())
                    os.replace(t1, p + '.1')
                except Exception as e: self.log('live state copy', f'{type(e).__name__}: {e}'[:200])
            try:
                with open(p + '.tmp', 'wb') as f_:
                    f_.write(data); f_.flush()
                    if fs: os.fsync(f_.fileno())
                os.replace(p + '.tmp', p)
            except BaseException:
                try: os.remove(p + '.tmp')
                except OSError: pass
                raise
            if fs and os.name != 'nt':
                try:
                    fd_ = os.open(self.dir, os.O_RDONLY)
                    try: os.fsync(fd_)
                    finally: os.close(fd_)
                except OSError: pass

    def save(self):
        with self.lock:
            if isinstance(self.venue, SimVenue): self.st['sim'] = self.venue.dump()
            self.st['events'] = self.st['events'][-300:]
            self._xp_scan(); self._archive_orders()
            self._persist()

    def _archive_orders(self, keep=300, age_days=3.):
        """8.1: final orders older than a few days move to orders_archive.jsonl (the orders page reads both), so state.json stays small
        even when the harvest ladder re-prices its resting buy many times."""
        o = self.st.get('orders') or {}
        if len(o) <= keep: return
        now = self.clock(); old = [c for c, r in o.items() if r.get('final') and now - float(r.get('placed') or now) > age_days * 86400 and not self._referenced(c)]
        if not old: return
        try:
            with open(f'{self.dir}/orders_archive.jsonl', 'a', encoding='utf-8') as fh:
                for c in old: fh.write(json.dumps(o[c], ensure_ascii=False, default=str) + '\n')
            for c in old: o.pop(c, None)
        except Exception: pass

    def exchange_history(self, force=False):
        """8.1: the sub-account's finished orders on every pair (also those made on the CEX.IO site, before the bot started, or by another
        program), kept in exchange_history.json. Read every 15 minutes; the first read goes back 90 days."""
        if not isinstance(self.venue, RealVenue): return None
        p = f'{self.dir}/exchange_history.json'
        try: H = json.load(open(p, encoding='utf-8'))
        except Exception: H = dict(rows={}, t=0)
        if not force and self.clock() - float(H.get('t') or 0) < 900: return H
        since = int(max(float(H.get('upto') or 0) / 1000. - 86400, self.clock() - 90 * 86400) * 1000)
        try: arch = self.venue.api.orders(self.venue.account, archived=True, since_ms=since) or []
        except Exception as e: H['error'] = str(e)[:160]; H['t'] = self.clock(); return H
        try: opn = self.venue.api.orders(self.venue.account, archived=False) or []
        except Exception: opn = []
        rows = H.get('rows') or {}; mx = float(H.get('upto') or 0)
        for x in list(arch) + list(opn):
            key = str(x.get('orderId') or x.get('clientOrderId') or '')
            if not key: continue
            cid = x.get('clientOrderId'); rec = self.st['orders'].get(cid or '') or {}
            try: ts = float(x.get('serverCreateTimestamp') or x.get('clientCreateTimestamp') or 0)
            except Exception: ts = 0.
            mx = max(mx, ts)
            rows[key] = dict(oid=x.get('orderId'), cid=cid, pair=x.get('pair') or (f"{x.get('currency1')}-{x.get('currency2')}" if x.get('currency1') else PAIR), side=(x.get('side') or '').lower(),
                             type=x.get('orderType'), status=norm_status(x.get('status')), qty=_f(x.get('requestedAmountCcy1') or x.get('amountCcy1')), filled=_f(x.get('executedAmountCcy1'), 0.),
                             price=_f(x.get('price')), avg=_f(x.get('averagePrice')), fee=_f(x.get('feeAmount'), 0.), fee_ccy=x.get('feeCurrency'), t=ts, mine=bool(str(cid or '').startswith('bl')),
                             sleeve=rec.get('sleeve'), open=x in opn)
        if len(rows) > 5000: rows = dict(sorted(rows.items(), key=lambda kv: kv[1].get('t') or 0)[-5000:])
        H = dict(rows=rows, t=self.clock(), upto=mx, n=len(rows))
        try: json.dump(H, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(p + '.tmp', p)
        except Exception: pass
        return H

    def _journal(self, **r):
        """one line of journal.csv. V0.11 stage 2 (S2C, live.safety.event_order): while an event is being applied the line waits for its end, and a
        line that cannot be written (the file is open in Excel, the disk is full) is kept in the books (journal_q) and written before the next
        one: a record never stops the money path."""
        if self._tx_defer(self._journal, (), r): return
        if not self.safe('event_order', True): return self._journal0(**r)
        r = dict(r, _t=self.clock(), _mode=self.st.get('mode')); r['cycle'] = r.get('cycle') or self._cycle(); Q = self.st.get('journal_q') or []
        try:
            while Q: self._journal0(**Q[0]); Q.pop(0)
            self.st.pop('journal_q', None); self._journal0(**r)
        except Exception as e:                                             # locked, full, or saved by another program in an encoding that does not read
            Q.append(r); del Q[:-1000]; self.st['journal_q'] = Q
            nk_ = int(self.clock() // 3600)
            if getattr(self, '_jq_note', None) != nk_: self._jq_note = nk_; self._event('warn', f'יומן העסקאות לא נכתב ({type(e).__name__}: {str(e)[:80]}); {len(Q)} שורות ממתינות וייכתבו כשהקובץ יהיה פנוי. המסחר ממשיך. אם journal.csv פתוח ב-Excel, סגור אותו.', push=True)

    def _tx_defer(self, fn, a, k):
        """S2C (event_order): inside an event that is being applied (_update), a journal line, a life record and a message wait for its end"""
        W = self.__dict__.get('_tx')
        if W is None or self.__dict__.get('_tx_id') != threading.get_ident(): return False          # (another thread's message is no part of this event)
        W.append((fn, a, dict(k))); return True

    def _journal0(self, **r):
        t_ = r.pop('_t', None); m_ = r.pop('_mode', None)
        p = f'{self.dir}/journal.csv'; cols = ['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note', 'cycle']
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f_: head = f_.readline()
            if 'fee' not in head: os.replace(p, f'{self.dir}/journal_70.csv')
            elif 'cycle' not in head:
                # 9.9.3: the decision cycle id (plan['cycle_id']) is a new last column; the old rows are kept with it empty
                try:
                    with open(p, encoding='utf-8', newline='') as f_: old_rows = list(csv.DictReader(f_))
                    with open(p + '.tmp', 'w', encoding='utf-8', newline='') as f_:
                        w_ = csv.DictWriter(f_, fieldnames=cols); w_.writeheader()
                        for r_ in old_rows: w_.writerow({c: r_.get(c, '') or '' for c in cols})
                    os.replace(p + '.tmp', p)
                except Exception: cols = cols[:-1]
        if not r.get('cycle'): r['cycle'] = self._cycle()
        new = not os.path.exists(p)
        with open(p, 'a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols)
            if new: w.writeheader()
            w.writerow({c: r.get(c, '') for c in cols} | {'t': time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock() if t_ is None else float(t_))), 'mode': self.st.get('mode') if t_ is None else m_})

    def _cycle(self):
        """9.9.3: the engine's decision cycle id of the plan in force (plan['cycle_id']), or '' before the engine sends one."""
        try: return str((self.plan or {}).get('cycle_id') or '')
        except Exception: return ''

    def _event(self, kind, text, push=False, code=None, ctx=None, crit=None, cause=None):
        if self._tx_defer(self._event, (kind, text), dict(push=push, code=code, ctx=ctx, crit=crit, cause=cause)): return
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), kind=kind, text=text); self.st['events'].append(e); self.log('live', kind, text)
        if kind in ('halt', 'pause', 'resume'): self._audit('state', dict(ev=kind, code=code, text=str(text)[:200]), fsync=True)      # V0.11 stage 1 (MB1A, T4): M7 replays them after a fallback
        if push:
            t_ = f'כסף אמיתי: {text}' if self.st.get('mode') == 'live' else f'הצללה: {text}'
            # V0.11 F4 (FB-15): a critical push of real money (a halt, a loss cap or the loss stop, dollars with no owner, a dollar drift) goes to
            # the engine's outbox (kept until delivered) when the engine gives notify.critical; any other push, and every push without it, as before
            # (fix round: crit names the critical kind of a push that has no code or a warning's kind: the warn-mode integrity and loss alarms)
            ck_ = (crit or CRIT_CODE.get(code) or CRIT_KIND.get(kind)) if self.st.get('mode') == 'live' else None
            cf_ = getattr(self.notify, 'critical', None) if ck_ else None
            if cf_ is not None: cf_(ck_, t_)
            else: self.notify(t_)
            br_ = getattr(self.notify, 'breach', None) if self.st.get('mode') == 'live' and (cause or code) in INTEGRITY else None      # V0.11 S2D fix round (X3 b)
            if br_ is not None:
                try: br_(cause or code, str(text))
                except Exception: pass
        if code: self._block(code, text, **(ctx or {}))          # 9.9.24: the gate code goes to the block ledger only; the event keeps exactly t, kind, text

    def _block(self, code, text='', sleeve='*', side='*', want_usd=None, got_usd=0., parts=None, every=3600., key=None, extra=None):
        """9.9.24 (safety.gate_codes): one line in <account folder>/blocks/YYYY-MM.jsonl for a gate that stopped or cut an order: the gate's code
        (gapaudit.GATES), the sleeve, the side, the dollars wanted and the dollars that went, the price and the engine's decision cycle.
        Written when the same (code, sleeve) was not seen in the last 5 minutes, and once every `every` seconds while it goes on (hb, with
        the count since the last line). A record only: nothing here can change, delay or fail an order.
        V0.11 stage 1 (H61): key, when given, replaces (code, sleeve) as what makes an episode (one what-would-have-happened record per
        skipped harvest buy); extra adds fields to the line (never over the ones above)."""
        try:
            if not self.safe('gate_codes', True): return
            now = float(self.clock()); B = self.__dict__.setdefault('_blk', {}); k = (str(code), str(sleeve)) if key is None else tuple(str(x_) for x_ in key); b = B.get(k)
            if b is not None and now - b['last'] <= 300:
                b['last'] = now; b['n'] += 1
                if now - b['wrote'] < float(every): return
                hb = True
            else: b = B[k] = dict(first=now, last=now, n=1, wrote=0.); hb = False
            q = self.last_quote or {}
            r = dict(t=round(now, 1), ts=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(now)), acct=self.name, mode=self.st.get('mode'), cycle=self._cycle(), sleeve=str(sleeve), side=str(side), code=str(code),
                     want_usd=None if want_usd is None else round(float(want_usd), 2), got_usd=None if got_usd is None else round(float(got_usd), 2), px=q.get('mid'), text=str(text)[:240])
            if parts: r['parts'] = [str(x) for x in parts]
            if extra: r.update({k_: v_ for k_, v_ in dict(extra).items() if k_ not in r})
            if hb: r.update(hb=True, n=b['n'], since=round(b['first'], 1)); b['n'] = 0
            b['wrote'] = now
            d = f'{self.dir}/blocks'; os.makedirs(d, exist_ok=True)
            with open(f"{d}/{time.strftime('%Y-%m', time.gmtime(now))}.jsonl", 'a', encoding='utf-8') as f_: f_.write(json.dumps(r, ensure_ascii=False, default=str) + '\n')
        except Exception: pass

    # ---------- venues
    def _public(self):
        if self.public is None: self.public = self.api_factory('', '')
        return self.public

    def _build_venue(self):
        m = self.st.get('mode', 'off'); k = self.keys()
        if m == 'live':
            api = self.api_factory(k.get('key', ''), k.get('secret', ''))
            try: api.sync_time()
            except Exception: pass
            self.venue = RealVenue(api, self.account(), self.st.get('limits'), lambda: (self.plan or {}).get('px')); self.venue.learned = self.st.setdefault('limits_learned', {}); self.venue.lookup_fix = bool(self.safe('lookup_window', True))
            g = self.st.get('gtd') or {}
            if g.get('mode') in CX.EXPIRE_MODES: api.expire_mode = g['mode']
            if g.get('ok') is not None: self.venue.gtd = g['ok']
        elif m == 'shadow':
            if self.sim_quote is not None: qf = self.sim_quote; lim = Limits(self.st.get('limits'))
            else:
                pub = self._public(); lim = Limits(self.st.get('limits') or pub.pairs().get(PAIR)); rv = RealVenue(pub, '')
                qf = rv.quote
            fm, ft = self.st.get('fees') or (.0025, .0025)
            self.venue = SimVenue(qf, lim, fm, ft, state=self.st.get('sim'), clock=self.clock)
        else: self.venue = None

    # ---------- control (called from the web page)
    def set_mode(self, mode, confirm=None, usd=None, keep_history=False):
        with self.lock:
            cur = self.st['mode']
            # 8.0: after an upgrade or a move turned real money off, the account can continue from the same start (value, date, deposits)
            prev = dict(started_at=self.st.get('started_at'), start_equity=self.st.get('start_equity'), start_price=self.st.get('start_price'), flows=list(self.st.get('flows') or []),
                        flows_v80=self.st.get('flows_v80')) if (keep_history and mode == 'live' and self.st.get('resume_live')) else None
            if mode not in ('off', 'shadow', 'live'): return dict(ok=False, error='מצב לא מוכר')
            if mode == cur:
                if self.st.pop('pending_mode', None): self._event('mode', 'החלפת המצב שהמתינה לביטולים בוטלה: המצב נשאר ' + {'off': 'כבוי', 'shadow': 'הצללה', 'live': 'כסף אמיתי'}[mode] + '. העצירה נשארת עד "המשך מסחר".', push=True); self.save()
                return dict(ok=True, mode=mode)
            if mode == 'live':
                k = self.keys()
                if not (k.get('key') and k.get('secret') and self.account()): return dict(ok=False, error='חסרים מפתח, סוד או מזהה תת-חשבון')
                if not _consent('live_on', confirm): return dict(ok=False, error=_consent_err('live_on'), need_confirm=CONFIRM)
                try: RealVenue(self.api_factory(k['key'], k['secret']), self.account(), self.st.get('limits')).balances()
                except Exception as e: return dict(ok=False, error=f'לא ניתן לקרוא את היתרה בתת-החשבון: {e}')
            self._cancel_all_bot('החלפת מצב')
            if self.safe('cancel_verify', True) and self.venue is not None:
                # 9.9.2: the books of the old mode are wiped only once the exchange shows none of the bot's orders open (9.9.1 wiped them at once,
                # so an order whose cancel failed kept living on the exchange with nobody tracking it)
                try: still = [o['cid'] for o in self.venue.open_orders() if o.get('cid') in self.st['orders'] and not (self.st['orders'][o['cid']].get('external') and self.safe('keep_external', True))]
                except Exception as e: still = None; err_ = str(e)[:120]
                if (still is None or still) and self.safe('mode_halt_pending', True):
                    # 9.9.3 (Z9): the request stops trading at once (a blocking halt, so no new order and the cancels are sent again on every
                    # step) and the mode changes by itself once the exchange shows none of the bot's orders open. 9.9.2 refused and kept trading.
                    nm = {'off': 'כבוי', 'shadow': 'הצללה', 'live': 'כסף אמיתי'}[mode]
                    self.st['pending_mode'] = dict(mode=mode, usd=usd, prev=prev, t=self.clock(), why=('בדיקה מול הבורסה נכשלה' if still is None else f'{len(still)} פקודות עדיין פתוחות'))
                    self.halt('manual', f'החלפת מצב ל"{nm}" ממתינה לאישור הבורסה על ביטול הפקודות', cancel=False)
                    self.save(); self._publish(self.last_quote)
                    return dict(ok=False, pending=True, open=(still or [])[:10],
                                error=(f'המסחר נעצר מיד. ' + (f'{len(still)} פקודות של הבוט עדיין פתוחות בבורסה' if still else f'לא ניתן לבדוק מול הבורסה ({err_})') +
                                       f'; הבוט שולח את הביטולים שוב בכל צעד, והמצב יוחלף ל"{nm}" לבד ברגע שהבורסה תאשר. לביטול הבקשה: "המשך מסחר".'))
                if still is None: self.save(); return dict(ok=False, error=f'לא ניתן לבדוק מול הבורסה שהפקודות של הבוט בוטלו ({err_}). המצב לא הוחלף; נסה שוב בעוד דקה.')
                if still: self.save(); return dict(ok=False, error=f'{len(still)} פקודות של הבוט עדיין פתוחות בבורסה (בקשות ביטול נשלחו). המצב לא הוחלף כדי לא לאבד אותן; נסה שוב בעוד דקה.', open=still[:10])
            return self._switch_mode(mode, cur, usd, prev)

    def _switch_mode(self, mode, cur, usd, prev):
        """The mode change itself, once the old mode's orders are confirmed closed (called with the lock held)."""
        with self.lock:
            # 9.9.5: a switch that fails (no quote, no balance, no pair limits) changes nothing: the books, the halts (a twin halt too),
            # the twin anchor and the venue are put back as they were (9.9.4 left them wiped, so a failed switch also lifted every halt)
            snap_ = dict(self.st); ta_ = self._twin_after; venue_ = self.venue; bal_ = self.last_bal
            def undo_():
                self.st.clear(); self.st.update(snap_); self._twin_after = ta_; self.venue = venue_; self.last_bal = bal_
            # V0.11 S2B third fix round (live.safety.cap_unknown_waits): the balance of the old mode's money goes before the mode does: a bar that began right after
            # the click read the paper balance and labelled its decision as made for the real money
            if self.safe('cap_unknown_waits', True): self.last_bal = None
            self.st.pop('pending_mode', None)
            lost_ = [c for c, r in self.st['orders'].items() if r.get('lost')]       # 9.9.5: reported once the switch worked (a failed one keeps them)
            fresh = mode == 'live' and not (prev and prev.get('started_at') and prev.get('start_equity')) and self.safe('fresh_start_flows', True)
            twin_ = any(h['kind'] == 'twin' for h in self.st['halts'])
            if not (prev and prev.get('started_at') and prev.get('start_equity')):
                for k_ in ('div_offset', 'div_raw', 'div_raw_t', 'div_raw_pa', 'div_basis') + (('divergence_pct', 'divergence_core', 'div_from') if self.safe('div_perf_base', True) else ()): self.st.pop(k_, None)     # 9.9.5: a new start, a new twin: no old offset (S2F: and no old gap)
            self.st.update(mode=mode, orders={}, chases={}, halts=[], pauses={}, started_at=None, start_equity=None, core=dict(btc=0., target=None, day=None, pending=False),
                           bid=dict(state='idle', lot=0., last_window=None), swing=dict(state='idle', lot=0., last_at=None), sim=None, lab=dict(lots={}, targets={}, lot=0.), leftover={})
            if self.safe('fit_min', True): self.st.pop('dormant', None)       # B3 fix round: the sizes of the old mode's account say nothing of the new one
            if mode == 'shadow':
                lim = None; fees = None
                try:
                    pub = self._public(); lim = pub.pairs().get(PAIR)
                except Exception: lim = snap_.get('limits')       # 9.9.5: keep the limits already known
                k = self.keys(); start_usd = float(usd or self.cfg.get('shadow_usd') or 100.); start_btc = 0.
                if k.get('key') and k.get('secret') and self.account():
                    try:
                        api = self.api_factory(k['key'], k['secret']); rv = RealVenue(api, self.account()); b = rv.balances(); fees = list(rv.fee()); self.st['fees_known'] = rv.fee_known
                        if usd is None and (b['USD']['total'] > 0 or b['BTC']['total'] > 0): start_usd, start_btc = b['USD']['total'], b['BTC']['total']
                    except Exception as e: self._event('warn', f'הצללה בלי קריאת היתרה האמיתית: {type(e).__name__}')
                self.st.update(limits=lim, fees=fees, sim=dict(bal={'USD': start_usd, 'BTC': start_btc}, ords={}))
                self.st['core']['btc'] = start_btc
            try: self._build_venue()
            except Exception as e:
                undo_(); return dict(ok=False, error=f'לא ניתן להכין את המצב החדש: {e}')
            if self.venue is not None:
                try:
                    try: q = self.venue.quote()
                    except Exception:
                        px_ = (self.plan or {}).get('px')
                        if mode != 'live' or not px_: raise
                        q = dict(bid=px_, ask=px_, last=px_, mid=px_, t=self.clock(), src='bitstamp')      # 7.1: start value from the engine price if CEX.IO limits requests
                    b = self.venue.balances(); self.st['start_equity'] = b['USD']['total'] + b['BTC']['total'] * q['mid']
                    # 8.2.1: the harvest ladder keeps its lots across a restart or a restore, so their BTC is not the core's (8.1-8.2 gave it to both)
                    self.st['core']['btc'] = max(b['BTC']['total'] - self.hv_btc(), 0.)
                    if self.safe('manual_reset', True): self._manual_restart(mode, b['BTC']['total'])      # V0.11 (S0-03)
                    elif mode == 'live': self.st.pop('manual_live', None)      # B3 fix round: a live start with the switch off ends the live copy kept aside
                    self.st['start_price'] = q['mid']
                except Exception as e:
                    undo_(); return dict(ok=False, error=f'לא ניתן לקרוא יתרה ומחיר: {e}')
            if twin_: self._twin_lifted()      # 9.9.5: the mode change clears the halts, a twin halt too (only once the new mode really works)
            if lost_: self._event('warn', f'{len(lost_)} פקודות של הבוט נעלמו ממעקב ולא נמצאו בבורסה ({", ".join(lost_[:3])}). בדוק באתר שאין פקודה פתוחה של הבוט.', push=True)
            if self.venue is not None:
                self.st['started_at'] = self.clock()
                if fresh:
                    # 9.9.3 (K9): a fresh live start begins with no deposits or withdrawals; the earlier run's are kept apart (9.9.2 counted them again)
                    old_f = list(self.st.get('flows') or [])
                    if old_f: self.st['flows_prev'] = ((self.st.get('flows_prev') or []) + old_f)[-200:]
                    self.st.update(flows=[], flow_ref=None, flow_fills=[], flow_cand=None, flows_v80=True)
                    for k_ in ('usd_drift', 'usd_carry', 'core_idx'): self.st.pop(k_, None)      # V0.11 (S0-09, S0-12): they start again with the books
                if prev and prev.get('started_at') and prev.get('start_equity'):
                    self.st.update(started_at=prev['started_at'], start_equity=prev['start_equity'], start_price=prev['start_price'] or self.st.get('start_price'), flows=prev['flows'], flows_v80=prev['flows_v80'])
                    self._event('mode', 'החשבון ממשיך מנקודת ההתחלה הקודמת (' + time.strftime('%Y-%m-%d %H:%M', time.gmtime(prev['started_at'])) + ')')
                    try:                         # money that came in or went out while trading was off: against the last line of the value log
                        with open(f'{self.dir}/equity.csv', encoding='utf-8') as f_: last = list(csv.DictReader(f_))[-1]
                        d_ = self.flow_of(float(last['usd']), float(last['btc']), b['USD']['total'], b['BTC']['total'], q['mid'], b['USD']['total'] + b['BTC']['total'] * q['mid'])
                        if d_: self._record_flow(d_, self.clock(), 'נמצאה בהמשך אחרי הפסקה')
                    except Exception: pass
                if mode == 'live': self.st.pop('resume_live', None)
                if mode == 'live':
                    # 9.9.5 (twin_guard): a copy that was off or in shadow sent no real order, so only orders sent after it turns live point to a
                    # second copy; what is open now is a leftover (of an earlier run or of a copy closed meanwhile) and is handled as stale
                    self._twin_after = max(self._twin_after, self.clock())
                    for o in self.venue.open_orders():
                        if o.get('cid'): self._adopt(o, baseline=True)
                    self._test_thread = threading.Thread(target=self.test_connection, kwargs=dict(trade=True), daemon=True); self._test_thread.start()
            self._event('mode', {'off': 'כבוי', 'shadow': 'הצללה: מסחר מדומה על מחירי CEX.IO', 'live': 'כסף אמיתי הופעל'}[mode], push=True); self.save(); self._publish(self.last_quote)
            return dict(ok=True, mode=mode)

    def _manual_restart(self, mode, total):
        """V0.11 (S0-03, safety.manual_reset): a mode change starts the books again from the exchange, and the core took every BTC there less
        the harvest's, while the manual lot (bought by the user on the bot's page, kept as his) stayed on top of it: 0.0003 + 0.0003 = 0.0006
        on the exchange read as 0.0009 in the books after off -> live, a balance mismatch that never cleared (in mode entry a buy block for
        good). The manual lot now comes out of the core's share, capped by what the exchange holds; the user's keep stays his. Shadow trades a
        copy: the live manual dict waits in st['manual_live'] and comes back (capped) at the next live start, so live -> shadow -> live keeps it.
        B3 fix round: every live start ends the copy kept aside, a start with the switch off too (set_mode); before, one kept from an earlier
        shadow came back at a much later live -> shadow -> live and took BTC the core managed as the user's kept lot again."""
        if mode == 'shadow': src = self.st.setdefault('manual_live', dict(self.st.get('manual') or {}))
        else:
            src = self.st.pop('manual_live', None)
            if src is None: src = self.st.get('manual') or {}
        room = max(float(total or 0.) - self.hv_btc(), 0.); lot = min(max(float(src.get('lot') or 0.), 0.), room)
        self.st['manual'] = dict(src, lot=lot, keep=min(max(float(src.get('keep') or 0.), 0.), lot))
        self.st['core']['btc'] = max(room - lot, 0.)

    def _manual_after_liq(self, b):
        """V0.11 (S0-03, safety.manual_reset): after the emergency sale only the BTC that the website's own open sells still hold is left on the
        exchange (keep_external: they are not cancelled); that is the manual lot now (it goes when they fill). V0.10 zeroed the core and the
        range, swing and lab lots and left the manual lot as it was: books 0.0003 against 0 on the exchange for good. The lab's lots go too."""
        ext_ = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in self.st['orders'].values() if r.get('external') and not r.get('final') and r.get('side') == 'sell')
        tot_ = float((((b or {}).get('BTC') or {}).get('total')) or 0.); m0_ = self.st.get('manual') or {}; lot = float(min(ext_, tot_))
        self.st['manual'] = dict(m0_, lot=lot, keep=min(max(float(m0_.get('keep') or 0.), 0.), lot)); self.st['lab'].update(lot=0., lots={})

    def set_limit_only(self, on):
        with self.lock: self.st['limit_only'] = bool(on); self._event('mode', 'מצב limit בלבד ' + ('הופעל' if on else 'כובה')); self.save(); return dict(ok=True)

    # ---------- 9.9.15: warnings instead of automatic halts, and an override for every stop
    def halt_mode(self):
        m = self.st.get('halt_mode') or os.environ.get('BOT_HALT_MODE') or self.cfg.get('auto_halt') or 'warn'
        return m if m in ('stop', 'entry') else 'warn'       # V0.06: 'entry' = an automatic halt blocks new buys only; exits go on

    def set_halt_mode(self, mode):
        with self.lock:
            if mode not in ('warn', 'stop', 'entry'): return dict(ok=False, error='warn, entry או stop')
            self.st['halt_mode'] = mode; self._event('mode', 'מה שהבוט מוצא לבד: ' + ('אזהרה בלבד, המסחר ממשיך' if mode == 'warn' else 'חוסם קניות חדשות, יציאות מותרות' if mode == 'entry' else 'עוצר את המסחר (כמו עד 9.9.14)'), push=True)
            if mode == 'warn': self._halts_to_warnings()
            self.save(); return dict(ok=True, halt_mode=mode)

    def _pauses(self):
        """The pauses that hold now: all of them, less the ones the user overrode."""
        return {k: v for k, v in (self.st.get('pauses') or {}).items() if not self._ov('pause_' + k)}

    def _ov(self, key):
        """True while the user's override of this stop holds."""
        try: return float((self.st.get('overrides') or {}).get(key) or 0) > self.clock()
        except Exception: return False

    def override(self, key, hours=24., off=False):
        """The user cancels one stop (a pause, an entry block, the harvest loss cap) for `hours`, or takes the override back."""
        with self.lock:
            if key not in OVERRIDES: return dict(ok=False, error='חסימה לא מוכרת')
            O = self.st.setdefault('overrides', {})
            if off: O.pop(key, None); self._event('mode', f'ביטול החסימה הוסר: {OVERRIDES[key]} חוסם שוב כרגיל')
            else:
                h = min(24. * 30, max(.25, float(hours or 24.))); O[key] = self.clock() + h * 3600
                if key == 'hv_stop': self._hv()['stop_buys'] = None
                self._event('mode', f'ביטלת חסימה ל-{h:g} שעות: {OVERRIDES[key]}. הבוט ממשיך לסחור למרות זה.', push=True)
            self.save(); return dict(ok=True, overrides=O)

    def _warn(self, kind, reason, push=True, crit=None):
        """An automatic halt in warn mode: one warning per kind (not again for a day after it was dismissed), nothing cancelled, nothing blocked.
        V0.11 F4 fix round (FB-15): crit = the critical kind of its push (warn mode's integrity and loss alarms go to the engine's outbox)."""
        W = self.st.setdefault('warnings', {})
        if kind in W: W[kind].update(reason=reason, last=self.clock()); return
        if float((self.st.get('warn_snooze') or {}).get(kind) or 0) > self.clock(): return
        W[kind] = dict(kind=kind, reason=reason, t=self.clock(), last=self.clock())
        self._event('warn', f'אזהרה (המסחר ממשיך): {reason}. {WARN_RISK.get(kind, "")}', push=push, crit=crit, cause=kind); self.save()

    def dismiss_warning(self, kind=None, hours=24.):
        with self.lock:
            W = self.st.setdefault('warnings', {}); ks = [kind] if kind else list(W)
            for k in ks:
                if k in W:
                    W.pop(k); self.st.setdefault('warn_snooze', {})[k] = self.clock() + float(hours or 24.) * 3600
                    if k == 'twin': self._twin_lifted()
                    if k == 'balance': self._streak = 0
            self.save(); return dict(ok=True, warnings=W)

    def _warn_conv(self, h):
        """True for a stored halt that warn mode turns into a warning. V0.11 (S0-11, live.safety.twin_entry_always): an entry-only twin block
        stays a block (another copy sizing its buys on the same balance doubles them)."""
        if h.get('kind') not in HALT_AUTO: return False
        return not (h.get('kind') == 'twin' and h.get('entry_only') and self.safe('twin_entry_always', True))

    def _halts_to_warnings(self):
        """Warn mode: a halt of an automatic kind that is still stored (raised by an earlier version, or before the mode changed) becomes a
        warning, so the account trades again without a phrase. V0.11 (S0-11, live.safety.twin_entry_always): a twin halt becomes an entry-only
        block instead (new buys wait, sells and exits go on), which ends 30 minutes after the other copy's last new order or with "המשך מסחר"."""
        if self.safe('twin_entry_always', True):
            for h in self.st.get('halts') or []:
                if h.get('kind') == 'twin' and not h.get('entry_only'):
                    h['entry_only'] = True; h['last'] = self.clock()
                    if self._halt_now and self._halt_now[0] == 'twin': self._halt_now = None
                    self._event('mode', 'עותק נוסף של הבוט על החשבון: העצירה הפכה לחסימת קניות חדשות בלבד (מכירות ויציאות ממשיכות)', push=True)
        hs = [h for h in self.st.get('halts') or [] if self._warn_conv(h)]
        if not hs: return 0
        self.st['halts'] = [h for h in self.st['halts'] if not any(h is x for x in hs)]
        for h in hs:
            if h['kind'] == 'twin': self._twin_lifted()
            self.st.setdefault('warnings', {})[h['kind']] = dict(kind=h['kind'], reason=h.get('reason'), t=h.get('t'), last=self.clock(), was_halt=True)
        self._streak = 0; self._halt_now = None
        self._event('warn', f"{len(hs)} עצירות אוטומטיות הפכו לאזהרות: המסחר ממשיך. " + ' · '.join(WARN_HE.get(h['kind'], h['kind']) for h in hs), push=True); return len(hs)

    def stops(self):
        """Everything that stops or limits this account NOW, each with how to cancel it: halts, pauses, entry blocks, the harvest loss cap,
        and the warnings (which stop nothing)."""
        out = []
        for h in self.st.get('halts') or []: out.append(dict(type='halt', key=h['kind'], text=h.get('reason'), cancel='resume', stops=True))
        for k, v in (self.st.get('pauses') or {}).items(): out.append(dict(type='pause', key='pause_' + k, text=v, cancel='override', stops=not self._ov('pause_' + k), overridden=self._ov('pause_' + k)))
        rw = self._risk_block_why() if hasattr(self, '_risk_block_why') else None
        if rw: out.append(dict(type='entry', key='risk', text=rw, cancel='override', stops=not self._ov('risk'), overridden=self._ov('risk')))
        if self.st.get('dq_entry'): out.append(dict(type='entry', key='dq_entry', text='איכות הנתונים: ' + str(self.st['dq_entry']), cancel='override', stops=not self._ov('dq_entry'), overridden=self._ov('dq_entry')))
        if not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True): out.append(dict(type='entry', key='sync', text=OVERRIDES['sync'], cancel='override', stops=not self._ov('sync'), overridden=self._ov('sync')))
        sb = (self.st.get('harvest') or {}).get('stop_buys')
        if sb: out.append(dict(type='entry', key='hv_stop', text='קציר טווח: ' + str(sb), cancel='override', stops=True))
        try: lb_ = [b for b in ((self._lessons(raw=True) or {}).get('blocks') or []) if isinstance(b, dict)]       # 9.9.24: lessons in force that block new buys
        except Exception: lb_ = []
        if lb_: out.append(dict(type='entry', key='lessons', text='מעגל הטעויות: ' + ' · '.join(f"{b.get('id')} ({SLEEVE_HE.get(b.get('sleeve'), 'כל המסלולים')}): {b.get('why')}" for b in lb_[:5]), cancel='override', stops=not self._ov('lessons'), overridden=self._ov('lessons')))
        for k, w in (self.st.get('warnings') or {}).items(): out.append(dict(type='warning', key=k, text=w.get('reason'), risk=WARN_RISK.get(k), cancel='dismiss', stops=False))
        return out

    def halt(self, kind, reason, cancel=True):
        # V0.11 (S0-11, live.safety.twin_entry_always): another copy of the bot on this account is at least an entry block in every mode. In warn
        # mode it was only a warning, so two bots sized their buys on one balance (double buys, exposure above V7); it now takes the entry branch
        twe_ = kind == 'twin' and self.halt_mode() == 'warn' and self.safe('twin_entry_always', True)
        if kind in HALT_AUTO and self.halt_mode() == 'warn' and not twe_:
            with self.lock: self._warn(kind, reason, crit=CRIT_WARN.get(kind))       # V0.11 F4 fix round (FB-15): critical in warn mode too
            return
        if kind in HALT_AUTO and (self.halt_mode() == 'entry' or twe_):
            # V0.06 (the research: the books and the exchange disagree, an order the bot did not send, another copy): new buys are blocked
            # and the bot's resting buys are cancelled; sells and exits go on. The block ends 30 minutes after the cause was last seen.
            with self.lock:
                self._warn(kind, reason); h_ = next((h for h in self.st['halts'] if h['kind'] == kind and h.get('entry_only')), None)
                if h_: h_['last'] = self.clock(); return
                self.st['halts'].append(dict(kind=kind, reason=reason, t=self.clock(), last=self.clock(), entry_only=True))
                if cancel: self._cancel_all_bot(reason, keep=lambda r: r.get('side') == 'sell')
                self._event('halt', f'חסימת קניות: {reason} (מכירות ויציאות ממשיכות)', push=True, cause=kind); self.save()
            return
        # 9.9.2: the flag is set before waiting for the lock, so a step that is busy on the network places nothing new after this moment
        if kind in HALT_BLOCK: self._halt_now = (kind, reason)
        with self.lock:
            # from here on the halt list itself carries it. 9.9.3 (Z11/Z13): only the halt of the kind that set the flag clears it; the step's own
            # halt('expect') under the expectation floor cleared a stop pressed meanwhile in 9.9.2, and the rest of that step could still send orders
            if not self.safe('halt_flag_by_kind', True) or (self._halt_now and self._halt_now[0] == kind): self._halt_now = None
            if kind == 'twin' and self.safe('twin_entry_always', True):
                # V0.11 (S0-11 fix round): stop mode, and another copy is seen again: a twin block stored as entry-only (made in warn or entry mode)
                # becomes the halt that stops everything, as stop mode does when it finds the copy itself (until now it stayed a buy block for good)
                ex_ = next((h for h in self.st['halts'] if h['kind'] == kind and h.get('entry_only')), None)
                if ex_ is not None: self.st['halts'] = [h for h in self.st['halts'] if h is not ex_]
            if any(h['kind'] == kind for h in self.st['halts']):
                # 9.9.2: pressing stop again sends the cancels again (9.9.1 returned here and sent nothing)
                if cancel and kind in HALT_BLOCK and self.safe('cancel_verify', True): self._cancel_all_bot(reason, resend=True); self.save()
                return
            self.st['halts'].append(dict(kind=kind, reason=reason, t=self.clock()))
            if cancel and kind in HALT_BLOCK: self._cancel_all_bot(reason)
            self._event('halt', f'עצירה: {reason}', push=True, cause=kind); self.save()

    def flag_halt(self, kind='manual', reason=''):
        """9.9.3: sets the early stop flag only, without waiting for the lock, so the engine's general stop can mark every account first and
        then call halt() on each (until halt() runs, _place refuses every order but the emergency sale)."""
        if kind in HALT_BLOCK: self._halt_now = (kind, reason)

    def cancel_all_bot_orders(self, reason='יציאה מסודרת של המנוע', timeout=20.):
        """9.9.3: for an orderly exit of the engine: a cancel for every order of the bot (website orders stay), then one check against the
        exchange. The sleeves place their orders again after the next start: a core trade that was being chased stays pending, a range buy
        whose order was cancelled here is placed again in the same window. Returns what was sent and what is still open.
        9.9.3 batch C7 (review): the orders that protect or close a position stay on the exchange (safety.exit_keep_stops: a swing's Stop Limit,
        which rests there since 7.8 'so it works even if this computer is off'; safety.exit_keep_tp: the resting take-profit sells of the
        harvest, swing and range sleeves). Only buys and chased trades are cancelled. From the first cancel on, no new order is placed
        (safety.exit_hold_s, but the emergency sale), so a step between the cancels and the end of the process cannot place them again."""
        hold_ = float(self.safe('exit_hold_s', 120) or 0)
        if hold_ > 0: self._exit_until = self.clock() + hold_
        if not self.lock.acquire(timeout=timeout): return dict(ok=False, error='המבצע עסוק (המנעול לא התפנה)')
        try:
            if self.venue is None or self.st.get('mode') == 'off': return dict(ok=True, sent=0, still_open=[])
            if self._chase_of('core'): self.st['core']['pending'] = True
            b = self.st['bid']
            if b.get('state') == 'resting':
                r_ = self.st['orders'].get(b.get('cid') or '')
                if r_ is not None and not r_.get('final'): r_['shutdown_cancel'] = True
            keep = self._exit_keep if (self.safe('exit_keep_stops', True) or self.safe('exit_keep_tp', True)) else None
            tg_ = [r for r in self._cancel_targets() if not (keep and keep(r))]; kept = [r['cid'] for r in self._cancel_targets() if keep and keep(r)]
            n = len(tg_); self._cancel_all_bot(reason, resend=True, keep=keep)
            failed = [r['cid'] for r in tg_ if r.get('cancel_err')]
            try: still = [o['cid'] for o in self.venue.open_orders() if o.get('cid') in self.st['orders'] and not (self.st['orders'][o['cid']].get('external') and self.safe('keep_external', True))
                          and o.get('cid') not in kept]
            except Exception as e: still = None; self._event('warn', f'יציאה: לא ניתן לבדוק מול הבורסה שהפקודות בוטלו ({str(e)[:100]})', push=True)
            if still: self._event('warn', f'יציאה: {len(still)} פקודות של הבוט עדיין פתוחות בבורסה אחרי בקשת הביטול. בדוק באתר.', push=True)
            if kept: self._event('cancel', f"יציאה: {len(kept)} פקודות שמגינות על פוזיציה או מממשות אותה (סטופ, מכירה ביעד) נשארות בבורסה ופועלות גם כשהבוט כבוי ({', '.join(kept[:4])})", push=True)
            self.save()
            return dict(ok=not failed and still == [], sent=n, failed=failed, still_open=still, kept=kept)
        finally: self.lock.release()

    def _exit_keep(self, r):
        """9.9.3 batch C7: an order the orderly exit leaves on the exchange: a sell that is a stop (Stop Limit), or a resting take-profit
        sell of the harvest, swing or range sleeve (not a chased trade). Buys and chased trades add or change exposure and are cancelled."""
        if r.get('side') != 'sell': return False
        if self.safe('exit_keep_stops', True) and (r.get('stop') or r.get('type') == 'Stop Limit'): return True
        return bool(self.safe('exit_keep_tp', True) and not r.get('chase') and r.get('sleeve') in ('harvest', 'swing', 'bid'))

    def resume(self, kind=None, confirm=None):
        with self.lock:
            why = self.not_trading_reason()                  # 8.0: 7.9 answered "resumed" even with no keys and the mode off, so pressing it did nothing visible
            if why and not self.st['halts']: return dict(ok=False, error=why)
            had = bool(self.st['halts']); old_ = list(self.st['halts'])
            if self.safe('resume_needs_kind', True):
                # 9.9.2: a balance or unknown-order halt means the books and the exchange disagree; it is lifted only with its phrase
                ok_hard = _consent('resume', confirm); ok_twin = _consent('twin', confirm)
                if not self.safe('halt_phrases', self.halt_mode() == 'stop'): ok_hard = ok_twin = True      # 9.9.15: every halt is lifted by the button alone (the phrases only in stop mode)
                lift = lambda h: (kind is None or h['kind'] == kind) and (h.get('entry_only') or h['kind'] not in HALT_HARD or (ok_twin if h['kind'] == 'twin' else ok_hard))
                kept = [h for h in self.st['halts'] if not lift(h)]
                if had and len(kept) == len(self.st['halts']) and any(h['kind'] in HALT_HARD for h in kept):
                    if any(h['kind'] == 'twin' for h in kept):
                        return dict(ok=False, error=f'העצירה היא בגלל עותק נוסף של הבוט על אותו חשבון. סגור את העותק השני ואז אשר בלחיצה ({TWIN_CONFIRM})', need_confirm=TWIN_CONFIRM)
                    return dict(ok=False, error=f'העצירה היא בגלל אי-התאמה ליתרה או פקודה לא מוכרת. בדוק את היתרה בבורסה ואז אשר בלחיצה ({RESUME_CONFIRM})', need_confirm=RESUME_CONFIRM)
                if any(h['kind'] == 'twin' for h in self.st['halts']) and not any(h['kind'] == 'twin' for h in kept): self._twin_lifted()
                self.st['halts'] = kept
            else:
                kept = [h for h in self.st['halts'] if kind and h['kind'] != kind]
                if any(h['kind'] == 'twin' for h in self.st['halts']) and not any(h['kind'] == 'twin' for h in kept): self._twin_lifted()
                self.st['halts'] = kept
            self._streak = 0
            if self.st.get('pending_mode') and not any(h['kind'] == 'manual' for h in self.st['halts']):
                pm_ = self.st.pop('pending_mode'); self._event('mode', f"החלפת המצב ל-{pm_.get('mode')} שהמתינה לביטולים בוטלה, כי המסחר חודש", push=True)
            if had: self._event('resume', 'המסחר חודש ידנית' + (f" (נשארו: {', '.join(h['kind'] for h in self.st['halts'])})" if self.st['halts'] else ''), push=True)
            if had: why = self.not_trading_reason()        # 9.9.5: the note says what is true after the lift (9.9.4 repeated the halt that was just lifted)
            # V0.10: what was lifted, so a page does not say "done" when there was nothing to lift
            lifted = [h['kind'] for h in old_ if h not in self.st['halts']]
            if self._en('states') != 'off':                # V0.11 S2A fix round (M3): the owner's resume is the record's consent ticket (a record only)
                try: self._states_owner_resume()
                except Exception: self.log('live states resume', traceback.format_exc()[-300:])
            self.save(); return dict(ok=True, note=why, halts=[h['kind'] for h in self.st['halts']], lifted=lifted) if why else dict(ok=True, halts=[h['kind'] for h in self.st['halts']], lifted=lifted)

    def _core_retry(self, ch, after_s):
        """9.9.8: a core chase that ended without its quantity is asked again after after_s seconds (not only at the next daily decision)."""
        if ch.get('sleeve') == 'core' and self.safe('core_retry', True):
            self.st['core'].update(pending=False, gap_usd=self.st['core'].get('gap_usd') or .01, recheck_at=self.clock() + after_s)

    def explain(self, q=None):
        """9.9.8: one answer to "why does the real account hold what it holds now": the target, what the core wants and holds in dollars,
        and ONE state with its reason. dict(state, text, target, eq_used, want_usd, held_usd, gap_usd, min_usd)."""
        q = q or self.last_quote or {}; px = q.get('mid'); c = self.st.get('core') or {}; o = dict(state=None, text=None)
        nt = self.not_trading_reason()
        if nt: return dict(o, state='not_trading', text=nt)
        if not px: return dict(o, state='no_price', text='אין מחיר עדכני מהבורסה.')
        if self.mod_off('core'):          # V0.11 stage 2 (S2E): said as it is, and no "under V7's target" alarm (no gap_usd)
            h_ = float(c.get('btc') or 0.) * px
            return dict(o, state='module_shadow', target=c.get('target'), held_usd=round(h_, 2), text=f"העברת את הליבה לצל: היעד של V7 ממשיך להיות מחושב ונרשם, ובכסף אמיתי הליבה לא מחזיקה ביטקוין" + (f" (נשארו {h_:.2f}$ שנמכרים)." if h_ >= 1. else '.'))
        tw = (self.plan or {}).get('twin')
        if not tw:
            cap = self.capital(); wt = (self.plan or {}).get('waiting')
            if wt: return dict(o, state='waiting_data', text=str(wt))
            return dict(o, state='no_twin', text=('אין עדיין החלטה של V7 לחשבון הזה, ולכן הליבה וקניית הטווח לא פועלות. ' +
                        ('הסיבה: אין הון רשום לחשבון (שווי התחלתי והפקדות). הפקד, או רשום הפקדה בטבלת "כסף שנכנס ויצא".' if not cap else 'התוכנית הראשונה מגיעה עם הנר הבא של 5 דקות.')))
        t = c.get('target')
        if t is None: return dict(o, state='no_target', text='ממתין להחלטה היומית הראשונה של V7.')
        try:
            # V0.08: against the engine's own decision day when the plan carries one (the core's record lagging the plan is the fault), else the clock
            day_t = lambda d_: time.mktime(time.strptime(str(d_)[:10], '%Y-%m-%d')) - time.timezone
            ref_ = day_t(tw['decision_day']) if tw.get('decision_day') else self.clock()
            age_d = (ref_ - day_t(c['day'])) / 86400. if c.get('day') else 0.
        except Exception: age_d = 0.
        if age_d > 2.5:
            # V0.08: a core decision days old (13.12: 29.11's, carried over from another install) is not shown as today's gap
            return dict(o, state='stale_decision', day=c.get('day'), text=f"ההחלטה האחרונה של הליבה היא מיום {c.get('day')}, לפני {age_d:.0f} ימים: הליבה מחכה להחלטה של היום מהמנוע (אחרי ההכנה היומית). "
                        'אם ההודעה הזו נשארת יותר משעה, ההחלטה היומית לא מגיעה: ראה "בריאות" ו"יומן".')
        try: eq = float(self.eq_used(q) or 0.)
        except Exception: eq = 0.
        try: mn = float(self.venue.limits().min_usd(px))
        except Exception: mn = 10.
        sc = float(self.core_scale() or 1.) * float(self.dial() or 1.); want = float(t) * sc * eq; held = float(c.get('btc') or 0.) * px; gap = want - held
        o.update(target=float(t), day=c.get('day'), eq_used=round(eq, 2), want_usd=round(want, 2), held_usd=round(held, 2), gap_usd=round(gap, 2), min_usd=round(mn, 2), scale=round(sc, 3))
        head = f"יעד הליבה של V7 ליום {c.get('day')}: {float(t) * 100:.0f}%" + (f" (אחרי התאמות: {float(t) * sc * 100:.0f}%)" if abs(sc - 1) > 1e-9 else '') + f" מתוך {eq:.2f}$ = {want:.2f}$. מוחזק: {held:.2f}$. "
        if eq <= 0: return dict(o, state='no_equity', text='אין הון לליבה: כל החשבון מוקצה לשרוול הקציר. הקטן את תקציב הקציר כדי שהליבה תפעל.')
        if eq * .25 < .5 * mn and held < .5 * mn:
            # 9.9.16 (found in the export: most of a small account in the harvest, the core left with less than one minimum order): one whole step of V7 (25
            # points) is smaller than half the exchange's minimum order, so the core can never trade, whatever V7 decides
            hvb = float(((self.st.get('harvest') or {}).get('real') or {}).get('budget_in') or (self.st.get('harvest') or {}).get('budget') or 0.) if (self.st.get('harvest') or {}).get('mode') in ('real', 'paused') else 0.
            return dict(o, state='too_small', need_usd=round(2 * mn, 2), text=head + f"ההון של הליבה קטן מדי כדי לסחור: צעד שלם של V7 (25%) שווה {eq * .25:.2f}$, והמינימום של הבורסה הוא {mn:.2f}$. הליבה תתחיל לסחור כשההון שלה יהיה {2 * mn:.0f}$ לפחות."
                        + (f" {hvb:.2f}$ מהחשבון מוקצים לקציר הטווח; הקטנת התקציב שלו מפנה הון לליבה." if hvb > 0 else ''))
        ch = next((x for x in (self.st.get('chases') or {}).values() if x.get('sleeve') == 'core'), None)
        if ch:
            if ch.get('no_usd_why'): return dict(o, state='no_free_usd', text=head + 'הקנייה ממתינה: ' + ch['no_usd_why'])
            tail = 'לימיט במחיר הטוב, ואחרי 4 שעות השארית מיד.'
            if self.st.get('limit_only'):
                tail = 'מצב "לימיט בלבד": רק פקודות לימיט, בלי פקודה מיידית אחרי 4 שעות.'; lc = self._lo_cost(ch, px)
                if lc is not None:
                    hrs = (self.clock() - float(ch['lo_t'])) / 3600
                    tail += f" הפקודה מחכה {hrs:.1f} שעות מעבר ל-4 השעות; מאז המחיר זז {(px / float(ch['lo_mid']) - 1) * 100:+.2f}%, וההמתנה " + (f'עלתה {lc:.2f}$' if lc > 0 else f'חסכה {-lc:.2f}$') + ' על החלק שלא התמלא.'
            return dict(o, state='moving', text=head + ('קונה' if ch.get('side') == 'buy' else 'מוכר') + f" עכשיו (מאז {time.strftime('%H:%M', time.gmtime(float(ch.get('start') or self.clock())))} UTC): " + tail)
        if c.get('pending') and c.get('blocked_why'): return dict(o, state='blocked', text=head + f"הקנייה ממתינה: {c['blocked_why']}. היא תבוצע כשהחסימה תוסר.")
        if abs(gap) < .5 * mn:
            if float(t) == 0 and held < .5 * mn: return dict(o, state='target_zero', text=f"היעד של V7 היום הוא 0%: הליבה כולה בדולרים, בכוונה. זו ההחלטה של השיטה כשהמגמה יורדת, לא תקלה. (יום {c.get('day')})")
            return dict(o, state='on_target', text=head + 'הליבה על היעד.')
        if c.get('gap_why'): return dict(o, state='gap', text=head + str(c['gap_why']))
        if c.get('pending'): return dict(o, state='pending', text=head + 'הפקודה תישלח בצעד הבא.')
        return dict(o, state='off_target', text=head + f"פער של {gap:+.2f}$ מהיעד; ייבדק שוב {'בשעה הקרובה' if c.get('recheck_at') else 'בהחלטה היומית הבאה (00:05 UTC)'}.")

    def not_trading_reason(self):
        """8.0: one sentence that says why the real account is not trading, or None when it can trade."""
        k = self.keys(); has = bool(k.get('key') and k.get('secret') and self.account())
        if not has: return ('אין מפתחות CEX.IO בתיקייה הזו של הבוט (secrets). אם התקנת גרסה חדשה בתיקייה חדשה, העתק את תיקיית secrets מהתיקייה הקודמת, '
                            'או השתמש בכפתור "ייבא מפתחות מהתיקייה הקודמת", או הזן אותם כאן. אחרי זה בחר מצב.')
        # V0.10: no typing since V0.03: the approval is a click in its window (the text still sent people to "the phrase")
        if self.st['mode'] == 'off': return 'המסחר האמיתי כבוי. כדי להפעיל: בחר "הצללה" או "כסף אמיתי" ואשר בחלון האישור שנפתח (לחיצה, בלי הקלדה).'
        if self._hard(): return 'עצירה פעילה: ' + '; '.join(h['reason'] for h in self._hard())[:300]
        if getattr(self, '_gate_since', None) and self.clock() - self._gate_since > 60 and self.safe('sync_gate', True):
            return 'קריאת הפקודות מהבורסה נכשלת מאז ' + time.strftime('%H:%M', time.gmtime(self._gate_since)) + ' UTC: קניות חדשות ממתינות עד שהיא תצליח. יציאות ממשיכות.'
        return None

    # ---------- 8.0: deposits, withdrawals and transfers (flows)
    @staticmethod
    def flow_of(usd0, btc0, usd1, btc1, px, eq):
        """The part of a balance change that neither the price nor a trade explains. A trade moves dollars and bitcoin in opposite
        directions by the same value less a fee, so  dUSD + dBTC * price  is about minus the fee; anything larger is money that came in
        or went out. Threshold: 0.50$ or 0.5% of the value, whichever is larger (a 10$ trade's fee is 0.025$)."""
        d = (usd1 - usd0) + (btc1 - btc0) * px
        return round(d, 2) if abs(d) > max(.5, .005 * max(eq or 0., 0.)) else 0.

    def _record_flow(self, usd, t, how, note='', eq=None):
        f = dict(id=f'f{int(t)}{len(self.st["flows"])}', t=int(t), when=time.strftime('%Y-%m-%d %H:%M', time.gmtime(t)), usd=round(float(usd), 2),
                 kind='הפקדה' if usd > 0 else 'משיכה', how=how, note=note)
        ref_t = float((self.st.get('flow_ref') or {}).get('t') or 0.)
        if self.safe('gap_flow', True) and ref_t and float(t) - ref_t > float(self.safe('gap_flow_h', 12) or 12) * 3600:
            # V0.08: the balance changed while no balance was read for hours (the bot did not run, or another bot ran on this account):
            # the change is kept out of the profit as before, but it is not called a deposit or a withdrawal (13.12: a 'withdrawal' of
            # was the gap between an install idle since 29.11 and the account two weeks later)
            f.update(kind='פער פתיחה', gap_h=round((float(t) - ref_t) / 3600., 1))
        if eq is not None: f['eq_before'] = round(float(eq) - float(usd), 4)        # 9.9.3: the value just before it, for the time-weighted return
        if any(abs(x['t'] - f['t']) < 600 and abs(x['usd'] - f['usd']) < .02 for x in self.st['flows']): return None
        self.st['flows'].append(f); self.st['flows'].sort(key=lambda x: x['t'])
        if usd > 0 and self.safe('core_retry', True) and (self.st.get('core') or {}).get('target') is not None:
            self.st['core']['pending'] = True        # 9.9.9: a deposit is invested by the core at once (9.9.8: only at the next daily decision)
        if f.get('gap_h') is not None:
            self._event('flow', f"פער פתיחה של {f['usd']:+.2f}$ אחרי {f['gap_h']:.0f} שעות בלי קריאת יתרה ({how}). זו לא בהכרח הפקדה או משיכה: אולי העברה, ואולי עסקאות של בוט אחר על החשבון. "
                        'הרווח מחושב בלעדיו. אם אתה רוצה למדוד מעכשיו בלבד: "נקודת התחלה חדשה לביצועים" בדף בקרה.', push=True); return f
        self._event('flow', f"{f['kind']} של {abs(f['usd']):.2f}$ נרשמה ({how}). הרווח מחושב בלעדיה, וההון של התאום מתעדכן.", push=True); return f

    def net_flows(self): return round(sum(f['usd'] for f in self.st.get('flows') or []), 2)

    def deposits_in(self, days=90.):
        """V0.11 S2F fix round (issue 1): the net deposits of the last days, over a new starting point and an earlier run too (perf_segments and flows_prev keep their
        flows aside): dict(usd, n, gaps: opening gaps left out (a change found after hours without a read is not known to be a deposit), since: the first day known,
        when it is inside the window)"""
        now = self.clock(); t0 = now - float(days) * 86400; L = {}; S = [s for s in self.st.get('perf_segments') or [] if isinstance(s, dict)]
        for f in list(self.st.get('flows_prev') or []) + [f for s in S for f in s.get('flows') or []] + list(self.st.get('flows') or []):
            if isinstance(f, dict) and _num(f.get('t')) is not None and _num(f.get('usd')) is not None: L[(f.get('id'), int(_num(f['t'])), round(_num(f['usd']), 2))] = f
        A = [x for x in [_num(self.st.get('started_at'))] + [_num(s.get('frm')) for s in S] + [_num(f['t']) for f in L.values()] if x]; I = [f for f in L.values() if _num(f['t']) >= t0]; K = [f for f in I if f.get('gap_h') is None]
        return dict(usd=round(sum(_num(f['usd']) for f in K), 2), n=len(K), gaps=len(I) - len(K), since=time.strftime('%Y-%m-%d', time.gmtime(min(A))) if A and min(A) > t0 else None)

    def capital(self):
        """The capital the twin and the return use: the starting value plus every deposit, minus every withdrawal."""
        se = self.st.get('start_equity')
        if se is None: return None
        c = float(se) + self.net_flows()          # 9.9.8: a start value of 0 (live turned on before the deposit) is a start value: 9.9.7 gave no capital, so no twin, ever
        return c if c > 0 else None

    def perf_ratio(self, eq):
        """9.9.3 (N6): the account's growth since the start without deposits and withdrawals, as a ratio (1 = no change). Time-weighted when
        every flow carries the value just before it (the ones the bot detected); else the profit over the money put in, as the statistics
        show it. With no flow it is equity / start_equity, as in 9.9.2."""
        se = self.st.get('start_equity'); fl = sorted(self.st.get('flows') or [], key=lambda f: f['t'])
        if not se or eq is None: return None
        if not fl or not self.safe('flows_in_guards', True): return eq / se
        if all(f.get('eq_before') is not None for f in fl):
            r = 1.; base = float(se)
            for f in fl:
                if base <= 0 or f['eq_before'] <= 0: break
                r *= f['eq_before'] / base; base = f['eq_before'] + f['usd']
            else:
                if base > 0: return r * eq / base
        dep = sum(f['usd'] for f in fl if f['usd'] > 0)
        return 1. + (eq - se - self.net_flows()) / (se + dep)

    def _flows_check(self, q, b):
        if self.st['mode'] != 'live' or not isinstance(self.venue, RealVenue) or not b or not q: return
        ref = self.st.get('flow_ref'); usd, btc = b['USD']['total'], b['BTC']['total']
        if ref and self.safe('flow_known_fills', True):
            # 9.9.3 (K9): the bot's own fills since the reference are taken out at their fill prices (9.9.2 valued the whole change at the mid,
            # so a large fill in a moving market looked like a deposit or a withdrawal), and a flow is recorded only if a second balance read agrees
            ff = self.st.get('flow_fills') or []; du = sum(x[0] for x in ff); db = sum(x[1] for x in ff); eq = self.equity(q, b)
            d = self.flow_of(ref['usd'] + du, ref['btc'] + db, usd, btc, q['mid'], eq)
            cand = self.st.get('flow_cand'); fk_ = None
            if d:
                thr = max(.5, .005 * max(eq or 0., 0.))
                if not cand or (cand.get('bal_t') != self._bal_t and abs(d - float(cand['usd'])) > thr):
                    # a new candidate (or the next read shows a different amount: it starts again from this one)
                    self.st['flow_cand'] = dict(usd=d, t=self.clock(), bal_t=self._bal_t); self._need_bal = True; return
                if cand.get('bal_t') == self._bal_t: self._need_bal = True; return          # the same read: wait for a new one
                self._record_flow(d, cand['t'], 'זוהתה מהיתרה', eq=eq)
            elif ff and self.safe('fee_measured', True):
                try: fk_ = self._fee_check(ff, ref, usd, btc, q['mid'])
                except Exception as e: self.log('live fee check', type(e).__name__)
            if self.safe('usd_reconcile', True):
                try: self._usd_drift(bool(d), ref, usd, btc, du, db, fk_)       # V0.11 (S0-09): the dollars the books do not explain
                except Exception: self.log('live usd drift', traceback.format_exc()[-300:])
            self.st['flow_cand'] = None
        elif ref:
            d = self.flow_of(ref['usd'], ref['btc'], usd, btc, q['mid'], self.equity(q, b))
            if d: self._record_flow(d, self.clock(), 'זוהתה מהיתרה')
        self.st['flow_ref'] = dict(usd=usd, btc=btc, t=self.clock()); self.st['flow_fills'] = []

    def _fee_check(self, ff, ref, usd, btc, mid):
        """V0.02 (safety.fee_measured): one balance window with the bot's own fills and no deposit. The dollars and bitcoin should have
        moved by exactly the booked fills (their fees included). Off by at most FEE_TOL of their value: every fill in it has its fee
        checked (fee_verified). Short by up to 1% of their value: the exchange took a fee it did not report; it is booked now (as a fee
        that came late, into the lot, the journal and the costs) and the fills are checked. Anything else: not decided, nothing marked."""
        rows = [x for x in ff if len(x) >= 4 and x[2]]; notional = sum(float(x[3] or 0.) for x in rows)
        if not rows or notional <= 0: return None
        du = sum(x[0] for x in ff); db = sum(x[1] for x in ff)
        r = (usd - (ref['usd'] + du)) + (btc - (ref['btc'] + db)) * float(mid)
        C = self.st.setdefault('fee_check', dict(ok=0, hidden=0, unclear=0)); cids = {x[2] for x in rows}
        tol = max(FEE_TOL * notional, .005)
        if abs(r) <= tol: kind = 'ok'
        elif -.01 * notional <= r < 0 and self._hidden_ok(rows, r, notional, btc - (ref['btc'] + db)): kind = 'hidden'
        else: kind = 'unclear'
        C[kind] = int(C.get(kind) or 0) + 1; C['last'] = dict(t=round(self.clock()), kind=kind, residual=round(r, 6), notional=round(notional, 4), fills=len(rows))
        if kind == 'unclear': return kind
        if kind == 'hidden':
            for x in rows:
                rec = self.st['orders'].get(x[2])
                if rec is not None and float(x[3] or 0.) > 0:
                    a_ = -r * float(x[3]) / notional; rec['fee_hidden'] = float(rec.get('fee_hidden') or 0.) + a_; self._late_fee(rec, a_)
            self._event('warn', f'עמלה שהבורסה לא דיווחה: היתרה ירדה ב-{-r:.4f}$ יותר מהמילויים ({-r / notional * 100:.3f}% מהשווי). נרשמה כעמלה.', push=True)
        for c in self.st.get('costs') or []:
            if c.get('cid') in cids and c.get('mode') == 'live': c['fee_verified'] = True
        return kind

    def _hidden_ok(self, rows, r, notional, rb):
        """V0.11 (S0-09, live.safety.hidden_fee_strict): may a window's dollar shortfall r (< 0, within 1% of its fills' value) be booked as a fee
        the exchange did not report? Only when the bitcoin side of the window matches the booked fills (rb within 2 lots: nothing else moved),
        and the fee it implies with the fees already booked is at most 1.25 x the taker rate (the larger of the declared and the measured one),
        + 0.01%. V0.10 booked any such shortfall: a 0.05$ withdrawal, or a website order's fee, in a fill's window became a 'hidden fee' on the
        bot's fill, which moved the measured fee rate the harvest's target, the twin and the paper costs use. Off: every such shortfall."""
        if not self.safe('hidden_fee_strict', True): return True
        try: lot = float(self.venue.limits().lot)
        except Exception: lot = 1e-8
        if abs(float(rb)) > max(2 * lot, 1e-8): return False
        booked = sum(-float(x[0]) - (1. if float(x[1]) > 0 else -1.) * float(x[3] or 0.) for x in rows)
        fm = self.fee_model(); tk = max(float((fm.get('declared') or [.0025])[-1]), float(fm.get('taker') or 0.))
        return (booked - float(r)) / float(notional) <= tk * 1.25 + .0001

    def _usd_drift(self, flowed, ref, usd, btc, du, db, kind):
        """V0.11 (S0-09, live.safety.usd_reconcile): the dollar books. The bot had none: only bitcoin was reconciled, and a window's dollar
        residual under the flow threshold (max(0.50$, 0.5% of the value)) was thrown away, so an unbooked fee, a small transfer or phantom
        harvest cash was never seen. Here every balance window with no deposit or withdrawal adds what its dollars do not explain (the
        dollars now less the reference, the booked fills and late fees) to st['usd_drift'], the running exchange_usd - (start + flows + fill
        cash - fees). A residual the fee check explained ('ok', or 'hidden': booked as a fee) adds nothing. A window whose bitcoin does not
        match its booked fills (a fill seen in the balance before the order poll books it) is carried to the next windows until it does (the
        fill's booking brings it back): at most 3 balance reads, or while an order's outcome is still unknown (sent with no answer, or lost for
        less than 2 hours), then its dollars count. A warning only (_guards): nothing is blocked."""
        if flowed: self.st.pop('usd_carry', None); return          # the deposit or withdrawal took the window's residual
        try: lot = float(self.venue.limits().lot)
        except Exception: lot = 1e-8
        tb = max(2 * lot, 1e-8); ru = float(usd) - (float(ref['usd']) + float(du)); rb = float(btc) - (float(ref['btc']) + float(db))
        if kind == 'hidden': ru -= float(((self.st.get('fee_check') or {}).get('last') or {}).get('residual') or 0.)      # booked as a late fee
        elif kind == 'ok' and abs(rb) <= tb: ru = 0.                                                                    # within the fee check's tolerance
        # B4 fix round: n counts the balance reads the carry has waited (_bal_key), not the steps: _flows_check runs every step (10 s) while the
        # balance is read again about every 30 s, so '3 windows' was 30-40 s and an order status that lagged its balance more warned falsely
        c = self.st.get('usd_carry') or {}; cu = float(c.get('u') or 0.) + ru; cb = float(c.get('b') or 0.) + rb; k_ = self._bal_key()
        n = int(c.get('n') or 0) + (0 if (c and c.get('k') == k_) else 1)
        if abs(cb) > tb and (n <= 3 or (n <= 240 and self._unresolved())): self.st['usd_carry'] = dict(u=round(cu, 6), b=round(cb, 10), n=n, k=k_); return
        self.st.pop('usd_carry', None); self.st['usd_drift'] = round(float(self.st.get('usd_drift') or 0.) + cu, 6)

    def _unresolved(self):
        """V0.11 (S0-09): an order of the bot whose outcome is not known yet (sent with no answer, or lost less than 2 hours ago): its fill may
        still be booked, so a window whose bitcoin does not match waits for it"""
        now = self.clock()
        return any((not r.get('final') and r.get('status') in ('sent', 'unknown')) or ((r.get('lost') or r.get('status') == 'lost') and now - float(r.get('lost_t') or r.get('placed') or 0.) < 7200)
                   for r in self.st['orders'].values() if not r.get('external'))

    def fee_backfill(self):
        """V0.02: once, for fills from before the check: each live fill of the journal with a reading of equity.csv before it and after it
        (each within 15 minutes, and no other fill between them) is checked the same way. Marks the costs records it can."""
        if self.st.get('fee_backfill') or not os.path.exists(f'{self.dir}/equity.csv') or not os.path.exists(f'{self.dir}/journal.csv'): return None
        import bisect
        try:
            with open(f'{self.dir}/equity.csv', encoding='utf-8', newline='') as f_: E = [(int(float(r['t'])), float(r['usd']), float(r['btc'])) for r in csv.DictReader(f_) if r.get('usd') not in (None, '')]
            with open(f'{self.dir}/journal.csv', encoding='utf-8', newline='') as f_: J = [r for r in csv.DictReader(f_) if r.get('mode') == 'live' and r.get('kind') == 'fill']
        except Exception: return None
        E.sort(); T = [e[0] for e in E]; FT = sorted(calendar.timegm(time.strptime(r['t'], '%Y-%m-%d %H:%M:%S')) for r in J); out = dict(ok=0, hidden=0, unclear=0, none=0)
        for r in J:
            try:
                tf = calendar.timegm(time.strptime(r['t'], '%Y-%m-%d %H:%M:%S')); i = bisect.bisect_left(T, tf)
                if i == 0 or i >= len(E) or tf - E[i - 1][0] > 900 or E[i][0] - tf > 900: out['none'] += 1; continue
                if sum(1 for x in FT if E[i - 1][0] <= x <= E[i][0]) != 1: out['none'] += 1; continue
                q_, px_, fee_ = float(r['qty']), float(r['price']), float(r.get('fee') or 0.); sg = 1 if r['side'] == 'buy' else -1; n_ = q_ * px_
                res = (E[i][1] - E[i - 1][1] - (-sg * n_ - fee_)) + (E[i][2] - E[i - 1][2] - sg * q_) * px_
                k = 'ok' if abs(res) <= max(FEE_TOL * n_, .005) else 'unclear'
                out[k] += 1
                if k == 'ok':
                    c = next((c for c in reversed(self.st.get('costs') or []) if c.get('cid') == r['cid']), None)
                    if c is None:
                        o_ = self.st['orders'].get(r['cid']) or {}
                        c = dict(t=tf, sleeve=r['sleeve'], side=r['side'], qty=q_, px=px_, mid=o_.get('mid'), fee=fee_, fee_rate=round(fee_ / n_, 6) if n_ > 0 else None, maker=None,
                                 post_only=False, mode='live', cid=r['cid'], rest=self._rested(o_)); self.st['costs'] = (self.st.get('costs') or []) + [c]
                    elif c.get('rest') is None: c['rest'] = self._rested(self.st['orders'].get(r['cid']) or {})
                    c['fee_verified'] = True
            except Exception: out['none'] += 1
        self.st['fee_backfill'] = dict(out, t=round(self.clock())); return out

    @staticmethod
    def _rested(o):
        """an order from before V0.02: rested when its limit was on the passive side of the mid it was sent at"""
        if o.get('rest') is not None: return o['rest']
        if o.get('type') != 'Limit' or not o.get('price') or not o.get('mid'): return None
        return bool(float(o['price']) < float(o['mid'])) if o.get('side') == 'buy' else bool(float(o['price']) > float(o['mid']))

    def reconstruct_flows(self):
        """Once, on the first start of 8.0: the value log of the account (equity.csv) is read again with the same rule, so a deposit
        that 7.x counted as profit (the dollars rose with no fill) becomes a deposit."""
        t0 = self.st.get('started_at') or 0; rows = []; found = []
        try:
            with open(f'{self.dir}/equity.csv', encoding='utf-8') as f:
                rows = [(int(r['t']), float(r['usd']), float(r['btc']), float(r['price']), float(r['equity'])) for r in csv.DictReader(f) if int(r['t']) >= t0 - 1]
        except Exception: rows = []
        for a, b_ in zip(rows, rows[1:]):
            d = self.flow_of(a[1], a[2], b_[1], b_[2], b_[3], b_[4])
            if d:
                f = self._record_flow(d, b_[0], 'שוחזרה מיומן השווי')
                if f: found.append(f)
        self.st['flows_v80'] = True; return found

    def add_flow(self, usd, when=None, note=''):
        """A deposit (positive) or withdrawal (negative) entered on the page, for one the bot could not see."""
        with self.lock:
            try: usd = float(usd)
            except Exception: return dict(ok=False, error='סכום לא תקין')
            if not usd: return dict(ok=False, error='סכום אפס')
            t = self.clock()
            if when:
                try: t = time.mktime(time.strptime(when[:16], '%Y-%m-%d %H:%M') if len(when) > 10 else time.strptime(when[:10], '%Y-%m-%d'))   # the computer's local time
                except Exception: return dict(ok=False, error='תאריך לא תקין (YYYY-MM-DD HH:MM)')
            f = self._record_flow(usd, t, 'הוזנה ידנית', note[:100]); self.save(); self._publish(self.last_quote)
            return dict(ok=bool(f), flow=f, error=None if f else 'כבר רשומה תנועה כזו')

    def remove_flow(self, fid):
        with self.lock:
            n = len(self.st['flows']); self.st['flows'] = [f for f in self.st['flows'] if f['id'] != fid]
            if len(self.st['flows']) < n: self._event('flow', 'תנועת כסף נמחקה מהרשימה'); self.save(); self._publish(self.last_quote); return dict(ok=True)
            return dict(ok=False, error='לא נמצאה')

    # ---------- 8.0: money held by open orders, the bot's and anyone else's
    def _holds_check(self, b, force=False):
        if not isinstance(self.venue, RealVenue) or not b: return
        if not force and self.clock() - (self.st.get('holds') or {}).get('t', 0) < 120: return
        try: oo = self.venue.all_open_orders()
        except Exception: return
        rows = []; usd_est = 0.; btc_est = 0.
        for o in oo:
            mine = o.get('cid') in self.st['orders'] and not (self.st['orders'][o['cid']] or {}).get('external')
            left = max((o.get('qty') or 0.) - (o.get('filled') or 0.), 0.); pr = o.get('price') or 0.; pair = o.get('pair') or PAIR
            stop = 'stop' in str(o.get('type') or '').lower()           # CEX.IO does not hold money for a Stop Limit until it triggers
            h_usd = 0. if stop else (left * pr if o.get('side') == 'buy' and pair.endswith('-USD') else 0.)
            h_btc = 0. if stop else (left if o.get('side') == 'sell' and pair.startswith('BTC-') else 0.)
            usd_est += h_usd; btc_est += h_btc
            rows.append(dict(cid=o.get('cid'), oid=o.get('oid'), pair=pair, side=o.get('side'), type=o.get('type'), qty=o.get('qty'), price=pr, held_usd=round(h_usd, 2), held_btc=round(h_btc, 8),
                             who='הבוט' if mine else ('נשלחה מחוץ לבוט' if pair == PAIR else f'צמד אחר ({pair})'), mine=mine))
        uh, bh = b['USD']['hold'], b['BTC']['hold']
        foreign = [r for r in rows if not r['mine']]
        self.st['holds'] = dict(t=self.clock(), usd_hold=round(uh, 2), btc_hold=round(bh, 8), orders=rows, foreign_usd=round(sum(r['held_usd'] for r in foreign), 2),
                                unexplained_usd=round(max(uh - usd_est, 0.), 2), unexplained_btc=round(max(bh - btc_est, 0.), 8), free_usd=round(b['USD']['total'] - uh, 2))
        for r in foreign:
            k = r['oid'] or r['cid']
            if k and k not in self.st['foreign_warned']:
                self.st['foreign_warned'] = (self.st['foreign_warned'] + [k])[-200:]
                self._event('warn', f"פקודה {r['who']}: {('קנייה' if r['side'] == 'buy' else 'מכירה')} {r['qty'] or 0:.6f} ב-{r['price'] or 0:,.4f}, מחזיקה {r['held_usd']:.2f}$. הבוט לא משתמש בכסף הזה.", push=True)
        if self.safe('usd_owners', True):
            try: self._usd_owner_check(b)                 # V0.11 F4 (FB-20): every held dollar named, two reads before 'no owner'
            except Exception: self.log('live usd owners', traceback.format_exc()[-300:])
            return
        if self.st['holds']['unexplained_usd'] > .5 and not self.st.get('_unexp_warned'):
            self.st['_unexp_warned'] = True; self._event('warn', f"{self.st['holds']['unexplained_usd']:.2f}$ מוחזקים בלי פקודה פתוחה שנמצאה (אולי משיכה בטיפול). בדוק באתר.", push=True)
        if self.st['holds']['unexplained_usd'] <= .5: self.st['_unexp_warned'] = False

    def usd_owners(self, b=None, gov=None):
        """V0.11 stage 1, batch F4 (FB-20, safety.usd_owners): who owns each dollar of the account. The field report found dollars held with no
        open order. Two ledgers are joined:
        the exchange's: its USD hold is the bot's open buys (each named with its sleeve), orders sent outside the bot (the owner's own), and
        what no open order explains (no owner: a withdrawal in progress, an order the bot cannot see, a hold the exchange did not release);
        the bot's: of the free dollars, the harvest ladder's cash not on an order (S0-05/S0-06 hv_reserved), a waiting request's reserve (V0.10
        hv_reserve; gov: the engine's waiting requests of this account, when known: a reserve no request asks for has no owner), buy chases
        between two orders, and buys sent after the last balance read (S0-06), and the rest, free for the core of V7.
        Claims above the free dollars are 'over' (counted twice). A read: changes nothing."""
        H = self.st.get('holds') or {}; snap = b is None and H.get('usd_hold') is not None and H.get('free_usd') is not None
        b = b or self.last_bal
        if not b: return dict(ok=None, why='אין עדיין קריאת יתרה')
        # without b (a page): the hold and the free dollars of the read the open orders were listed with (a newer read beside older orders
        # would show a race as dollars with no owner)
        tot = float(b['USD']['total']); hold = float(H['usd_hold']) if snap else float(b['USD']['hold']); free = (float(H['free_usd']) if snap else tot - hold); rows = []
        if snap: tot = hold + free
        def add(owner, kind, usd, he, sleeve=None):
            if abs(usd) >= .005: rows.append(dict(owner=owner, kind=kind, usd=round(float(usd), 2), he=he, **({'sleeve': sleeve} if sleeve else {})))
        by = {}; est = 0.; ubk_ = self._bal_key() if self.safe('one_free_usd', True) else object()
        for r in H.get('orders') or []:
            u = float(r.get('held_usd') or 0.)
            # F4 fix round (FB-20): a buy of the bot sent after the balance read: its hold is not in that read, and it is claimed below as sent
            # after the read (_unbooked_buys); listed here too it was counted twice
            if r.get('mine') and (self.st['orders'].get(r.get('cid') or '') or {}).get('bal_n') == ubk_: continue
            est += u
            if u <= 0: continue
            if r.get('mine'):
                s = (self.st['orders'].get(r.get('cid') or '') or {}).get('sleeve') or '?'; by[s] = by.get(s, 0.) + u
            else: add('outside', 'exchange', u, f"פקודה {r.get('who') or 'מחוץ לבוט'} ({r.get('pair')})")
        for s, u in sorted(by.items()): add(s, 'exchange', u, f'פקודות קנייה פתוחות של {SLEEVE_HE.get(s, s)}', sleeve=s)
        un = max(hold - est, 0.) if H.get('t') else 0.
        tol = max(.5, .003 * est + .1)
        if un > tol: add('none', 'exchange', un, 'מוחזק בבורסה בלי פקודה פתוחה שנמצאה')
        hv = self.hv_reserved(); rv = self.hv_reserve(); h_ = self.st.get('harvest') or {}
        if hv > 0: add('harvest', 'bot', hv, f"המזומן של קציר הטווח ({h_.get('mode') or 'off'}) שלא בפקודה", sleeve='harvest')
        if rv > 0:
            if gov is not None and not gov: add('none', 'bot', rv, 'שמור לבקשה להפעיל קציר בכסף אמיתי, אבל אין בקשה כזו שממתינה')
            else: add('request', 'bot', rv, 'שמור לבקשה ממתינה להפעיל קציר בכסף אמיתי (מופעלת אחרי 24 שעות)')
        for ch in self.st['chases'].values():
            if ch.get('side') == 'buy' and not self._live_order(ch):
                u = (float(ch['qty']) - float(ch.get('filled', 0.))) * float((self.last_quote or {}).get('ask', 0) or 0.) * 1.01
                if u > 0: add(ch.get('sleeve') or '?', 'bot', u, f"מרדף קנייה של {SLEEVE_HE.get(ch.get('sleeve'), ch.get('sleeve'))} בין שתי פקודות", sleeve=ch.get('sleeve'))
        if self.safe('one_free_usd', True):
            ub = self._unbooked_buys()
            if ub > 0: add('sent', 'bot', ub, 'קניות שנשלחו אחרי קריאת היתרה האחרונה')
        claimed = sum(r['usd'] for r in rows if r['kind'] == 'bot'); over = max(claimed - max(free, 0.), 0.)
        add('core', 'free', max(free - claimed, 0.), 'פנוי: של הליבה של V7')
        no_own = round(sum(r['usd'] for r in rows if r['owner'] == 'none'), 2)
        return dict(ok=no_own <= 0 and over <= .01, total=round(tot, 2), hold=round(hold, 2), free=round(free, 2), rows=rows, no_owner_usd=no_own, over_usd=round(over, 2),
                    unexplained_usd=round(un, 2), tol_usd=round(tol, 2), t=H.get('t'))

    def _gov_hint(self):
        """V0.11 F4 fix round (FB-20): the engine's waiting requests of this account, as it last told them (gov_hint: (time, {kind: True})); None
        when it never did or it is older than 5 minutes (then a waiting request's reserve is taken as asked for, as before)"""
        g = getattr(self, 'gov_hint', None)
        try: return dict(g[1]) if g and self.clock() - float(g[0]) <= 300 else None
        except Exception: return None

    def _usd_owner_check(self, b):
        """V0.11 F4 (FB-20): the ledger above on every holds check; dollars with no owner on two fresh balance reads in a row (an order that
        filled or was cancelled between the balance read and the order list is not an alarm) are said once a day (push), with the amount and
        the parts, and written to the block ledger (code usd_no_owner). The stage-0 single warning is replaced by this one. Nothing is blocked."""
        O = self.usd_owners(b, gov=self._gov_hint()); self.st['usd_owners'] = O
        prev = self.st.get('_usd_noown') or {}; amt = float(O.get('no_owner_usd') or 0.)
        if amt <= 0: self.st.pop('_usd_noown', None); return O
        k_ = self._bal_key()
        if prev.get('bal') is None or prev.get('bal') == k_:
            if prev.get('bal') is None: self.st['_usd_noown'] = dict(bal=k_, usd=amt)
            self._need_bal = True; return O
        d = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        O['confirmed'] = True
        if self.st.get('_usd_noown_day') != d:
            self.st['_usd_noown_day'] = d; parts_ = '; '.join(f"{r['he']}: {r['usd']:.2f}$" for r in O['rows'] if r['owner'] == 'none')
            self._event('warn', f'{amt:.2f}$ בחשבון בלי בעלים ({parts_}). כל שאר הדולרים מוסברים: '
                        + ', '.join(f"{r['he']} {r['usd']:.2f}$" for r in O['rows'] if r['owner'] != 'none')[:300] + '. המסחר ממשיך; בדוק באתר (משיכה בטיפול? פקודה מחוץ לבוט?).', push=True, code='usd_no_owner', ctx=dict(sleeve='*', side='*', extra=dict(usd=round(amt, 2))))      # F4 fix round: a note, not a blocked buy
        self.st['_usd_noown'] = dict(bal=k_, usd=amt)
        return O

    def cancel_foreign(self, key, confirm=False):
        """Cancels an open order the bot did not send, only after the page asked for a confirmation."""
        with self.lock:
            if not confirm: return dict(ok=False, error='צריך אישור')
            r = next((x for x in ((self.st.get('holds') or {}).get('orders') or []) if not x['mine'] and key in (x.get('cid'), x.get('oid'))), None)
            if r is None: return dict(ok=False, error='הפקודה לא נמצאה ברשימה (רענן)')
            try: self.venue.api.cancel(r['cid'], oid=r.get('oid'))
            except Exception as e: return dict(ok=False, error=str(e)[:200])
            self._event('manual', f"בוטלה פקודה {r['who']} ({r['pair']}), באישור מהדף", push=True); self.st['holds']['t'] = 0; self.save(); return dict(ok=True)

    # ---------- 8.0: the fee the account really pays
    def fee_model(self): return fee_model_from(self.st, measured=bool(self.safe('fee_measured', True)), min_n=int(self.safe('fee_min_fills', 2) or 2))



    def rebase(self):
        """After a deposit or withdrawal: the books take the exchange balances as the truth (extra BTC goes to the core)."""
        with self.lock:
            if self.venue is None: return dict(ok=False, error='כבוי')
            b = self.venue.balances(); q = self.venue.quote(); btc = b['BTC']['total']
            # 7.2: if bitcoin left the account (withdrawal, transfer, sale outside the bot), the parts are cut too, manual first, so the books equal the exchange
            excess = self.st['bid'].get('lot', 0.) + self.st['swing'].get('lot', 0.) + self.st['manual'].get('lot', 0.) + self.st['lab'].get('lot', 0.) - btc
            for s_ in ('manual', 'lab', 'swing', 'bid'):
                if excess <= 1e-12: break
                cut = min(self.st[s_].get('lot', 0.), excess); self.st[s_]['lot'] = self.st[s_].get('lot', 0.) - cut; excess -= cut
                if s_ != 'manual' and self.st[s_]['lot'] <= 1e-12 and self.st[s_].get('state') in ('holding', 'exiting'):
                    self.st[s_].update(state='idle', lot=0.); self.st['chases'] = {k: c for k, c in self.st['chases'].items() if c['sleeve'] != s_}
            others = self.st['bid'].get('lot', 0.) + self.st['swing'].get('lot', 0.) + self.st['manual'].get('lot', 0.) + self.st['lab'].get('lot', 0.)
            short_hv = others + self.hv_btc() - btc                   # 8.2.1: still more than the exchange holds: the harvest lots, newest first
            if short_hv > 1e-12 and self.hv_btc() > 0:
                R = self.st['harvest']['real']; L = HV.Ladder(state=R)
                for lot in sorted(list(L.lots), key=lambda l: -l['id']):
                    if short_hv <= 1e-12: break
                    cut = min(lot['q'], short_hv); lot['q'] -= cut; short_hv -= cut
                    self._hv_ev('rebase', f'קציר טווח: מנה {lot["id"]} הוקטנה ב-{cut:.8f} BTC כי הביטקוין לא נמצא בבורסה')
                L.lots = [l for l in L.lots if l['q'] > 1e-12]; R.update(L.dump())
            lots = self.st['bid'].get('lot', 0.) + self.st['swing'].get('lot', 0.) + self.st['manual'].get('lot', 0.) + self.st['lab'].get('lot', 0.) + self.hv_btc() + self.hv_pending_btc()
            self.st['core']['btc'] = max(btc - lots, 0.); old = self.st.get('start_equity'); eq = b['USD']['total'] + b['BTC']['total'] * q['mid']
            self.st['start_equity'] = eq if not old else old + (eq - self.equity(q, b)); self.st['halts'] = [h for h in self.st['halts'] if h['kind'] != 'balance']
            for k_ in ('usd_drift', 'usd_carry'): self.st.pop(k_, None)          # V0.11 (S0-09): the exchange's dollars are the books' now too
            self._event('rebase', 'הספרים יושרו ליתרה בבורסה'); self.save(); return dict(ok=True)

    LIQ_OFF = ('החשבון לא במצב "כסף אמיתי", ולכן הבוט לא מחובר למסחר בו ולא מכר דבר (גם לא נעצר דבר). '
               'כדי למכור: הפעל קודם "כסף אמיתי" ואז מכור, או מכור באתר CEX.IO.')

    def liquidate(self, confirm, before=None):
        """before: called with the lock held once the sale goes ahead (the engine ends a waiting request to turn the harvest to real money there,
        so no step in between sets its dollars aside again)"""
        with self.lock:
            if not _consent('liquidate', confirm): return dict(ok=False, error=_consent_err('liquidate'))
            # V0.10: with the account off there is no venue to sell through (self.venue is None): V0.09 added the halt, then answered with a raw
            # exception ('NoneType' object has no attribute 'balances') and sold nothing, while the approval window had promised the sale
            if self.venue is None and self.safe('liq_off_refuse', True): return dict(ok=False, error=self.LIQ_OFF)
            if before is not None:
                try: before()
                except Exception: self.log('liquidate before', traceback.format_exc()[-300:])
            self.halt('manual', 'מכירת חירום לבקשתך', cancel=True)
            try:
                b = self.venue.balances(); q = self.venue.quote(); lim = self.venue.limits(); qty = lim.qty(b['BTC']['total'] - b['BTC']['hold'])
                if lim.ok(qty, q['bid']): o = self._place('liq', 'sell', qty, lim.px_sell(q['bid'] * .995), tif='IOC', force=True)
                if self.safe('liq_harvest', True):
                    # 9.9.3 (K9): the harvest is part of "sell everything": its lots are closed at this price and it is turned off (9.9.2 left
                    # phantom lots that bought again after resume), and BTC whose hold the exchange releases a little later is sold on the next steps
                    self._hv_liquidate(q); self.st['liq_pending'] = dict(t=self.clock(), n=0)
                for s in ('bid', 'swing'): self.st[s].update(state='idle', lot=0.)
                self.st['lab']['lot'] = 0.; self.st['core']['btc'] = 0.
                if self.safe('manual_reset', True): self._manual_after_liq(b)          # V0.11 (S0-03): the manual lot and the lab's lots too
                self._chases_gone('מכירת חירום'); self.st['chases'] = {}; self.save(); return dict(ok=True)
            except Exception as e:      # V0.10: said with what is true now (the trading stays stopped), not as a bare exception
                return dict(ok=False, halted=True, error=f'מכירת החירום לא הושלמה ({type(e).__name__}: {str(e)[:160]}). המסחר עצור (עצירה ידנית); בדוק באתר CEX.IO ונסה שוב.')

    def _hv_liquidate(self, q):
        h = self._hv(); R = h.get('real')
        for r_ in self.st['orders'].values():
            if r_.get('sleeve') == 'harvest' and not r_.get('hv_done'): r_['hv_liq'] = True      # its fill, if any, was sold with the rest
        h.update(buy=None, deep=[])
        if not R: return
        n = len(R.get('lots') or []); px = float(q.get('bid') or q.get('mid') or 0.)
        if h.get('mode') != 'off' or n: self._mod_line('harvest', mode='off', lots=0, sold=round(px, 2))          # V0.11 stage 2 (S2E second fix round): the journal, before the books
        self._hv_close_at(R, px)
        if h.get('mode') != 'off' or n:
            h['mode'] = 'off'; h['since'] = self.clock(); self._hv_ev('mode', f'קציר טווח: מכירת חירום. {n} מנות נסגרו במחיר {px:,.1f}$ והמסלול כבוי. כדי להפעיל שוב: מצב "כסף אמיתי" (יתרה חדשה).', push=True)

    def _hv_close_at(self, R, px):
        """the ladder's open lots closed in the books at px (sold with everything in an emergency sale)"""
        L = HV.Ladder(state=R)
        for lot in list(L.lots): L.close_lot(lot, self.clock(), px, q=lot['q'], proceeds=lot['q'] * px * (1 - L.fee), keep_partial=self.safe('hv_partial_closed', True))
        R.update(L.dump())

    def _liq_followup(self, q):
        """9.9.3: after an emergency sale, BTC still free on the exchange (a hold released after its cancel landed) is sold too, up to 5 times
        in 15 minutes. Website orders keep their BTC (it is on hold for them)."""
        lp = self.st.get('liq_pending')
        if not lp: return
        if self.safe('liq_parts', True): self._liq_parts(q, lp); return              # V0.11 S2C second fix round
        if self.clock() - float(lp.get('t') or 0) > 900 or int(lp.get('n') or 0) >= 5:
            self.st.pop('liq_pending', None); b_ = self.last_bal or {}
            left = float((b_.get('BTC') or {}).get('total', 0.)) - float((b_.get('BTC') or {}).get('hold', 0.))
            if left * q['mid'] > 1.: self._event('warn', f'מכירת חירום: נשארו {left:.8f} BTC פנויים שלא נמכרו. בדוק באתר.', push=True)
            return
        if any(not r.get('final') and not r.get('external') for r in self.st['orders'].values()): return     # cancels still in flight
        b = self.venue.balances(); self.last_bal = b; self._bal_t = self.clock(); self._bal_n += 1; lim = self.venue.limits(); qty = lim.qty(b['BTC']['total'] - b['BTC']['hold'])
        if lim.ok(qty, q['bid']):
            n_ = int(lp.get('n') or 0); lp['n'] = n_ + 1; r_ = self._place('liq', 'sell', qty, lim.px_sell(q['bid'] * .995), tif='IOC', force=True); self._need_bal = True
            if r_ is None and self._waits('liq'): lp['n'] = n_; return          # V0.11 S2C fix round: nothing went out (no points left this minute): not one of its five tries
            self._event('liq', f'מכירת חירום: עוד {qty:.8f} BTC שהתפנו אחרי הביטולים נמכרו')
        else: self.st.pop('liq_pending', None); self._event('liq', 'מכירת חירום הושלמה: אין ביטקוין פנוי בחשבון')
        for s_ in ('bid', 'swing'): self.st[s_].update(state='idle', lot=0.)
        self.st['lab']['lot'] = 0.; self.st['core']['btc'] = 0.
        if self.safe('manual_reset', True): self._manual_after_liq(b)              # V0.11 (S0-03)

    def _liq_open(self, now, t0=None):
        """the orders of the bot that can still release or buy BTC at the exchange: not final, an event of theirs not booked yet, ended with a rest and not read
        again, or not found and not confirmed absent. t0: only those sent up to then (an emergency sale of that moment)"""
        import sendpath as SP
        st_ = float(__import__('policy').param('gate.settle_s', self.cfg))
        return [r for r in self.st['orders'].values() if not r.get('external') and (t0 is None or r.get('sleeve') == 'liq' or float(r.get('placed') or 0.) <= t0 + 1e-6)
                and (not r.get('final') or r.get('ev_q') or SP.unsettled(r, now, st_) is not None or ((r.get('lost') or r.get('late_watch') or r.get('status') == 'lost') and not r.get('absent')))]

    def _liq_parts(self, q, lp):
        """V0.11 S2C second fix round (live.safety.liq_parts): after an emergency sale, in every step, the BTC the balance shows as free now is sold, whatever
        orders are still being cancelled or read. Free BTC is the exchange's own number (what an order still holds is not in it), so this cannot
        sell more than there is. Only an earlier order of the sale itself whose answer is unknown is waited for, at most send.n_unknown_exit_s. A
        try that filled is not one of the five tries. It is done only when no order is left that can still release or buy BTC, 15 minutes at most.
        (Until now it waited for the answer about every order: with twenty of them the last sale went out 90 seconds after the press.) When the
        owner has resumed the trading and a sleeve has placed orders since, only BTC beyond the books is sold and the books stay as they are."""
        now = float(self.clock()); t0 = float(lp.get('t') or 0.); O = list(self.st['orders'].values()); nx = float(self._sp('n_unknown_exit_s')); rest_ = lambda r: max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.)
        own = [r for r in O if r.get('sleeve') == 'liq' and float(r.get('placed') or 0.) >= t0 - nx]
        lp['n'] = int(lp.get('none') or 0) + sum(1 for r in own if float(r['placed']) > t0 + 1e-6 and r.get('final') and float(r.get('filled') or 0.) <= 1e-12)
        if now - t0 > 900 or lp['n'] >= 5:
            self.st.pop('liq_pending', None); x = (self.last_bal or {}).get('BTC') or {}; free = float(x.get('total') or 0.) - float(x.get('hold') or 0.); L = self._liq_open(now, t0); held = sum(rest_(r) for r in L if r.get('side') == 'sell' and not r.get('final'))
            if free * q['mid'] > 1. or L:
                self._event('warn', f"מכירת חירום הופסקה ({'חמישה ניסיונות לא התמלאו' if lp['n'] >= 5 else 'עברו 15 דקות'}): נשארו {max(free, 0.):.8f} BTC פנויים שלא נמכרו" + (f", ו-{len(L)} פקודות של הבוט שעוד לא ידוע איך הסתיימו ({', '.join(r['cid'] for r in L[:3])}" + (f"; הן מחזיקות {held:.8f} BTC" if held > 0 else '') + ')' if L else '') + '. בדוק באתר.', push=True)
            else: self._event('liq', 'מכירת חירום הושלמה: אין ביטקוין פנוי בחשבון')
            return
        if any(not r.get('final') and r.get('status') in ('sent', 'unknown') and now - float(r['placed']) <= nx for r in own): return          # its own last order: not answered yet
        since = [r for r in O if r.get('sleeve') != 'liq' and not r.get('external') and float(r.get('placed') or 0.) > t0 + 1e-6 and r.get('status') != 'rejected']
        b = self.venue.balances(); self.last_bal = b; self._bal_t = self.clock(); self._bal_n += 1; lim = self.venue.limits(); free = float(b['BTC']['total']) - float(b['BTC']['hold'])
        if since: free = min(free, float(b['BTC']['total']) - self._books_btc() - sum(rest_(r) for r in since if r.get('side') == 'buy' and (not r.get('final') or r.get('lost') or r.get('status') == 'lost') and not r.get('absent')))
        qty = lim.qty(max(free, 0.))
        if lim.ok(qty, q['bid']):
            r_ = self._place('liq', 'sell', qty, lim.px_sell(q['bid'] * .995), tif='IOC', force=True); self._need_bal = True; f_ = float((r_ or {}).get('filled') or 0.)
            if r_ is None:
                if self._waits('liq'): return                             # nothing went out (no points left this minute): not one of its five tries
                lp['none'] = int(lp.get('none') or 0) + 1
            elif f_ > 0: self._event('liq', f'מכירת חירום: עוד {f_:.8f} BTC שהתפנו אחרי הביטולים נמכרו')
            else: self._event('liq', f"מכירת חירום: מכירה של {qty:.8f} BTC {'נשלחה ועוד לא נענתה' if not r_.get('final') else 'לא התמלאה'}; הבוט ממשיך")
        elif not self._liq_open(now, t0): self.st.pop('liq_pending', None); self._event('liq', 'מכירת חירום הושלמה: אין ביטקוין פנוי בחשבון')
        if since: return
        for s_ in ('bid', 'swing'): self.st[s_].update(state='idle', lot=0.)
        self.st['lab']['lot'] = 0.; self.st['core']['btc'] = 0.
        if self.safe('manual_reset', True): self._manual_after_liq(b)

    def test_connection(self, trade=True):
        """Read: time, limits, fee, balances. Trade: a limit buy at half the price for the minimum size, cancelled at once."""
        steps = []; ok = True; k = self.keys()
        def step(n, fn):
            nonlocal ok
            try: r = fn(); steps.append(dict(step=n, ok=True, detail=r)); return r
            except Exception as e: ok = False; steps.append(dict(step=n, ok=False, detail=str(e)[:200])); return None
        if not (k.get('key') and k.get('secret') and self.account()): return dict(ok=False, steps=[dict(step='מפתחות', ok=False, detail='חסרים מפתח, סוד או מזהה תת-חשבון')])
        api = self.api_factory(k['key'], k['secret']); rv = RealVenue(api, self.account(), self.st.get('limits'))
        g = self.st.get('gtd') or {}
        if g.get('mode') in CX.EXPIRE_MODES: api.expire_mode = g['mode']          # start with the expiry format that worked before (the other is still tried)
        def soft(n, fn, fallback):
            try: r = fn(); steps.append(dict(step=n, ok=True, detail=r)); return r
            except Exception as e: steps.append(dict(step=n, ok=None, detail=f'{str(e)[:120]} · {fallback}')); return None
        soft('שעון השרת', lambda: f'הפרש {api.sync_time():+.1f} שניות', 'ממשיך עם שעון המחשב')
        lim = soft('מגבלות הצמד', lambda: rv.limits().raw, 'משתמש במגבלות שנשמרו או בברירת מחדל'); fee = soft('עמלה מהחשבון', lambda: f'{rv.fee()[0]*100:.3f}%', 'משתמש ב-0.25%')
        bal = step('יתרה בתת-החשבון (הרשאת Read)', lambda: rv.balances())
        q = soft('מחיר מ-CEX.IO', lambda: rv.quote(), 'משתמש במחיר של Bitstamp לבדיקה')
        if q is None and (self.plan or {}).get('px'): p_ = self.plan['px']; q = dict(bid=p_, ask=p_, mid=p_)
        if ok and trade and q is None: steps.append(dict(step='פקודת בדיקה', ok=None, detail='דולגה: אין מחיר כרגע')); trade = False
        if ok and trade:
            L_ = rv.limits() if lim else Limits(self.st.get('limits')); p = L_.px_buy(q['bid'] * .5); qty = L_.qty(max(L_.base_min, L_.quote_min / p) * 1.05)
            side_ = 'buy'; name_ = 'פקודת בדיקה במחצית המחיר (הרשאת Trade)'
            free_usd = (bal['USD']['total'] - bal['USD']['hold']) if bal else 0.; free_btc = (bal['BTC']['total'] - bal['BTC']['hold']) if bal else 0.
            if bal and free_usd < qty * p * 1.01 and self.safe('test_sell_fallback', True):
                # 9.9.4: no free dollars (everything in BTC or in resting orders): the same check with a sell at twice the price, which cannot
                # fill either. 9.9.3 failed the test here ('not enough free dollars'), seen eight times in a row on a real install
                ps_ = L_.px_sell(q['ask'] * 2.); qs_ = L_.qty(max(L_.base_min, L_.quote_min / ps_) * 1.05)
                if free_btc >= qs_ * 1.001: side_ = 'sell'; p = ps_; qty = qs_; name_ = 'פקודת בדיקה במכירה בכפול המחיר (הרשאת Trade)'
            if bal and ((side_ == 'buy' and free_usd >= qty * p * 1.01) or side_ == 'sell'):
                cid = f'bltest{int(self.clock()*1000)}'; exp_ms = int((self.clock() + 120) * 1000); self._my_cids.add(cid)     # 9.9.5: never taken for a second copy
                o = step(name_, lambda: self._send(dict(cid=cid, sleeve='test', side=side_, otype='Limit', qty=qty, price=p, tif='GTD', expire_ms=exp_ms, free_usd=free_usd), venue=rv))      # V0.11 S2A: the one sender
                if o is None: steps.append(dict(step='ביטול פקודת הבדיקה', ok=None, detail='דולג: הפקודה לא נוצרה'))
                else:
                    if o.get('status') == 'rejected': ok = False; steps[-1].update(ok=False, detail=f"נדחתה: {o.get('reject')}")
                    else:
                        steps[-1]['detail'] = f"התקבלה ({o.get('status')}): {qty:.8f} BTC ב-{p:,.1f}$"
                        ea = o.get('expire')
                        if o.get('gtd_fallback'): steps.append(dict(step='פקודה עם תפוגה (GTD)', ok=None, detail='הבורסה לא קיבלה תפוגה. הבוט ישלח GTC ויבטל בעצמו בזמן התפוגה'))
                        elif ea and abs(ea - exp_ms / 1000.) > 300: rv.gtd = False; steps.append(dict(step='פקודה עם תפוגה (GTD)', ok=None, detail=f'הבורסה רשמה תפוגה שונה ב-{(ea - exp_ms / 1000.) / 60:+.0f} דקות. הבוט ישלח GTC ויבטל בעצמו בזמן'))
                        else: steps.append(dict(step='פקודה עם תפוגה (GTD)', ok=True, detail='התקבלה, תאריך התפוגה ' + ('בפורמט טקסט UTC' if api.expire_mode == 'fix' else 'כמספר מילישניות') + (f'; הבורסה רשמה {time.strftime("%H:%M:%S", time.gmtime(ea))} UTC' if ea else '')))
                    step('ביטול פקודת הבדיקה', lambda: rv.cancel(cid) or 'נשלח'); time.sleep(1.5)
                    o2 = step('אישור שהפקודה בוטלה ולא בוצעה', lambda: rv.order(cid))
                    if o2: steps[-1]['detail'] = f"סטטוס {o2.get('status')}, בוצע {o2.get('filled') or 0:.8f} BTC"
                    if o2 and (o2.get('filled') or 0) > 0: ok = False; steps[-1].update(ok=False, detail='הפקודה בוצעה חלקית — בדוק באתר')
            else: steps.append(dict(step='פקודת בדיקה', ok=False, detail=f'אין מספיק דולרים פנויים לבדיקה ({qty*p:.2f}$) וגם לא מספיק ביטקוין פנוי למכירת בדיקה')); ok = False
        res = dict(ok=ok, trade=trade, ts=self.clock(), t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), steps=steps, fee=fee)
        with self.lock:
            self.st['test'] = res
            if lim: self.st['limits'] = lim
            try: self.st['fees'] = list(rv.fee()); self.st['fees_known'] = rv.fee_known
            except Exception: pass
            if rv.gtd is not None:
                self.st['gtd'] = dict(mode=api.expire_mode, ok=rv.gtd)
                if isinstance(self.venue, RealVenue): self.venue.gtd = rv.gtd; self.venue.api.expire_mode = api.expire_mode
            bad = next((x for x in steps if x['ok'] is False), None); res['error'] = None if ok else (f"{bad['step']}: {bad['detail']}" if bad else 'נכשלה')
            self._event('test', 'בדיקת חיבור ' + ('עברה' if ok else f"נכשלה — {res['error']}"), push=True); self.save()
        return res

    def test_margin_api(self):
        """7.6: read-only check of the new CEX.IO margin API (getPositions) with the margin key. Nothing is opened or changed."""
        k = self.keys(); key, sec = k.get('margin_key') or '', k.get('margin_secret') or ''
        if not (key and sec): r = dict(ok=None, detail='אין מפתח מרג\'ין. צור מפתח בחשבון המרג\'ין של CEX.IO עם הרשאות Read ו-Trade בלבד, והזן אותו בדף.')
        else:
            m = CX.CexMargin(key, sec)
            try:
                d = m.positions(); li = d if isinstance(d, list) else ((d or {}).get('positions') if isinstance(d, dict) else None)
                r = dict(ok=True, detail=f'יש גישה לממשק המרג\'ין החדש. פוזיציות פתוחות: {len(li or [])}', raw=str(d)[:600])
            except Exception as e: r = dict(ok=False, detail=str(e)[:200])
        r['t'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))
        with self.lock: self.st['margin_api_test'] = r; self.save()
        return r

    def test_order_types(self):
        """7.6: checks two order types the router may use, with orders that cannot fill, cancelled at once:
        Stop Limit: a buy whose trigger is twice the price (fires only if the price doubles within seconds).
        Post-only: a limit buy at half the price with a post-only flag. If the exchange rejects the flag it is not supported; if it accepts
        it, it is accepted but not proven (a post-only flag shows its effect only on an order that would cross), so the router keeps
        using it only after a real fill shows the maker fee. Needs Read + Trade and free dollars for the minimum size."""
        k = self.keys(); out = []
        if not (k.get('key') and k.get('secret') and self.account()): return dict(ok=False, steps=[dict(step='מפתחות', ok=False, detail='חסרים מפתח, סוד או מזהה תת-חשבון')])
        api = self.api_factory(k['key'], k['secret']); rv = RealVenue(api, self.account(), self.st.get('limits'))
        try: q = rv.quote(); L_ = rv.limits(); bal = rv.balances()
        except Exception as e: return dict(ok=False, steps=[dict(step='מחיר ומגבלות', ok=False, detail=str(e)[:200])])
        def one(name, side, otype, price, extra, tif='GTC'):
            qty = L_.qty(max(L_.base_min, L_.quote_min / price) * 1.05); cid = f'bltype{int(self.clock() * 1000)}{len(out)}'; self._my_cids.add(cid)   # 9.9.5
            if bal['USD']['total'] - bal['USD']['hold'] < qty * max(price, q['ask']) * 1.01: out.append(dict(step=name, ok=None, detail=f'דולג: אין מספיק דולרים פנויים ({qty * price:.2f}$)')); return
            try:
                d = self._send(dict(cid=cid, sleeve='test', side=side.lower(), otype=otype, qty=qty, price=price, tif=tif, extra=extra, free_usd=bal['USD']['total'] - bal['USD']['hold']), venue=rv,
                               raw=dict(side=side, amount_base=f'{qty:.{L_.bp}f}', price=f'{price:.{L_.pp}f}')) or {}      # V0.11 S2A: the one sender, the same request
                st_ = str(d.get('status') or '').upper()
                if st_ == 'REJECTED': out.append(dict(step=name, ok=False, detail=f"נדחתה: {d.get('rejectReason')}", raw=str(d)[:300])); return
                try: api.cancel(cid)
                except Exception: pass
                time.sleep(1.)
                try: o2 = (api.orders(self.account(), client_id=cid) or [{}])[0]
                except Exception: o2 = {}
                filled = float(o2.get('executedAmountCcy1') or 0)
                out.append(dict(step=name, ok=filled == 0, detail=f"התקבלה ({st_ or '?'}) ובוטלה; סטטוס אחרון {o2.get('status')}" + (f'; בוצע {filled:.8f} BTC — בדוק באתר' if filled else ''), raw=str(d)[:300]))
            except Exception as e:
                msg = str(e)[:200]; unsupported = getattr(e, 'http', None) in (400, 422)
                out.append(dict(step=name, ok=False if unsupported else None, detail=('הבורסה לא מקבלת את זה: ' if unsupported else 'שגיאה: ') + msg))
        p2 = L_.px_buy(q['ask'] * 2.); one('Stop Limit (טריגר בכפול מהמחיר)', 'BUY', 'Stop Limit', p2, {'stopPrice': f'{p2:.{L_.pp}f}'})
        p_ = L_.px_buy(q['bid'] * .5); one('Post-only (דגל postOnly, במחצית המחיר)', 'BUY', 'Limit', p_, {'postOnly': True})
        res = dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), steps=out, stop_limit=next((x['ok'] for x in out if x['step'].startswith('Stop')), None),
                   post_only=('accepted_unproven' if next((x['ok'] for x in out if x['step'].startswith('Post')), None) else next((x['ok'] for x in out if x['step'].startswith('Post')), None)))
        res['ok'] = all(x['ok'] is not False for x in out) if out else False
        ev_ = (self.st.get('exec_verify') or {}).get('post_only')
        if ev_ in ('ignored', 'proven') and self.safe('post_only_keep_verdict', True):
            # V0.08: a deliberate crossing order already decided it (13.12: 'ignored' at 06:28, then two clicks on this weaker test at 06:28
            # and 06:29 set it back to 'accepted_unproven', so post-only was trusted again). An order that was only accepted proves nothing more.
            res['post_only'] = 'proven' if ev_ == 'proven' else False; res['post_only_from'] = 'exec_verify'
        with self.lock: self.st['order_types'] = res; self._event('test', 'בדיקת סוגי פקודות: Stop Limit ' + {True: 'נתמך', False: 'לא נתמך', None: 'לא נבדק'}[res['stop_limit']] + ', post-only ' + {'accepted_unproven': 'התקבל (לא הוכח)', False: 'לא נתמך' if not res.get('post_only_from') else 'לא נאכף (לפי אימות הביצוע)', 'proven': 'מוכח (לפי אימות הביצוע)', None: 'לא נבדק'}[res['post_only']]); self.save()
        return res

    def verify_execution(self):
        """V0.06 (the research: two economic assumptions never proven). Two deliberate orders at the exchange minimum, about 3-10 cents in all:
        1. post-only: a post-only BUY at the ask (it would take liquidity). Rejected = the flag works ('proven'); filled = the exchange ignores
           it (the router stops sending it, and the fill shows the taker fee); resting = not proven either way (cancelled).
        2. taker fee: one IOC buy at the minimum, then one IOC sell of the same amount: the fee of each as the exchange reports it, with every
           fee field it sent (a promotional fee balance shows there). The current fee from the exchange's own endpoint is read too."""
        k = self.keys(); out = []
        if not (k.get('key') and k.get('secret') and self.account()): return dict(ok=False, steps=[dict(step='מפתחות', ok=False, detail='חסרים מפתח, סוד או מזהה תת-חשבון')])
        # V0.11 (S0-01, safety.verify_books): with real money on, the two test orders go through the books (registered and written to disk before
        # each is sent, booked to the core when they fill, under the account's lock so no step runs between them), and none is sent while the
        # account is stopped. V0.10 sent them beside the books: a sell-back that failed left BTC no book knew (a balance mismatch, orphan BTC).
        vb_ = bool(self.safe('verify_books', True)) and self.st.get('mode') == 'live' and isinstance(self.venue, RealVenue) and not isinstance(self.venue, SimVenue)
        with (self.lock if vb_ else threading.Lock()):
            # fix round: the stop is checked once the lock is held (a stop pressed while this call waited for a step is seen)
            if vb_ and (any(h['kind'] in HALT_BLOCK for h in self._hard()) or getattr(self, '_halt_now', None) or self.clock() < float(getattr(self, '_exit_until', 0) or 0)):
                return dict(ok=False, steps=[dict(step='עצירה', ok=False, detail='המסחר בחשבון עצור: אימות הביצוע לא שולח פקודות עכשיו')])
            return self._verify_run(k, vb_ and self.st.get('mode') == 'live')

    def _verify_run(self, k, vb_):
        out = []
        api = self.api_factory(k['key'], k['secret']); rv = RealVenue(api, self.account(), self.st.get('limits'))
        try: q = rv.quote(); L_ = rv.limits(); bal = rv.balances()
        except Exception as e: return dict(ok=False, steps=[dict(step='מחיר ומגבלות', ok=False, detail=str(e)[:200])])
        try: fee_now = rv.fee()
        except Exception as e: fee_now = dict(error=str(e)[:120])
        qty = L_.qty(max(L_.base_min, L_.quote_min / q['ask']) * 1.1)
        if bal['USD']['total'] - bal['USD']['hold'] < qty * q['ask'] * 1.01: return dict(ok=False, steps=[dict(step='דולרים', ok=False, detail=f'אין מספיק דולרים פנויים ({qty * q["ask"]:.2f}$)')])
        def send(name, side, price, tif, extra=None, q_=None):
            q_ = q_ or qty; cid = f'blver{int(self.clock() * 1000)}{len(out)}'; self._my_cids.add(cid); rec = None
            if vb_:
                rec = dict(cid=cid, sleeve='test', verify=True, side=side.lower(), type='Limit', qty=q_, price=price, tif=tif, placed=self.clock(), status='sent', filled=0., avg=None, fee=0., final=False,
                           chase=None, cancel_req=False, mid=q.get('mid'), note=name)
                self.st['orders'][cid] = rec
                try: self._persist()
                except Exception as e:
                    self.st['orders'].pop(cid, None); return dict(step=name, status='error', detail=f'הספרים לא נשמרו לפני השליחה ({type(e).__name__}); הפקודה לא נשלחה')
            try:
                d = self._send(dict(cid=cid, sleeve='test', side=side.lower(), otype='Limit', qty=q_, price=price, tif=tif, extra=extra, free_usd=bal['USD']['total'] - bal['USD']['hold']), venue=rv,
                               raw=dict(side=side, amount_base=f'{q_:.{L_.bp}f}', price=f'{price:.{L_.pp}f}')) or {}      # V0.11 S2A: the one sender, the same request
            except Exception as e:
                if rec is not None:
                    if getattr(e, 'not_sent', False) or (hasattr(e, 'definite') and e.definite()): rec.update(status='rejected', final=True, note=str(e)[:160])
                    else: rec.update(status='unknown', note=str(e)[:160])          # no answer: resolved by its id at the next steps (booked if it filled)
                return dict(step=name, status='error', http=getattr(e, 'http', None), detail=str(e)[:200])
            if str(d.get('status') or '').upper() == 'REJECTED':
                if rec is not None: rec.update(status='rejected', final=True, note=str(d.get('rejectReason'))[:160])
                return dict(step=name, status='rejected', detail=str(d.get('rejectReason'))[:200])
            time.sleep(1.)
            try: o2 = (api.orders(self.account(), client_id=cid) or [{}])[0]
            except Exception: o2 = {}
            filled = float(o2.get('executedAmountCcy1') or 0); quote = float(o2.get('executedAmountCcy2') or 0); fee = float(o2.get('feeAmount') or 0)
            if rec is not None and o2: self._update(rec, RealVenue._o(o2))
            if not filled:
                try:
                    api.cancel(cid)
                    if rec is not None and not rec.get('final'): rec.update(cancel_req=True, cancel_t=self.clock())
                except Exception: pass
            raw = {kk: o2.get(kk) for kk in o2 if 'fee' in str(kk).lower() or 'commission' in str(kk).lower()}
            return dict(step=name, side=side, status='filled' if filled else 'resting', filled=filled, quote=quote, fee=fee, fee_ccy=o2.get('feeCurrency'),
                        rate=round(fee / quote, 6) if quote and str(o2.get('feeCurrency') or 'USD').upper() in ('USD', 'USDT', 'USDC') else None, fee_raw=raw or None)
        po = send('post-only שחוצה את המחיר', 'BUY', L_.px_buy(q['ask']), 'GTC', {'postOnly': True}); out.append(po)
        prior = (self.st.get('order_types') or {}).get('post_only')
        refused = po['status'] == 'rejected' or (po['status'] == 'error' and po.get('http') in (400, 422))
        # a refusal proves the flag only when the same flag was accepted on an order that could not cross (the 7.6 test), or the reason names it
        post_only = ('proven' if refused and (prior in ('accepted_unproven', 'proven') or 'post' in str(po.get('detail') or '').lower()) else
                     'refused_unclear' if refused else 'ignored' if po['status'] == 'filled' else 'unproven')
        def back(b_):                                      # sell back what was bought (less a fee taken in BTC)
            q2 = L_.qty(b_['filled'] - (b_['fee'] if str(b_.get('fee_ccy') or '').upper() == 'BTC' else 0.))
            return send('מכירה חזרה (taker)', 'SELL', L_.px_sell(q['bid'] * .997), 'IOC', q_=q2) if q2 >= L_.base_min - 1e-12 else dict(step='מכירה חזרה', status='skipped', detail=f'נשאר {q2:.8f} BTC, מתחת למינימום')
        if po['status'] == 'filled': out.append(back(po))   # it bought at the ask: that fill is a taker fill
        else:
            b_ = send('קנייה מיידית (taker)', 'BUY', L_.px_buy(q['ask'] * 1.003), 'IOC'); out.append(b_)
            if b_['status'] == 'filled': out.append(back(b_))
        rates = [x['rate'] for x in out if x.get('status') == 'filled' and x.get('rate') is not None]
        bchk = None
        try:
            # V0.08: the fills checked against the balance (as fee_measured does for the bot's own fills): a reported 0 counts as a measured 0 only
            # when the dollars and the bitcoin moved by exactly the filled amounts (a fee the exchange did not report would show as a shortfall)
            time.sleep(1.); bal2 = rv.balances(); fl_ = [x for x in out if x.get('status') == 'filled']
            if fl_:
                eu = sum((x['quote'] if x.get('side') == 'SELL' else -x['quote']) - (x['fee'] if str(x.get('fee_ccy') or 'USD').upper() != 'BTC' else 0.) for x in fl_)
                eb = sum((-x['filled'] if x.get('side') == 'SELL' else x['filled']) - (x['fee'] if str(x.get('fee_ccy') or '').upper() == 'BTC' else 0.) for x in fl_)
                ru = (bal2['USD']['total'] - bal['USD']['total']) - eu; rb = (bal2['BTC']['total'] - bal['BTC']['total']) - eb; mid_ = float(q.get('mid') or q['ask'])
                val = ru + rb * mid_; traded = sum(x['quote'] for x in fl_)
                bchk = dict(ok=abs(val) <= max(.005, .0005 * traded), residual_usd=round(val, 6), traded_usd=round(traded, 4), n=len(fl_))
        except Exception as e: bchk = dict(ok=False, error=f'{type(e).__name__}')
        res = dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), post_only=post_only, taker_rate=round(sum(rates) / len(rates), 6) if rates else None,
                   fee_endpoint=fee_now, steps=out, ok=bool(out), balance_check=bchk)
        with self.lock:
            ot = dict(self.st.get('order_types') or {})
            if post_only == 'proven': ot['post_only'] = 'proven'
            elif post_only == 'ignored': ot['post_only'] = False
            self.st['order_types'] = ot; self.st['exec_verify'] = res; self._need_bal = True
            self._event('test', f"אימות ביצוע: post-only {dict(proven='עובד (נדחה כשחצה)', ignored='לא נאכף (התמלא)', unproven='לא הוכרע', refused_unclear='נדחה בלי הוכחה שהדגל עצמו מוכר — הרץ קודם את בדיקת סוגי הפקודות')[post_only]}; עמלת taker " +
                        ('לא נמדדה' if res['taker_rate'] is None else f"{res['taker_rate'] * 100:.3f}%"), push=True); self.save()
        return res

    def test_margin(self):
        """Read-only check of the legacy margin API (open positions). Nothing is opened."""
        k = self.keys(); m = CX.LegacyMargin(k.get('legacy_uid'), k.get('legacy_key'), k.get('legacy_secret'))
        try: r = m.positions(); ok = True; d = r.get('data') if isinstance(r, dict) else r; detail = f'יש גישה. פוזיציות פתוחות: {len(d or [])}'
        except Exception as e: ok = False; detail = str(e)[:200]
        with self.lock: self.st['margin_test'] = dict(ok=ok, detail=detail, t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))); self.save()
        return self.st['margin_test']

    # ---------- plan from the engine
    def set_plan(self, plan):
        with self.lock: self.plan = plan; self.plan_at = self.clock()      # 9.9.2: when it arrived, for the plan-age check

    # ---------- helpers
    def equity(self, q, b=None):
        b = b or self.last_bal
        return None if not b or not q else b['USD']['total'] + b['BTC']['total'] * q['mid']

    twin_feed = None          # V0.11 stage 2 (S2E, enforce.twins): twins.Feed, set by the engine; None = nothing is recorded for the paper twin

    def _twin_note(self, s, dq, px, fee):
        """one fill, for the paper twin's meter (memory only). While an event is being applied (event_order) it waits for its end, like every record"""
        if self._tx_defer(self._twin_note, (s, dq, px, fee), {}): return
        try: self.twin_feed.note(s, dq, px, fee)
        except Exception: self.log('live twin feed', traceback.format_exc()[-200:])

    CORE_MODES = {'v7': 'V7 (כמו עד היום)', 'conservative': 'שמרני: V8, יעד קטן כשהתנודתיות גבוהה', 'experiment': 'ניסוי בכסף קטן: כלל מהמפעל, בתקציב ובתקרת הפסד'}

    def core_scale(self):
        """8.2: the conservative core (V8's volatility target, 40% a year, known at the last daily close) or 1 for V7's own target.
        V0.11 stage 2 (S2E): 0 while the owner has the core in shadow: V7's target itself is still taken and recorded, and none of it is held in real money."""
        if self.mod_off('core'): return 0.
        if self.st.get('core_mode', 'v7') != 'conservative': return 1.
        try: return min(1., max(0., float(((self.plan or {}).get('twin') or {}).get('cons_scale', 1.))))
        except Exception: return 1.

    def set_experiment(self, idea_id, budget_usd, loss_cap_pct, confirm=None, eligible=None, by='owner'):
        """9.9 (board rec 12): a small-money experiment for one idea of the research factory that is a candidate (passed its test and 56
        days of paper). Only in an account other than the main one, only after the phrase, only inside the budget; the loss cap ends it."""
        with self.lock:
            if self.name == 'main': return dict(ok=False, error='ניסוי רק בחשבון נפרד (תת-חשבון עם מפתחות משלו), לא בחשבון הראשי')
            if not _consent('experiment', confirm): return dict(ok=False, error=_consent_err('experiment'))
            if eligible is not None and idea_id not in eligible: return dict(ok=False, error='הרעיון לא במצב "מועמד לניסוי"')
            try: b = float(budget_usd); lc = float(loss_cap_pct)
            except Exception: return dict(ok=False, error='תקציב או תקרה לא תקינים')
            if not (10 <= b <= 500) or not (5 <= lc <= 50): return dict(ok=False, error='תקציב 10$ עד 500$, תקרת הפסד 5% עד 50%')
            ex = dict(id=str(idea_id), budget_usd=b, loss_cap_pct=lc, state='on', start_value=None, start_equity=None, lost_usd=0., confirmed_at=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())))
            self._mod_line('core', by=by, core_mode='experiment', exp=ex); self.st['experiment'] = ex
            self.st['core_mode'] = 'experiment'; self.st['core']['pending'] = True
            self._event('core', f'ניסוי בכסף קטן: {idea_id}, תקציב {b:.0f}$, תקרת הפסד {lc:.0f}%', push=True); self.save(); return dict(ok=True)

    def stop_experiment(self, why='עצרת', by='owner'):
        with self.lock:
            ex = self.st.get('experiment')
            if not ex: return dict(ok=False, error='אין ניסוי')
            v7_ = self.safe('exp_end_v7ns', True); new = dict(state='off', stopped=why, **({'to': 'v7ns'} if v7_ else {}))
            self._mod_line('core', by=by, exp=dict(ex, **new)); ex.update(new); self.st['core']['pending'] = True
            self._event('core', f'הניסוי נעצר: {why}' + ('. הליבה חוזרת ליעד של V7 בתוך התקציב של הניסוי; כדי שתנהל את כל החשבון בחר V7 במצב הליבה' if v7_ else ''), push=True); self.save(); return dict(ok=True)

    def _exp_src(self):
        """V0.11 S2C fix round (M9, live.safety.exp_end_v7ns): who sets the core's target while the core mode is 'experiment': (source, target 0..1, decision
        day). A read. 'experiment': its own rule (target None: it waits for a plan). 'v7ns': V7ns' target of the day, on the experiment's dollars only (min(equity,
        budget): never more than the owner gave it; the whole account follows V7 when he sets the core mode back): the envelope refused the experiment
        (plan.experiment.refused), the owner stopped it, or its loss cap was reached while the envelope is on. 'end': 0, as before (the loss cap with the
        envelope not on; an experiment that ended before this version; the switch off)."""
        ex = self.st.get('experiment') or {}; pl = self.plan or {}; pe = pl.get('experiment') or {}; tw = pl.get('twin') or {}; day = tw.get('decision_day')
        if ex.get('state') == 'on':
            if pe.get('refused') and pe.get('id') == ex.get('id'): return 'v7ns', pe.get('target'), pe.get('day') or day
            return 'experiment', None if pe.get('id') != ex.get('id') and self.safe('exp_end_v7ns', True) else pe.get('target'), pe.get('day') or day      # (a plan made for another experiment is no answer: the core waits for its own)
        if self.safe('exp_end_v7ns', True) and (self._en('envelope') == 'on' if ex.get('stopped') == EXP_CAP else ex.get('to') == 'v7ns'): return 'v7ns', tw.get('core_target'), day
        day = pe.get('day') or day
        if day is None and ex.get('stopped') == EXP_CAP and self.safe('exp_end_v7ns', True): day = 'loss_cap'          # (the cap was hit with no plan at all: the sale does not wait for one)
        return 'end', 0., day

    def _experiment_target(self, eq):
        """The target of an experiment's core and the equity it may use (_exp_src: the experiment's own, V7ns' with the risk dial, or 0); None when it waits for a
        plan. Ends the experiment when its loss cap is hit, also when the plan carries no experiment (its rule failed, or it did not arrive: V0.11 S2C second fix
        round, live.safety.exp_end_v7ns): an experiment that traded has a loss whether its rule answers today or not."""
        ex = self.st.get('experiment') or {}; pe = (self.plan or {}).get('experiment') or {}; use = min(eq, float(ex.get('budget_usd') or 0) or eq); src, t, _ = self._exp_src()
        if ex.get('state') == 'on' and not (src == 'v7ns' and ex.get('start_equity') is None):      # (one the envelope refused before it traded has no loss yet)
            if src == 'experiment' and (pe.get('id') != ex.get('id') or t is None) and (ex.get('start_equity') is None or not self.safe('exp_end_v7ns', True)): return None
            bud = float(ex['budget_usd'])
            if ex.get('start_equity') is None:          # (in the journal too: a start on older books counts the loss from the same point, not from the crash)
                new = dict(start_equity=round(float(eq), 2), start_value=round(use, 2)); self._mod_line('core', by='bot', exp=dict(ex, **new)); ex.update(new)
            lost = float(ex['start_equity']) - float(eq); ex['lost_usd'] = round(lost, 2)          # the loss since the start, measured on the account's equity
            if lost > bud * float(ex['loss_cap_pct']) / 100:                                         # against the budget (not the account), so a large account cannot hide it
                self._mod_line('core', by='bot', exp=dict(ex, state='off', stopped=EXP_CAP)); ex['state'] = 'off'; ex['stopped'] = EXP_CAP; self._event('core', f"הניסוי נעצר: תקרת הפסד ({ex['loss_cap_pct']:.0f}% מ-{bud:.0f}$, הפסד {lost:.2f}$)", push=True); src, t, _ = self._exp_src()
        if src == 'end': return 0., use
        return None if t is None else (float(min(1., max(0., t))) * (self.dial() if src == 'v7ns' else 1.), use)

    def set_swing(self, on, confirm=None, by='owner'):
        """9.9.2: the swing sleeve in real money (and shadow) needs its own phrase; off at once, without a phrase. An open swing lot is
        still managed (target, stop, time exit) when it is turned off; only new entries stop."""
        with self.lock:
            if on and not _consent('swing', confirm): return dict(ok=False, error=f'התנודה הקצרה לא נבדקה במרשם המחקרים ונבדקה בעמלה נמוכה מזו של החשבון. ' + _consent_err('swing'), need_confirm=SWING_CONFIRM)
            ok_ = dict(on=bool(on), t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))); self._mod_line('swing', by=by, consent=bool(on), ok=ok_['on'], approved_t=ok_['t']); self.st['swing_ok'] = ok_
            self._event('swing', 'תנודה קצרה: ' + ('הופעלה עם המשפט' if on else 'כבויה לכניסות חדשות'), push=True); self.save(); self._publish(self.last_quote)
            return dict(ok=True, swing_ok=self.st['swing_ok'])

    def swing_state(self):
        """V0.11 stage 1 (FB-6): the one answer to "does the swing sleeve trade real money now", read the way the money path decides it
        (_swing): the account is live, the sleeve is on (sleeves.swing), safety.swing_real is on, and its approval was given while
        safety.swing_needs_confirm asks for one. The approval alone (swing_ok, what /control showed as "on") never sends a real order while
        safety.swing_real is off: every signal is recorded on paper (swing_paper_only). Every page reads this. A read: changes nothing."""
        sl = bool((self.cfg.get('sleeves') or {}).get('swing', True)); live = self.st.get('mode') == 'live'; sw = bool(self.safe('swing_real', False))
        need = bool(self.safe('swing_needs_confirm', True)); ok_ = self.st.get('swing_ok') or {}; appr = bool(ok_.get('on'))
        real = bool(sl and live and sw and (appr or not need))
        if not sl: he = 'כבויה: השרוול כבוי בהגדרות (sleeves.swing)'
        elif not live: he = 'לא בכסף אמיתי: החשבון במצב ' + str(self.st.get('mode') or 'off')
        elif not sw: he = 'נייר בלבד: המתג safety.swing_real כבוי בהגדרות, ולכן כל אות נרשם על הנייר' + (' (האישור שנתת נשמר, אבל לבדו הוא לא שולח פקודה אמיתית)' if appr else '')
        elif need and not appr: he = 'ממתינה לאישור: המתג safety.swing_real דלוק, ובלי האישור אות לא מבוצע'
        else: he = 'בכסף אמיתי: המתג safety.swing_real דלוק' + (f" והאישור ניתן ב-{ok_.get('t')}" if appr else ' (בלי צורך באישור)')
        return dict(real=real, approved=appr, approved_t=ok_.get('t'), switch=sw, needs_approval=need, sleeve_on=sl, mode=self.st.get('mode'), paper=bool(sl and live and not real), he=he)

    def set_core_mode(self, mode, by='owner'):
        """8.2: V7's core target as it is, or the conservative one (smaller when volatility is high). Takes effect at once: the core rebalances.
        No phrase: it can only lower the BTC share (never above V7's own target)."""
        with self.lock:
            if mode not in self.CORE_MODES: return dict(ok=False, error='מצב לא מוכר')
            if mode == 'experiment' and not (self.st.get('experiment') or {}).get('state') == 'on': return dict(ok=False, error='ניסוי מתחיל רק דרך "ניסוי בכסף קטן" עם המשפט שלו')
            old = self.st.get('core_mode', 'v7')
            if old != mode: self._mod_line('core', by=by, core_mode=mode)
            self.st['core_mode'] = mode
            if old != mode:
                self.st['core']['pending'] = True; self._event('core', f'מצב הליבה: {self.CORE_MODES[mode]} (במקום {self.CORE_MODES[old]})', push=True)
            self.save(); return dict(ok=True, core_mode=mode)

    def dial_own(self):
        """7.8: the risk dial (share of the plan's exposure this account takes), 0.05..1 on a spot account: the owner's setting. V0.11 S2F fix round
        (live.safety.dial_checked): a stored value that is no finite number is a damaged setting, not a dial of 0.05: the last good one stays (_dial_seen)"""
        x = self.cfg.get('risk_dial', 1.)
        if self.safe('dial_checked', True) and _num(x) is None: k = self._dial_ok(self.st.get('dial_own'), .05); return 1. if k is None else k
        try: return min(1., max(.05, float(x)))
        except Exception: return 1.

    @staticmethod
    def _dial_ok(x, lo):
        """a dial that was kept: the number when it is a finite one from lo to 1, else None"""
        v = _num(x); return v if v is not None and lo - 1e-6 <= v <= 1. + 1e-6 else None

    def _dial_seen(self):
        """V0.11 S2F fix round (live.safety.dial_checked): the owner's dial as it was when it was last read well (kept only while it is under 1, the default), and one
        event when the stored one is damaged"""
        v = _num(self.cfg.get('risk_dial', 1.))
        if not self.safe('dial_checked', True): self.st.pop('dial_own', None); self.st.pop('dial_bad', None); return
        if v is None:
            if not self.st.get('dial_bad'):
                self.st['dial_bad'] = True; self._event('risk', f'החשיפה השמורה בהגדרות פגומה (לא מספר). ממשיכים עם ×{self.dial_own():g}' + (', הערך התקין האחרון' if self._dial_ok(self.st.get('dial_own'), .05) is not None else ', ברירת המחדל') + '. שום דבר לא נמכר בגלל זה. קבע אותה מחדש בדף', push=True)
            return
        self.st.pop('dial_bad', None); v = min(1., max(.05, v))
        if v < 1.: self.st['dial_own'] = v
        else: self.st.pop('dial_own', None)

    def dial(self):
        """the dial every sizing uses: the owner's (dial_own) and, only while enforce.glide is 'on' (V0.11 stage 2, S2F, D1.4), at most the glide of the
        decision day (_glide_step). Never above the owner's, so the glide can only lower an exposure."""
        d = self.dial_own()
        if self._en('glide') != 'on': return d
        import goalcards as GC
        G = self.st.get('glide'); K = self.st.get('glide_dial'); g = self._dial_ok(G.get('g') if isinstance(G, dict) else None, GC.GLIDE_DIAL)
        if g is None: g = self._dial_ok(K.get('g') if isinstance(K, dict) else None, GC.GLIDE_DIAL)          # (S2F fix round: a damaged record is not a dial of 0.05: the last good one, else the owner's own)
        return d if g is None else min(d, g)

    def _glide_facts(self, q):
        """what a decision of the glide needs: (the plan, the account's value, the decision day, the glide, why there is none)"""
        import goalcards as GC
        m = _num(self.cfg.get('glide_monthly')); W = _num(self.equity(q)); day = ((self.plan or {}).get('twin') or {}).get('decision_day') or self.st['core'].get('day'); g = GC.glide(W, m)
        return m, W, day, g, str(self.cfg.get('glide_plan_why') or 'no_plan') if m is None else 'no_equity' if g is None else 'no_day' if day is None else None

    def _glide_step(self, q):
        """V0.11 stage 2 (S2F, D1.4, enforce.glide, 'off' by default): goalcards.glide() with the account's value and the owner's monthly deposit plan
        (cfg['glide_monthly'], given by the engine to the main account only), taken once a decision day and kept in the books (st['glide']); a plan lowered
        inside the day lowers it at once. 'shadow': a record only (dial() does not read it), with one line a day of what the core would hold less. 'on': dial()
        takes the lower of the two; when that lowers it inside a day (the owner's click) the core is sized again at once and may sell without waiting for a plan, as
        after set_risk. A higher one waits for the next decision, as every raise. No plan, a plan that is not approved, or no balance: the dial of before stays, the
        reason and its time are written (the card says them), and nothing rises. V7ns's target, the exits and the safety lines are never touched.
        S2F fix round: one row a decision day in the blocks ledger while in shadow (glide_would); the days ('would') stay when the switch goes off; a damaged
        record goes back to the last good value (st['glide_dial']), with one event."""
        mode = self._en('glide'); G = self.st.get('glide')
        if mode == 'off':
            self.st.pop('glide_dial', None)
            if isinstance(G, dict) and G.get('would'): self.st['glide'] = dict(would=G['would'])
            else: self.st.pop('glide', None)
            return
        import goalcards as GC
        m, W, day, g, why = self._glide_facts(q); now_ = round(self.clock()); K = self.st.get('glide_dial'); k0 = self._dial_ok(K.get('g') if isinstance(K, dict) else None, GC.GLIDE_DIAL)
        if G is not None and (not isinstance(G, dict) or 'g' in G and self._dial_ok(G['g'], GC.GLIDE_DIAL) is None):
            G = {k_: v_ for k_, v_ in G.items() if k_ != 'g'} if isinstance(G, dict) else {}
            if k0 is not None: G.update(g=k0, day=K.get('day'), mode='on')
            self._event('risk', 'חוגת הגלישה: הרשומה השמורה שלה הייתה פגומה (לא מספר בין 0.75 ל-1). ' + ('ממשיכים עם הערך התקין האחרון עד ההחלטה הבאה.' if k0 is not None else 'עד החישוב הבא קובעת החשיפה שקבעת.'), push=mode == 'on')
        G = self.st['glide'] = {} if G is None else G; g0 = self._dial_ok(G.get('g'), GC.GLIDE_DIAL); m0 = _num(G.get('monthly_deposit'))
        if why is None and (G.get('day') != day or g0 is None or m0 is None or m < m0 - 1e-9):
            if G.get('day') == day and g0 is not None: g = min(g, g0)          # (a plan raised inside the day waits for the next decision)
            if mode == 'on' and k0 is not None and K.get('day') == day: g = min(g, k0)          # (and so does a record that lost its day)
            G.update(day=day, g=round(g, 6), equity=round(W, 2), monthly_deposit=m, t=now_, less_usd=self._glide_less(q, g)); W_ = [r for r in G.get('would') or [] if isinstance(r, dict)]
            if mode == 'shadow' and not any(r.get('day') == day and r.get('mode', 'shadow') == 'shadow' for r in W_): self._glide_would(day, g, G['less_usd'], W)
            G['would'] = [r for r in W_ if r.get('day') != day or r.get('mode', 'shadow') != mode][-179:] + [dict(day=day, mode=mode, g=round(g, 4), less_usd=G['less_usd'])]
        if why is None: G.pop('why_t', None)
        elif G.get('why') != why: G['why_t'] = now_
        if mode == 'on' and self._dial_ok(G.get('g'), GC.GLIDE_DIAL) is not None: self.st['glide_dial'] = dict(g=G['g'], day=G.get('day'))
        elif mode != 'on': self.st.pop('glide_dial', None)
        own = self.dial_own(); now = self.dial(); was = _num(G.get('used')); first = G.get('mode') != 'on'; same = G.get('used_day') == day; G.update(why=why, mode=mode, used=now, used_day=day)
        if mode == 'on' and now < own - 1e-9 and (first or (same and was is not None and now < was - 1e-9)):
            # the owner's click, or a plan lowered inside the day (a new day's own target sizes the core anyway)
            self.st['core']['pending'] = True
            if self.safe('cap_down_sells', True): self.st['core']['owner_down'] = True
            self._event('risk', f'חוגת הגלישה: החשיפה ×{now:.2f} במקום ×{own:.2f}; הליבה מתאימה את עצמה', push=True)

    def _glide_would(self, day, g, less, W):
        """the shadow's row of one decision day in the blocks ledger (code glide_would): the dollars that the core would hold less, and their share of the whole
        account (S2F second fix round: of its value W, never of the part of it that the plan is applied to, which max_equity_usd and the harvest's own money make
        smaller). No target or no value: no percent, never 0"""
        own = self.dial_own(); W = _num(W); pct = None if less is None or W is None or W <= 0 else round(less / W * 100, 2)
        self._block('glide_would', f'(צל) חוגת הגלישה: ×{g:.2f}, החשיפה שלך ×{own:.2f}. ' + ('יעד הליבה לא ידוע עכשיו' if less is None else 'שווי החשבון לא ידוע עכשיו' if pct is None else f'הליבה הייתה קטנה יותר ב-{pct:.1f}% מהחשבון' if pct > 0 else 'היא לא הייתה מקטינה את הליבה'),
                    sleeve='core', side='*', want_usd=less, got_usd=0., key=('glide_would', day), extra=dict(day=day, dial=round(own, 4), dial_would=round(min(own, g), 4), less_pct=pct))

    def _glide_failed(self):
        """the step of the glide failed: the dial of before stays (dial() reads what is kept) and the card says so"""
        G = self.st.get('glide')
        if not isinstance(G, dict): G = self.st['glide'] = {}
        if G.get('why') != 'error': G.update(why='error', why_t=round(self.clock()))

    def _glide_stuck(self, q):
        """why the glide shown is not a fresh decision, and since when: (code, time or None). (None, None) = the last decision of the day used the plan, the
        account's value and the engine's plan of now"""
        import goalcards as GC
        G = self.st.get('glide'); G = G if isinstance(G, dict) else {}; mode = self._en('glide'); m, W, day, g, why = self._glide_facts(q)
        if self.st.get('mode', 'off') == 'off': return 'acct_off', None
        if G.get('why') == 'error': return 'error', _num(G.get('why_t'))
        if why: return why, _num(G.get('why_t')) if G.get('why') == why else None
        if self.plan_at is None: return 'no_engine', None
        if self.clock() - float(self.plan_at) > (float(self.safe('plan_max_age_s', 900.) or 0) or 900.): return 'no_engine', float(self.plan_at)
        if G.get('mode') != mode or G.get('day') != day or self._dial_ok(G.get('g'), GC.GLIDE_DIAL) is None: return 'not_yet', None
        return None, None

    def glide_note(self):
        """V0.11 S2F second fix round (S2F-r2): what the live page says of the glide (status['risk']['glide']): the mode, the exposure in force and, in the words of the
        risk page's card (goalcards.glide_words, the one function of both pages), whether it works or stands still, why and since when"""
        import goalcards as GC
        try: why, t_ = self._glide_stuck(self.last_quote)
        except Exception: why, t_ = 'error', None
        g = dict(mode=self._en('glide'), dial=self.dial(), why=why, why_since=_utc_min(t_)); return dict(g, text=GC.glide_words(g)['line'])

    def _glide_less(self, q, g):
        """how many dollars less the core would hold at today's target with the glide g than with the owner's dial (0 when the glide does not bind)"""
        if self.st.get('core_mode') == 'experiment': return 0.          # (an experiment has its own budget; the dial is not in its size)
        t = _f(((self.plan or {}).get('twin') or {}).get('core_target')); eq = _f(self.eq_used(q)) if q else None; own = self.dial_own()
        return None if t is None or eq is None or g is None else round(t * float(self.core_scale()) * max(0., own - g) * eq, 2)

    def glide_view(self):
        """the glide as the risk page shows it: what is kept while it is not off, else what it would be now (a read; nothing is kept)"""
        import goalcards as GC
        mode = self._en('glide'); G = self.st.get('glide'); G = G if isinstance(G, dict) else {}; q = self.last_quote; m, W, day, g1, why = self._glide_facts(q); g = self._dial_ok(G.get('g'), GC.GLIDE_DIAL) if mode != 'off' else None
        if g is None: g = g1
        w_ = [r for r in G.get('would') or [] if isinstance(r, dict) and r.get('mode', 'shadow') == 'shadow']; b_ = [r for r in w_ if r.get('less_usd')]; why, t_ = self._glide_stuck(q) if mode != 'off' else (why, None)
        return dict(mode=mode, dial_own=self.dial_own(), dial=self.dial(), g=None if g is None else round(g, 4), monthly=m, day=G.get('day'), why=why, why_since=_utc_min(t_), t=G.get('t'),
                    less_usd=self._glide_less(q, g), would=b_[-10:], would_n=len(b_), would_days=len(w_))

    def eq_used(self, q, b=None):
        """Equity the plan is applied to: the whole account, or at most max_equity_usd when that cap is set.
        8.1: without the range-harvest sleeve's own money (its cash and its lots), which only that sleeve uses."""
        eq = self.equity(q, b); cap = float(self.cfg.get('max_equity_usd') or 0)
        # V0.10: and without the budget set aside for a waiting request to turn the harvest to real money (hv_reserve): the core plans without it now,
        # as it will once the harvest runs, so the dollars are there when it comes due (V0.09: the core spent them a minute after the request)
        if eq is not None and q: eq = max(eq - self.hv_value(q['mid']) - self.hv_reserve(), 0.)
        if eq is not None and self.safe('own_capital', True):
            # 9.9.10: dollars held by orders the bot did not send (another pair, the website) are not the bot's to plan with: the core
            # wanted 50% of an account whose dollars were partly locked in orders of another pair, and the harvest's buys were refused 20 times a day
            eq = max(eq - float(((self.st.get('holds') or {}).get('foreign_usd')) or 0.), 0.)
        return None if eq is None else (min(eq, cap) if cap > 0 else eq)

    def event_window(self):
        g = self.cfg.get('event_guard') or {}
        if not g.get('on'): return None
        try:
            import macro as MC, pandas as pd
            return MC.near(pd.Timestamp(self.clock(), unit='s', tz='UTC'), self.home, before_h=float(g.get('before_min', 30)) / 60, after_h=float(g.get('after_min', 30)) / 60)
        except Exception: return None

    def _hard(self):
        """V0.06: the halts that stop trading (an entry-only block of mode 'entry' does not)"""
        return [h for h in self.st['halts'] if not h.get('entry_only')]

    def _entry_fresh(self, h):
        """V0.06: an entry-only block holds until ENTRY_HALT_S (30 minutes) after its cause was last seen."""
        return bool(h.get('entry_only')) and self.clock() - float(h.get('last') or h.get('t') or 0) < ENTRY_HALT_S

    def _entry_gate(self, sleeve=None, pauses=True, sync=True, quiet=False):
        """V0.11 (S0-02, live.safety.one_gate): the one answer to "may a NEW buy of this sleeve go out now": None, or (gate code, why) of the
        first reason, in this order: a hard halt that stops everything, the stop-mode expectation floor, an entry-only block that still holds
        (the kill switch's, or one of mode 'entry'), the Risk Authority, the PC clock, the order sync (sync=True), a pause (pauses=True), a
        lesson in force (sleeve given). Overrides the user set are honoured. blocked(entry=True), _entry_code, _entry_why and the harvest all
        read it: in V0.10 the harvest counted every STORED halt (an entry-only block that had ended 30 minutes after its cause still stopped
        its buys while the core bought again) and ignored the kill switch's block, and _entry_why counted an expired expectation block.
        quiet (V0.11 stage 1, H61 fix round): the same answer with no record written (the harvest gate's paper twin asks it every step)."""
        hs = self._hard()
        hb = next((h for h in hs if h.get('kind') in HALT_BLOCK), None)
        if hb is not None: return ('halt_' + str(hb['kind']), 'עצירה של החשבון')
        if any(h.get('kind') in HALT_ENTRY for h in hs): return ('halt_expect', 'רצפת הציפייה')
        fe = next((h for h in self.st['halts'] if self._entry_fresh(h)), None)
        if fe is not None: return ('kill_switch' if fe.get('kind') == 'kill' else 'halt_entry', 'חסימת קניות: ' + str(fe.get('reason') or WARN_HE.get(fe.get('kind'), fe.get('kind'))))
        rw = self._risk_block_why()
        if rw and not self._ov('risk'): return ('risk_block', rw)
        cw_ = self._cap_why() if pauses else None          # V0.11 S2B third fix round: the owner's cap is set and its amount is not known: it passes like a pause
        if cw_: return ('cap_unknown', cw_)
        if self.st.get('dq_entry') and not self._ov('dq_entry'): return ('dq_entry', 'איכות הנתונים: ' + str(self.st['dq_entry']))
        if sync and not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True) and not self._ov('sync'): return ('sync_unconfirmed', 'מצב הפקודות בבורסה לא אושר בצעד הזה')
        ps = self._pauses() if pauses else {}
        if ps: return ('pause_' + str(next(iter(ps))), 'השהיה: ' + ' · '.join(ps.values()))
        if sleeve and self.mod_off(sleeve): return ('module_shadow', MOD_WHY)          # V0.11 stage 2 (S2E): the owner moved this module to shadow (his act: no override of a gate ends it)
        lb = self._lesson_block(sleeve) if sleeve else None
        if lb: return (lb.get('code') or 'lesson_block', lb['why'])
        ls_ = self._ls_gate_safe(sleeve, quiet=quiet) if sleeve else None             # V0.11 F4 (FB-16): the account loss stop ('on' only; shadow records)
        if ls_: return ls_
        return None

    def _prune_entry_halts(self):
        """V0.11 (S0-02, live.safety.prune_entry_halts): an entry-only block whose cause was not seen for ENTRY_HALT_S (30 minutes) leaves the
        list of halts, with one message per kind. V0.10 kept it for good: the page listed it as a stop, and the harvest read it as an account
        halt. The kill switch keeps its own identical rule (_kill_check). A twin block leaves the other copy's seen orders as they are."""
        gone = [h for h in self.st.get('halts') or [] if h.get('entry_only') and h.get('kind') != 'kill' and not self._entry_fresh(h)]
        if not gone: return 0
        self.st['halts'] = [h for h in self.st['halts'] if not any(h is g for g in gone)]
        for k in dict.fromkeys(h.get('kind') for h in gone):
            self._event('resume', f'חסימת הקניות הסתיימה: {WARN_HE.get(k, k)} לא נראה {ENTRY_HALT_S // 60} דקות. קניות חדשות מותרות שוב', push=True)
        return len(gone)

    # ---------- V0.11 stage 2, S2F second fix round (S2F-N1, live.safety.expect_perf_base): the expectation floors after a new starting point
    def _expect_mode(self):
        m = self.safe('expect_perf_base', 'shadow'); return m if m in ('off', 'shadow', 'on') else 'shadow'

    def expect_days(self, days):
        """the days the floors in force are read at: days (since the account's real start), or, only while expect_perf_base is 'on' and there is a newer starting point,
        the days since that point"""
        at, new = self.perf_base(); return max((self.clock() - at) / 86400, 1e-6) if new and self._expect_mode() == 'on' else days

    def _expect_by(self, r, days, hf, wf, k_, lvl, d):
        """the two expectation floors by both dates: 'start' = as before (the days since the account's real start), 'point' = the days since the last starting point, from
        which the value (r) is measured too. The curves fall with the days, so the floors of a newer point are higher: 'on' only stops and warns earlier. None (nothing
        computed, nothing written) while there is no newer point, or in 'off': then every setting is the same step. 'shadow': the floors in force are 'start', and a day
        on which only 'point' would have stopped or warned has one row in the blocks ledger (expect_base_would) and its place in st['expect_would'] (the worst of the day)"""
        at, new = self.perf_base(); m = self._expect_mode()
        if not new or m == 'off': return None
        dp = max((self.clock() - at) / 86400, 1e-6); up = lambda f_: None if f_ is None else 1 - (1 - f_) * k_          # (as the lines above: the owner's own dial)
        hi = lambda a, b: b if a is None or b is not None and b > a else a          # (never under the floor of before, whatever a curve file says)
        hp, wp = hi(hf, up(floor_at(self.curves['halt']['curve'], dp))), hi(wf, up(floor_at(self.curves['warn']['curve'], dp)))
        side = lambda t_, n_, h_, w_: dict(since=_utc_day(t_), days=round(n_, 2), halt_floor=h_, warn_floor=w_, halt_usd=None if h_ is None else round(lvl(h_), 2), warn_usd=None if w_ is None else round(lvl(w_), 2))
        out = dict(mode=m, start=side(self.st['started_at'], days, hf, wf), point=side(at, dp, hp, wp))
        if m != 'shadow' or r is None: return out
        wait = bool(self.st.get('flow_cand')) and self.safe('flows_in_guards', True); now = 2 if hf is not None and r < hf else 1 if wf is not None and r < wf else 0
        would = 2 if hp is not None and r < hp else 1 if wp is not None and r < wp else 0
        if would <= now or (would == 2 and wait): return out          # (a deposit or a withdrawal being confirmed: the halt decides on the next read, here too)
        what = {2: 'halt', 1: 'warn'}[would]; W = [x for x in self.st.get('expect_would') or [] if isinstance(x, dict)]; last = W[-1] if W and W[-1].get('day') == d else None
        if last is None:
            self.st['expect_would'] = W[-179:] + [dict(day=d, would=what)]
            self._block('expect_base_would', f'(צל) רצפת הציפייה לפי נקודת ההתחלה האחרונה ({out["point"]["since"]}) הייתה ' + ('עוצרת כניסות' if would == 2 else 'מזהירה') + f': השווי {r * 100:.1f}% מנקודת הפתיחה, הקו {(hp if would == 2 else wp) * 100:.1f}%. הקו שבתוקף, מתחילת החשבון: ' + f'{((hf if would == 2 else wf) or 0) * 100:.1f}%',
                        key=('expect_base_would', d), extra=dict(day=d, would=what, ratio=round(r, 4), halt_floor=hf, warn_floor=wf, halt_floor_point=hp, warn_floor_point=wp))
        elif would == 2 and last.get('would') != 'halt': last['would'] = 'halt'          # (one row a day; the count below keeps the worst of the day)
        return out

    def expect_he(self):
        """both floors in one line, for the risk page and the live page (None while there is no newer starting point, or with the switch off)"""
        by = (self.st.get('guard') or {}).get('by')
        if not isinstance(by, dict) or self._expect_mode() == 'off' or not self.perf_base()[1]: return None
        s, p = by['start'], by['point']; f = lambda x: '—' if x is None else f'{x:,.2f}$'
        one = lambda he, x: f"{he} ({x['since']}, {x['days']:.0f} ימים): עצירה מתחת ל-{f(x['halt_usd'])}, אזהרה מתחת ל-{f(x['warn_usd'])}"
        W = [x for x in self.st.get('expect_would') or [] if isinstance(x, dict) and str(x.get('day')) >= p['since']]; n = lambda k: sum(x.get('would') == k for x in W)
        return 'רצפת הציפייה לפי שני תאריכים. ' + one('מתחילת החשבון', s) + '. ' + one('מנקודת ההתחלה האחרונה', p) + '. ' + (
            'בתוקף: לפי נקודת ההתחלה האחרונה (expect_perf_base = on).' if by.get('mode') == 'on' else
            f"בתוקף: מתחילת החשבון. השנייה בצל בלבד (expect_perf_base): מאז הנקודה היא לבדה הייתה עוצרת כניסות ב-{n('halt')} ימים ומזהירה ב-{n('warn')} ימים.")

    def _expect_lift(self, r, wf):
        """V0.11 (S0-02, live.safety.expect_lift, OFF by default: stop mode is the user's choice that an automatic halt waits for him): a
        stop-mode expectation-floor halt is lifted after expect_lift_h hours with the value back above the WARNING line (above the halt line,
        so it does not flap at it). Entry mode needs none (its block ends 30 minutes after the cause), warn mode stores none."""
        h_ = next((h for h in self.st['halts'] if h.get('kind') == 'expect' and not h.get('entry_only')), None)
        if h_ is None or r is None or wf is None or r < wf: self.st.pop('_expect_ok_since', None); return False
        t0 = float(self.st.setdefault('_expect_ok_since', self.clock()))
        try: need = max(0., float(self.safe('expect_lift_h', 1.)))
        except (TypeError, ValueError): need = 1.
        if self.clock() - t0 < need * 3600: return False
        self.st['halts'] = [h for h in self.st['halts'] if h is not h_]; self.st.pop('_expect_ok_since', None)
        self._event('resume', f'רצפת הציפייה: השווי מעל קו האזהרה כבר {need:g} שעות; כניסות חדשות מותרות שוב', push=True); return True

    def blocked(self, entry=False, sleeve=None):
        hs = [h['kind'] for h in self.st['halts'] if not h.get('entry_only')]
        he = [h['kind'] for h in self.st['halts'] if h.get('entry_only') and self.clock() - float(h.get('last') or h.get('t') or 0) < ENTRY_HALT_S]      # V0.06
        if any(k in HALT_BLOCK for k in hs) or any(not self._ov('pause_' + k) for k in self.st['pauses']): return True      # 9.9.15: a pause the user overrode does not block
        if entry and self.safe('one_gate', True): return self._entry_gate(sleeve) is not None        # V0.11 (S0-02): the same answer as the harvest and the skip messages
        return entry and (any(k in HALT_ENTRY for k in hs) or bool(he) or (self._risk_block_why() is not None and not self._ov('risk')) or self._cap_why() is not None or (bool(self.st.get('dq_entry')) and not self._ov('dq_entry'))
                          or (not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True) and not self._ov('sync'))
                          or (sleeve is not None and self._lesson_block(sleeve) is not None)       # 9.9.24: a lesson in force (entries of that sleeve only)
                          or (sleeve is not None and self.mod_off(sleeve))                         # V0.11 stage 2 (S2E)
                          or (sleeve is not None and self._ls_gate_safe(sleeve) is not None))      # V0.11 F4 (FB-16)

    # ---------- 9.9.3 batch C5: the plan's risk, allocation and market-state fields. A missing or broken field changes nothing.
    def _plan_part(self, key, flag):
        if not self.safe(flag, True): return None
        r = (self.plan or {}).get(key)
        return r if isinstance(r, dict) else None

    def _risk_block_why(self):
        """The Risk Authority's entry block in this account's plan (risk.py), as the reason to show; None when there is none."""
        r = self._plan_part('risk', 'risk_gate')
        if not r or r.get('block_entries') is not True: return None
        w = r.get('why'); return 'רשות הסיכון: ' + (' · '.join(str(x) for x in list(w)[:3]) if isinstance(w, (list, tuple)) and w else 'אין כניסות חדשות')

    def _state_exec(self):
        """plan['state']['exec'] when the engine marks the market state enforced (statemachine.py; state.enforce, default off), else None."""
        s = self._plan_part('state', 'state_exec')
        if not s or s.get('enforce') is not True or not isinstance(s.get('exec'), dict): return None
        return s['exec']

    def _num01(self, x):
        try:
            v = float(x)
            return min(1., max(0., v)) if v == v else 1.
        except Exception: return 1.

    @staticmethod
    def _f01(x):
        """V0.11 (S0-15): a factor from 0 to 1, or None when it is not a number (NaN or text)"""
        try: v = float(x)
        except Exception: return None
        return min(1., max(0., v)) if v == v else None

    # ---------- 9.9.24: the error loop's lessons (lessons.py). The engine sends only lessons that are in force; a missing or broken field changes nothing.
    def _lessons(self, raw=False):
        """plan['lessons'] when the engine marks it enforced, else None. raw: also while the user's override holds (for the list of stops)."""
        L = self._plan_part('lessons', 'lessons_gate')
        if not L or L.get('enforce') is not True: return None
        return L if raw or not self._ov('lessons') else None

    def _lesson_block(self, sleeve):
        """A lesson in force that blocks new buys of this sleeve: dict(id, why), or None. It never touches a sale or an exit, never stops the
        account, and the user's override 'lessons' lifts it.
        V0.11 (S0-15, safety.plan_parts_gate): a lessons part that cannot be read (an error here), or one the engine marks failed (plan
        parts.lessons), blocks the new buys of every sleeve but the core (code lessons_error); V0.10 swallowed the error and allowed the buy.
        V0.11 (S0-20, safety.lessons_no_core): a lesson never blocks the core (V7's own route), also a '*' block or a core block of a cached or
        older plan (V0.10 matched '*' for the core: a min_edge lesson with no measured edge kept V7's core buy waiting)."""
        if sleeve == 'core' and self.safe('lessons_no_core', True): return None
        if not self.safe('plan_parts_gate', True):
            try:
                L = self._lessons()
                if not L or not sleeve: return None
                for b in L.get('blocks') or []:
                    if isinstance(b, dict) and b.get('sleeve') in (sleeve, '*'): return dict(id=b.get('id'), why=f"לקח {b.get('id') or ''}: {b.get('why') or 'אין כניסות חדשות'}")
            except Exception: pass
            return None
        if not sleeve: return None
        try:
            L = self._lessons()
            if L:
                for b in L.get('blocks') or []:
                    if isinstance(b, dict) and b.get('sleeve') in (sleeve, '*'):
                        if b.get('id') == 'lessons_error': return self._lessons_error(sleeve, b.get('why'))
                        return dict(id=b.get('id'), why=f"לקח {b.get('id') or ''}: {b.get('why') or 'אין כניסות חדשות'}")
            pa = (self.plan or {}).get('parts')
            if isinstance(pa, dict) and pa.get('lessons') == 'failed': return self._lessons_error(sleeve, 'המנוע לא הצליח לקרוא את מעגל הטעויות בנר הזה')
        except Exception as e: return self._lessons_error(sleeve, f'החלק של הלקחים בתוכנית לא נקרא ({type(e).__name__})')
        return None

    def _lessons_error(self, sleeve, why=None):
        """V0.11 (S0-15): the fail-closed answer when the lessons part failed: a block for every sleeve but the core, under the lessons switch
        and the user's override 'lessons' like any lesson"""
        if sleeve == 'core' or not self.safe('lessons_gate', True) or self._ov('lessons'): return None
        return dict(id='lessons_error', code='lessons_error', why='מעגל הטעויות לא נקרא: ' + str(why or 'אין כניסות חדשות במסלולים שאינם הליבה')[:160])

    def _relaxed(self, code):
        """True when a lesson the user promoted lifts this rule gate (gapaudit.GATES marks the few gates that may be lifted)."""
        try:
            L = self._lessons(raw=True); return bool(L) and code in (L.get('relax') or [])
        except Exception: return False

    def _entry_code(self, sleeve=None):
        """The gate code (gapaudit.GATES) of the reason _entry_why gives, in the same order."""
        if self.safe('one_gate', True): return (self._entry_gate(sleeve) or ('halt_other',))[0]       # V0.11 (S0-02)
        hs = [h['kind'] for h in self._hard()]; hb = next((k for k in hs if k in HALT_BLOCK), None)
        if sleeve and self.mod_off(sleeve): return 'module_shadow'          # V0.11 stage 2 (S2E)
        if any(k in HALT_ENTRY for k in hs): return 'halt_expect'
        if self._risk_block_why(): return 'risk_block'
        if self._cap_why(): return 'cap_unknown'
        if self.st.get('dq_entry'): return 'dq_entry'
        if not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True): return 'sync_unconfirmed'
        if self._pauses(): return 'pause_' + str(next(iter(self._pauses())))
        if sleeve and self._lesson_block(sleeve): return 'lesson_block'
        return 'halt_' + hb if hb else 'halt_other'

    def _entry_why(self, sleeve=None):
        """Why new entries are blocked now (the expectation floor, the Risk Authority, a pause), for the skip messages."""
        if self.safe('one_gate', True): return (self._entry_gate(sleeve) or (None, 'עצירה'))[1]       # V0.11 (S0-02): an expired entry-only 'expect' is no reason
        if sleeve and self.mod_off(sleeve): return MOD_WHY          # V0.11 stage 2 (S2E)
        if any(h['kind'] in HALT_ENTRY for h in self.st['halts']): return 'רצפת הציפייה'
        rw = self._risk_block_why()
        if rw: return rw
        cw_ = self._cap_why()
        if cw_: return cw_
        if self.st.get('dq_entry'): return 'איכות הנתונים: ' + str(self.st['dq_entry'])       # 9.9.3 batch C7: the PC clock is off
        if not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True): return 'מצב הפקודות בבורסה לא אושר בצעד הזה'
        if self._pauses(): return 'השהיה: ' + ' · '.join(self._pauses().values())
        lb = self._lesson_block(sleeve) if sleeve else None
        return lb['why'] if lb else 'עצירה'

    def _entry_usd(self, sleeve, usd, free=None):
        """9.9.3 batch C5: the dollars a NEW buy of this sleeve may use: the Risk Authority's size_factor and max_buy_usd (risk.py), the
        allocator's cap when it is enforced (allocator.py: cap minus what the sleeve holds) and, when the market state is enforced
        (statemachine.py), at most max_cash_share of the free cash. Every step is a min(): the result is never more than usd.
        Returns (usd, notes)."""
        self._cut_parts = cuts = []                 # 9.9.24: the gate codes of the cuts made here, for the block ledger
        try: u = max(float(usd), 0.)
        except Exception: return usd, []
        notes = []; cw_ = self._cap_why()
        if cw_: u = 0.; notes.append(cw_); cuts.append('cap_unknown')          # V0.11 S2B third fix round: a cap whose amount is not known is no 'no cap'
        r = self._plan_part('risk', 'risk_gate')
        if r:
            f = self._num01(r.get('size_factor', 1.))
            if f < 1.: u *= f; notes.append(f'רשות הסיכון: גודל ×{f:g}'); cuts.append('risk_size')
            try: mb = float(r['max_buy_usd']) if r.get('max_buy_usd') is not None else None
            except Exception: mb = None
            ob_ = 0.
            if sleeve == 'core' and mb is not None and mb == mb and self.safe('core_room_open_buys', True):
                # V0.11 S2B second fix round: under an owner's cap the core leaves room for the buys that already rest (the harvest's ladder, a range buy)
                try: mb, ob_ = self._core_room(float((self.last_quote or {})['mid']))
                except Exception: ob_ = 0.
            elif sleeve != 'core' and mb is not None and mb == mb and self.safe('cap_all_sleeves', True):
                # V0.11 S2B third fix round: every sleeve leaves room for every other buy that can still fill, the core's own included (one function, _cap_room)
                try: mb, ob_ = self._cap_room(float((self.last_quote or {})['mid']), sleeve) or (mb, 0.)
                except Exception: mb = 0.; notes.append('רשות הסיכון: המקום מתחת לתקרה לא חושב')
            if mb is not None and mb == mb and u > max(mb, 0.):
                u = max(mb, 0.); notes.append(f'רשות הסיכון: עד {u:.2f}$' + (f' (אחרי {ob_:.2f}$ בקניות אחרות שמחכות בבורסה)' if ob_ > .005 else '')); cuts.append('risk_max_buy')
        pg_ = self.safe('plan_parts_gate', True)     # V0.11 (S0-15): a part that cannot be read is no reason for more (fail-closed, never the core)
        try:
            # 9.9.24: a lesson in force makes a new buy of its sleeve smaller (a factor from 0 to 1, so never more)
            # V0.11 (S0-20, safety.lessons_no_core): never the core's (V7's own route; V0.10 applied '*' and 'core' factors to it)
            Ls = None if sleeve == 'core' and self.safe('lessons_no_core', True) else self._lessons(); sz = (Ls or {}).get('size')
            if isinstance(sz, dict):
                if pg_ and sleeve != 'core' and any(self._f01(sz.get(k_, 1.)) is None for k_ in (sleeve, '*')): f = 0.     # a factor that is not a number
                else: f = min(self._num01(sz.get(sleeve, 1.)), self._num01(sz.get('*', 1.)))
                if f < 1.: u *= f; notes.append(f'מעגל הטעויות: גודל ×{f:g}'); cuts.append('lesson_size')
            elif pg_ and sz is not None and sleeve != 'core': u = 0.; notes.append('מעגל הטעויות: הגודל בתוכנית לא נקרא'); cuts.append('lesson_size')
        except Exception:
            if pg_ and sleeve != 'core': u = 0.; notes.append('מעגל הטעויות: הגודל בתוכנית לא נקרא'); cuts.append('lesson_size')
        a = self._plan_part('alloc', 'alloc_gate')
        if a and a.get('enforce') is True:
            cu = ((a.get('caps_usd') or {}) if isinstance(a.get('caps_usd'), dict) else {}).get(sleeve)
            try:
                cu = float(cu) if cu is not None else None
                if cu is not None and cu == cu:
                    q = self.last_quote or {}; px = float(q.get('mid') or 0)
                    if pg_: held = float(((self.st['core'].get('btc', 0.)) if sleeve == 'core' else (self.st[sleeve].get('lot', 0.))) or 0.) if sleeve in ('core', 'bid', 'swing', 'lab') else None      # this sleeve's only
                    else: held = {'core': self.st['core'].get('btc', 0.), 'bid': self.st['bid'].get('lot', 0.), 'swing': self.st['swing'].get('lot', 0.), 'lab': self.st['lab'].get('lot', 0.)}.get(sleeve)
                    room = max(cu - (held or 0.) * px, 0.) if held is not None and px > 0 else max(cu, 0.)
                    if u > room: u = room; notes.append(f'מקצה: תקרת {SLEEVE_HE.get(sleeve, sleeve)} {cu:.2f}$'); cuts.append('alloc_cap')
            except Exception:
                if pg_ and sleeve != 'core': u = 0.; notes.append(f'מקצה: התקרה של {SLEEVE_HE.get(sleeve, sleeve)} בתוכנית לא נקראה'); cuts.append('alloc_cap')
        ex = self._state_exec()
        if ex is not None:
            cs = self._num01(ex.get('max_cash_share', 1.))
            if cs < 1.:
                fr = self.free_usd() if free is None else free
                if u > cs * fr: u = cs * fr; notes.append(f"מצב שוק {ex.get('state_he') or ''}: עד {cs*100:.0f}% מהמזומן הפנוי"); cuts.append('state_cash')
        return u, notes

    def _count_today(self):
        d = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); self.st['day'] = {d: self.st['day'].get(d, 0)}; return d

    def _sell_cap(self, n):
        """V0.11 (S0-07, live.safety.daycap_sells_free): the daily cap n is for new exposure; sells have their own, daycap_sell_x times it (0 =
        none). A runaway guard only (an exchange that refuses the same sell every step): V7's de-risking and the exits never reach it."""
        try: x = float(self.safe('daycap_sell_x', 3.))
        except (TypeError, ValueError): x = 3.
        return int(math.ceil(n * x)) if x > 0 else 10 ** 9

    def _rej_sells(self, d):
        """V0.11 (B2 fix round, live.safety.daycap_sell_rejects): today's sells the exchange refused, the harvest's apart from the others"""
        rs_ = self.st.get('rej_sells')
        if not isinstance(rs_, dict) or rs_.get('d') != d: rs_ = self.st['rej_sells'] = dict(d=d, main=0, harvest=0)
        return rs_

    def _rej_count(self, rec, d):
        """a sell the exchange refused at once is counted for today (daycap_sell_rejects); no other order is"""
        if rec.get('side') == 'sell' and rec.get('status') == 'rejected' and rec.get('sleeve') not in ('liq', 'test', 'manual') and self.safe('daycap_sells_free', True) and self.safe('daycap_sell_rejects', True):
            rs_ = self._rej_sells(d); sc_ = 'harvest' if rec.get('sleeve') == 'harvest' else 'main'; rs_[sc_] = int(rs_.get(sc_) or 0) + 1

    def _day_undo(self, d, ch_):
        """an order that was counted and never went out (not sent, or the books could not be written): not counted, and its chase not either"""
        self.st['day'][d] = max(0, self.st['day'][d] - 1)
        if ch_ is not None and ch_.get('day_n') == d: ch_.pop('day_n', None)

    def _fit_min(self, usd, price, side='buy', fee=None, lim=None):
        """V0.11 (S0-08, safety.fit_min): (qty, None) when `usd` makes an order the exchange takes at the order's own price (a buy with its fee),
        else (None, why). Nothing is rounded up to the minimum: when the sleeve's own cash is what binds, a minimum order costs more than it has."""
        lim = lim or self.venue.limits(); f_ = (float(self._hv_fee()) if fee is None else float(fee)) if side == 'buy' else 0.
        q_ = lim.qty(float(usd) / (float(price) * (1 + f_)))
        if lim.ok(q_, price): return q_, None
        return None, (f'אין מספיק מזומן במסלול למנה: {float(usd):.2f}$ במחיר {float(price):,.1f}$' + (' עם העמלה' if f_ else '') +
                      f' הם {q_ * float(price):.2f}$, מתחת למינימום של הבורסה ({lim.min_usd(price):.2f}$)')

    def _dormant(self, sleeve, want_usd, min_usd):
        """V0.11 (S0-08, safety.fit_min): a sleeve whose size is under one order the exchange takes cannot trade at this account size. V0.10
        said nothing of it (the lab returned silently, the range buy and the swing wrote an exch_min skip, the harvest 'under the minimum' every
        step): kept in st['dormant'][sleeve] for the page (status['dormant']) and written once a day as a skip (code sleeve_dormant). Cleared
        when the sleeve places an order or its size reaches the minimum. B3 fix round: also when the sleeve no longer sizes a buy (_dormant_sweep:
        the lab's rules removed, the harvest off, paused, at its loss cap, with all its lots open or released, a sleeve turned off, a range buy or
        swing record not renewed for DORMANT_EVENT_H hours, a mode change), and the day's one message is kept apart (st['dormant_said']), so a
        record that goes and comes back the same day writes no second line."""
        if not self.safe('fit_min', True): return
        D = self.st.setdefault('dormant', {}); o_ = D.get(sleeve) or {}; d_ = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); w_ = float(want_usd or 0.); m_ = float(min_usd or 0.)
        D[sleeve] = dict(want=round(w_, 2), min=round(m_, 2), since=o_.get('since') or round(self.clock()), t=round(self.clock()), day=d_); self._dorm_seen_().add(sleeve)
        S_ = self.st.setdefault('dormant_said', {})
        if (S_.get(sleeve) or o_.get('day')) != d_:
            S_[sleeve] = d_
            self._event('skip', f'{SLEEVE_HE.get(sleeve, sleeve)}: רדום. הגודל שלו ({w_:.2f}$) מתחת למינימום של הבורסה ({m_:.2f}$), ולכן הוא לא סוחר בגודל החשבון הזה', code='sleeve_dormant', ctx=dict(sleeve=sleeve, side='buy', want_usd=w_))

    def _dormant_clear(self, sleeve):
        D = self.st.get('dormant')
        if D and sleeve in D: D.pop(sleeve, None)

    def _dorm_seen_(self):
        s_ = getattr(self, '_dorm_seen', None)
        if s_ is None: s_ = self._dorm_seen = set()
        return s_

    def _dormant_keep(self, sleeve):
        """B3 fix round: the sleeve did not size a buy in this step for a reason that says nothing of its size (a pause, a closed gate, a halt,
        a lost order being looked for, its cash under the minimum at the mid, no equity read yet): its dormant record, if any, stays as it is"""
        if (self.st.get('dormant') or {}).get(sleeve): self._dorm_seen_().add(sleeve)

    DORMANT_EVENT_H = 26.          # the range buy and the swing size a buy once per window or signal: a record not renewed for this long is old

    def _dormant_sweep(self, ran):
        """B3 fix round (safety.fit_min): a dormant record went only when its sleeve placed a buy, so one whose sleeve stopped sizing buys (lab rules
        removed, the harvest off, paused or released, a sleeve turned off) stayed on the page for good. The harvest and the lab look at their size
        on every step they run: a record of one that ran this step to its end (`ran`) and neither renewed it (_dormant) nor kept it (_dormant_keep,
        a reason that says nothing of its size) goes; a step that raised keeps it. The range buy and the swing size one per window or signal:
        their record goes when the sleeve is off or after DORMANT_EVENT_H hours. A release and a mode change drop the record where they happen."""
        D = self.st.get('dormant')
        if not D or not self.safe('fit_min', True): return
        seen_ = self._dorm_seen_(); now = self.clock(); sl_ = self.cfg.get('sleeves') or {}
        for k_ in list(D):
            if k_ in ('harvest', 'lab'): drop_ = (k_ in ran and k_ not in seen_) or (k_ == 'lab' and not sl_.get('lab', True))
            else: drop_ = not sl_.get(k_, True) or now - float((D.get(k_) or {}).get('t') or 0.) > self.DORMANT_EVENT_H * 3600
            if drop_: D.pop(k_, None)

    def _cap_qty(self, qty, ref0, cap, lim, side='buy', force=False):
        """7.8: the size of one order under max_order_usd (`cap`, already known to bind). V0.11 (S0-04, safety.cap_min_floor): V0.10 cut every
        order but the emergency sale's to cap/price before the exchange's minimum was checked, so a cap under the minimum (set_risk took 1$)
        refused every order of every sleeve, the stops, V7's de-risking sells and the take-profit sells too, on every step. Now a sell is never
        cut under one order the exchange takes (its minimum + 2%, never more than what was asked), and a forced sell (a stop, an urgent exit, a
        harvest lot sold now, the user's own sell from the page) is not cut at all: both only lower the exposure. A buy keeps the user's cap
        (one under the minimum is refused, as before; set_risk no longer takes such a cap). Off = V0.10.
        B3 fix round: a cut sell never leaves behind a rest under one such order, which the exchange would refuse alone (a chase of V7's de-risking
        under a 9$ cap ended on 0.000178 BTC it could not sell; a 28$ sell under a 20$ cap left 8$): the whole is sent now (less than one minimum
        order more than the cut size, and only for a sell, which lowers the exposure)."""
        qc = lim.qty(cap / ref0)
        if not self.safe('cap_min_floor', True) or side != 'sell': return qc
        if force: return qty
        qmin = round(ceil_to(lim.min_usd(ref0) * 1.02 / ref0, lim.lot), lim.bp)
        q_ = max(qc, min(qmin, qty))
        if q_ < qty and round(qty - q_, lim.bp) < qmin: return qty
        return q_

    def _min_usd_now(self):
        """V0.11 (S0-04): the exchange's minimum order in dollars at the last price (the venue's limits, else the ones kept in the books)."""
        px_ = (self.last_quote or {}).get('mid') or (self.plan or {}).get('px')
        if not px_: return None
        try: lim_ = self.venue.limits() if self.venue is not None else Limits(self.st.get('limits'))
        except Exception: lim_ = Limits(self.st.get('limits'))
        return lim_.min_usd(float(px_))

    def _place(self, sleeve, side, qty, price, otype='Limit', tif='GTC', expire_ms=None, force=False, chase=None, extra=None, meta=None):
        lim = self.venue.limits(); qty = lim.qty(qty); cap = float(self.cfg.get('max_order_usd') or 0); ref0 = price if price else (self.last_quote or {}).get('mid')
        if cap > 0 and ref0 and qty * ref0 > cap and sleeve not in ('liq', 'test'): qty = self._cap_qty(qty, ref0, cap, lim, side, force)        # 7.8: one order is at most max_order_usd; the chase sends the rest later
        if self.cfg.get('exec_split') and ref0 and sleeve == 'core' and self.depth_fn is not None:     # 9.9: the depth split (execution.plan_order), core only (it re-sends its gap every cycle), only ever smaller
            try:
                # V0.11 (S0-08, safety.fit_min): no slice under the exchange's minimum (MIN_SLICE_USD, 12.5$, can be under it: a 25$ buy was cut
                # to 12.51$ against a learned 12.61$ minimum and refused every time); an order whose slice would be under it is sent whole
                fm_ = self.safe('fit_min', True)
                sl_ = EXE.plan_order(side, qty * ref0, float(ref0), self.depth_fn(side), **(dict(min_slice=max(EXE.MIN_SLICE_USD, lim.min_usd(ref0) * 1.05)) if fm_ else {}))
                if len(sl_) > 1 and sl_[0]['usd'] < qty * ref0:
                    q2 = lim.qty(sl_[0]['usd'] / ref0)
                    if 0 < q2 < qty and (not fm_ or lim.ok(q2, ref0)): qty = q2; self.st['split_n'] = int(self.st.get('split_n') or 0) + 1
            except Exception: pass
        if any(h['kind'] in HALT_BLOCK for h in self._hard()) and sleeve != 'liq': return None
        if getattr(self, '_halt_now', None) and sleeve != 'liq': return None          # 9.9.2: a stop pressed while this step was busy
        if sleeve != 'liq' and self.clock() < float(getattr(self, '_exit_until', 0) or 0): return None      # 9.9.3 batch C7: the orderly exit is under way
        if side == 'buy' and sleeve not in ('liq', 'test', 'manual') and not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True):
            # 9.9.6: no new buy while this step could not confirm the exchange's orders (a duplicate of an order that did go through)
            if self.st.get('_sync_note') != int(self.clock() // 600):
                self.st['_sync_note'] = int(self.clock() // 600); self._event('skip', 'קנייה נדחתה: מצב הפקודות בבורסה לא אושר בצעד הזה (קריאת הפקודות נכשלה); תישלח כשהקריאה תצליח', code='sync_unconfirmed', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * (ref0 or 0)))
            return self._passing(sleeve, 'sync')
        if side == 'buy' and sleeve not in ('liq', 'test', 'manual', 'drill') and (cw_ := self._cap_why()):
            # V0.11 S2B third fix round (live.safety.cap_unknown_waits): the owner's cap is set and its amount for this money is not known: a chase begun before
            # waits too. Sells and exits are never asked here
            self._block('cap_unknown', f'{SLEEVE_HE.get(sleeve, sleeve)}: הקנייה ממתינה: {cw_}', sleeve=sleeve, side='buy', want_usd=qty * (ref0 or 0)); return self._passing(sleeve, 'cap')
        if side == 'buy' and sleeve in LS_SLEEVES and self._ls_on_breached():
            # V0.11 F4 fix round (FB-16): with the loss stop 'on' (the owner's click) and breached, no buy of its sleeves goes out at all: a lab
            # chase begun before the breach, a re-send; their entries were already denied. Sells and exits are never asked here
            self._block('loss_stop', 'עצירת הפסד בחשבון: קנייה של השרוול לא נשלחה', sleeve=sleeve, side='buy', want_usd=qty * (ref0 or 0)); return None
        if side == 'buy' and self.mod_off(sleeve):
            # V0.11 stage 2 (S2E): a module the owner moved to shadow buys nothing with real money, whichever path asks (a chase begun before, a re-send). Sells and exits are never asked
            self._block('module_shadow', f'{SLEEVE_HE.get(sleeve, sleeve)}: {MOD_WHY}', sleeve=sleeve, side='buy', want_usd=qty * (ref0 or 0)); return None
        if side == 'buy' and sleeve in CTL_SLEEVES and self._ctl_gate(sleeve, qty * (ref0 or 0)): return None          # V0.11 stage 2 (S2C, T1): 'on', or a sleeve the owner stopped
        if side == 'sell' and sleeve in LS_SLEEVES and self._stopping(sleeve, urgent=force or bool((extra or {}).get('stopPrice'))): return None          # V0.11 stage 2 (S2C, T1): the owner stopped it a moment ago: its BTC is on its way to the core, which sells it
        if side == 'buy' and sleeve not in ('liq', 'test', 'manual') and self._gen_hold():
            # V0.11 (B1 fix round, safety.state_gen_hold): the books came from an older copy of the state file; no new buy until the orders sent after
            # it were looked for on the exchange (orphan_recover), or state_gen_hold_min minutes passed. Sells and exits go on.
            if self.st.get('_gen_note') != int(self.clock() // 600):
                self.st['_gen_note'] = int(self.clock() // 600); self._event('skip', 'קנייה נדחתה: הספרים נקראו מעותק קודם של קובץ המצב; קניות חדשות ממתינות עד שהפקודות שנשלחו אחריו נבדקות מול הבורסה (מכירות ממשיכות)', code='state_fallback', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * (ref0 or 0)))
            return self._passing(sleeve, 'books')
        # V0.11 (S0-07, live.safety.daycap_sells_free): the daily cap's pause is for new exposure; a sell (V7's de-risking, an exit, a take-profit)
        # is not refused by it (V0.10: once 30 orders were counted every order of every sleeve waited for midnight)
        sf_ = side == 'sell' and self.safe('daycap_sells_free', True)
        ps_ = {k: v for k, v in self._pauses().items() if not (sf_ and k == 'daycap')}
        if side == 'sell' and 'guards' in ps_ and self.safe('guards_failclosed', True) and getattr(self, '_guards_sells', True): ps_.pop('guards')      # V0.11 (S0-16): the guards' pause holds new buys only; a sale reduces risk
        # (B5 fix round: only while the price, the plan's age and the data quality check out on their own: _guards_safe)
        if ps_ and not force:
            if self.st.get('_pause_note') != tuple(ps_): self.st['_pause_note'] = tuple(ps_); self._event('skip', 'פקודה נדחתה: ' + ' · '.join(ps_.values()), code='pause_' + str(next(iter(ps_))), ctx=dict(sleeve=sleeve, side=side, want_usd=qty * (ref0 or 0)))
            return self._passing(sleeve, 'pause') if 'daycap' not in ps_ else None
        ref = price if price else (self.last_quote or {}).get('mid')
        if not ref or not lim.ok(qty, ref): self._event('skip', f'{SLEEVE_HE.get(sleeve, sleeve)}: {qty:.8f} BTC מתחת למינימום של הבורסה ({lim.min_usd(ref or 0):.2f}$)', code='exch_min', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * (ref or 0))); return None
        d = self._count_today()
        # V0.11 (S0-07, live.safety.daycap_decisions): a chase is one decision; its first order of the day is counted (and checked against the cap),
        # its re-prices, immediate tries and re-sends are neither counted nor refused (V0.10 counted each one, so one chase could use 11 of 30)
        ch_ = self.st['chases'].get(chase) if chase and self.safe('daycap_decisions', True) else None
        rep_ = ch_ is not None and ch_.get('day_n') == d
        rj_ = sf_ and sleeve not in ('liq', 'test', 'manual') and self.safe('daycap_sell_rejects', True)
        if rj_ and not force:
            # V0.11 (B2 fix round, live.safety.daycap_sell_rejects): sells may go past the daily cap (daycap_sells_free, up to daycap_sell_x times it),
            # but sells the exchange refused stay bounded as in V0.10, where every order, refused ones too, counted against the cap: after that many
            # refusals today (the daily cap; the harvest's own cap for its sells) no more sells but forced ones until midnight (S0-07 let a loop of
            # refused exit sells run three times longer, with a push message each). Never stricter than V0.10: these refusals alone would have filled its cap.
            rs_ = self._rej_sells(d); sc_ = 'harvest' if sleeve == 'harvest' else 'main'
            n_ = int(self.cfg.get('harvest_orders_per_day') or 40) if sc_ == 'harvest' else int(self.cfg['max_orders_per_day'])
            if int(rs_.get(sc_) or 0) >= n_:
                if rs_.get('noted_' + sc_) != d:
                    rs_['noted_' + sc_] = d; self._event('pause', f'{SLEEVE_HE.get(sleeve, sleeve)}: הבורסה דחתה היום {n_} מכירות; מכירות נוספות (חוץ ממכירה כפויה) ממתינות לחצות', push=True, code='pause_daycap', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref))
                return None
        if sleeve == 'harvest':                     # 8.1: the harvest ladder has its own daily cap, so re-pricing its buy can never block the core
            hd = self.st.setdefault('hv_day', {}); hd[d] = hd.get(d, 0)
            hc_ = int(self.cfg.get('harvest_orders_per_day') or 40); hc_ = self._sell_cap(hc_) if sf_ else hc_       # V0.11 (S0-07): the cap of 40 is for its buys
            if not force and hd[d] >= hc_:
                if (self.st.get('harvest') or {}).get('_cap_noted') != d: self.st['harvest']['_cap_noted'] = d; self._hv_ev('pause', f'קציר טווח: הגיע לתקרה של {hc_} פקודות היום; ממשיך מחר', code='hv_daycap', ctx=dict(sleeve='harvest', side=side, want_usd=qty * ref))
                return None
        elif not force and not rep_ and self.st['day'][d] >= (self._sell_cap(int(self.cfg['max_orders_per_day'])) if sf_ else int(self.cfg['max_orders_per_day'])): self.st['pauses']['daycap'] = 'הגעה לתקרת הפקודות היומית'; self._event('pause', 'תקרת פקודות יומית', code='pause_daycap', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref)); return None
        # V0.11 stage 2 (S2C, M8 rule 2, enforce.lookup_before_resend): an earlier order of this intent whose outcome is not known is looked up at the
        # exchange first. A buy waits for the answer (G_LOOKUP_WAIT, priced); an exit goes out once more after n_unknown_exit_s, at the size the
        # balance leaves it; the order after one that has just ended with a rest leaves out what the balance shows that one filled (_after_end).
        # Nothing here runs when no such order exists (a first order, a re-price once the ended order was read again)
        rs_ = self._resend(sleeve, side, qty, ref, chase, meta, lim, tif)
        if rs_ is not None:
            if rs_.get('qty') is None: return None
            qty = rs_['qty']
        iid_ = self._intent(sleeve, side, chase, meta, extra)          # V0.11 stage 2 (S2C, M8 rule 1): None with enforce.intent_ids off
        # V0.11 stage 2 (S2A, M2, enforce.gate): the one pre-trade gate, asked here, after stage 0's own halt, pause, cap and minimum lines (they
        # stay check 1's stage-0 holds and decide as before) and before the order is written to the books. 'shadow' (the default) records what it
        # would deny and changes nothing; 'off' does not ask it. Only in 'on' (the owner's click) a risk-adding order it denies is not sent and an
        # exit above its bound is cut to the bound (an exit is never denied whole).
        g_ = self._gate(dict(sleeve=sleeve, side=side, qty=qty, price=price, otype=otype, tif=tif, chase=chase, force=force, pair=PAIR, stop=bool(extra and extra.get('stopPrice')),
                             decision=(self.st['chases'].get(chase) or {}).get('dec') if chase else None, stop_px=_f((extra or {}).get('stopPrice')), intent=iid_))
        if g_ is not None:
            if g_.get('enforce') and not g_.get('allow'): return self._passing(sleeve, 'gate') if (g_.get('verdict_enf') or g_.get('verdict')) == 'wait' or g_.get('code_enf') in __import__('sendpath').PASSING else None
            q0_ = qty
            if g_.get('enforce_cut') and g_.get('qty') is not None and 0 < float(g_['qty']) < qty: qty = lim.qty(float(g_['qty']))
            if qty < q0_ and not lim.ok(qty, ref):
                # V0.11 S2A fix round: the cut left less than the exchange takes (a small free balance right after a cancel, a reduction under
                # the minimum). The exchange would refuse it, and refused sells count against the day's refusals (daycap_sell_rejects), which
                # can hold later sells. Stage 0's own minimum line, applied to the cut quantity: nothing is sent in this step (a physical
                # reason, not a denial) and the sleeve asks again in the next one
                nk_ = (sleeve, int(self.clock() // 600))
                if getattr(self, '_cutmin_note', None) != nk_:
                    self._cutmin_note = nk_
                    self._event('skip', f'{SLEEVE_HE.get(sleeve, sleeve)}: היציאה נחתכה בשער ל-{qty:.8f} BTC, מתחת למינימום של הבורסה ({lim.min_usd(ref):.2f}$); לא נשלחה בצעד הזה ותישלח כשיהיה מה למכור', code='exch_min', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref))
                return None
            if g_.get('enforce_cancel') and g_.get('cancel_first'): self._gate_cancel_first(g_['cancel_first'])
        cid = self._new_id(f"bl{sleeve[:2]}", self.st['orders']) if iid_ is None else self._intent_cid(sleeve, iid_)
        rec = dict(cid=cid, sleeve=sleeve, side=side, type=otype, qty=qty, price=price, tif=tif, placed=self.clock(), status='sent', filled=0., avg=None, fee=0., final=False, chase=chase, cancel_req=False,
                   expire_at=(float(expire_ms) / 1000.) if expire_ms else None, mid=(self.last_quote or {}).get('mid'))     # 7.3: mid price when sent, for the execution report
        q_ = self.last_quote or {}                                        # V0.02: does it rest in the book (maker) or cross (taker)?
        if otype == 'Limit' and price and q_.get('bid') and q_.get('ask'): rec['rest'] = bool(float(price) < float(q_['ask'])) if side == 'buy' else bool(float(price) > float(q_['bid']))
        elif otype != 'Limit': rec['rest'] = False
        # V0.02 (safety.post_only_rest): a resting order of a sleeve that waits for its price goes post-only, so a move between the quote
        # and the order's arrival cannot turn it into a taker. Only after the order-type test showed the exchange takes the flag; an order
        # that crosses on purpose (the price ran through the level) is sent as before.
        if extra is None and rec.get('rest') and sleeve in ('harvest', 'bid', 'swing') and tif in ('GTC', 'GTD') and self.safe('post_only_rest', True) \
                and self.cfg.get('use_post_only', True) and (self.st.get('order_types') or {}).get('post_only') in ('accepted_unproven', 'proven'):
            extra = {'postOnly': True}
        cy_ = (self.st['chases'].get(chase or '') or {}).get('cycle') or self._cycle()
        # V0.03 (safety.net_orders; 9.9.17 "one planner that decides"): two sleeves that cross the book in opposite directions in the same
        # decision cycle would pay the taker fee twice and leave the exposure where it was. The later one is held for this cycle, with its
        # gate code; the books of each sleeve are untouched (it sends again in the next cycle if it still wants to). Exits that must go out
        # (liquidation, a forced order, a manual one) are never held.
        # V0.11 stage 2 (S2C, live.safety.net_hold_cycle): "this cycle" is the plan's current one. The hold compared the cycle each chase was born in, so
        # a core sell and another sleeve's crossing order born in one bar met again at every later try: the sell was held for good (702 tries in 2
        # hours in tests/test_v011_s2c.py), the longest an exit may never wait. A plan with no cycle id: five minutes of the clock.
        cx_ = (self._cycle() or f't{int(self.clock() // 300)}') if self.safe('net_hold_cycle', True) else cy_
        if not rec.get('rest') and not force and sleeve not in ('liq', 'test', 'manual') and self.safe('net_orders', True):
            X = getattr(self, '_cross', None)
            if not X or X.get('cy') != cx_: X = self._cross = dict(cy=cx_, L=[])
            opp = next((x for x in X['L'] if x[0] != sleeve and x[1] != side), None)
            if opp:
                self.st['net_held'] = int(self.st.get('net_held') or 0) + 1
                why_ = f'{SLEEVE_HE.get(sleeve, sleeve)}: הפקודה הוחזקה במחזור הזה, כי {SLEEVE_HE.get(opp[0], opp[0])} שלח בו פקודה הפוכה שחוצה את המחיר (שתי עמלות taker בלי שינוי בחשיפה). תישלח במחזור הבא אם עדיין צריך.'
                self._event('skip', why_, code='net_conflict', ctx=dict(sleeve=sleeve, side=side, want_usd=round(float(qty) * float(price or (self.last_quote or {}).get('mid') or 0), 2), parts=[opp[0]]))
                return self._passing(sleeve, 'net')
            X['L'].append((sleeve, side, qty))
        if cy_: rec['cycle'] = cy_                                        # 9.9.3: the engine's decision cycle that this order serves
        arr_ = (self.st['chases'].get(chase or '') or {}).get('mid0')
        if arr_: rec['arr'] = arr_                                        # 9.9.3: the mid when the chase began (implementation shortfall)
        if self.safe('exec_measure_v2', True):
            # V0.11 F4 (FB-19): how good the send mid is as a benchmark: its age and its source (a start value from Bitstamp is not CEX.IO's)
            try: rec['mid_age'] = round(max(float(self.clock()) - float(q_.get('t') or self.clock()), 0.), 1); rec['mid_src'] = q_.get('src')
            except Exception: pass
        if meta: rec.update(meta)                                         # 8.1: what the sleeve needs when the order is final (it may be final at once)
        if side == 'buy' and self.safe('one_free_usd', True): rec['bal_n'] = self._bal_key()        # V0.11 (S0-06): sent after this balance read
        if sleeve == 'bid' and side == 'buy' and self.safe('wal_place', True):
            # V0.11 (S0-01): the range buy's window travels with the order, so the start-up relink can give it back to the range buy after a crash
            b_ = self.st.get('bid') or {}; tb_ = ((self.plan or {}).get('twin') or {}).get('bid') or {}
            w_ = b_.get('window') if b_.get('state') == 'resting' and b_.get('window') else tb_.get('placed')
            if w_: rec['bid_window'] = w_; rec['bid_hold'] = int((b_.get('hold_days') if b_.get('state') == 'resting' else None) or tb_.get('hold_days') or 2)
        try:
            # 9.9.24 (safety.stamp_orders): the confidence stamp of this sleeve at this order size, and the lessons in force, kept with the order (a record only)
            sp_ = self._plan_part('stamp', 'stamp_orders'); u_ = qty * float(ref)
            if sp_ and isinstance(sp_.get('by_sleeve'), dict):
                bs_ = (sp_['by_sleeve'].get(sleeve) or {}).get('by_size') or {}; k_ = next((z for z in ('10', '100', '1000', '10000') if u_ <= float(z) * 3.1623), '10000'); s_ = bs_.get(k_)
                if isinstance(s_, dict): rec['stamp'] = dict(grade=s_.get('grade'), score=s_.get('score'), ready=s_.get('ready'), edge_net=s_.get('edge_net'), p=s_.get('p'), n=s_.get('n'), t=s_.get('t'), tf=(sp_['by_sleeve'].get(sleeve) or {}).get('tf'), usd=k_, at=sp_.get('at'))
            li_ = (self._lessons(raw=True) or {}).get('ids')
            if li_: rec['lessons'] = [str(x) for x in list(li_)[:20]]
        except Exception: pass
        if iid_ is not None: self._intent_add(rec, iid_)                  # V0.11 stage 2 (S2C, M8): the intent and this attempt, in the same write as the order
        if rs_ is not None: rec.update(rs_.get('rec') or {})              # V0.11 stage 2 (S2C, M8 rule 2b): the lost orders this one was sent after
        self.st['orders'][cid] = rec
        if side == 'sell':                                             # V0.11 stage 2 (S2C, M8): the sales sent since the last balance read (_after_end)
            if (self.__dict__.get('_sold_n') or (None,))[0] != self._bal_n: self._sold_n = (self._bal_n, [])
            self._sold_n[1].append(cid)
        if sleeve == 'harvest': self.st['hv_day'][d] += 1
        elif not rep_:
            self.st['day'][d] += 1
            if ch_ is not None: ch_['day_n'] = d          # V0.11 (S0-07): this chase is counted for today
        if self.safe('wal_place', True) and isinstance(self.venue, RealVenue) and not isinstance(self.venue, SimVenue):
            # V0.11 (S0-01, safety.wal_place): the books, with this order in them, reach the disk before the order is sent, so a crash after the
            # send cannot forget it (V0.10 wrote them only at the end of the step: the order was unknown after a restart and its fill left BTC the
            # books never knew). When they cannot be written a new buy is not sent; a sale, a forced order and the emergency sale still go out.
            try: self._persist()
            except Exception as e_:
                if side == 'buy' and not force and sleeve != 'liq':
                    self.st['orders'].pop(cid, None); self._intent_drop(rec)
                    if sleeve == 'harvest': self.st['hv_day'][d] = max(0, self.st['hv_day'][d] - 1)
                    elif not rep_: self._day_undo(d, ch_)
                    why_ = f'{SLEEVE_HE.get(sleeve, sleeve)}: הקנייה לא נשלחה: לא ניתן היה לשמור את הספרים לפני השליחה ({type(e_).__name__}); תישלח כשהשמירה תצליח'
                    wk_ = (sleeve, int(self.clock() // 600))          # fix round: once per sleeve in 10 minutes (a chase tries every step)
                    if getattr(self, '_wal_note', None) != wk_: self._wal_note = wk_; self._event('skip', why_, code='wal_fail', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref))
                    return self._passing(sleeve, 'disk')
                rec['wal_fail'] = f'{type(e_).__name__}'[:60]
        t_send = time.time()
        try:
            try: o = self._send(dict(cid=cid, sleeve=sleeve, side=side, otype=otype, qty=qty, price=price, tif=tif, expire_ms=expire_ms, extra=extra), verdict=g_ if g_ is not None else 'off')
            finally:
                if self._lkb_on(): rec['sent_t'] = round(float(self.clock()), 3)        # V0.11 stage 2 (S2C, M8): the last moment this request can have left (what "absent" counts from)
            rec['ack_ms'] = round((time.time() - t_send) * 1000)
            if extra and extra.get('postOnly'): rec['post_only'] = True; self.st['post_only']['sent'] = self.st['post_only'].get('sent', 0) + 1
            if extra and extra.get('stopPrice'): rec['stop'] = float(extra['stopPrice'])
        except CX.CexError as e:
            if getattr(e, 'not_sent', False):
                # 9.9.3 (audit A3-F4): the local rate budget ran out before anything was sent: no order exists and nothing is recorded or counted;
                # the sleeve asks again at a later step (9.9.2 recorded it 'unknown', then 'lost', and searched for it for 24 hours)
                self.st['orders'].pop(cid, None); self._intent_drop(rec)
                if sleeve == 'harvest': self.st['hv_day'][d] = max(0, self.st['hv_day'][d] - 1)
                elif not rep_: self._day_undo(d, ch_)
                if self.st.get('_notsent_note') != d + str(int(self.clock() // 600)):
                    self.st['_notsent_note'] = d + str(int(self.clock() // 600)); self._event('skip', f'{SLEEVE_HE.get(sleeve, sleeve)}: הפקודה לא נשלחה (תקציב הקריאות לבורסה לדקה זו נגמר); תישלח שוב בצעד הבא', code='api_budget', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref))
                return self._passing(sleeve, 'points')
            if e.definite():          # 7.2: the exchange answered and refused, so no order exists: say so now instead of 'not found' two minutes later
                rec.update(status='rejected', final=True, note=str(e)[:160]); self._rej_count(rec, d); self._event('reject', f'{SLEEVE_HE.get(sleeve, sleeve)}: הבורסה דחתה את הפקודה ({e})', push=True, code='exch_reject', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref))
                self._journal(kind='reject', sleeve=sleeve, side=side, qty=qty, price=price or '', cid=cid, cycle=rec.get('cycle') or '', note=str(e)[:120])
                self._flow_api(e); self._flow_note('sent', rec, ok=True); return rec          # V0.11 S2B (M5): answered (a refusal is a confirm)
            rec.update(status='unknown', note=str(e)[:160]); self._event('error', f'שליחת פקודה נכשלה: {e}')
            self._flow_api(e)                                       # V0.11 S2B (M5): no answer: the flow brake's window is API-degraded
            self._flow_note('sent', rec, ok=False); return rec      # no answer: resolved later by clientOrderId (V0.11 S2B, M5: a send not confirmed)
        self._update(rec, o); rec['note'] = o.get('reject')
        self._flow_note('sent', rec, ok=True)                      # V0.11 stage 2 (S2B, M5): a send and its answer, for the flow brake's minute
        self._life(rec, 'sent', status=rec.get('status'), alt_px=rec.get('alt_px'), ack_ms=rec.get('ack_ms'), post_only=bool(rec.get('post_only')), rest=rec.get('rest'), tif=rec.get('tif'), otype=otype, reject=o.get('reject'))
        if o.get('gtd_fallback'):
            rec['tif'] = 'GTC'; rec['note'] = 'GTD לא התקבל; הבוט יבטל בעצמו בזמן התפוגה'
            if not self.st.get('_gtd_warned'): self.st['_gtd_warned'] = True; self._event('warn', 'הבורסה לא קיבלה פקודות עם תפוגה (GTD). הבוט שולח GTC ומבטל בעצמו בזמן התפוגה.', push=True)
        ea = o.get('expire') if isinstance(self.venue, RealVenue) and not isinstance(self.venue, SimVenue) else None        # (the simulator keeps its own expiry in ms, also when a test dresses it as the real venue)
        if expire_ms and ea and not o.get('gtd_fallback') and abs(ea - expire_ms / 1000.) > 300:
            if hasattr(self.venue, 'gtd'): self.venue.gtd = False
            self._event('warn', f'הבורסה רשמה תפוגה שונה ב-{(ea - expire_ms / 1000.) / 60:+.0f} דקות ממה שנשלח. מעכשיו הבוט שולח GTC ומבטל בעצמו בזמן.', push=True)
        mid0 = (self.last_quote or {}).get('mid')                                  # 9.9.1: the mid when the order was decided, for the real cost of each fill (execution.shortfall); journal only
        self._journal(kind='place', sleeve=sleeve, side=side, qty=qty, price=price or '', usd=round(qty * (price or ref), 2), cid=cid, cycle=rec.get('cycle') or '',
                      note=f'{otype} {rec["tif"] or ""}' + (f' mid={float(mid0):.2f}' if mid0 else '') + (f' arr={float(rec["arr"]):.2f}' if rec.get('arr') else ''))
        if rec['status'] == 'rejected':
            self._rej_count(rec, d)                                                # V0.11 (B2 fix round, daycap_sell_rejects)
            po_ = 'post-only' in str(o.get('reject') or '').lower() or 'post only' in str(o.get('reject') or '').lower()      # V0.04: a post-only refusal is the price moving, not an error: counted, no message
            if po_: self.st.setdefault('post_only', dict(sent=0, rejected=0, maker=0, taker=0)); self.st['post_only']['rejected_quiet'] = int(self.st['post_only'].get('rejected_quiet') or 0) + 1
            self._event('reject', f"{SLEEVE_HE.get(sleeve, sleeve)}: הפקודה נדחתה ({o.get('reject')})" + (' · תישלח שוב בצעד הבא' if po_ else ''), push=not po_, code='exch_reject', ctx=dict(sleeve=sleeve, side=side, want_usd=qty * ref))
            lm = self.venue.learn_min(o.get('reject')) if hasattr(self.venue, 'learn_min') else None
            if lm:
                unit = 'BTC' if lm[0] == 'baseMin' else '$'
                self._event('warn', f'המינימום של הבורסה בפועל הוא {lm[2]:g} {unit}, לא {lm[1]:g} כפי שהיא מפרסמת. מעכשיו הבוט משתמש ב-{lm[2]:g} ולא שולח פקודה קטנה ממנו.', push=True)
        elif side == 'buy': self._dormant_clear(sleeve)    # V0.11 (S0-08): the sleeve buys again (its dormant record goes)
        return rec

    # ---------- V0.11 stage 2, batch S2C (M8 of the rule-enforcement design): the crash-consistent send path (sendpath.py is its pure part)
    def _sp(self, k): return __import__('policy').param('send.' + k, self.cfg)

    def _lkb_on(self): return self._en('lookup_before_resend') == 'on'

    # V0.11 S2C fix round: a chance is used by an order that went out, or by a denial that is final; never by a wait. The sleeves mark a window or a signal
    # used before the placement (the mark travels to the disk with the order, so a crash never doubles it) and take the mark back when nothing went out
    WAIT_HE = dict(lookup='פקודה קודמת שעוד לא נבדקה', sync='קריאת הפקודות נכשלה', books='הספרים נקראו מעותק קודם', pause='השהיה', gate='השער ממתין לנתון', net='פקודה הפוכה באותו מחזור', disk='הספרים לא נשמרו', points='תקציב הקריאות נגמר', cap='הסכום של תקרת החשיפה לא ידוע')

    def _passing(self, sleeve, why):
        """_place sends nothing in this step for a reason that ends by itself (always None)"""
        self._held_by = (self.__dict__.get('_step_i', 0), sleeve, why)

    def _waits(self, sleeve):
        """why this sleeve's placement of this step only waited, or None: a lookup of an earlier order (M8), or (live.safety.chance_kept) another reason
        that ends by itself: the orders were not read, a pause, no points left this minute, the books could not be written"""
        i = self.__dict__.get('_step_i', 0); h = self.__dict__.get('_held_by') or (None, None, None)
        if self.__dict__.get('_lk_hold') == (i, sleeve): return 'lookup'
        return h[2] if h[:2] == (i, sleeve) and self.safe('chance_kept', True) else None

    def _wait_rec(self, x, key, usd, why, was=None):
        """the chance (key: the window or the signal) of sleeve books x that waits, with its dollars, since when (was: its record of the step before) and why;
        asked again in the next step"""
        now = round(float(self.clock()), 1); x['wait'] = dict(k=key, usd=round(float(usd or 0.), 2), t=(was or {}).get('t') or now, last=now, why=why)

    def _wait_missed(self, x, sleeve):
        """a chance that was still waiting when its own time ended: not sent late, and written with its dollars as missed because of the wait"""
        w = x.pop('wait', None) or {}
        self._event('skip', f"{SLEEVE_HE.get(sleeve, sleeve)}: הכניסה של {w.get('k')} לא נשלחה: היא המתינה {(float(self.clock()) - float(w.get('t') or self.clock())) / 60:.0f} דקות ({self.WAIT_HE.get(w.get('why'), w.get('why'))}) והזמן שלה עבר", code='wait_missed', ctx=dict(sleeve=sleeve, side='buy', want_usd=float(w.get('usd') or 0.), got_usd=0.))

    def _intent(self, sleeve, side, chase=None, meta=None, extra=None):
        """M8 rule 1: the intent of an order for its id and its record; None with enforce.intent_ids off"""
        return None if self._en('intent_ids') == 'off' else self._intent_key(sleeve, side, chase, meta, extra)

    def _intent_key(self, sleeve, side, chase=None, meta=None, extra=None):
        """M8 rule 1: the intent this order serves, 'sleeve|decision|leg', derived from what the books hold (so a restart derives the same one): the
        core and its decision day, the range buy and its window, the swing and its signal's time, the harvest and the number of the lot it
        buys or sells, the lab and its trade. None for the orders that are no strategy intent (the emergency sale, the page's orders, the tests)."""
        try:
            import sendpath as SP
            if sleeve not in SP.STRATEGY: return None
            ch = self.st['chases'].get(chase or '') or {}; dec = None; leg = side
            if sleeve == 'core': dec = ch.get('dec') or self.st['core'].get('day')
            elif sleeve == 'bid': dec = self.st['bid'].get('window') if self.st['bid'].get('state') != 'idle' else (((self.plan or {}).get('twin') or {}).get('bid') or {}).get('placed') or self.st['bid'].get('last_window')
            elif sleeve == 'swing': dec = self.st['swing'].get('last_at'); leg = 'stop' if (extra or {}).get('stopPrice') else side + ('' if chase or side == 'buy' else ':tp')
            elif sleeve == 'harvest':
                if side == 'sell': dec = f"lot{(meta or {}).get('hv_lot')}"
                else:                                                      # the ladder's next lot: its last number, plus the resting buys already in the book
                    n_ = sum(1 for r in self.st['orders'].values() if r.get('sleeve') == 'harvest' and r.get('side') == 'buy' and not r.get('final'))
                    dec = f"lot{int((((self.st.get('harvest') or {}).get('real')) or {}).get('seq') or 0) + 1 + n_}"
            if dec is None: dec = chase or 'x'
            return SP.key(sleeve, dec, leg)
        except Exception: return None

    def _intent_cid(self, sleeve, iid):
        """the id of the next attempt of an intent. 'shadow': the id of stage 1 goes out (_new_id) and the one this mechanism would send is computed
        beside it and checked (its form, its send time as the readers of other copies' orders parse it, its uniqueness); 'on': it goes out."""
        import sendpath as SP
        I = self.st.setdefault('intents', {}); n = len((I.get(iid) or {}).get('att') or []) + int((I.get(iid) or {}).get('cut') or 0)
        held = self.st['orders']; t = float(self.clock()); c = SP.make_cid(f'bl{sleeve[:2]}', t, iid, n); k = 0
        S = self.st.setdefault('intent_sh', dict(n=0, clash=0, bad=0)); S['n'] = int(S.get('n') or 0) + 1
        while c in held and k < 100: k += 1; S['clash'] = int(S.get('clash') or 0) + 1; c = SP.make_cid(f'bl{sleeve[:2]}', t, iid, n + k)
        t_ = self._cid_time(c)
        if t_ is None or abs(t_ - t) > .002 or c in held: S['bad'] = int(S.get('bad') or 0) + 1
        if self._en('intent_ids') == 'on' and c not in held: self._my_cids.add(c); return c
        S['last'] = dict(iid=iid, cid=c); return self._new_id(f'bl{sleeve[:2]}', held)

    def _intent_add(self, rec, iid):
        """the attempt, written with the order before the send: which intent, which attempt, when. The table (st['intents']) keeps every attempt's id and
        send time after the order's own record has left the books"""
        try:
            import sendpath as SP
            rec['intent'] = iid; rec['ep'] = SP.add_attempt(self.st.setdefault('intents', {}), iid, rec['cid'], rec['placed'], rec['qty'], rec['side'])
        except Exception: pass

    def _intent_drop(self, rec):
        if not rec.get('intent'): return
        try:
            import sendpath as SP; SP.drop_attempt(self.st.get('intents') or {}, rec['intent'], rec['cid'])
        except Exception: pass

    def _intent_ctx(self, order):
        """check 10's context: the intent of the order about to be sent and its attempts that can still fill (not final, or lost and still held for)"""
        import sendpath as SP
        iid = order.get('intent')
        if not iid: return None
        return dict(id=iid, live=SP.live_attempts(self.st.get('intents') or {}, iid, self.st['orders'], held=self._lost_wait))

    def _t_last(self, rec):
        """the last moment this order's request can have left the computer: the end of its send call, or, for an order of an earlier run, this start"""
        if rec.get('cid') in self._my_cids: return float(rec.get('sent_t') or rec.get('placed') or self.clock())
        return max(float(self._boot), float(rec.get('placed') or 0.)) if float(rec.get('placed') or 0.) <= float(self._boot) else float(rec.get('sent_t') or rec['placed'])

    def _preds(self, sleeve, side, chase=None, meta=None):
        """M8 rule 2: the sleeve's own earlier orders in this direction whose outcome is not known (sent with no answer, or not found) and that no new
        attempt has passed yet (released). A harvest sell looks at its own lot only; a resting harvest buy the ladder points to is another lot's."""
        out = []; lot = (meta or {}).get('hv_lot')
        for c, r in self.st['orders'].items():
            if r.get('sleeve') != sleeve or r.get('side') != side or r.get('external') or r.get('adopted') or r.get('released'): continue
            open_ = not r.get('final') and r.get('status') in ('sent', 'unknown')
            if not (open_ or (r.get('final') and (r.get('lost') or r.get('late_watch') or r.get('status') == 'lost'))): continue
            if sleeve == 'harvest' and ((side == 'sell' and r.get('hv_lot') != lot) or (side == 'buy' and open_ and self._referenced(c))): continue
            out.append(r)
        return out

    def _absent_note(self, rec, found=None):
        """after a lookup of an order: found clears 'absent'; not found, answered by the exchange (open and finished orders, every page) transit_s or
        more after the order can last have left this computer, confirms that it is not there (rec['absent']). A timeout alone never does. It stays on
        the late watch (lost_watch_days): a venue that lists an order late is still believed."""
        if not self._lkb_on(): return False
        if found is not None: rec.pop('absent', None); return False
        import sendpath as SP
        x = (self.__dict__.get('_lk') or {}).get(rec.get('cid')) or (None, False)
        if x[0] != self.__dict__.get('_step_i') or not x[1]: return bool(rec.get('absent'))
        if rec.get('absent'): return True
        if SP.verdict(False, True, self.clock(), self._t_last(rec), self._sp('transit_s')) != 'absent': return False
        rec['absent'] = round(float(self.clock()), 1); self._life(rec, 'absent', age_s=round(float(self.clock()) - float(rec.get('placed') or self.clock()))); return True

    def _booked(self, rec, o, **done):
        """what a lookup found, into the books; done: the marks that end the watch on this order (settled, lost, late_watch; 'absent' goes with them). They stay
        only when the event was booked. V0.11 S2C fix round: they were written first, and an event that failed (event_order takes it back) was then
        read by nobody again: its fill never reached the books, and the sleeve could trade it a second time. False: not booked, every mark is as it
        was, and the next step reads it again. With event_order off: as stage 1 (the exception goes on, the marks are written)."""
        old = {k: (k in rec, rec.get(k)) for k in (*done, 'absent')}; rec.update(done)
        if self._lkb_on(): rec.pop('absent', None)
        if self._update(rec, o) is not False: return True
        for k, (had, v) in old.items():
            if had: rec[k] = v
            else: rec.pop(k, None)
        return False

    def _lk_now(self, rec):
        """M8 rule 2: this order's state at the exchange now, by its id and then in the archive (the answer of this step's own sync counts): 'found'
        (the books take what it says), 'absent', 'pending' (asked before transit_s passed) or 'unknown' (no answer)"""
        import sendpath as SP
        cid = rec['cid']; x = (self.__dict__.get('_lk') or {}).get(cid)
        if not x or x[0] != self.__dict__.get('_step_i') or not x[1]:
            o_, g_ = self._order_lookup(cid, rec); x = (self.__dict__.get('_lk') or {}).get(cid) or (None, False, False)
            if o_ is not None:
                f0_ = float(rec.get('filled') or 0.); l0_ = bool(rec.get('lost') or rec.get('late_watch') or rec.get('status') == 'lost')
                if self._booked(rec, o_, lost=False, late_watch=False): self._late_fill(rec, f0_)
                else: l0_ = False                                           # its booking failed: it stays on the watch, and is read and booked again at the next step
                if l0_: self._event('warn', f"פקודה {cid} שנרשמה כאבודה נמצאה בבורסה לפני שליחה חוזרת ({o_.get('status')}); הספרים עודכנו ולא נשלחה פקודה נוספת", push=True)
                return 'found'
        ans_ = x[0] == self.__dict__.get('_step_i') and x[1]
        if ans_ and x[2]: return 'found'                                   # this step's sync read it (a status the books do not know yet): not a missing order
        if ans_ and self._absent_note(rec): return 'absent'
        return SP.verdict(False, ans_, self.clock(), self._t_last(rec), self._sp('transit_s'))

    def _resend(self, sleeve, side, qty, ref, chase, meta, lim, tif=None):
        """M8 rule 2 (enforce.lookup_before_resend). None: no earlier order of this intent is unresolved, the order goes as it was asked. Else a dict:
        qty None = nothing is sent in this step; qty = what may go out now; rec = fields for its record."""
        import sendpath as SP
        if sleeve not in SP.STRATEGY or not self._lkb_on(): return None
        L = self._preds(sleeve, side, chase, meta)
        if L and side != 'buy': return self._resend_exit(L, sleeve, qty, ref, chase, meta, lim, tif)
        return (self._resend_buy(L, sleeve, qty, ref) if L else None) or self._after_end(sleeve, side, qty, ref, meta, lim, tif)

    def _gap_note(self):
        """M8 rule 2, after a balance read: the difference between the books and the exchange that no order of the bot explains, [BTC the books hold less
        the exchange's total, BTC held there by no order the books know]. A new value is taken (st gap0.ok) only when it has stayed the same for two
        minutes and no order's fill is in doubt; so a fill that the balance shows before the books do (a late record, a lost answer, an order not
        read yet) never becomes part of it. What differs from it is such a fill (_gone). With no reference yet (a state file of an earlier version) while an
        order's fill is in doubt, only BTC beyond the books' is taken: BTC that is missing can be that fill. V0.11 S2C second fix round: the two minutes
        are counted between the balance reads of this run (s; at most 60 s for one gap): the hours the bot was off are no answer of the exchange."""
        if not self._lkb_on(): return
        try: g = [round(x, 8) for x in self._bal_split(self.last_bal)]
        except Exception: return
        now = float(self.clock()); S = self.st.get('gap0'); same = lambda a, b: abs(a[0] - b[0]) <= 5e-8 and abs(a[1] - b[1]) <= 5e-8; t_ = self.__dict__.get('_gap_t'); self._gap_t = now; dbt = self._in_doubt(now)
        if not isinstance(S, dict): S = self.st['gap0'] = dict(v=g, t=round(now, 1), ok=[min(g[0], 0.), 0.] if dbt else g, s=0.)
        elif not same(g, S['v']): S.update(v=g, t=round(now, 1), s=0.)
        else:
            S['s'] = 0. if t_ is None else round(float(S.get('s') or 0.) + min(max(now - t_, 0.), 60.), 1)
            if not same(g, S['ok']) and S['s'] >= 120 and not dbt: S['ok'] = g
        # exit_cash_check: the last balance the books explained in full (every fill booked since is added to it, _cash0_add): what the dollars are compared
        # with when a sale is not found. It stays as it is while an order's fill is in doubt or a sale that was not found has had no new attempt yet
        if not self.safe('exit_cash_check', True): self.st.pop('cash0', None)
        elif not dbt and same(g, S['ok']) and not any(r.get('side') == 'sell' and (r.get('lost') or r.get('late_watch') or r.get('status') == 'lost') and not r.get('released') for r in self.st['orders'].values()):
            self.st['cash0'] = dict(usd=float(self.last_bal['USD']['total']), btc=float(self.last_bal['BTC']['total']), t=round(now, 1))

    def _in_doubt(self, now):
        """is there an order whose fill the books may not know: not answered, lost (until ten minutes after the exchange's own answer that it is not there),
        ended with a rest and not read again, or with an event whose booking failed and still waits (ev_q; V0.11 S2C second fix round)"""
        import sendpath as SP
        st_ = float(__import__('policy').param('gate.settle_s', self.cfg)); hold = 5 * float(self._sp('n_unknown_exit_s'))
        for r in self.st['orders'].values():
            if r.get('ev_q') or SP.unsettled(r, now, st_) is not None: return True
            if r.get('released') or not (r.get('lost') or r.get('status') == 'lost' or (not r.get('final') and r.get('status') in ('sent', 'unknown'))): continue
            if not r.get('absent') or now - float(r['absent']) < hold: return True
        return False

    def _gone(self, b):
        """(BTC gone from the exchange, BTC locked there) in the balance read b that neither the books nor what was there before (_gap_note) explains; and that reference"""
        ok = (self.st.get('gap0') or {}).get('ok') or [0., 0.]; g = self._bal_split(b); return g[0] - float(ok[0]), g[1] - float(ok[1]), ok

    def _just_ended(self, sleeve, side, lot):
        """(the orders of this side that ended with a rest and were not read again since, those of this sleeve among them; of a harvest sale: of its lot)"""
        import sendpath as SP
        if not self.safe('late_fill_book', True): return [], []
        now = float(self.clock()); st_ = float(__import__('policy').param('gate.settle_s', self.cfg)); E = [r for r in self.st['orders'].values() if r.get('side') == side and SP.unsettled(r, now, st_) is not None]
        return E, [r for r in E if r.get('sleeve') == sleeve and not r.get('external') and not r.get('adopted') and (side == 'buy' or sleeve != 'harvest' or r.get('hv_lot') == lot)]

    def _may_have(self, side, E, skip=(), open_=False):
        """the rests of the orders of this side whose fill the books may not know: not answered, lost and not confirmed absent, or ended just now (E).
        open_: those that rest too (one can have filled since it was read, or be shown open for a while after it filled)"""
        return [max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in self.st['orders'].values() if id(r) not in skip and r.get('side') == side and not r.get('absent') and not r.get('released')
                and (r.get('lost') or r.get('status') in ('lost', 'sent', 'unknown') or any(r is x for x in E) or (open_ and r.get('status') == 'open' and not r.get('final')))]

    def _late_part(self, side, ev, held, mine, E, ids, tol, wait):
        """(how much of the BTC that moved, ev, is left out of the next order as the fill of this sleeve's own ended orders, whose rests are mine; is it in
        doubt). It is in doubt when another order of this side explains it as well, or when one of the other side can have filled too (its BTC
        moves the other way and hides part of this fill, or all of it). An open sale whose BTC the exchange no longer locks (held below 0) counts
        among them: it has filled and is still shown open. Of a buy that rests nothing says so, so all of them count. wait: the second read is seconds away, so all that may be its own is left out;
        otherwise only what cannot be another's."""
        import sendpath as SP
        gone_ = [-held] if held < -tol else []; oth = self._may_have(side, E, ids) + (gone_ if side == 'sell' else []); o_ = 'sell' if side == 'buy' else 'buy'; sure = min(SP.share(ev, mine, oth, tol), mine)
        if not wait: return sure, False
        opp = sum(self._may_have(o_, self._just_ended('', o_, None)[0], open_=side == 'sell') + (gone_ if side == 'buy' else [])); most = max(min(ev + opp, mine), 0.)
        return most, most > max(sure, 0.) + tol

    def _in_told(self, x, tol):
        """x BTC came in: is that what the buys whose fill the books may not know explain, each in full or not at all (or are there none)? If not, a sale that has
        just ended can have filled as well, hidden behind one of them"""
        Y = self._may_have('buy', self._just_ended('', 'buy', None)[0], open_=True)[:10]
        return not Y or any(abs(sum(y for i, y in enumerate(Y) if m >> i & 1) - x) <= tol for m in range(1 << len(Y)))

    def _after_end(self, sleeve, side, qty, ref, meta, lim, tif=None):
        """M8 rule 2 for a predecessor that has just ended. An order that was cancelled or expired with a rest can have filled just before its end, and its
        record says so only later (E18). Until it is read once more (_settle_due), the sleeve's next order on that side is sized by a balance read taken
        after that end: BTC that moved, and that neither the books nor another order explains (_gone), is its late fill and is
        not traded a second time. So a buy does not repeat it, and a sale does not take it from the owner's manual lot or from another sleeve.
        A sale does not wait while no BTC is missing and what came in is explained (_in_told). Whose fill it was can be in doubt (_late_part): the second read answers it within seconds and the next order
        waits for that; a sale at most n_unknown_exit_s, then it leaves out only what cannot be another's, and one that crosses the market sends what is
        certain at once. With no balance answer a buy waits for one (or for the second read); a sale waits at most settle_s,
        and only while BTC that is not its own lies at the exchange. After ten minutes without the second read a sale no longer goes by whose the missing
        BTC is, only by what is the bot's own (_bot_free; BTC missing then is the manual lot's first; after an hour when it is exactly what this sleeve's
        ended sales left, which is their fill and not a withdrawal unless a read says otherwise): an exit is never held for good.
        V0.11 S2C second fix round: an ended order that was read, but whose fill could not be booked yet (ev_q), needs no evidence: the exchange said how much
        filled. That much is left out of the sleeve's next order on that side; without it a sale was repeated in the step in which its booking failed."""
        import sendpath as SP
        E, L = self._just_ended(sleeve, side, (meta or {}).get('hv_lot'))
        if not L: return None
        K = [r for r in L if (r.get('ev_q') or {}).get('filled') is not None]; kn = sum(max(min(float(r['ev_q']['filled']), float(r.get('qty') or 0.)) - float(r.get('filled') or 0.), 0.) for r in K)
        if kn > 1e-12:
            q = lim.qty(max(float(qty) - kn, 0.) + 1e-12); ok_ = bool(lim.ok(q, ref)); L = [r for r in L if not r.get('ev_q')]
            self._block('late_fill_seen', f"{SLEEVE_HE.get(sleeve, sleeve)}: {'הקנייה' if side == 'buy' else 'המכירה'} הקודמת ({K[-1]['cid']}) בוצעה ({kn:.8f} BTC) והרישום שלה בספרים נכשל; היא לא {'נקנית' if side == 'buy' else 'נמכרת'} שוב " + (f'(יוצאת פקודה על {q:.8f})' if ok_ else '(לא יוצאת פקודה)')
                        + '. הרישום ינוסה שוב בצעד הבא', sleeve=sleeve, side=side, want_usd=round(kn * float(ref or 0), 2), got_usd=0., key=('late_fill_seen', K[-1]['cid']), extra=dict(cid=K[-1]['cid'], late_btc=round(kn, 8), sent=ok_))
            if not ok_: self._lk_hold = (getattr(self, '_step_i', 0), sleeve); return dict(qty=None)
            return (self._after_end_of([r for r in E if not r.get('ev_q')], L, sleeve, side, q, ref, lim, tif, K, kn) if L else None) or dict(qty=q, rec=dict(late_seen=round(kn, 8)))
        return self._after_end_of(E, L, sleeve, side, qty, ref, lim, tif)

    def _after_end_of(self, E, L, sleeve, side, qty, ref, lim, tif, K=(), kn=0.):
        """_after_end for the orders L of the sleeve that ended and were not read since (E: those of every sleeve). K, kn: its orders whose fill is known and not booked yet"""
        import sendpath as SP
        now = float(self.clock()); st_ = float(__import__('policy').param('gate.settle_s', self.cfg)); rest_ = lambda r: max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.)
        ft_ = max(float(r['final_t']) for r in [*L, *K]); tol = 3 * lim.lot; mine = sum(rest_(r) for r in L); ids = {id(r) for r in L}; c = L[-1]['cid']
        if self.last_bal is None or self._need_bal or float(self._bal_t or 0.) < ft_:
            try: self.last_bal = self.venue.balances(); self._bal_t = self.clock(); self._bal_n += 1; self._need_bal = False
            except Exception as e:
                if isinstance(e, CX.CexError): self._api_fail(e)
                if side == 'sell':
                    if now - ft_ >= st_ or self._books_btc() - mine <= tol: return None          # (only this sale's own BTC is there: the exchange itself refuses more than that)
                    self._lk_for_exit(*L)
                    return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({c}) הסתיימה עכשיו עם שארית והיתרה לא נענתה; ממתינה לה עד {st_:.0f} שניות, כדי לא למכור ביטקוין שאינו של המסלול", L[-1])
                return self._buy_wait(sleeve, qty, ref, c, 'ended', 'הסתיימה עכשיו עם שארית, והיתרה לא נענתה', 0)
        g_, held, ok = self._gone(self.last_bal); g_ = (g_ if side == 'sell' else -g_) - kn; nx = float(self._sp('n_unknown_exit_s'))
        if side == 'sell' and g_ <= tol and self._in_told(-g_, tol): return None
        # another order that can explain it: one whose outcome is unknown, or that has just ended too. (An open one was read in this step: should it have filled
        # since, this order leaves that part out for one step and no longer)
        ev, dbt = (0., False) if side == 'sell' and now - ft_ > 5 * nx else self._late_part(side, g_, held, mine, E, ids, tol, side == 'buy' or now - ft_ < nx)
        if dbt and side == 'buy': return self._buy_wait(sleeve, qty, ref, c, 'ended', 'הסתיימה עכשיו עם שארית, ולפי היתרה עוד לא ברור אם בוצעה', 0)
        if dbt: self._lk_for_exit(*L)                                      # (a sale: one that waits, or one that leaves a part out until it is read)
        if dbt and tif != 'IOC': return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({c}) הסתיימה עכשיו עם שארית, ולפי היתרה עוד לא ברור אם היא בוצעה או פקודה אחרת; ממתינה לקריאה שלה, עד {nx:.0f} שניות", L[-1])
        if g_ <= tol and not dbt: return None
        q = float(qty) - ev
        if side == 'sell':                                                  # whoever's fill it was: the owner's lot does not pay for it (a sale sent since that read is not in it yet)
            sn_ = self.__dict__.get('_sold_n') or (None, ()); q = min(q, self._bot_free(self.last_bal, ok, sure=now - ft_ > (30 if abs(g_ - mine) <= tol else 5) * nx) - sum(rest_(r) for c_ in (sn_[1] if sn_[0] == self._bal_n else ()) for r in [self.st['orders'].get(c_) or {}] if not r.get('final')))
        if q >= float(qty) - 1e-12: return None
        ev = float(qty) - max(q, 0.); q = lim.qty(max(q, 0.) + 1e-12); ok_ = bool(lim.ok(q, ref))
        self._block('late_fill_seen', f"{SLEEVE_HE.get(sleeve, sleeve)}: {'הקנייה' if side == 'buy' else 'המכירה'} הקודמת ({c}) הסתיימה עם שארית, {'ולפי היתרה בבורסה ייתכן' if dbt else 'אבל היתרה בבורסה מראה'} ש-{ev:.8f} BTC ממנה כן בוצעו; הם לא {'נקנים' if side == 'buy' else 'נמכרים'} שוב "
                    + (f'(יוצאת פקודה על {q:.8f})' if ok_ else '(לא יוצאת פקודה)') + '. הספרים יתעדכנו כשהיא תיקרא שוב', sleeve=sleeve, side=side, want_usd=round(ev * float(ref or 0), 2), got_usd=0., key=('late_fill_seen', c), extra=dict(cid=c, late_btc=round(ev, 8), sent=ok_))
        if ok_: return dict(qty=q, rec=dict(late_seen=round(ev, 8)))
        self._lk_hold = (getattr(self, '_step_i', 0), sleeve); return dict(qty=None)

    def _resend_buy(self, L, sleeve, qty, ref):
        """(a) a risk-adding order: only when every earlier one is confirmed absent by a lookup of this step (after S0-10's hold, which is not
        shortened). Otherwise the buy waits: G_LOOKUP_WAIT with its dollars. The wait ends with the exchange's answer, never by a clock."""
        now = float(self.clock()); W = []
        for r in L:
            # a lookup that got no answer is asked again after 30 s, not at every step (5 points a call of the venue's budget); an answer decides at once
            x_ = (self.__dict__.get('_lk') or {}).get(r['cid']) or (None, False); ask_ = not (x_[0] == self.__dict__.get('_step_i') and x_[1])      # (this step's own sync has not asked it yet)
            v = r['lk_v'] if r.get('lk_v') == 'unknown' and now - float(r.get('lk_t') or 0.) < 30 else 'points' if ask_ and not self._lk_room() else self._lk_now(r)
            if v != r.get('lk_v') or v != 'unknown' or now - float(r.get('lk_t') or 0.) >= 30: r.update(lk_v=v, lk_t=round(now, 1))
            if v != 'absent': W.append((r, v))
        if not W:
            for r in L: r['released'] = round(now, 1)
            return None
        he_ = dict(found='נמצאה עכשיו בבורסה', pending='נשלחה לפני פחות מ-' + f"{self._sp('transit_s'):g}" + ' שניות', unknown='הבדיקה שלה לא נענתה', points='תיבדק בצעדים הבאים (חלק הבדיקות בתקציב הקריאות של הדקה נוצל)')
        r, v = W[0]; return self._buy_wait(sleeve, qty, ref, r['cid'], v, he_.get(v, v), 5)

    def _buy_wait(self, sleeve, qty, ref, cid, v, why, lookups):
        """a buy that waits for the exchange's answer about an earlier order: one G_LOOKUP_WAIT record with its dollars, heartbeats while it lasts"""
        self._lk_hold = (getattr(self, '_step_i', 0), sleeve); G = self.st.setdefault('lookup_wait', dict(n=0)); G['n'] = int(G.get('n') or 0) + 1; G['last'] = dict(t=round(float(self.clock())), sleeve=sleeve, cid=cid, why=v)
        self._block('G_LOOKUP_WAIT', f"{SLEEVE_HE.get(sleeve, sleeve)}: קנייה ממתינה: פקודה קודמת ({cid}) {why}; לא קונים שוב לפני שהבורסה עונה עליה", sleeve=sleeve, side='buy',
                    want_usd=round(float(qty) * float(ref or 0), 2), got_usd=0., key=('G_LOOKUP_WAIT', sleeve, cid), extra=dict(cid=cid, state=v, lookups=lookups))
        return dict(qty=None)

    def _exit_wait(self, sleeve, qty, ref, why, r=None):
        """an exit that sends nothing in this step because an earlier one may have done its work: a record (the exit watchdog, M10, still counts it)"""
        self._lk_for_exit(r)
        self._block('exit_resend_wait', f'{SLEEVE_HE.get(sleeve, sleeve)}: {why}', sleeve=sleeve, side='sell', want_usd=round(float(qty) * float(ref or 0), 2), got_usd=0., key=('exit_resend_wait', sleeve, (r or {}).get('cid')))
        return dict(qty=None)

    def _bal_split(self, b):
        """(the BTC the books hold less the exchange's total, the BTC held at the exchange by no order the books know)"""
        x = b['BTC']; kn = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in self.st['orders'].values() if r.get('side') == 'sell' and not r.get('final') and not r.get('stop') and r.get('status') == 'open')
        return self._books_btc() - float(x.get('total') or 0.), float(x.get('hold') or 0.) - kn

    def _bot_free(self, b, ok, sure=False):
        """the bot's own BTC free at the exchange in the balance read b: the total less what orders hold, less the part of the owner's manual lot that can still
        be there (the part no website sale of his offers) and less BTC the books never knew (ok: _gone's reference). BTC that is missing at the
        exchange is taken from the manual lot first, as rebase() takes it: the owner withdrew what he keeps and the books were not levelled, so
        that lot is not there to protect. V0.11 S2C fix round: the whole lot was subtracted, nothing was left as the bot's own and an exit whose
        first request was lost was held for good. sure: ten minutes of answers that no earlier sale is there: any BTC missing now is counted
        so, not only the difference that stood before."""
        x = b['BTC']; ext_ = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in self.st['orders'].values() if r.get('external') and not r.get('final') and r.get('side') == 'sell')
        miss = self._bal_split(b)[0] if sure else float(ok[0])
        mu_ = max(float((self.st.get('manual') or {}).get('lot') or 0.) - max(miss, 0.) - ext_, 0.) + max(-miss, 0.)
        return max(float(x.get('total') or 0.) - float(x.get('hold') or 0.) - mu_, 0.)

    def _resend_exit(self, L, sleeve, qty, ref, chase, meta, lim, tif=None):
        """(b) an exit never waits for a lost predecessor beyond n_unknown_exit_s (120 s, S0-10's own threshold): it goes out once more (forced, one per
        exit while its predecessor is unknown; when the exchange has confirmed every earlier one absent it is a plain new attempt). Its size
        comes from a balance read now, after the predecessor was sent: what the exit still needs, less what the balance shows the lost one
        did (BTC gone or locked that no known order explains; another sleeve's lost sale explains its own part first), at most what no open
        sell of the sleeve offers, at most the bot's own free BTC: the owner's manual lot and BTC the books never knew are never in it. An order of the
        same exit that has just ended with a rest can have filled as well (_after_end): the two are weighed together."""
        import sendpath as SP
        now = float(self.clock()); lot = (meta or {}).get('hv_lot'); nx = float(self._sp('n_unknown_exit_s')); pend = []; self._lk_for_exit(*L)
        for r in L:
            v = self._lk_now(r)
            if v == 'found': return dict(qty=None)                          # the books have it now: the sleeve asks again with them in the next step
            if v != 'absent' and not r.get('absent'): pend.append(r)       # one the exchange confirmed absent before stays so for an exit while lookups fail
        yng = next((r for r in pend if not r.get('final') and now - float(r.get('placed') or now) <= nx), None)
        if yng is not None: return self._exit_wait(sleeve, qty, ref, f"מכירה קודמת ({yng['cid']}) עוד לא נענתה; אם לא תימצא תוך {nx:.0f} שניות תצא מכירה נוספת", yng)
        # one per exit intent: a chase that ended inside the same decision (a deposit, the dial, its tries used up) and began again is the same exit. The lab's books name
        # no decision, only its chase: its sales of one UTC day are one exit
        key = SP.key('lab', time.strftime('%Y-%m-%d', time.gmtime(now)), 'sell') if sleeve == 'lab' else self._intent_key(sleeve, 'sell', chase, meta)
        same = lambda r: (r.get('hv_lot') == lot) if sleeve == 'harvest' else (r.get('chase') == chase or (key is not None and r.get('exit_of') == key))
        used = next((r for r in pend if r.get('forced') and same(r)), None)
        if used is not None: return self._exit_wait(sleeve, qty, ref, f"המכירה החוזרת ({used['cid']}) גם היא לא נמצאה; ניסיון נוסף רק אחרי שהבורסה תענה עליה (בדוק באתר)", used)
        sure = not pend and all(now - float(r.get('absent') or now) >= 5 * nx for r in L)          # (ten minutes of answers that none of them is there outweigh a balance that moved for another reason, a withdrawal say: an exit is never held for good)
        E, N = self._just_ended(sleeve, 'sell', lot); N = [r for r in N if now - float(r['final_t']) <= 5 * nx]; rest_ = lambda r: max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.)
        try: b = self.venue.balances(); self.last_bal = b; self._bal_t = self.clock(); self._bal_n += 1; self._need_bal = False; blind = 0.
        except Exception as e:
            # no balance now: the exit is not held for it. The last one read is used as if every lost sale, and every sale sent since that read,
            # had filled: what is still the bot's own after that can be sold whatever really happened
            if isinstance(e, CX.CexError): self._api_fail(e)
            b = self.last_bal; blind = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in self.st['orders'].values() if r.get('side') == 'sell' and (not r.get('final') or r.get('lost') or r.get('status') == 'lost') and not r.get('absent') and r.get('status') != 'open')
            blind += sum(float(r.get('filled') or 0.) for r in self.st['orders'].values() if r.get('side') == 'sell' and float(r.get('placed') or 0.) >= float(self._bal_t or 0.))
            blind += sum(rest_(r) for r in N if now - float(r['final_t']) < float(__import__('policy').param('gate.settle_s', self.cfg)))
            if not b and sure: return None                                 # (no balance was ever read, and ten minutes of answers that no earlier sale is there: stage 1's size)
            if not b: return self._exit_wait(sleeve, qty, ref, 'אין אף קריאת יתרה; המכירה החוזרת תצא כשהיתרה תיקרא', L[0])
        gone, held, ok = self._gone(b); ids = {id(r) for r in L + N}; tol = 3 * lim.lot if N else max(3 * lim.lot, .02 * qty)
        cf = self._cash_fill(L, b, lim, held) if sure and not blind and self.safe('exit_cash_check', True) else (None, None)          # V0.11 S2C second fix round: the dollars decide first
        if cf[0] == 'filled': return dict(qty=None)                        # it took place: the books have it, and the sleeve asks again with them in the next step
        ev = 0.; M = ([] if sure else L) + N
        if M:
            ev = SP.exit_evidence(gone, 0., 0. if sure else held, 0., tol=tol)
            ev, dbt = self._late_part('sell', ev if ev > 0 else gone, held, sum(rest_(r) for r in M), E, ids, tol, (ev > 0 or not self._in_told(-gone, tol)) and any(now - float(r['final_t']) < nx for r in N))
            if dbt and tif != 'IOC': return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({N[-1]['cid']}) הסתיימה עכשיו עם שארית, ולפי היתרה עוד לא ברור אם היא בוצעה או פקודה אחרת; ממתינה לקריאה שלה, עד {nx:.0f} שניות", N[-1])
        free = max(self._bot_free(b, ok, sure) - blind, 0.)
        bk = dict(core=self.st['core'].get('btc'), harvest=self.hv_btc() + self.hv_pending_btc()).get(sleeve, (self.st.get(sleeve) or {}).get('lot') if sleeve != 'core' else None)
        pe = float(bk or 0.) - sum(rest_(r) for r in self.st['orders'].values() if id(r) not in ids and r.get('sleeve') == sleeve and r.get('side') == 'sell' and not r.get('final') and not r.get('external'))
        q = lim.qty(SP.exit_qty(qty, pe, free, ev) + 1e-12)
        if not lim.ok(q, ref):
            r0 = (N or L)[0]
            return self._exit_wait(sleeve, qty, ref, f"מכירה קודמת ({r0['cid']}) {'הסתיימה עכשיו עם שארית' if N else 'לא נמצאה'}, והיתרה בבורסה מראה שאין עוד מה למכור ({ev:.8f} BTC כבר נמכרו או נעולים, {free:.8f} פנויים של הבוט); הספרים יתעדכנו כשהיא {'תיקרא שוב' if N else 'תימצא'}", r0)
        out = dict(qty=q, rec=dict(after=[r['cid'] for r in L][-10:]))
        if N and ev > 0: out['rec']['late_seen'] = round(ev, 8)
        if pend:
            out['rec'].update(forced=True, exit_of=key)
            self._event('warn', f"{SLEEVE_HE.get(sleeve, sleeve)}: מכירה קודמת ({pend[0]['cid']}) לא נמצאה בבורסה {now - float(pend[0].get('placed') or now):.0f} שניות; יוצאת מכירה חוזרת אחת של {q:.8f} BTC, רק מהביטקוין הפנוי של הבוט", push=True)
        elif ev <= 0:
            for r in L: r['released'] = round(now, 1)
            if cf[0] == 'unclear':
                self._event('warn', f"{SLEEVE_HE.get(sleeve, sleeve)}: מכירה קודמת ({L[0]['cid']}) לא נמצאת בבורסה כבר {(now - float(L[0].get('placed') or now)) / 60:.0f} דקות וחסר ביטקוין בחשבון, אבל לפי הדולרים לא ברור שהיא בוצעה ({cf[1]}). יוצאת מכירה שנייה של {q:.8f} BTC; "
                            "אם הראשונה כן בוצעה, השנייה יכולה להיות מהביטקוין שלך, לכל היותר בגודל של הראשונה. בדוק באתר CEX.IO", push=True)
        return out

    def _cash0_add(self, usd, btc):
        """a fill or a fee booked after the reference balance (st cash0, _gap_note) goes into it: what differs from it is what the books do not explain"""
        c = self.st.get('cash0')
        if isinstance(c, dict): c['usd'] = float(c['usd']) + float(usd or 0.); c['btc'] = float(c['btc']) + float(btc or 0.)

    def _cash_fill(self, L, b, lim, held):
        """V0.11 S2C second fix round (live.safety.exit_cash_check): the exchange has answered "not there" about the sales L for ten minutes. Did they fill all the
        same? The dollars decide: a fill lowers the BTC and raises the USD, a withdrawal of BTC does not. (state, why): 'filled': the BTC of exactly
        one set of them is missing against the last balance the books explained (st cash0) and the dollars rose by what that set brings at the
        prices of its time (from the lower of its limit and the mid at the send less the fee, to the higher; param.send.cash_tol_pct, 2%, each
        way): it is booked from the balance, and nothing is sent again. 'unclear': BTC is missing and the dollars do not say so (a deposit, a withdrawal,
        another order of unknown outcome in the same span). None: no BTC is missing."""
        import sendpath as SP
        c = self.st.get('cash0'); now = float(self.clock()); tol = 3 * lim.lot; rest_ = lambda r: max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.)
        if not isinstance(c, dict): return ('unclear', 'אין יתרה קודמת להשוות אליה') if self._gone(b)[0] > tol else (None, None)
        m = float(c['btc']) - float(b['BTC']['total']); u = float(b['USD']['total']) - float(c['usd'])
        if m <= tol: return None, None
        lost_ = lambda r: bool(r.get('lost') or r.get('late_watch') or r.get('status') == 'lost'); st_ = float(__import__('policy').param('gate.settle_s', self.cfg)); ids = {id(r) for r in L}
        O = [r for r in self.st['orders'].values() if id(r) not in ids and not r.get('external')]
        if held > tol or any(r.get('ev_q') or (not r.get('final') and r.get('status') in ('sent', 'unknown')) or (lost_(r) and not r.get('absent')) or SP.unsettled(r, now, st_) is not None for r in O): return 'unclear', 'יש עוד פקודה שלא ידוע איך הסתיימה'
        P = (list(L) + [r for r in O if r.get('side') == 'sell' and lost_(r) and not r.get('released')])[:12]; W = []
        for k in range(1, 1 << len(P)):
            s = [r for i, r in enumerate(P) if k >> i & 1]
            if abs(sum(rest_(r) for r in s) - m) <= tol: W.append(s)
        if not W and len(P) == 1 and m < rest_(P[0]): W = [P]                  # a part of the only one
        if len(W) != 1 or any(id(r) not in ids for r in W[0]): return 'unclear', f'חסרים {m:.8f} BTC, וזה לא בדיוק הגודל שלה'
        fees = self.st.get('fees') or [0., 0.]; pt = float(self._sp('cash_tol_pct')) / 100.; tot = sum(rest_(r) for r in W[0]); R = []
        for r in W[0]:
            px = [float(x) for x in (r.get('price'), r.get('mid')) if x]; q = rest_(r) * m / tot
            if not px: return 'unclear', 'המחיר שלה לא ידוע'
            R.append((r, q, min(px), max(px), float(fees[0] if r.get('rest') else fees[-1])))
        lo = sum(q * a * (1 - f - pt) for _, q, a, _, f in R); hi = sum(q * z * (1 + pt) for _, q, _, z, _ in R); w0 = sum(q * (a + z) for _, q, a, z, _ in R)
        if not lo <= u <= hi: return 'unclear', f'הדולרים השתנו ב-{u:+,.2f}$, והיא הייתה מביאה {lo:,.2f}$ עד {hi:,.2f}$'
        for r, q, a, z, f in R:
            f0 = float(r.get('filled') or 0.); net = u * q * (a + z) / w0; g = net / (1 - f); fl = f0 + q; full = fl >= float(r.get('qty') or 0.) - tol; q0 = float(r.get('quote_seen') or f0 * float(r.get('avg') or r.get('price') or 0.))
            o = dict(cid=r['cid'], side=r['side'], status='filled' if full else 'cancelled', filled=float(r['qty']) if full else round(fl, 8), quote=q0 + g, avg=(q0 + g) / fl, fee=float(r.get('fee_seen') or 0.) + g - net, fee_ccy='USD')
            if not self._booked(r, o, lost=False, late_watch=False, settled=True, from_bal=dict(t=round(now), btc=round(q, 8), usd=round(net, 2))): return 'filled', None          # (its booking failed: the next step does it again)
            self._late_fill(r, f0); self._life(r, 'from_balance', qty=round(q, 8), usd=round(net, 2))
            self._event('warn', f"{SLEEVE_HE.get(r.get('sleeve'), r.get('sleeve'))}: מכירה קודמת ({r['cid']}) לא נמצאת בבורסה כבר {(now - float(r.get('placed') or now)) / 60:.0f} דקות, אבל היתרה מראה שהיא בוצעה: {q:.8f} BTC ירדו ו-{net:,.2f}$ נכנסו. היא נרשמה לפי היתרה ולא יוצאת מכירה נוספת. בדוק אותה באתר CEX.IO", push=True)
        return 'filled', None

    def _exit_lost_due(self, rec):
        """(b) in the sync: an exit that the open orders do not show and no lookup finds is treated as not found after n_unknown_exit_s, counted from its send
        when it was never seen, else from when it was first missing (a cancel whose outcome nothing tells); not after 30 failed lookups (about 5 minutes) or 15
        minutes from its placement: its one resend is sized by the balance (_resend_exit)"""
        import sendpath as SP
        if rec.get('side') != 'sell' or rec.get('sleeve') not in SP.STRATEGY or rec.get('external') or rec.get('final') or not self._lkb_on(): return False
        t0 = rec.get('placed') if rec.get('status') in ('sent', 'unknown') else rec.get('miss_t')
        return t0 is not None and float(self.clock()) - float(t0) > float(self._sp('n_unknown_exit_s'))

    def _lost_after(self, rec):
        """seconds without a trace after which an unanswered order is 'lost' (S0-10: 120); an exit's is n_unknown_exit_s while M8 is on"""
        import sendpath as SP
        return float(self._sp('n_unknown_exit_s')) if rec.get('side') == 'sell' and rec.get('sleeve') in SP.STRATEGY and self._lkb_on() else 120.

    def _settle_due(self, rec, mark=True):
        """late_fill_book: a cancelled or expired order with a rest is read once more settle_s after its end (at most 4 orders a step). A read that failed, that
        did not find it, or that answered with an older state of it is asked again: at the next two steps, then after 20 s, 40 s and once a minute; after 30
        reads every five minutes for a day of reads (SETTLE_GIVE_UP; sendpath.settle_wait; V0.11 S2C fix round: at every step 30 times, four orders at once emptied the
        key's budget for five minutes and an exit's send waited for it)"""
        if rec.get('final_t') is None or rec.get('settled') or not self.safe('late_fill_book', True): return False
        import sendpath as SP
        if SP.unsettled(rec, self.clock(), __import__('policy').param('gate.settle_s', self.cfg)) != 0.: return False
        n_ = self.__dict__.get('_settle_n') or (None, 0); i_ = self.__dict__.get('_step_i'); k_ = int(rec.get('settle_n') or 0)
        if (mark and n_[0] == i_ and n_[1] >= 4 and not self._lk_exit_waits(rec.get('cid'))) or float(self.clock()) - float(rec.get('settle_t') or 0.) < SP.settle_wait(k_): return False
        if mark: self._settle_n = (i_, (n_[1] if n_[0] == i_ else 0) + 1); rec.update(settle_n=k_ + 1, settle_t=round(float(self.clock()), 1))
        return True

    # ---- the points of the lookups (M8; V0.11 S2C fix round): the key has 200 a minute for everything. Reads that no exit waits for (settle reads, the lost and
    # the late watch, the lookups before a buy) may use param.send.lookup_points of them (66: a third); what does not fit waits for a later step, the
    # one asked longest ago first. V0.11 S2C second fix round: an order that is not final (its cancel was asked, a take-profit the exchange ended, an
    # emergency sale is on) and an order a sale waits for are outside that share. They are bounded by the key's real budget (cexapi.Bucket.left), of
    # which param.send.exit_points (30) stay free for the exits themselves: a balance read is 5 points, a send 1. When it is short, the order a sale
    # waits for is asked first (down to 10 points), then the sells, and the rest in the next steps; the first in line is asked in every step.
    def _lk_for_exit(self, *recs):
        """a sale waits for what the exchange says of these orders: they are read outside the share, and first when the key's points are short"""
        M = self.__dict__.setdefault('_lk_exit', {}); i = int(self.__dict__.get('_step_i') or 0)
        for c in [c for c, j in M.items() if i - j > 3]: del M[c]
        for r in recs:
            if r and r.get('cid'): M[r['cid']] = i

    def _lk_exit_waits(self, cid): return int(self.__dict__.get('_step_i') or 0) - int((self.__dict__.get('_lk_exit') or {}).get(cid, -9)) <= 2          # (asked again at every step; two steps may pass without the sleeves, a quote that failed)

    def _lk_left(self):
        """the points of the key's 200 a minute that are left now; None: a venue that has no such budget"""
        try: return float(self.venue.api.prv_bucket.left())
        except Exception: return None

    def _lk_room(self, need=10.):
        """is there room for a lookup of `need` points (by the id and then in the archive: 2 calls of 5) in this minute's share?"""
        if not self._lkb_on() and not self.safe('late_fill_book', True): return True
        now = float(self.clock()); L = [x for x in (self.__dict__.get('_lk_pts') or []) if 0 <= now - x[0] < 60]; self._lk_pts = L
        return sum(x[1] for x in L) + float(need) <= float(self._sp('lookup_points')) + 1e-9

    def _lk_used(self, n0, rec=None):
        """the points of the lookup of rec that has just ended: 5 a call to the exchange (n0: the client's count of calls before it). Outside the share: an order
        that is not final, or one a sale waits for"""
        if rec is not None and (not rec.get('final') or self._lk_exit_waits(rec.get('cid'))): return
        try: n = int(getattr(getattr(self.venue, 'api', None), 'calls', None)) - int(n0)
        except (TypeError, ValueError): return                              # (a venue with no points: the shadow account's own)
        self.__dict__.setdefault('_lk_pts', []).append((float(self.clock()), 5. * max(n, 1)))

    def _lk_plan(self, open_):
        """which orders this step's sync may look up: None = all that are due (the points are there, both switches are off, or this is the first sync after
        a start, which must read every order before anything else is done)"""
        if (not self._lkb_on() and not self.safe('late_fill_book', True)) or not getattr(self, '_booted', True): return None
        now = float(self.clock()); A = []; D = []; at = self.__dict__.setdefault('_lk_at', {}); O = self.st['orders']
        for c, r in O.items():
            if c in open_: continue
            due_ = not r.get('final') or self._settle_due(r, mark=False) or ((r.get('lost') or r.get('late_watch')) and now - float(r.get('lost_check') or 0) >= (60 if r.get('lost') else 3600))
            if due_: (A if not r.get('final') or self._lk_exit_waits(c) else D).append(c)
        for c in [c for c in at if c not in O]: del at[c]
        left = self._lk_left(); free = float('inf') if left is None else left; keep = float(self._sp('exit_points')); ask = lambda c: float((at.get(c) or (0., 0.))[0]); may = set()
        for c in sorted(A, key=lambda c: (not self._lk_exit_waits(c), O[c].get('side') != 'sell', ask(c))):
            # the first in line is asked whatever is left, so every step gets one answer and no order waits for good (not while an emergency sale is out: its
            # balance read and its send come first)
            if free - 10. >= (min(10., keep) if self._lk_exit_waits(c) else keep) or not (may or self.st.get('liq_pending')): may.add(c); free -= 10.
        n = 0
        for c in sorted(D, key=lambda c: (ask(c), O[c].get('side') != 'sell')):
            if (free - 10. < keep and (may or self.st.get('liq_pending'))) or not self._lk_room(10. * (n + 1)): break
            may.add(c); free -= 10.; n += 1
        return None if len(may) >= len(A) + len(D) else may

    def _lk_skip(self, cid):
        """an order this step does not look up, for want of points. True: nothing answered about it in the last minute, so this step has not confirmed the
        exchange's orders (no new buy, as after a lookup that failed)"""
        return float(self.clock()) - float((self.__dict__.get('_lk_at') or {}).get(cid, (0., 0.))[1]) > 60

    def _late_home(self, rec, delta, px, h0, lot0):
        """late_fill_book: a fill that shows after its order's end (a cancel that came after it, an order that was not found) is in the books already
        (_apply_fill); here it goes where it belongs when the sleeve has moved on. Core: it trades back to its target. A harvest buy: a lot of its own
        (or its lot, still open); a harvest sale: its lot, which holds less. The range buy and the swing, no longer in a trade: to the core. A
        sale of a lot that is gone: from the core (one of the harvest that the core cannot cover: from the ladder's lot nearest in size)."""
        s = rec.get('sleeve'); buy = rec.get('side') == 'buy'
        if s == 'core': self.st['core']['pending'] = True
        elif s in ('bid', 'swing'):
            x = self.st[s]
            if buy and x.get('state') == 'idle' and float(x.get('lot') or 0.) > 0:
                q = float(x['lot']); x['lot'] = 0.; self.st['core']['btc'] = float(self.st['core'].get('btc') or 0.) + q; self.st['core']['pending'] = True
                self._event('merge', f"{SLEEVE_HE.get(s, s)}: מילוי שהופיע אחרי סיום הפקודה ({q:.8f} BTC ב-{float(px or 0):,.1f}$) עבר לליבה, שחוזרת ליעד שלה", push=True)
            elif not buy and delta > float(lot0 or 0.) + 1e-12 and not self._lost_sib(rec): self._sale_to_core(rec, delta - float(lot0 or 0.), px)
        elif s == 'harvest' and h0 is not None:
            q, usd, fee = (float(rec.get(k_) or 0.) - v_ for k_, v_ in zip(('hv_q', 'hv_usd', 'hv_fee'), h0)); h = self._hv(); R = h.get('real')
            if q <= 1e-12: return
            if not R: self.st['core']['btc'] = max(float(self.st['core'].get('btc') or 0.) + (q if buy else -q), 0.); self.st['core']['pending'] = True; return
            L = HV.Ladder(state=R)
            if buy:
                lot = next((l for l in L.lots if l['id'] == rec.get('hv_lot_made')), None)
                if lot is not None: lot['q'] += q; lot['amt'] += usd + fee; L.cash -= usd + fee; R.update(L.dump())
                else: r2 = dict(rec, hv_q=q, hv_usd=usd, hv_fee=fee); self._hv_final(r2); rec['hv_lot_made'] = r2.get('hv_lot_made')
            else:
                lot = next((l for l in L.lots if l['id'] == rec.get('hv_lot')), None)
                # its lot is gone (sold by the next sale): the core pays; when it holds less than that, the BTC was another lot's, the one nearest in size
                if lot is None and float(self.st['core'].get('btc') or 0.) < q - 1e-12: lot = min(L.lots, key=lambda l: abs(float(l['q']) - q), default=None)
                if lot is None: self._sale_to_core(rec, q, px); return
                oc = lot.get('sell_cid'); o2 = self.st['orders'].get(oc or '') if oc != rec.get('cid') else None; q0 = float(lot['q'])
                self._hv_final(dict(rec, hv_q=q, hv_usd=usd, hv_fee=fee, hv_lot=lot['id']))
                if o2 is not None and not o2.get('final'):                  # another sale of this lot rests at its old size: cancelled, and sent again at the new one
                    L = HV.Ladder(state=R); l2 = next((l for l in L.lots if l['id'] == lot['id']), None)
                    if l2 is not None: l2['sell_cid'] = oc; R.update(L.dump())
                    self._cancel(o2, why='קציר: מכירה קודמת של המנה התמלאה אחרי הביטול שלה')
                if q > q0 + 1e-12: self._sale_to_core(rec, q - q0, px)

    def _fsm_note(self, rec, o):
        """M8 rule 5 (enforce.order_fsm, 'shadow': alarms only): what the exchange says of an order against what its state allows next"""
        try:
            import sendpath as SP
            al = SP.fsm(('absent' if rec.get('absent') else rec.get('status'), rec.get('filled')), (o.get('status') or rec.get('status'), o.get('filled')), rec.get('qty'))
            if not al: return
            F = self.st.setdefault('fsm', dict(n=0, by={}, last=[])); s_ = rec.setdefault('fsm', [])
            for k_, why_ in al:
                key_ = f'{k_}:{why_}'[:80]
                if key_ in s_: continue                                    # one alarm for one kind on one order (a lagging copy repeats its old answer)
                s_.append(key_); del s_[:-10]; F['n'] = int(F.get('n') or 0) + 1; F['by'][k_] = int(F['by'].get(k_) or 0) + 1
                F['last'] = (F.get('last') or [])[-19:] + [dict(t=round(self.clock()), cid=rec.get('cid'), kind=k_, why=why_)]
                self._block('G_ORDER_FSM_would', f"{SLEEVE_HE.get(rec.get('sleeve'), rec.get('sleeve'))} {rec.get('cid')}: {why_}", sleeve=rec.get('sleeve') or '*', side=rec.get('side') or '*', key=('G_ORDER_FSM', rec.get('cid'), k_), extra=dict(cid=rec.get('cid'), kind=k_))
        except Exception: pass

    def _fsm_step(self):
        """M8 rule 5, once a step: a risk-adding order whose outcome is unknown for more than t_unknown_min minutes would send its sleeve to REDUCING
        (PAT-R4; an unknown exit follows rule 2b instead). A record: enforce.order_fsm has no 'on' in this version."""
        if self._en('order_fsm') == 'off': return
        import sendpath as SP
        now = float(self.clock()); mx = float(self._sp('t_unknown_min')) * 60; U = {}
        for c, r in self.st['orders'].items():
            if r.get('side') != 'buy' or r.get('sleeve') not in SP.STRATEGY or r.get('external') or r.get('absent') or r.get('released'): continue
            if ((not r.get('final') and r.get('status') in ('sent', 'unknown')) or r.get('lost') or r.get('status') == 'lost') and now - float(r.get('placed') or now) > mx: U.setdefault(r['sleeve'], []).append(c)
        F = self.st.get('fsm')
        if U or (F or {}).get('reducing'): F = self.st.setdefault('fsm', dict(n=0, by={}, last=[])); F['reducing'] = {k: v[:5] for k, v in U.items()}
        for sl, cs in U.items():
            self._block('G_UNKNOWN_would', f"{SLEEVE_HE.get(sl, sl)}: תוצאה של קנייה לא ידועה כבר יותר מ-{mx / 60:.0f} דקות ({cs[0]}); המסלול היה עובר להקטנה בלבד", sleeve=sl, side='buy', key=('G_UNKNOWN', sl), extra=dict(cids=cs[:5]))

    def sendpath_view(self):
        """M8: what the control page shows of the send path"""
        F = self.st.get('fsm') or {}; I = self.st.get('intent_sh') or {}; W = self.st.get('lookup_wait') or {}
        O_ = list(self.st['orders'].items())                                # the page's thread reads while the executor's writes
        un = [c for c, r in O_ if not r.get('external') and not r.get('absent') and ((not r.get('final') and r.get('status') in ('sent', 'unknown')) or r.get('lost') or r.get('late_watch'))]
        return dict(lookup=self._en('lookup_before_resend'), waits=int(W.get('n') or 0), wait_last=W.get('last'), intent_ids=self._en('intent_ids'), ids=int(I.get('n') or 0), id_clash=int(I.get('clash') or 0), id_bad=int(I.get('bad') or 0),
                    order_fsm=self._en('order_fsm'), alarms=int(F.get('n') or 0), alarms_by=F.get('by') or {}, alarms_last=(F.get('last') or [])[-5:], reducing=F.get('reducing') or {}, unknown=un[:10], journal_wait=len(self.st.get('journal_q') or []),
                    not_applied=[c for c, r in O_ if r.get('ev_q')][:10])

    # ---------- V0.11 stage 2, batch S2C (T1): a controller of its own for every sleeve that is not V7ns (tradestate.py holds the states)
    def _ctl(self, s=None):
        import tradestate as TS
        C = self.st.setdefault('ctl', dict(sl={}, fills=[]))
        return C if s is None else C.setdefault('sl', {}).setdefault(s, TS.sleeve_new())

    def _cp(self, k): return __import__('policy').param('sleeve_ctl.' + k, self.cfg)

    def _ctl_op(self, **d):
        """an act on a sleeve or a route (a stop, a start, a spent budget, a demotion) in the audit journal, on the disk before anything is done about it; the
        books keep the hash of the last line they know, so a start sees which acts they do not have (_ctl_boot)"""
        r = self._audit('sleeve', d, fsync=True)
        if r: self._ctl().update(op=r['h'], op_t=round(float(self.clock()), 3))

    def _ctl_boot(self):
        """T1 and T5: the acts the loaded books do not have are read from the audit journal, as M7 does for the guards. Books that came from an older copy
        (S0-17), or a crash between the owner's click and the write, would lose his stop and the sleeve would trade on. A stop is carried out
        again (its orders cancelled, what it holds to the core); a start, a spent budget and a demoted route are marked as they were. No order here."""
        import auditlog as AL, tradestate as TS
        if not AL.on(self.cfg.get('enforce')): return
        L = AL.entries(self.home, acct=self.name, kinds=('sleeve',)); C = self.st.get('ctl') or {}; h = C.get('op'); i = [k for k, x in enumerate(L) if h and x.get('h') == h]
        L = L[i[-1] + 1:] if i else [x for x in L if float(x.get('t') or 0.) > float(C.get('op_t') or 0.)]          # (books from another folder: their last act is not in this journal, so its older lines are not news)
        said = []; end_ = {str((x.get('data') or {}).get('sleeve')): i for i, x in enumerate(L) if (x.get('data') or {}).get('op') in MOD_OPS}          # the last act on each module: only it can start or raise anything
        for i_, x in enumerate(L):
            d = x.get('data') or {}; s, op, t = d.get('sleeve'), d.get('op'), float(x.get('t') or 0.)
            if op in ('demote', 'demote_end'):
                D = self.st.setdefault('harm', dict(s={}, cards={}, pages=[], demoted={})).setdefault('demoted', {}); r_ = str(d.get('route'))
                if op == 'demote':
                    if r_ == 'experiment' and (self.st.get('experiment') or {}).get('state') == 'on': self.st['experiment'].update(state='off', **({'to': 'v7ns'} if self.safe('exp_end_v7ns', True) else {}), stopped='הורד לפי הצעת שומר הנזק'); self.st['core']['pending'] = True
                    D[r_] = dict(t=round(t), id=d.get('id'), stream=d.get('stream')); said.append(f'{r_}: הורד לפי הצעת שומר הנזק')
                elif D.pop(r_, None): said.append(f'{r_}: אושר מחדש')
            elif op in MOD_OPS: said += self._mod_replay(s, op, d, t, last=end_.get(str(s)) == i_)          # V0.11 stage 2 (S2E)
            elif s in CTL_SLEEVES and TS.sleeve_replay(self._ctl(s), d, t):
                if op == 'stop': self._ctl(s)['stopping'] = dict(t=round(float(self.clock())), tries=0)
                said.append(f"{SLEEVE_HE.get(s, s)}: " + dict(stop='נעצר; הפקודות שלו מבוטלות, ומה שהוא מחזיק עובר לליבה', restart='הבקר שוחרר', budget='תקציב ההפסד נגמר').get(op, op))
            self._ctl().update(op=x.get('h'), op_t=t)
        if said: self.__dict__.setdefault('last_quote', None); self._event('warn', 'הספרים שנטענו נכתבו לפני פעולות שנרשמו ביומן הביקורת; הן הוחזרו לתוקף. ' + '; '.join(said[-6:]), push=True)

    def _ctl_exc(self, s, e):
        """a step of one sleeve raised (its own fault: a failed call to the exchange is not counted). exc_n times in exc_window_s: that sleeve alone goes to
        REDUCING (no new entries; its exits, the core and the others go on). The core's own exceptions are counted and never stop it. Never raises."""
        try:
            m_ = self._en('sleeve_ctl')
            if m_ == 'off': return
            import tradestate as TS
            if not TS.sleeve_exc(self._ctl(s), self.clock(), f'{type(e).__name__}: {e}', n=self._cp('exc_n'), window_s=self._cp('exc_window_s'), core=s == 'core'): return
            self._event('warn', f"{'(צל) ' if m_ == 'shadow' else ''}{SLEEVE_HE.get(s, s)}: {self._ctl(s)['why']}. " + ('המסלול היה עובר להקטנה בלבד; שום דבר לא השתנה' if m_ == 'shadow' else 'אין כניסות חדשות במסלול הזה בלבד; היציאות שלו, הליבה והמסלולים האחרים ממשיכים'), push=True)
            self._block('sleeve_reducing_would' if m_ == 'shadow' else 'sleeve_reducing', f'{SLEEVE_HE.get(s, s)}: ' + str(self._ctl(s)['why']), sleeve=s, side='buy', key=('sleeve_reducing', s))
        except Exception: self.log('live sleeve ctl', traceback.format_exc()[-300:])

    def _ctl_gate(self, s, usd):
        """True: this buy of the sleeve is not sent. Only when its controller holds new entries and either enforce.sleeve_ctl is 'on' (the owner's click)
        or the owner stopped the sleeve (his own act holds in shadow, and also when the switch was turned off after it: until he starts the sleeve again).
        'shadow': the would-deny is recorded with its dollars. Exits never ask."""
        try:
            import tradestate as TS
            m_ = self._en('sleeve_ctl'); c = ((self.st.get('ctl') or {}).get('sl') or {}).get(s); own_ = bool((c or {}).get('stopped') or (c or {}).get('stopping'))          # (his stop first: a switch turned off later does not undo it)
            if s not in CTL_SLEEVES or (m_ == 'off' and not own_): return False
            if not TS.sleeve_blocks(c) and not own_: return False
            on_ = m_ == 'on' or own_
            self._block('sleeve_ctl' if on_ else 'sleeve_ctl_would', f"{SLEEVE_HE.get(s, s)}: {TS.SLEEVE_HE.get(c['state'], c['state'])} ({c.get('why')})", sleeve=s, side='buy', want_usd=round(float(usd or 0.), 2), got_usd=0., extra=dict(state=c['state']))
            return on_
        except Exception: self.log('live sleeve ctl', traceback.format_exc()[-300:]); return False

    def _dev_route(self):
        """which route moves the core away from V7ns now (the stream its result belongs to)"""
        tw = (self.plan or {}).get('twin') or {}
        if self.st.get('core_mode') == 'experiment': return 'experiment'
        for k_, r_ in (('ai', 'ai_authority'), ('champion', 'champion'), ('one', 'one_real')):
            if tw.get(k_): return r_
        return 'v8_scale' if self.st.get('core_mode') == 'conservative' else 'other'

    def _ctl_step(self, q, b):
        """T1 and T5, once a step after the sleeves: the exceptions' own return, the result of every deviation from V7ns on each fresh balance read (its BTC
        times the price change, and each fill against the price now, less its fee: against holding the cash, as the loss stop measures it, but
        per deviation), the loss budgets (none until the owner sets one), the day's close (the cost speed limit, the harm monitors) and the
        sleeves the owner stopped. Records; nothing here places an order."""
        m_ = self._en('sleeve_ctl'); hm_ = self._en('harm')
        if m_ == 'off' and hm_ == 'off': return
        import tradestate as TS
        now = float(self.clock()); C = self._ctl()
        for s, c in list((C.get('sl') or {}).items()):
            if TS.sleeve_tick(c, now, self._cp('clear_s'), self._cp('n_resume')): self._event('resume', f"{SLEEVE_HE.get(s, s)}: {'(צל) ' if m_ == 'shadow' else ''}הבקר חזר לפעיל לבד (אין תקלות)")
        if self.st.get('mode') != 'live' or not q or not b: return
        key = self._bal_key(); mid = float(q['mid'])
        if C.get('n') == key: return
        d_ = time.strftime('%Y-%m-%d', time.gmtime(now)); T = C.setdefault('d', {}); act = C.setdefault('act', {}); F = C.get('fills') or []
        if C.get('px'):
            px0 = float(C['px']); P = {k: float(v) * (mid - px0) for k, v in (C.get('pos') or {}).items()}
            for s, v in (C.get('pos') or {}).items():
                if abs(float(v)) > 1e-12: act[s] = True
            for s, x_, p_, f_ in F: P[s] = P.get(s, 0.) + float(x_) * (mid - float(p_)) - float(f_); act[s] = True
            for s, v in P.items():
                T[s] = round(float(T.get(s) or 0.) + v, 6)
                if s in LS_SLEEVES and m_ != 'off' and act.get(s):
                    bd = float(self._cp('budget_' + s) or 0.)
                    if TS.sleeve_pnl(self._ctl(s), v, bd, now):
                        c = self._ctl(s); self._ctl_op(op='budget', sleeve=s, spent=c['spent'], why=c['why'], mode=m_); self._event('warn' if m_ == 'shadow' else 'halt', f"{'(צל) ' if m_ == 'shadow' else ''}{SLEEVE_HE.get(s, s)}: {c['why']}. " + ('היה נעצר עד שתפעיל אותו מחדש' if m_ == 'shadow' else 'המסלול לא נכנס יותר עד שתפעיל אותו מחדש (בלי חזרה אוטומטית); היציאות שלו ממשיכות'), push=True)
                        self._block('sleeve_budget_would' if m_ == 'shadow' else 'sleeve_budget', f"{SLEEVE_HE.get(s, s)}: {c['why']}", sleeve=s, side='buy', key=('sleeve_budget', s))
                        if m_ == 'on': self._stop_cancel(s, buys=True, why='תקציב ההפסד של המסלול נגמר')
        sl, dev = self._ls_positions(q, b); pos = {k: round(float(v), 10) for k, v in sl.items()}
        if abs(float(dev or 0.)) > 1e-12: pos['core:' + self._dev_route()] = round(float(dev), 10)
        if C.get('day') not in (None, d_): self._ctl_day(C, C['day'], hm_, m_)
        if C.get('day') != d_: C.update(day=d_, d={}, act={}, eq0=round(float(self.eq_used(q, b) or self.equity(q, b) or 0.), 4))
        C.update(n=key, px=mid, pos=pos, fills=[], t=round(now))

    def _ctl_day(self, C, day, hm, m):
        """a UTC day closed: each deviation that held something or traded has one more day in its record; the cost speed limit and the harm e-process read it"""
        import tradestate as TS
        eq = float(C.get('eq0') or 0.); H = C.setdefault('hist', {})
        for s in [s for s, a in (C.get('act') or {}).items() if a]:
            H.setdefault(s, []).append([day, round(float((C.get('d') or {}).get(s) or 0.), 6), eq]); del H[s][:-400]
            if hm != 'off' and eq > 0: self._harm_day(s, -float((C.get('d') or {}).get(s) or 0.) / eq, day)
        if m == 'off': return
        for s in LS_SLEEVES:
            if not H.get(s): continue
            was = self._ctl(s).get('state')
            if TS.sleeve_cost(self._ctl(s), self._cost_sr(s, H[s]), self._cp('cost_sr'), self.clock()) and self._ctl(s)['state'] != was:
                self._event('warn', f"{'(צל) ' if m == 'shadow' else ''}{SLEEVE_HE.get(s, s)}: {self._ctl(s)['why']}" + (': היה עובר לצל' if m == 'shadow' and self._ctl(s)['state'] == 'SHADOW' else ''), push=True)

    def _cost_sr(self, s, days):
        """a sleeve's measured cost in Sharpe points a year: its fees and the slippage of its crossing fills over its record, a year's worth, over the yearly
        volatility of its result. None under 30 days of record or with no movement"""
        if len(days) < 30: return None
        t0 = calendar.timegm(time.strptime(days[0][0], '%Y-%m-%d')); span = max((float(self.clock()) - t0) / 86400., 1.); cost = 0.
        for c in self.st.get('costs') or []:
            if c.get('sleeve') != s or float(c.get('t') or 0.) < t0: continue
            cost += float(c.get('fee') or 0.)
            if c.get('rest') is False and c.get('mid') and c.get('px'): cost += max((1 if c.get('side') == 'buy' else -1) * (float(c['px']) - float(c['mid'])) * float(c.get('qty') or 0.), 0.)
        x = [float(r[1]) for r in days]; mu = sum(x) / len(x); sd = math.sqrt(sum((v - mu) ** 2 for v in x) / (len(x) - 1))
        return (cost * 365. / span) / (sd * math.sqrt(365.)) if sd > 1e-9 else None

    def stop_sleeve(self, s, why='עצרת את המסלול'):
        """T1 'stop sleeve' (the owner's click; it lowers risk, so at once): the sleeve takes no new entries until the owner starts it again; its resting orders
        and chases are cancelled; when the exchange itself shows none of them open, what it holds goes to the core as a recorded transfer. Never a
        market sale: the core then trades to its target in its own way. The range buy is V7's own track and is not stopped here."""
        if s not in LS_SLEEVES: return dict(ok=False, error='אי אפשר לעצור כאן את המסלול הזה (קניית הטווח היא חלק מ-V7)')
        if self._en('sleeve_ctl') == 'off': return dict(ok=False, error='בקר המסלולים כבוי (enforce.sleeve_ctl)')
        if self.venue is None or self.st.get('mode') == 'off': return dict(ok=False, error='החשבון כבוי')
        import tradestate as TS
        with self.lock:
            c = self._ctl(s); TS.sleeve_stop(c, self.clock(), why); c['stopping'] = dict(t=round(self.clock()), tries=0); self._ctl_op(op='stop', sleeve=s, why=why)
            self._event('mode', f'{SLEEVE_HE.get(s, s)}: {why}. הפקודות שלו מבוטלות, ומה שהוא מחזיק יעבור לליבה (בלי מכירה בשוק)', push=True)
            done = False
            try: self._stop_cancel(s, why=why); done = self._stop_finish(s)
            except Exception as e_: self.log('live stop sleeve', repr(e_)[:200])          # the exchange did not answer: the stop is in force, and every step goes on with it
            self.save()
        return dict(ok=True, stopped=True, done=bool(done), note='כל הפקודות של המסלול בוטלו ואושרו מול הבורסה, ומה שהחזיק עבר לליבה' if done else 'הביטולים נשלחו; ההעברה לליבה תיעשה כשהבורסה תאשר שאין פקודה פתוחה של המסלול')

    def _stop_step(self):
        """the stops under way, once a step BEFORE the sleeves: the orders this step's sync showed ended are followed by the hand-over at once, so the sleeve
        has no moment in between to send its next take-profit (V0.11 S2C fix round: this ran after the sleeves, and a stop that outlived its hold cancelled
        each new take-profit of the sleeve in a loop, 12 orders in about ten minutes, until the kill switch held the core's buy too). A stop the owner
        pressed is finished whatever the switches say now."""
        for s, c in list(((self.st.get('ctl') or {}).get('sl') or {}).items()):
            if not c.get('stopping'): continue
            try: self._stop_finish(s)
            except Exception: self.log('live stop sleeve', traceback.format_exc()[-300:])

    def _stopping(self, s, urgent=False):
        """a stop of the sleeve is under way (its orders being cancelled, its BTC not handed over yet): it sends nothing of its own meanwhile, or its next
        take-profit would keep the stop from finishing. For n_unknown_exit_s (120 s: the longest any exit waits), and for two steps more when the
        exchange answers again after that (_stop_finish; once in ten minutes): then its exits go on as before while the stop is still tried every step.
        An urgent exit (a stop price reached, a forced sale, a stop order for the exchange) is never held by it. With the mechanism off
        nothing is held (the stop itself is still finished: _stop_step)."""
        S = (((self.st.get('ctl') or {}).get('sl') or {}).get(s) or {}).get('stopping')
        if not S or urgent or self._en('sleeve_ctl') == 'off': return False
        now, mx = float(self.clock()), float(self._sp('n_unknown_exit_s'))
        return now - float(S.get('t') or 0.) < mx or (int(S.get('hold') or 0) > 0 and now - float(S.get('again') or 0.) < mx)

    def _stop_cancel(self, s, buys=False, why=''):
        for k_, ch in list(self.st['chases'].items()):
            if ch.get('sleeve') == s and (not buys or ch.get('side') == 'buy'): self._chase_end(ch, why); del self.st['chases'][k_]
        for r in self.st['orders'].values():
            if r.get('sleeve') == s and not r.get('external') and (not r.get('final') or r.get('lost')) and (not buys or r.get('side') == 'buy'): r['stop_x'] = True; self._cancel(r, resend=True, why=why)

    def _stop_finish(self, s):
        """the second half of a stop: only when the books have every order of the sleeve final and the exchange's own list shows none of them open (its records
        and any order with the sleeve's prefix), the BTC and the harvest's cash go to the core. Called every step until it is done."""
        c = self._ctl(s); S = c.get('stopping')
        if not S: return True
        S['tries'] = int(S.get('tries') or 0) + 1; now = float(self.clock()); S['hold'] = max(int(S.get('hold') or 0) - 1, 0)
        own = {k: r for k, r in self.st['orders'].items() if r.get('sleeve') == s and not r.get('external')}
        for k, r in own.items():
            if r.get('final'): continue
            o_, g_ = self._order_lookup(k, r)
            if o_ is not None: self._update(r, o_)
        op = [o.get('cid') for o in self.venue.open_orders() if o.get('cid') in own or str(o.get('cid') or '').startswith('bl' + s[:2])]
        S['open'] = len(op)
        for k in op:
            r = own.get(k)
            if r is not None and r.get('final') and not r.get('lost'): r['final'] = False
            if r is not None: r['stop_x'] = True; self._cancel(r, resend=True, why='עצירת מסלול')
            else: self.venue.cancel(k)
        if op or any(not r.get('final') for r in own.values()):
            # V0.11 S2C fix round: the exchange answers (its list was read) and the first hold ran out while it did not: the sleeve is held for two steps more, so
            # the cancel is confirmed and the hand-over is done before it sends again. Once in ten minutes: an exit is never held for good
            if now - float(S.get('t') or 0.) >= float(self._sp('n_unknown_exit_s')) and now - float(S.get('again') or 0.) >= 600.: S.update(again=round(now, 1), hold=2)
            return False
        q = self.last_quote or self.venue.quote(); bid = float(q['bid']); btc = 0.; usd = 0.
        if s == 'harvest':
            h = self._hv(); R = h.get('real'); self._mod_line('harvest', by='stop', mode='paused' if self._hv_keep() and R else 'off', lots=0)          # (S2E second fix round) a start that has the stop again carries it out again: _mod_replay skips the lines of 'stop'
            if R:
                L = HV.Ladder(state=R)
                for lot in list(L.lots): x = float(lot['q']); btc += x; L.close_lot(lot, self.clock(), bid, q=x, proceeds=x * bid, keep_partial=self.safe('hv_partial_closed', True))
                R.update(L.dump())
            h['buy'] = None; h['deep'] = []; h['mode'] = 'paused' if self._hv_keep() and R else 'off'; self.st['core']['btc'] = float(self.st['core'].get('btc') or 0.) + btc          # (V0.11 S2E: held money stays the harvest's: paused, not off)
            if R and float(R.get('cash') or 0.) >= .01 and h['mode'] == 'off' and self._en('hv_move_cash') == 'shadow': self._hv_would(float(R['cash']), 'stop')
            if R and float(R.get('cash') or 0.) >= .01: usd = float((self.hv_release_cash(save=False, by='stop') or {}).get('usd') or 0.)
        else:
            x = self.st[s]; btc = float(x.get('lot') or 0.); x['lot'] = 0.; self.st['core']['btc'] = float(self.st['core'].get('btc') or 0.) + btc
            if s == 'swing': x.update(state='idle', cid=None, tp_cid=None, sl_cid=None)
        self.st['core']['pending'] = True; C = self._ctl(); tr = dict(t=round(self.clock()), sleeve=s, btc=round(btc, 8), px=round(bid, 2), usd=round(btc * bid, 2), cash=round(usd, 2), why=c.get('why'))
        C['transfers'] = (C.get('transfers') or [])[-49:] + [tr]; c.pop('stopping', None)
        self._journal(kind='transfer', sleeve=s, side='to_core', qty=round(btc, 8), price=round(bid, 2), usd=round(btc * bid, 2), cid='', note=f"עצירת מסלול: עבר לליבה{'' if usd < .01 else f' (ועוד {usd:.2f}$ מזומן)'}")
        self._event('merge', f'{SLEEVE_HE.get(s, s)} נעצר: אין לו פקודה פתוחה בבורסה; {btc:.8f} BTC ({btc * bid:.2f}$) עברו לליבה', push=True)
        return True

    def restart_sleeve(self, s, confirm=None, via=None):
        """the owner starts a sleeve again after its loss budget was spent, a stop, or more exceptions than its own returns: the only way back (a ticket).
        via: the engine took the owner's ticket when he asked (a ticket is good once, for a minute; the governance applies the start 24 hours later)"""
        if s not in CTL_SLEEVES: return dict(ok=False, error='מסלול לא מוכר')
        if not via and not _consent('sleeve_restart', confirm): return dict(ok=False, error=_consent_err('sleeve_restart'), need_confirm=True)
        import tradestate as TS
        with self.lock:
            c = self._ctl(s)
            if c.get('stopping'): return dict(ok=False, error='העצירה עוד לא הסתיימה (ממתינה לאישור הבורסה שאין פקודות פתוחות)')
            TS.sleeve_restart(c, self.clock()); self._ctl_op(op='restart', sleeve=s, via=via or 'ticket'); self._event('mode', f'{SLEEVE_HE.get(s, s)}: הבקר שוחרר באישור שלך; תקציב ההפסד נספר מעכשיו' + ('. הקציר עצמו כבוי מאז העצירה: כסף אמיתי רק באישור שלו' if s == 'harvest' and (self.st.get('harvest') or {}).get('mode') == 'off' else ''), push=True); self.save()
        return dict(ok=True, state=c['state'])

    def rule_facts(self):
        """what the rule inventory (promote.py) reads of this account"""
        live = self.st.get('mode') == 'live'; h = self.st.get('harvest') or {}; sw = self.swing_state(); sl = self.cfg.get('sleeves') or {}; ex = self.st.get('experiment') or {}; C = self.st.get('ctl') or {}; H = (self.st.get('harm') or {}).get('s') or {}
        hm = h.get('mode') or 'off'; T3 = (((self.plan or {}).get('harvest') or {}).get('test')) or {}; mo_ = {k: 'shadow' for k in MODULES if self.mod_off(k)}
        return dict(modules={k: self.module_state(k) for k in MODULES}, state=dict(dict(core='live' if live else ('shadow' if self.st.get('mode') == 'shadow' else 'off'), bid=('live' if live else 'shadow') if sl.get('bid', True) else 'off',
                               harvest='live-small' if hm == 'real' else ('paper' if hm in ('shadow', 'paused') else 'off'), swing='live-small' if sw.get('real') else ('paper' if sw.get('paper') else 'off'),
                               lab='live-small' if live and self.cfg.get('lab_rules') else 'off', experiment='live-small' if ex.get('state') == 'on' and self.st.get('core_mode') == 'experiment' else 'off',
                               manual='live' if live else 'off', margin='paper'), **mo_),
                    limits=dict(core=dict(max_equity_usd=self.cfg.get('max_equity_usd'), risk_dial=self.cfg.get('risk_dial'), max_order_usd=self.cfg.get('max_order_usd')), harvest=dict(budget=h.get('budget'), max_loss_pct=h.get('max_loss_pct'), orders_per_day=self.cfg.get('harvest_orders_per_day')),
                                swing=dict(max_share=self.safe('swing_max_share')), lab=dict(share=self.cfg.get('lab_trial_share')), experiment=dict(budget=ex.get('budget_usd'), loss_cap_pct=ex.get('loss_cap_pct'))),
                    ctl=C.get('sl') or {}, budget={s: float(self._cp('budget_' + s) or 0.) for s in LS_SLEEVES}, assessed=dict(harvest=T3.get('t') or T3.get('at')),
                    harm={k: dict(alarm=H.get(k, {}).get('alarm')) for k in LS_SLEEVES})

    def stop_preview(self, s):
        """V0.11 S2C fix round: what stopping a sleeve does to the core, from the plan, the balance and the price of this moment (a read): usd, the sleeve's free
        dollars that go to the core's capital (the harvest's own money and what is set aside for its waiting request); btc, the BTC it holds; before and after, the
        core's BTC now and what its target gives once it has both; target; None without a price or a target. The hand-over itself stays immediate:
        a stop is the owner's own act, and turning the harvest off always did the same"""
        try:
            q = self.last_quote or {}; mid = _f(q.get('mid')); eq = self.eq_used(q); t = self.st['core'].get('target'); t = ((self.plan or {}).get('twin') or {}).get('core_target') if t is None else t
            if s not in LS_SLEEVES or not mid or eq is None: return None
            cap = float(self.cfg.get('max_equity_usd') or 0); hv = self.hv_value(mid) + self.hv_reserve() if s == 'harvest' and not self._hv_keep() else 0.; btc = self._held(s)          # (V0.11 S2E: held money does not go to the core)
            e1 = min(eq + hv, cap) if cap > 0 else eq + hv; a = self._core_owes(q, t, eq=e1)
            if a is None: return None
            return dict(usd=round(max(hv - self.hv_btc() * mid, 0.), 2) if s == 'harvest' else 0., btc=round(btc, 8), btc_usd=round(btc * mid, 2), before=round(self._held('core'), 8), after=round(a, 8), target=t, px=round(mid, 2))
        except Exception: self.log('stop preview', traceback.format_exc()[-200:]); return None

    def stop_say(self, s):
        """the same in words: the confirm window of the stop button and the harm card show it"""
        p = self.stop_preview(s); x = 'הפקודות שלו מבוטלות, ושום דבר לא נמכר בשוק בגלל העצירה עצמה. '
        if p is None: return x + 'מה שהוא מחזיק והכסף הפנוי שלו עוברים לליבה מיד, והיא סוחרת בהם לפי היעד של V7 (הסכומים לא ידועים כרגע: אין מחיר, יתרה או תוכנית).'
        d = p['after'] - p['before'] - p['btc']; u = abs(d) * p['px']
        return x + f"לליבה עוברים מיד {p['usd']:.2f}$ פנויים ו-{p['btc']:.8f} BTC ({p['btc_usd']:.2f}$). הליבה מחזיקה עכשיו {p['before']:.8f} BTC; לפי היעד שלה עכשיו היא תחזיק אחרי העצירה {p['after']:.8f} BTC" + \
            (f": היא תקנה ביטקוין בכ-{u:.2f}$, כלומר החשיפה לביטקוין עולה." if d * p['px'] >= .01 and u >= .01 else f': היא תמכור ביטקוין בכ-{u:.2f}$.' if u >= .01 else ' (בלי קנייה או מכירה).')

    def sleeve_ctl_view(self):
        C = self.st.get('ctl') or {}
        return dict(stop_say={s: self.stop_say(s) for s in LS_SLEEVES}, mode=self._en('sleeve_ctl'), sl=C.get('sl') or {}, today=C.get('d') or {}, day=C.get('day'), days={k: len(v) for k, v in (C.get('hist') or {}).items()}, transfers=(C.get('transfers') or [])[-5:])

    # ---------- V0.11 stage 2, batch S2E (the owner's request, task 60): every module of real money moves to shadow and back by the owner's click
    def _mod(self, s):
        """the owner's move of one module (st['modules'][s]); {} = where the settings put it"""
        M = self.st.get('modules'); x = M.get(s) if isinstance(M, dict) else None
        return x if isinstance(x, dict) else {}

    def mod_off(self, s):
        """the owner moved this module to shadow (it counts while the account itself is in real money): no new buy of it with real money, its own exits go on.
        Read by the entry gate, by _place and by the core's and the lab's sizing. The switch module_moves does not end a move already made."""
        return self._mod(s).get('state') == 'shadow' and self.st.get('mode') == 'live'

    def module_state(self, s):
        """where a module is now: 'account' (the whole account is not in real money), 'shadow' (the owner moved it), 'real', 'paused' (the harvest: no buys, its
        lots and its cash are its own), 'paper' or 'off'. A read"""
        if self.st.get('mode') != 'live': return 'account'
        if self.mod_off(s): return 'shadow'
        sl = self.cfg.get('sleeves') or {}
        if s in ('core', 'bid'): return 'real' if sl.get(s, True) else 'off'
        if s == 'harvest': m = (self.st.get('harvest') or {}).get('mode') or 'off'; return m if m in ('real', 'paused', 'off') else 'paper'
        if s == 'swing': w = self.swing_state(); return 'real' if w.get('real') else 'paper' if w.get('paper') else 'off'
        return 'real' if sl.get('lab', True) and self.cfg.get('lab_rules') else 'off'

    def module_say(self, s):
        """what moving this module to shadow does now, in numbers: the confirm window of its button shows it. A read"""
        px = float((self.last_quote or {}).get('mid') or 0.); btc = self._held(s) if s in MODULES else 0.; w = f'{btc:.8f} BTC ({btc * px:.2f}$)'
        x = 'מיד: אין יותר קניות של המסלול בכסף אמיתי, והפקודות שלו שמחכות לקנייה מבוטלות. ' + self._twin_say()
        if s == 'core': return x + f'הליבה מוכרת את כל מה שהיא מחזיקה, {w}, בפקודות הרגילות שלה, והכסף נשאר דולרים בחשבון. היעד של V7 ממשיך להיות מחושב ונרשם.'
        if s == 'harvest': return x + f"המנות הפתוחות, {w}, נשארות עם פקודת המכירה שלהן. {self.hv_reserved(booked=True):.2f}$ פנויים נשמרים בצד ולא עוברים לליבה עד שתאשר שחרור (24 שעות)."
        if s == 'lab': return x + f'המסלול מוכר את מה שהוא מחזיק, {w}, בפקודות הרגילות שלו.'
        return x + f'מה שהוא מחזיק, {w}, יוצא ביציאות הרגילות שלו.'

    def _twin_say(self):
        """what goes on after a move, by enforce.twins as it is (S2E fix round: it always said that a twin goes on, also with the twins off)"""
        return 'התאום שלו ממשיך על הנייר. ' if self._en('twins') != 'off' else 'התאומים על הנייר כבויים (enforce.twins), ולכן אין מדידה שלו בצל. '

    def _mod_facts(self, s):
        """S2E second fix round: a module's whole mode and money as its journal line keeps them, so a start on older books ends where the acts ended, whatever the books missed. off: the words of the
        owner's move to shadow. The harvest: its mode, budget, consent, cash and what it paid out, and which ladder it is (when it started, how many lots); the core: its mode and its experiment;
        the swing: its approval; the laboratory: its rules and their share. The range buy has only the move"""
        x = dict(off=(self._mod(s).get('why') or 'העברת לצל') if self._mod(s).get('state') == 'shadow' else None)
        if s == 'core': ex = self.st.get('experiment'); x.update(core_mode=self.st.get('core_mode', 'v7'), exp=copy.deepcopy(ex) if isinstance(ex, dict) else None)
        elif s == 'swing': k = self.st.get('swing_ok') or {}; x.update(ok=bool(k.get('on')), approved_t=k.get('t'))
        elif s == 'lab': x.update(rules=[str(i) for i in self.cfg.get('lab_rules') or []], share=self.cfg.get('lab_trial_share'))
        elif s == 'harvest':
            h = self.st.get('harvest') or {}; R = h.get('real') or {}; x.update(mode=h.get('mode'), max_loss_pct=h.get('max_loss_pct'), depth=h.get('depth'), budget_set=h.get('budget'), consent=bool(h.get('confirmed')), held=h.get('held'), rel=copy.deepcopy(h.get('rel')))
            if R: x.update(budget=round(float(R.get('budget_in') or 0.), 8), cash=round(float(R.get('cash') or 0.), 8), paid=round(float(R.get('paid_out') or 0.), 8), started=R.get('started'), lots=len(R.get('lots') or []))
        return x

    def _mod_line(self, s, op='mod_set', by='owner', **new):
        """S2E second fix round (S2E-R2): the one line in the audit journal of a change of a module's mode or budget, written before the change takes effect: who did it (owner, governance, loop,
        authority, bot, stop), and what the module is after it (_mod_facts with new over it). j says that this build writes every such change"""
        self._ctl_op(op=op, sleeve=s, by=by, j=MOD_J, **dict(self._mod_facts(s), **new))

    def _mod_set(self, s, t, why):
        """the books of a move to shadow, with no order (also replayed from the audit journal at a start)"""
        self.st.setdefault('modules', {})[s] = dict(state='shadow', t=round(float(t)), why=str(why)[:160])
        if s == 'core': self.st['core'].update(pending=True, owner_down=True)
        if s == 'harvest':
            h = self._hv(); h.pop('rel', None); R = h.get('real')
            if R and (h.get('mode') == 'real' or (R.get('lots') and h.get('mode') != 'paused')): h.update(mode='paused', since=self.clock())          # its cash stays its own (hv_value), so the core is not sized on it

    def module_shadow(self, s, why='העברת לצל', answer=False):
        """real money -> shadow, by the owner's click; it lowers risk, so at once: the act goes to the audit journal, then no new buy of the module leaves (the entry
        gate, _place), its resting buys and buy chases are cancelled, and what it holds leaves by its own exits: the core sells to 0 and the lab to 0 in their
        own way, the range buy and the swing keep their target, stop and time, the harvest's lots keep their sells. The harvest's cash is set aside: it goes to the
        core only by hv_move_release (the owner's request, 24 hours). An exchange that does not answer changes nothing here: _mod_step goes on every step.
        S2E fix round: with no connection to the exchange at all the act is recorded the same way, and the answer says that its orders are cancelled at the first step in which the exchange
        answers. answer: the owner's yes to a proposal that lowers risk (harm_answer, demote_answer); the switch of the buttons (module_moves) does not refuse it"""
        if s not in MODULES: return dict(ok=False, error='מסלול לא מוכר')
        if not answer and not self.safe('module_moves', True): return dict(ok=False, error='הכפתורים כבויים (live.safety.module_moves)')
        with self.lock:
            m = self.module_state(s)
            if m == 'shadow': return dict(ok=True, already=True, state=m, note='המסלול כבר בצל')
            if m not in ('real', 'paused'): return dict(ok=False, state=m, error='החשבון כולו לא בכסף אמיתי' if m == 'account' else 'המסלול לא בכסף אמיתי: אין מה להעביר')
            say = self.module_say(s); self._mod_line(s, op='mod_shadow', why=why); self._mod_set(s, self.clock(), why)
            try: self._mod_orders(s)
            except Exception as e_: self.log('live module', s, repr(e_)[:200])
            if (w_ := self._mod_wait_say(s)): say += ' ' + w_
            self._event('mode', f'{SLEEVE_HE.get(s, s)} עבר לצל: {why}. {say}', push=True); self.save()
            try: self._publish(self.last_quote)
            except Exception: self.log('live module', traceback.format_exc()[-200:])
        return dict(ok=True, state='shadow', note=say)

    def _mod_buys(self, s):
        """a module's buys that the books still have open at the exchange"""
        return [r for r in self.st['orders'].values() if r.get('sleeve') == s and r.get('side') == 'buy' and not r.get('external') and not r.get('final')]

    def _mod_wait_say(self, s):
        """S2E fix round: the move is recorded and the exchange did not take the cancels (no connection, or no answer): said in the answer, in the event and in the module's row. '' when nothing waits for it"""
        n = sum(1 for r in self._mod_buys(s) if self.venue is None or r.get('cancel_err') or not r.get('cancel_req'))
        if not n and (self.venue is not None or self._held(s) < 1e-9): return ''
        return (('אין עכשיו חיבור לבורסה. ' if self.venue is None else 'הבורסה לא ענתה לביטול. ') + 'ההעברה כבר נרשמה, וקנייה חדשה של המסלול לא תצא. '
                + (f'{n} פקודות קנייה שלו עוד רשומות בבורסה ויבוטלו' if n else 'היציאות שלו ימשיכו') + ' בצעד הראשון שבו הבורסה עונה.')

    def _mod_orders(self, s, why='המסלול הועבר לצל'):
        """the resting buys and the buy chases of a module in shadow, off the exchange (its sells stay); True when none is left"""
        self._stop_cancel(s, buys=True, why=why)
        return not self._mod_buys(s)

    def _mod_min(self, s, q=None):
        """S2E fix round: what a module in shadow holds against the exchange's minimum now: (the dollars it holds, the minimum in dollars, can it be sold). The order path's own test (Limits.ok) at the
        price of an immediate sale (0.3% through the bid, _exit_px), with none of the rounding rules of a module that trades. None without a price or a connection"""
        q = q or self.last_quote or {}; mid, bid = _f(q.get('mid')), _f(q.get('bid'))
        if not mid or not bid or self.venue is None: return None
        lim = self.venue.limits(); b = self._held(s); return b * mid, lim.min_usd(mid), lim.ok(lim.qty(b), lim.px_sell(bid * .997))

    def _mod_step(self):
        """once a step, before the sleeves: a buy of a module in shadow that is still open is cancelled again (the exchange may not have answered at the click), the
        approved release of the harvest's cash goes on as its lots are sold, and the moment a module holds nothing more is recorded once"""
        if self.st.get('mode') != 'live': return
        if (h_ := self.st.get('harvest') or {}).get('x_buys') and (h_.get('mode') == 'real' or self._mod_orders('harvest', 'הקציר לא קונה: כך נרשם ביומן הביקורת')): h_.pop('x_buys')          # S2E second fix round: a start that brought back its pause or its end from the journal: the buys of the older books
        for s in MODULES:
            if not self.mod_off(s): continue
            x = self._mod(s); o = any(r.get('sleeve') == s and not r.get('external') and not r.get('final') for r in self.st['orders'].values()); ch = any(c.get('sleeve') == s for c in self.st['chases'].values())
            if (o or ch) and not self._mod_orders(s): continue
            z = self._mod_min(s)
            if z is None or o or ch: continue
            # S2E fix round: flat only when it holds nothing (a cent). What is left under the exchange's minimum cannot be sold: said as that, with the numbers. And a core that
            # can be sold and has no sizing waiting is sized again, at most once an hour: a price that rose over the minimum, or a core left as it was by the move of an earlier build
            u, mn, ok_ = z
            if u < .01:
                x.pop('dust', None)
                if not x.get('flat'): x['flat'] = round(self.clock()); self._event('mode', f'{SLEEVE_HE.get(s, s)} בצל: אין לו יותר פקודות או ביטקוין בכסף אמיתי')
                continue
            x.pop('flat', None)
            if not ok_:
                if not x.get('dust'): self._event('mode', f'{SLEEVE_HE.get(s, s)} בצל: נשארו לו {self._held(s):.8f} BTC ({u:.2f}$), ואי אפשר למכור אותם: מתחת למינימום של הבורסה ({mn:.2f}$)')
                x['dust'] = dict(btc=round(self._held(s), 8), usd=round(u, 2), min_usd=round(mn, 2)); continue
            x.pop('dust', None)
            if s == 'core' and not self.st['core'].get('pending') and self.clock() - float(x.get('again') or 0.) >= 3600.: x['again'] = round(self.clock()); self.st['core']['pending'] = True
        self._hv_rel_step()

    def module_real_why(self, s):
        """why a module cannot go back to real money now, or None (asked when the owner asks, and again when the 24 hours passed)"""
        if s not in MODULES: return 'מסלול לא מוכר'
        if not self.safe('module_moves', True): return 'הכפתורים כבויים (live.safety.module_moves)'
        if self.st.get('mode') != 'live': return 'החשבון כולו לא בכסף אמיתי'
        if not self.mod_off(s): return 'המסלול לא הועבר לצל בכפתור הזה'
        sl = self.cfg.get('sleeves') or {}; c = ((self.st.get('ctl') or {}).get('sl') or {}).get(s) or {}
        if s != 'harvest' and not sl.get(s, True): return f'המסלול כבוי בהגדרות (sleeves.{s})'
        if c.get('stopped') or c.get('stopping'): return 'המסלול גם נעצר ב"עצור את המסלול": הפעל אותו מחדש קודם (דף הבקרה)'
        if any(h.get('kind') in HALT_BLOCK for h in self._hard()): return 'המסחר בחשבון עצור: הסר קודם את העצירה'
        return None

    def module_real(self, s, via='governance'):
        """shadow -> real money: it raises risk, so only the engine calls it, after the owner's approval and the 24 hours of governance ('module:<s>:<account>'). The module
        starts trading from its next step by its own rule; the harvest goes through its own request (harvest_real: hv_owner_real), which has a budget."""
        with self.lock:
            e = self.module_real_why(s)
            if e: return dict(ok=False, error=e)
            if s == 'harvest': return dict(ok=False, error='הקציר חוזר לכסף אמיתי בבקשה שלו (harvest_real), עם תקציב')
            self._mod_line(s, op='mod_real', by='governance', via=via, off=None); self.st['modules'].pop(s, None)
            if s == 'core': self.st['core'].update(pending=True); self.st['core'].pop('owner_down', None)
            self._event('mode', f'{SLEEVE_HE.get(s, s)} חזר לכסף אמיתי, באישור שלך', push=True); self.save()
            try: self._publish(self.last_quote)
            except Exception: self.log('live module', traceback.format_exc()[-200:])
        return dict(ok=True, state=self.module_state(s))

    def hv_owner_real(self, **kw):
        """set_harvest(mode='real') as the owner's own approved request: a harvest he had moved to shadow comes back with it (every other caller is refused). A request that fails leaves the
        move as it was."""
        with self.lock:
            x = copy.deepcopy(self._mod('harvest')); w_ = self._hv_back_why(kw.get('budget'))
            if w_: return dict(ok=False, code='hv_cash_held', error=w_)
            if x: self.st['modules'].pop('harvest', None)
            try: r = self.set_harvest(**dict(dict(by='governance'), **kw))
            except BaseException:
                if x: self.st['modules']['harvest'] = x; self._mod_line('harvest', by='governance')
                raise
            if not x: return r
            if not (r or {}).get('ok'): self.st['modules']['harvest'] = x; return r
            self._mod_line('harvest', op='mod_real', by='governance', via='harvest_real'); self.save(); return r

    def _hv_back_why(self, budget):
        """a harvest in shadow comes back with the money it has, or more: a smaller budget would send the rest to the core by an approval that is not the release's"""
        h = self.st.get('harvest') or {}; R = h.get('real')
        if budget is None or not self.mod_off('harvest') or not R or self._hv_new_ladder(h): return None
        try: less = float(budget) < float(R.get('budget_in') or 0.) - .01
        except (TypeError, ValueError): return None                      # not a number: set_harvest answers
        return f"לקציר שמורים {float(R.get('budget_in') or 0.):.2f}$. להחזיר אותו עם פחות: קודם שחרר לליבה את ההפרש (\"שחרר לליבה\" בדף הכללים, אישור נפרד ו-24 שעות)" if less else None

    # -- the harvest's cash after it left real money
    def _hv_keep(self):
        """what holds the harvest's cash out of the core: 'mod' (the owner moved the harvest to shadow), 'on' (enforce.hv_move_cash), 'held' (S2E fix round: the switch left 'on', and this money
        was already set aside while it was on: it stays, until a release the owner approved or the harvest's own return to real money), or None"""
        if self._mod('harvest').get('state') == 'shadow': return 'mod'
        return 'on' if self._en('hv_move_cash') == 'on' else 'held' if (self.st.get('harvest') or {}).get('held') else None

    def _hv_held_mark(self):
        """once a step: the harvest's books say that its money is set aside by enforce.hv_move_cash (_hv_keep: 'held'); taken away when it buys again in real money or has nothing left"""
        h = self.st.get('harvest') or {}; R = h.get('real'); on = self._en('hv_move_cash') == 'on'
        if not (on or h.get('held')): return
        its = R and (h.get('mode') in ('real', 'paused') or R.get('lots')) and (R.get('lots') or float(R.get('cash') or 0.) >= .01)
        if not its or (h.get('mode') == 'real' and not self._hv_lasting(h.get('no_buy_code'))): h.pop('held', None)
        elif on: h.setdefault('held', round(self.clock()))

    def _hv_would(self, usd, how):
        """enforce.hv_move_cash in shadow: the harvest's cash is about to become the core's with no release approved; recorded, nothing else"""
        self._block('hv_move_cash_would', f'(צל) קציר טווח: {usd:.2f}$ עוברים לליבה בלי אישור שחרור; עם enforce.hv_move_cash על on הם היו נשמרים בצד', sleeve='harvest', side='*', want_usd=usd, got_usd=0., key=('hv_move_cash', how, round(self.clock())))

    def _hv_leaving(self):
        """the harvest's free cash that a change of its mode to off or shadow moves out of its own money"""
        h = self.st.get('harvest') or {}
        return self.hv_reserved(booked=True) if h.get('real') and h.get('mode') in ('real', 'paused') else 0.

    def hv_move_release(self, usd=None, via='governance'):
        """the owner's approved release of the harvest's money to the core (the engine calls it 24 hours after his request 'hv_release:<account>'): up to usd dollars, what the harvest
        was worth when he asked. The free cash goes now, by hv_release_cash; what the open lots sell for goes when it comes, until that sum is used. Profit
        beyond it stays the harvest's until he asks again. Never with the harvest in real money."""
        with self.lock:
            h = self._hv(); R = h.get('real'); px = float((self.last_quote or {}).get('mid') or 0.)
            if not R or self.hv_value(px) < .01: return dict(ok=False, error='לקציר אין כסף ששמור בצד')
            if h.get('mode') == 'real': return dict(ok=False, error='הקציר בכסף אמיתי: אין מה לשחרר. את התקציב שלו משנים בדף החשבון')
            if not self._hv_keep() and via != 'authority': return dict(ok=False, error='הכסף של הקציר לא שמור בצד')          # (S2E fix round: an approved proposal of the authority to move a paused harvest's cash)
            cap = round(self.hv_value(px) if usd is None else min(max(float(usd), 0.), self.hv_value(px) * 1.05), 2)
            if cap < .01: return dict(ok=False, error='סכום לא תקין')
            rel = dict(cap=cap, used=0., t=round(self.clock()), via=via); self._mod_line('harvest', op='mod_release', by='authority' if via == 'authority' else 'governance', usd=cap, via=via, rel=rel); h['rel'] = rel
            u = self._hv_rel_step(); self.save()
            try: self._publish(self.last_quote)
            except Exception: self.log('live module', traceback.format_exc()[-200:])
        return dict(ok=True, usd=round(u, 2), cap=cap, left=round(cap - u, 2))

    def _hv_rel_step(self):
        """the approved release, once a step: the free cash, up to what is left of the approved sum. Returns the dollars moved now"""
        h = self.st.get('harvest') or {}; x = h.get('rel'); R = h.get('real')
        if not isinstance(x, dict): return 0.
        if h.get('mode') == 'real' or not R: h.pop('rel', None); return 0.
        room = float(x.get('cap') or 0.) - float(x.get('used') or 0.); free = min(self.hv_reserved(booked=True), room); u = 0.
        if free >= .01:
            n_ = round(float(x.get('used') or 0.) + free, 6); r = self.hv_release_cash(free, save=False, approved=True, by='governance', rel=dict(x, used=n_) if float(x.get('cap') or 0.) - n_ >= .01 else None)
            if r.get('ok'):
                u = free; x['used'] = round(float(x.get('used') or 0.) + free, 6); self._hv_ev('release', f"קציר טווח: {free:.2f}$ הועברו לליבה באישור שלך (מתוך {float(x['cap']):.2f}$ שאישרת)", push=True)
        if not R.get('lots') and float(R.get('cash') or 0.) < .01 and not any(r_.get('sleeve') == 'harvest' and not r_.get('final') for r_ in self.st['orders'].values()): self._mod_line('harvest', by='governance', mode='shadow', rel=None, held=None); h['mode'] = 'shadow'; h.pop('rel', None); h.pop('held', None)
        elif room - u < .01: h.pop('rel', None)
        return u

    def _hv_replay_set(self, d, t, buys=True):
        """S2E fix round: the harvest's money in the loaded books brought to what the journal wrote at an act of the owner (_mod_facts). The same ladder: the budget he gave or released since these
        books were written, and what was paid out, go in and out of its cash (its fills come from the exchange). A ladder these books do not have: made again from the journal's cash. Returns
        what cannot be known with certainty, or None (buys: it is to buy again, so lots that these books do not have are a reason also in the same ladder; one that is paused waits for their fills from
        the exchange). Nothing goes to the core here: the caller holds the harvest in shadow whenever this returns a reason"""
        h = self._hv(); R = h.get('real') or {}; b, c, st_ = _f(d.get('budget')), _f(d.get('cash')), _f(d.get('started')); n = int(d.get('lots') or 0)
        if b is None or c is None or st_ is None: return 'ביומן לא רשומים התקציב והמזומן שלו'
        same = bool(R) and abs(float(R.get('started') or 0.) - st_) < 1.
        if same:
            c_ = float(R.get('cash') or 0.) + (b - float(R.get('budget_in') or 0.)) - (float(d.get('paid') or 0.) - float(R.get('paid_out') or 0.))
            if c_ < -.01: return 'התקציב שביומן לא מתאים לספרים שנטענו'
            R.update(cash=max(c_, 0.), budget_in=b)
            if _f(d.get('paid')): R['paid_out'] = float(d['paid'])
        elif R.get('lots'): return 'בספרים שנטענו יש מנות פתוחות של קציר קודם'
        else:
            h['real'] = dict(HV.Ladder(cash=max(c, 0.), fee=self._hv_fee()).dump(), budget_in=b, started=st_, peak=b); h['mode'] = 'paused'; h.pop('reserve', None)
        h['budget'] = b
        return f'הספרים שנטענו ישנים מהקציר הזה, ו-{n} מנות שהיו פתוחות לא רשומות בהם' if n and not h['real'].get('lots') and (buys or not same) else None

    def _mod_replay(self, s, op, d, t, last=True):
        """a start whose books do not have the last acts on a module (_ctl_boot goes through the journal's lines in order). S2E second fix round (S2E-R2), one rule for the five modules: what lowers or
        stops real money is always done again; what starts or raises it only as the LAST act on the module (last), and only when that line says its mode, its budget and its consent, so the
        end is as living through them, or safer. The replay gives no consent of its own. A last return to real money that an earlier build wrote (no j) proves nothing about what came
        after it: that build did not write a later pause or switch-off"""
        he = SLEEVE_HE.get(s, s)
        if s not in MODULES: return []
        if op in ('mod_shadow', 'mod_release') and not (op == 'mod_release' and d.get('j')):
            h = self._hv() if s == 'harvest' else {}
            if op == 'mod_release':          # an earlier build's line: an approved release goes on
                if h.get('real') and h.get('mode') != 'real' and float(d.get('usd') or 0.) >= .01: h['rel'] = dict(cap=float(d['usd']), used=0., t=round(float(t)), via='replay'); return [f"{he}: שחרור של עד {float(d['usd']):.2f}$ לליבה"]
                return []
            w_ = self._hv_replay_set(d, t) if s == 'harvest' else None
            if last and d.get('j') and s != 'harvest': self._mod_apply(s, d, t)
            self._mod_set(s, t, d.get('why') or 'העברת לצל')
            if w_: self._mod(s)['doubt'] = w_
            if s == 'harvest':
                h['x_buys'] = True
                if last and d.get('j'): h['confirmed'] = bool(d.get('consent')); h.update({k: d[k] for k in ('max_loss_pct', 'depth') if d.get(k) is not None})
            return [f'{he}: בצל'] if last else []
        if s == 'harvest' and d.get('by') == 'stop' and self._ctl(s).get('stopping'): return []          # the stop itself is carried out again, with its hand-over (_stop_finish)
        if not last:
            # not the last act: only what it lowers. (The last one's line has the whole of the module)
            if s == 'harvest' and self._hv().get('mode') == 'real' and d.get('mode') in ('off', 'shadow', 'paused'): self._hv().update(mode='paused', x_buys=True)
            if s == 'swing' and d.get('ok') is False: self.st['swing_ok'] = dict(on=False, t=d.get('approved_t'))
            if s == 'lab': self._mod_apply(s, d, t)
            return []
        if s == 'harvest': return [f'{he}: ' + self._hv_replay_last(op, d, t)]
        if not d.get('j'):
            # an earlier build's return to real money: the approved move back is certain; what that build did not write is not (a swing switched off, an experiment stopped)
            (self.st.get('modules') or {}).pop(s, None); more = ''; ex = self.st.get('experiment') or {}
            if s == 'core': self.st['core'].update(pending=True); self.st['core'].pop('owner_down', None)          # as module_real
            if s == 'core' and ex.get('state') == 'on': ex.update(state='off', stopped='היומן של הגרסה הקודמת לא אומר אם הוא עוד רץ', **({'to': 'v7ns'} if self.safe('exp_end_v7ns', True) else {})); more = '; הניסוי שלה נעצר, כי הגרסה הקודמת לא רשמה אם הוא עוד רץ'
            if s == 'swing' and (self.st.get('swing_ok') or {}).get('on'): self.st['swing_ok'] = dict(on=False, t=None); more = '; האישור שלה כבוי עד שתאשר שוב, כי הגרסה הקודמת לא רשמה אם כיבית אותה'
            return [f'{he}: חזר לכסף אמיתי{more}']
        self._mod_apply(s, d, t)
        if d.get('off'):
            if self._mod(s).get('state') != 'shadow': self._mod_set(s, t, d['off'])
            return [f'{he}: בצל']
        was = (self.st.get('modules') or {}).pop(s, None)
        if s == 'core': self.st['core']['pending'] = True; self.st['core'].pop('owner_down', None)
        ex = self.st.get('experiment') or {}
        return [f'{he}: ' + ('חזר לכסף אמיתי' if was or op == 'mod_real' else self.CORE_MODES.get(self.st.get('core_mode'), '') + (f" ({ex.get('stopped')})" if self.st.get('core_mode') == 'experiment' and ex.get('state') == 'off' else '') if s == 'core'
                             else ('מאושרת' if (self.st.get('swing_ok') or {}).get('on') else 'כבויה לכניסות חדשות') if s == 'swing' else 'כללים בכסף אמיתי: ' + (', '.join(self.cfg.get('lab_rules') or []) or 'אין'))]

    def _mod_apply(self, s, d, t):
        """the settings of a module (not the harvest) as the journal's line has them. The laboratory's rules live in the account's settings, a file of its own that can be newer than the line:
        there the journal only takes away (a rule that is not in the line, a larger share), and cfg_back asks the engine to write it"""
        if s == 'core' and d.get('core_mode') in self.CORE_MODES:
            self.st['core_mode'] = d['core_mode']; self.st['core']['pending'] = True; ex = d.get('exp')
            if isinstance(ex, dict): self.st['experiment'] = copy.deepcopy(ex)
            elif 'exp' in d: self.st.pop('experiment', None)
            if d['core_mode'] == 'experiment' and not isinstance(ex, dict): self.st['core_mode'] = 'v7'
        if s == 'swing' and 'ok' in d: self.st['swing_ok'] = dict(on=bool(d['ok']) and (d.get('consent') is not False or not d['ok']), t=d.get('approved_t'))
        if s == 'lab' and isinstance(d.get('rules'), list):
            now, sh, s1 = [str(i) for i in self.cfg.get('lab_rules') or []], _f(self.cfg.get('lab_trial_share')), _f(d.get('share')); new = [i for i in now if i in set(map(str, d['rules']))]; back = {}
            if new != now: back['lab_rules'] = new
            if s1 is not None and sh is not None and s1 < sh - 1e-12: back['lab_trial_share'] = s1
            if back: self.cfg.update(back); self.cfg_back = dict(getattr(self, 'cfg_back', None) or {}, **back)

    def _hv_replay_last(self, op, d, t):
        """the harvest's last line in the journal, on the loaded books: its money (_hv_replay_set), then its mode. What cannot be known with certainty leaves it paused, with its money set aside (in shadow: only the
        owner's request brings it back), and the module's row says why. Returns what the start's event says"""
        h = self._hv(); m = d.get('mode'); real = m == 'real'; w = None; has = d.get('started') is not None
        if real and not d.get('j'): w = 'את היומן כתבה גרסה קודמת, שלא רשמה השהיה או כיבוי שבאו אחרי החזרה לכסף אמיתי'
        elif m not in ('off', 'shadow', 'paused', 'real') or (real and float(d.get('budget') or 0.) < .01): w = 'ביומן לא רשומים המצב והתקציב שאישרת'
        elif real and not d.get('consent'): w = 'ביומן לא רשום האישור שלך לכסף אמיתי'
        if has or (real and w is None):
            if d.get('sold') and (R := h.get('real') or {}).get('lots') and abs(float(R.get('started') or 0.) - float(d.get('started') or 0.)) < 1.: self._hv_close_at(R, float(d['sold']))          # an emergency sale: its lots were sold with everything
            w1 = self._hv_replay_set(d, t, buys=real); w = w or w1          # (its money as the line has it, also when its mode is not taken from it: it stays the harvest's)
        if w is None and m in ('off', 'shadow') and (h.get('real') or {}).get('lots'): m = 'paused'          # as set_harvest: open lots keep their sells
        if m != 'real' or w: h['x_buys'] = True
        self.st['core']['pending'] = True
        if w:
            self._mod_set('harvest', t, 'חזרה לכסף אמיתי שלא שוחזרה' if real or m is None else 'מצב הקציר לא שוחזר'); self._mod('harvest')['doubt'] = w
            if h.get('real') and m not in ('off', 'shadow'): h['mode'] = 'paused'          # (its cash is its own: hv_value)
            return f'נשאר בצל, לא קונה, והכסף שלו שמור בצד, כי אי אפשר לשחזר בוודאות את המצב האחרון שלו ({w})'
        if d.get('off'):
            if self._mod('harvest').get('state') != 'shadow': self._mod_set('harvest', t, d['off'])
        else: (self.st.get('modules') or {}).pop('harvest', None)
        if real and h.get('mode') != 'real': h['stop_buys'] = None
        if h.get('mode') != m: h.update(mode=m, since=self.clock())
        h['confirmed'] = bool(d.get('consent')); h.update({k: d[k] for k in ('max_loss_pct', 'depth') if d.get(k) is not None})
        if d.get('budget_set') is not None: h['budget'] = d['budget_set']
        for k in ('rel', 'held'):
            if d.get(k): h[k] = copy.deepcopy(d[k])
            else: h.pop(k, None)
        x = f" (תקציב {float(d['budget']):.2f}$)" if d.get('budget') else ''
        return ('בצל' + x if d.get('off') else f'כסף אמיתי{x}, כפי שאישרת' if m == 'real' else ('מושהה' + x if m == 'paused' else 'כבוי' if m == 'off' else 'צל, על הנייר'))

    def auto_pause(self, by, why):
        """the loop's and the authority's own pause of a harvest in real money (they lower risk without asking, V0.10). O24(a): a demotion is the owner's decision. enforce.demote_by_owner:
        'off' = as before; 'shadow' (the default) = as before, and recorded beside the proposals; 'on' = not done: a proposal that waits for the owner's click. The hard
        safety stops (the loss cap, the halts, the kill switch) are not here and never wait."""
        m = self._en('demote_by_owner')
        if m == 'off': return self.set_harvest('paused', by=by)
        with self.lock:
            P = self.st.setdefault('demote_props', {}); o = P.get('harvest') or {}
            if m == 'on':
                if o.get('state') not in ('waiting', 'rejected') or (o.get('state') == 'rejected' and self.clock() - float(o.get('answered') or 0.) > 28 * 86400.):
                    P['harvest'] = dict(id=f'd{int(self.clock())}', by=str(by), why=str(why)[:400], t=round(self.clock()), state='waiting', module='harvest')
                    self._event('warn', f'קציר טווח: {"הסמכות" if by == "authority" else "הלולאה"} מציעה להשהות אותו ({str(why)[:200]}). שום דבר לא משתנה בלי התשובה שלך (דף הכללים, הצעות)', push=True); self.save()
                self._block('demote_wait', 'קציר טווח: ההשהיה האוטומטית לא בוצעה, היא ממתינה כהצעה לתשובה שלך', sleeve='harvest', side='*'); return dict(ok=False, code='demote_wait', error='ההשהיה ממתינה כהצעה לאישור שלך (דף הכללים)')
            r = self.set_harvest('paused', by=by)
            if r.get('ok'): P['harvest'] = dict(id=f'd{int(self.clock())}', by=str(by), why=str(why)[:400], t=round(self.clock()), state='done', module='harvest'); self._block('demote_auto', 'קציר טווח: הושהה אוטומטית; עם enforce.demote_by_owner על on זו הייתה הצעה שממתינה לך', sleeve='harvest', side='*')
            return r

    def auto_raise(self, by, why, step=1, **kw):
        """the loop ladder's own raise of the harvest (its level 2, which the owner turned on with a click). O24(a): a promotion is the owner's decision too. enforce.raise_by_owner:
        'off' = as before; 'shadow' = made, and recorded; 'on' (the default: it only withholds a raise) = not made: a proposal that waits for his click, and then the 24 hours"""
        m = self._en('raise_by_owner')
        if m != 'on':
            r = self.set_harvest(**dict(kw, by=by))
            if m == 'shadow' and r.get('ok'): self._block('raise_auto', 'קציר טווח: הסולם העלה אותו לבד; עם enforce.raise_by_owner על on זו הייתה הצעה שממתינה לך', sleeve='harvest', side='*')
            return r
        with self.lock:
            P = self.st.setdefault('demote_props', {}); o = P.get('harvest_up') or {}
            if o.get('state') not in ('waiting', 'rejected') or (o.get('state') == 'rejected' and self.clock() - float(o.get('answered') or 0.) > 28 * 86400.):
                P['harvest_up'] = dict(id=f'u{int(self.clock())}', by=str(by), why=str(why)[:400], t=round(self.clock()), state='waiting', module='harvest', step=int(step), kw={k: v for k, v in kw.items() if k in ('mode', 'budget')})
                self._event('mode', f'קציר טווח: הסולם מציע להעלות אותו ({str(why)[:200]}). שום דבר לא משתנה בלי האישור שלך (דף הכללים, הצעות)', push=True); self.save()
            self._block('raise_wait', 'קציר טווח: ההעלאה של הסולם לא בוצעה, היא ממתינה כהצעה לתשובה שלך', sleeve='harvest', side='*')
        return dict(ok=False, code='raise_wait', error='ההעלאה ממתינה כהצעה לאישור שלך (דף הכללים)')

    def raise_answer(self, accept, confirm=None):
        """the owner's answer to a waiting raise; accept only from the engine, after the 24 hours (the kind 'raise:<account>')"""
        with self.lock:
            p = (self.st.get('demote_props') or {}).get('harvest_up') or {}
            if p.get('state') != 'waiting': return dict(ok=False, error='אין הצעה פתוחה כזו')
            kw = dict(p.get('kw') or {}); r = dict(ok=True) if not accept else self.hv_owner_real(**dict(kw, confirm=confirm)) if kw.get('mode') == 'real' else self.set_harvest(budget=kw.get('budget'), confirm=confirm, by='governance')
            if r.get('ok'): p.update(state='accepted' if accept else 'rejected', answered=round(self.clock())); self.save()
            return dict(r, accepted=bool(accept), step=p.get('step'), budget=kw.get('budget'))

    def demote_answer(self, accept):
        """the owner's answer to a waiting pause of the harvest (auto_pause, 'on'): accept = the harvest moves to shadow now (module_shadow: its cash is set aside)"""
        with self.lock:
            p = (self.st.get('demote_props') or {}).get('harvest') or {}
            if p.get('state') != 'waiting': return dict(ok=False, error='אין הצעה פתוחה כזו')
            r = self.module_shadow('harvest', why='הצעת השהיה שאישרת', answer=True) if accept else dict(ok=True)
            if r.get('ok'): p.update(state='accepted' if accept else 'rejected', answered=round(self.clock())); self.save()
            return dict(r, accepted=bool(accept))

    def modules_view(self):
        """the modules for the page: where each is, what it holds, what the move does, and why it cannot go back now. A read"""
        px = float((self.last_quote or {}).get('mid') or 0.); h = self.st.get('harvest') or {}; out = []
        for s in MODULES:
            m = self.module_state(s); x = self._mod(s); btc = self._held(s)
            out.append(dict(module=s, he=SLEEVE_HE.get(s, s), state=m, since=x.get('t'), why=x.get('why'), flat=x.get('flat'), doubt=(f"{x['doubt']}. לכן {SLEEVE_HE.get(s, s)} לא קונה והכסף שלו שמור בצד. אם הוא צריך לקנות, הפעל אותו מחדש כאן: \"החזר לכסף אמיתי\" (24 שעות).") if x.get('doubt') else None, dust=x.get('dust') if m == 'shadow' else None, waits=(self._mod_wait_say(s) or None) if m == 'shadow' else None, btc=round(btc, 8), usd=round(btc * px, 2), can_shadow=m in ('real', 'paused') and bool(self.safe('module_moves', True)),
                            can_real=m == 'shadow' and self.module_real_why(s) is None, real_why=self.module_real_why(s) if m == 'shadow' else None, say=self.module_say(s) if m in ('real', 'paused') else None))
        rel = h.get('rel') if isinstance(h.get('rel'), dict) else None
        return dict(rows=out, moves=bool(self.safe('module_moves', True)), hold=dict(keep=self._hv_keep(), mode=self._en('hv_move_cash'), cash=round(self._hv_leaving(), 2) if self._hv_keep() else 0., value=round(self.hv_value(px), 2) if self._hv_keep() and h.get('mode') != 'real' else 0., rel=rel),
                    demote=dict(mode=self._en('demote_by_owner'), up=self._en('raise_by_owner'), props={k: v for k, v in (self.st.get('demote_props') or {}).items()}))

    # ---------- V0.11 stage 2, batch S2C (T5): the harm monitors of every deviation from V7ns (monitors.HarmE): a record and a proposal, nothing else
    def _harm_day(self, stream, y, day):
        import monitors as MO
        pr = lambda k: __import__('policy').param('harm.' + k, self.cfg)
        H = self.st.setdefault('harm', dict(s={}, cards={}, pages=[], demoted={})); E = MO.HarmE(H.setdefault('s', {}).setdefault(stream, {}), c=pr('c'), alpha=pr('alpha'), n_min=pr('n_min'))
        if E.update(y, day): self._harm_card(stream, E.st['alarm'], day)

    def _harm_card(self, stream, a, day):
        """the proposal of an alarm. act: what "accept" does (stop the sleeve, demote the route, end the experiment), None when the deviation is not a route
        that can be demoted (the owner's own conservative mode; a difference no route names): then the text says what it is, and nothing is offered"""
        import envelope as EV, monitors as MO
        pr = lambda k: __import__('policy').param('harm.' + k, self.cfg); H = self.st.setdefault('harm', dict(s={}, cards={}, pages=[], demoted={}))
        route = stream.split(':', 1)[1] if stream.startswith('core:') else {'harvest': 'harvest_real', 'swing': 'swing', 'lab': 'lab_rule'}.get(stream, stream)
        act = 'stop' if stream in LS_SLEEVES else 'experiment' if route == 'experiment' else 'route' if (EV.ROUTES.get(route) or {}).get('where') == 'core' else None
        he = SLEEVE_HE.get(stream, stream) if ':' not in stream else 'הסטייה של הליבה מ-V7 (' + {'v8_scale': 'מצב הליבה השמרני', 'other': 'בלי מסלול מוכר'}.get(route, (EV.ROUTES.get(route) or {}).get('he') or route) + ')'
        end_ = {'experiment': 'מוצע לסיים את הניסוי; שום דבר לא ישתנה בלי התשובה שלך.', None: 'זו הגדרה שלך, ולכן אין כאן מה להוריד: כדי לחזור ל-V7ns בחר V7 בדף החשבון האמיתי, מצב הליבה.' if route == 'v8_scale' else 'ההפרש לא שייך למסלול שאפשר להוריד (למשל בין היעד לביצוע); הוא נרשם לבדיקה.'}.get(act, 'מוצע להוריד אותו ולחזור ל-V7ns; שום דבר לא ישתנה בלי התשובה שלך.')
        tx = f"{he}: מזיק מול V7ns. ב-{a['n']} ימים פעילים הפסיד בממוצע {float(a['mean']) * 1e4:.1f} נ״ב ליום מהחשבון (e = {a['e']:.0f}, הסף {1 / float(pr('alpha')):.0f}). {end_}"
        H.setdefault('cards', {})[stream] = dict(id=f"h{int(self.clock())}", stream=stream, route=route, act=act, he=he, day=day, t=round(self.clock()), state='waiting', text=tx, **{k: a[k] for k in ('n', 'e', 'mean')})
        self._event('warn', tx, push=MO.page_budget(H.setdefault('pages', []), self.clock(), pr('pages_year')))
        self._block('harm_would', tx, sleeve=stream if ':' not in stream else 'core', side='buy', key=('harm', stream), extra=dict(route=route, n=a['n'], e=a['e']))

    def harm_answer(self, stream, accept, to=None):
        """the owner's answer to a harm proposal. Accept: a sleeve is stopped (stop_sleeve: its orders cancelled, what it holds to the core); a route of the core
        is demoted: the envelope refuses it until a new approval (the engine reads st['harm']['demoted']); an experiment ends. Dismiss: the count
        starts again. Both lower risk or leave it: at once. A proposal with nothing to demote can only be dismissed (its text says what to do).
        to='shadow' (V0.11 stage 2, S2E: the list of proposals): the module moves to shadow (module_shadow) instead of being stopped, so the harvest's cash is set aside and not the core's"""
        import monitors as MO
        with self.lock:
            H = self.st.get('harm') or {}; c = (H.get('cards') or {}).get(stream)
            if not c or c.get('state') != 'waiting': return dict(ok=False, error='אין הצעה פתוחה כזו')
            r = dict(ok=True)
            if accept and c.get('act', '') is None: return dict(ok=False, error='אין כאן מה להוריד: ' + str(c.get('he')))
            if accept:
                if to == 'shadow' and stream in MODULES: r = self.module_shadow(stream, why='הורד לפי הצעת שומר הנזק, באישור שלך', answer=True)
                elif stream in LS_SLEEVES: r = self.stop_sleeve(stream, why='הורד לפי הצעת שומר הנזק, באישור שלך')
                else:
                    if c.get('route') == 'experiment': self.stop_experiment('הורד לפי הצעת שומר הנזק, באישור שלך')
                    H.setdefault('demoted', {})[c['route']] = dict(t=round(self.clock()), id=c['id'], stream=stream); self._ctl_op(op='demote', route=c['route'], id=c['id'], stream=stream)
                if not r.get('ok'): return r
            c.update(state='accepted' if accept else 'dismissed', answered=round(self.clock())); MO.HarmE(H['s'].setdefault(stream, {})).answer()
            self._event('mode', f"{c['he']}: " + ('ההורדה אושרה' if accept else 'ההצעה נדחתה; הספירה מתחילה מחדש'), push=False); self.save()
        return dict(r, accepted=bool(accept))

    def harm_view(self):
        H = self.st.get('harm') or {}
        return dict(mode=self._en('harm'), streams={k: {q: v.get(q) for q in ('n', 'logm', 'alarm')} for k, v in (H.get('s') or {}).items()}, cards=[dict(c, **({'say': self.stop_say(c.get('stream'))} if c.get('act') == 'stop' and c.get('state') == 'waiting' else {})) for c in list((H.get('cards') or {}).values())[-10:]], demoted=H.get('demoted') or {}, pages=len(H.get('pages') or []))

    # ---------- V0.11 stage 2, batch S2C (M9): what the gate's check 15 reads of the plan's envelope
    def _env_ctx(self, order):
        e = (self.plan or {}).get('envelope'); s = order.get('sleeve')
        if not isinstance(e, dict): return None
        out = dict(mode=e.get('mode'), why=e.get('why'))
        if s == 'core' and self.st.get('core_mode') == 'experiment' and self._exp_src()[0] != 'v7ns': out['route'] = (e.get('sleeves') or {}).get('experiment') or dict(ok=False, why='no_approval')
        elif s == 'core':
            c = self.st['core']; out.update(target=c.get('target'), env_t=c.get('env_t'), noap=any(w in ('no_approval', 'expired', 'revoked') for _, w in e.get('codes') or []))
        elif s in ('harvest', 'swing', 'lab'): out['route'] = (e.get('sleeves') or {}).get(s) or dict(ok=False, why='no_approval')
        return out

    # ---------- V0.11 stage 2, batch S2A (M2 of the rule-enforcement design): the one sender and the pre-trade gate
    def _send(self, order, verdict=None, venue=None, raw=None):
        """V0.11 stage 2 (S2A, M2): the one sender. Every spot order of the bot reaches a venue here and nowhere else (tests/test_v011_s2a.py proves it
        with an AST scan of app/*.py; the margin account's positions, margin.py on the legacy margin API with its own switches, do not pass here,
        and tests/test_v011_s2a_fix.py pins their call sites): the strategy orders and the emergency sale of _place (which asked the gate: verdict, or 'off'), and the
        test orders (the Trade-permission test, the order-type probe and the execution check), which ask the gate here as sleeve 'test'. raw: the
        probe's and the check's exact request (RealVenue.place_raw, their own formatted amount and price, the raw answer back). With the gate
        'on' an order it denies is answered as refused and nothing is sent; with 'shadow' and 'off' exactly what was asked is sent."""
        v_ = self.venue if venue is None else venue
        if verdict is None: verdict = self._gate(order)
        if isinstance(verdict, dict) and verdict.get('enforce') and not verdict.get('allow'):
            why_ = f"gate:{verdict.get('code_enf') or verdict.get('code')}"
            if raw is not None: return {'status': 'REJECTED', 'rejectReason': why_}
            return dict(cid=order.get('cid'), status='rejected', reject=why_, filled=0., qty=order.get('qty'))
        if raw is not None: return v_.place_raw(order['cid'], raw.get('side', order['side']), order['otype'], raw['amount_base'], raw['price'], order.get('tif'), order.get('extra'))
        return v_.place(order['cid'], order['side'], order['otype'], order['qty'], order.get('price'), order.get('tif'), order.get('expire_ms'), extra=order.get('extra'))

    def _gate(self, order):
        """M2: the gate's verdict for one order (pretrade.check on _gate_ctx), recorded (_gate_record); None when enforce.gate is off. The
        verdict carries enforce (a denial), enforce_cut (an exit cut to its bound) and enforce_cancel (the oldest risk-adding order cancelled
        before an exit at the open-order cap) only when the check that decided it is 'on' (the gate, its own sub-switch and, for a mechanism with a
        key of its own, that key). Never raises: with the gate and gate.safety 'on' an error here denies a risk-adding order; any other order goes."""
        try: m_ = self._en('gate')
        except Exception: m_ = 'off'
        if m_ == 'off': return None
        subs = {}
        try:
            import pretrade as PT
            subs = {k: PT.sub_mode(m_, self._en('gate.' + k)) for k in PT.CHECKS}          # before the context: an error in building it answers to gate.safety's own mode
            ctx = self._gate_ctx(order)
            for k, v in subs.items():
                if v == 'off': ctx['na'].setdefault(k, 'switched_off')
            g = PT.check(order, ctx)
            # V0.11 S2B second fix round: the switches that decide a reason are those of the check that raised it (Reason.check, Reason.prov): the
            # weakest of the gate, that check's sub-switch and its mechanism's own key. Until this round they were looked up by the reason's
            # code, and G_SAFETY_INPUT, which every check raises for its own missing input, always answered to gate.safety: a check in shadow held
            # real orders with gate.safety on, and an 'on' check without its input let them go with gate.safety in shadow
            eff_ = {}
            def on_(r):
                k_ = (r.check, r.prov)
                if k_ not in eff_: eff_[k_] = PT.effective(self._en, *k_)[0]
                return eff_[k_] == 'on'
            # V0.11 S2A fix round: a denial is enforced by the reasons whose own check is on, and it is recorded under the first of THOSE; a
            # reason of a check that is only in shadow stays that check's would-deny (the per-check shadow counts are the evidence for
            # moving each sub-switch on, so an enforced denial must never be booked under a check that only watched).
            # V0.11 S2B fix round: the waits are decided the same way (pretrade.enforced). Until then a would-deny of a mechanism in shadow (a
            # stale reference, a velocity hold, a headroom) replaced the settle wait an 'on' check asked for, and the order went out at once
            g['verdict_enf'], r_ = PT.enforced(g, on_); g['r_enf'] = r_
            g['code_enf'], g['why_enf'] = r_ if r_ is not None else (None, None)
            g['enforce'] = g['verdict_enf'] is not None
            g['enforce_cut'] = bool(g.get('exit') and g.get('qty') is not None and subs.get('side_size') == 'on')
            g['enforce_cancel'] = bool(g.get('cancel_first') and subs.get('venue') == 'on')
            g['mode'] = m_; g['px'] = ctx.get('px'); g['E'] = ((ctx.get('explained') or {}).get(order.get('sleeve')) or {})
            try:
                if g.get('risk_adding') and g['E']: g['p_risk'] = PT.p_risk(order.get('sleeve'), ctx, hi=False)          # a field of the record: it decides nothing
            except Exception: pass
        except Exception as e:
            ra_ = order.get('side') == 'buy'
            # V0.11 S2B third fix round: this branch answers to gate.safety's own configured mode, and when even that cannot be read to its shipped default, never
            # to the gate's: with the pretrade module broken every buy was held although gate.safety was off or in shadow
            try: sm_ = self._en('gate.safety')
            except Exception: sm_ = 'shadow'
            g = dict(allow=not ra_, verdict='deny' if ra_ else 'allow', code='G_SAFETY_INPUT' if ra_ else None, why=f'שגיאה בשער ({type(e).__name__})', codes=[('G_SAFETY_INPUT', type(e).__name__)] if ra_ else [], waits=[],
                     na=[], kind='error', risk_adding=ra_, exit=False, qty=None, cancel_first=None, notes=[], mode=m_, enforce=bool(ra_ and m_ == 'on' and sm_ == 'on'), enforce_cut=False, enforce_cancel=False)
            g['code_enf'] = 'G_SAFETY_INPUT' if g['enforce'] else None; g['why_enf'] = g['why'] if g['enforce'] else None
        try: self._gate_record(order, g)
        except Exception: self.log('live gate record', traceback.format_exc()[-300:])
        return g

    def _gate_ctx(self, order):
        """M2: the gate's context for one order, built from the books (st), the last balance and quote, the plan, the live price, the limits and
        the registry. Any error here is ctx_error, which denies a risk-adding order (check 3: fail closed)."""
        import pretrade as PT, policy as PL
        now = float(self.clock()); c = dict(now=now, na=None)
        try:
            sl = order.get('sleeve'); side = order.get('side'); v = self.venue; q = self.last_quote or {}
            c['na'] = PT.na_checks({k: self._en(k) for k in PT.PROVIDER.values() if k in PL.ENFORCE}, set(PL.ENFORCE), {k: bool(self.safe(k, True)) for k in PT.STAGE0.values()})
            mid = _f(q.get('mid')); px = _f(order.get('price')) or mid; c['px'] = px
            lim = v.limits() if v is not None else Limits(self.st.get('limits'))
            c['lim'] = dict(base_min=lim.base_min, quote_min=lim.quote_min, lot=lim.lot); c['lot1'] = PT.min_qty(px, c['lim']) if px else PT.LOT
            fees = self.st.get('fees') or [.0025, .0025]; c['fee'] = float(fees[-1])
            c['settle_s'] = PL.param('gate.settle_s', self.cfg); c['points_exec'] = PL.param('gate.points_exec', self.cfg); c['points_reserve'] = PL.param('gate.points_reserve', self.cfg)
            c['clock_deny_s'] = PL.param('gate.clock_deny_s', self.cfg); c['clock_alert_s'] = PL.param('gate.clock_alert_s', self.cfg); c['min_buffer'] = float(self.safe('min_buffer', 1.1))
            pl = self.plan if isinstance(self.plan, dict) else None
            c['plan_age_s'] = (now - float(self.plan_at)) if (pl is not None and self.plan_at is not None) else None
            c['plan_max_age_s'] = float(self.safe('plan_max_age_s', 900.) or 0)
            pa = (pl or {}).get('parts')
            if isinstance(pa, dict): c['parts_bad'] = {k: str(x) for k, x in pa.items() if k not in ('as_of', 'stale_s') and not isinstance(x, (int, float)) and str(x) not in ('ok', 'off', 'shadow')}
            else: c['parts_bad'] = {k: 'missing' for k in ('dq', 'risk', 'state')}
            c['alloc_enforced'] = bool(((pl or {}).get('alloc') or {}).get('enforce')) if isinstance((pl or {}).get('alloc'), dict) else False
            G = self.st.get('gate') or {}; ft = G.get('ft') or {}
            # V0.11 S2A fix round: a buy S0-10 declared lost and still holds (lost_hold_h: its outcome is unknown, it may yet show up filled) is
            # in flight for the projections, not final: P_risk counts it for as long as the sleeve's own sizing leaves it out (_lost_held)
            c['orders'] = [dict(cid=k, sleeve=r.get('sleeve'), side=r.get('side'), qty=r.get('qty'), filled=r.get('filled'), final=bool(r.get('final')) and not self._lost_wait(r), status=r.get('status'),
                                placed=r.get('placed'), lost=bool(self._lost_wait(r)),
                                stop=bool(r.get('stop')), external=bool(r.get('external')), final_t=ft.get(k), cancel_req=bool(r.get('cancel_req'))) for k, r in self.st['orders'].items() if isinstance(r, dict)]
            c['books'] = dict(core=float(self.st['core'].get('btc') or 0.), bid=float(self.st['bid'].get('lot') or 0.), swing=float(self.st['swing'].get('lot') or 0.),
                              lab=float(self.st['lab'].get('lot') or 0.), harvest=self.hv_btc() + self.hv_pending_btc(), manual=float((self.st.get('manual') or {}).get('lot') or 0.))
            E = {}
            cc = self.st['core']
            if self.st.get('core_mode') != 'experiment':
                if cc.get('target') is None: E['core'] = dict(buy=None, sell=None, decision=None)
                elif mid:
                    eq = self.eq_used(q)
                    w_ = float(cc['target']) * self.core_scale() * self.dial() * float(eq or 0.) / mid
                    ch_ = self.st['chases'].get(order.get('chase') or '') if order.get('chase') else None
                    wd_ = _f((ch_ or {}).get('want'))
                    E['core'] = dict(buy=max(w_, wd_) if wd_ is not None else w_, sell=min(w_, wd_) if wd_ is not None else w_, decision=cc.get('day'))
                    # V0.11 S2A fix round: what cancel-on-cut credits the core's resting buys: the decision-time target of every live buy chase of
                    # the CURRENT decision beside the target at this price (the size check credits each order the same way). A decision cuts
                    # a target; the price rising under an order that was sized right does not
                    E['core']['cut'] = max([w_] + [x_ for x_ in (_f(z_.get('want')) for z_ in self.st['chases'].values() if z_.get('sleeve') == 'core' and z_.get('side') == 'buy' and z_.get('dec') == cc.get('day')) if x_ is not None])
            c['explained'] = E
            sv_ = self.cfg.get('sleeves') or {}
            c['enabled'] = dict(core=bool(sv_.get('core', True)), bid=bool(sv_.get('bid', True)), swing=bool(sv_.get('swing', True)), lab=bool(sv_.get('lab', True)),
                                harvest=(self.st.get('harvest') or {}).get('mode') == 'real')
            b_ = self.last_bal or {}
            if side == 'buy': c['free_usd'] = self.free_usd(exclude=order.get('chase') or ('harvest' if sl == 'harvest' else None)) if b_ else None
            if order.get('free_usd') is not None: c['free_usd'] = _f(order.get('free_usd'))        # a test order: the free dollars its own balance read showed
            if b_:
                fb_ = float((b_.get('BTC') or {}).get('total', 0.)) - float((b_.get('BTC') or {}).get('hold', 0.))
                ext_ = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in self.st['orders'].values() if r.get('external') and not r.get('final') and r.get('side') == 'sell')
                mu_ = max(float((self.st.get('manual') or {}).get('lot') or 0.) - ext_, 0.)
                c['free_btc'] = fb_; c['bot_free_btc'] = max(fb_ - mu_, 0.)
            c['open_n'] = sum(1 for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('final') and r.get('status') != 'rejected')
            real_ = isinstance(v, RealVenue) and not isinstance(v, SimVenue)
            if real_:
                try: c['points_used'] = float(v.api.prv_bucket.last_minute())
                except Exception: c['points_used'] = None
                c['clock_off_s'] = float(getattr(v.api, 'offset', 0.) or 0.) if getattr(v.api, 'synced_at', None) else 'unknown'
            else: c['na'].setdefault('clock', 'paper_venue')
            rk_ = (pl or {}).get('risk') if pl is not None else None
            risk_on = bool(self.safe('risk_gate', True)) and not (isinstance(pa, dict) and pa.get('risk') == 'off')
            if not risk_on: c['na'].setdefault('exposure', 'provider_off:risk')
            elif self._cap_miss():
                # V0.11 S2B third fix round: an owner's cap is set (the settings say so) and there is no decision with its amount for this money, or one from two
                # bars ago: check 9 and the headroom fail closed under their own switches (the cap was not compared at all then)
                c['cap_missing'] = self._cap_miss()
            elif isinstance(rk_, dict) and rk_.get('max_buy_usd') is not None:
                # V0.11 S2B fix round (M6, "in-line: deny if P_risk + order > H"): the room is the cap less the BTC the risk decision knew; what is in
                # flight against it is every open buy, also one older than that decision, and the BTC bought since it
                c['cap_room_usd'] = rk_.get('max_buy_usd'); C_ = self._owner_cap(mid) if mid else None
                c['cap_inflight_usd'] = sum(self._rest_btc(r) * float(r.get('price') or mid or 0.) for r in self._open_buys()) + (C_['since'] * mid if C_ else 0.)
                if C_ and self.safe('cap_all_sleeves', True):
                    # V0.11 S2B third fix round: the numbers of the sizing's own function, so the two never disagree: a buy that S0-10 holds as lost can still fill
                    # (once), and the BTC held now is compared with the cap itself
                    b9_, o9_ = self._cap_base(C_, mid); c['cap_inflight_usd'] = float(C_['room']) - b9_ + o9_
            inp = dict(plan=dict(fn=lambda: (pl, self.plan_at), max_age_s=(c['plan_max_age_s'] or 1e18), key=None, kind='dict'),
                       balance=dict(fn=lambda: (dict(usd=(b_.get('USD') or {}).get('total')) if b_ else None, self._bal_t), max_age_s=300., key='usd', kind='num'))
            if risk_on: inp['risk'] = dict(fn=lambda: (rk_, _f((rk_ or {}).get('t')) if isinstance(rk_, dict) and rk_.get('t') is not None else self.plan_at), max_age_s=(c['plan_max_age_s'] or 1e18), key='block_entries', kind='bool')
            pxa_ = float(self.safe('px_max_age_s', 0) or 0); pxl_ = getattr(self, 'px_live', None)
            if pxa_ > 0: inp['band_ref'] = dict(fn=lambda: (dict(ref=pxl_[0]), pxl_[1]) if pxl_ else None, max_age_s=pxa_, key='ref', kind='num')
            c['inputs'] = inp
            ts_ = self.st.get('tstate') or {}
            if ts_.get('state'): c['state'] = dict(state=ts_.get('state'), why=ts_.get('why'), enforced=False)
        except Exception as e:
            # V0.11 S2B third fix round: the error belongs to gate.safety alone (check 3) and may hold risk-adding orders only; it is recorded once a day per
            # line, whatever the order was. A failure before the n/a checks were known leaves every mechanism of its own provider n/a for this
            # order: whether it is switched on was not read
            ln_ = next((f_.lineno for f_ in traceback.extract_tb(e.__traceback__) if f_.name == '_gate_ctx'), None)
            c['ctx_error'] = f'שורה {ln_}: {type(e).__name__}: {str(e)[:60]}'; c['ctx_line'] = ln_
            if c['na'] is None or not isinstance(c['na'], dict): c['na'] = {k: 'ctx_error' for k in PT.PROVIDER}
            try: self._block('gate_ctx', f"בניית ההקשר של השער נכשלה ({c['ctx_error']}): קנייה מוחזקת רק כש-gate.safety אוכפת; יציאות ממשיכות", key=('gate_ctx', ln_, type(e).__name__), every=86400., extra=dict(line=ln_, error=f'{type(e).__name__}: {str(e)[:200]}'))
            except Exception: pass
        # V0.11 stage 2 (S2B): the contexts of checks 11 (the collar), 12 (the flow brake) and 9's headroom, each on its own (an error in one is that
        # mechanism's missing input: a provider-gated G_SAFETY_INPUT for a risk-adding order, never an error of the whole context)
        na_ = c.get('na') or {}
        if 'dup_intent' not in na_:                          # V0.11 stage 2 (S2C, M8 rule 1): check 10
            try: c['intent'] = self._intent_ctx(order)
            except Exception: c['intent'] = None
        if 'envelope' not in na_:                            # V0.11 stage 2 (S2C, M9): check 15
            try: c['env'] = self._env_ctx(order)
            except Exception: c['env'] = None
        if 'collar' not in na_:
            try: c['collar'] = self._collar_ctx()
            except Exception as e: c['collar'] = dict(ok=False, why=f'שגיאה ({type(e).__name__})')
        if 'flow' not in na_:
            try: c['flow'] = self._flow_ctx(order)
            except Exception: c['flow'] = None
        if 'headroom' not in na_:
            try:
                h_ = self._headroom_ctx(order)
                if h_ is not None: c['headroom'] = h_
            except Exception: pass
        return c

    def _gate_record(self, order, g):
        """M2: what the gate found, recorded: a denial it enforced (an event and its code), a would-deny in shadow (code + '_would': a record
        that changes nothing, priced in the gap ledger like any gate, with the order's cost against V7ns), a would-wait, the notes (an exit cut
        to its bound, the trading state's record, the clock's warning), and the counters the control page shows. Exits are never denied."""
        G = self.st.setdefault('gate', {}); G['mode'] = g.get('mode'); G['n'] = int(G.get('n') or 0) + 1
        q_ = _f(order.get('qty')) or 0.; px_ = _f(g.get('px')) or _f((self.last_quote or {}).get('mid')) or 0.; usd_ = round(q_ * px_, 2)
        sl = order.get('sleeve'); side = order.get('side')
        if sl in ('test', 'drill'):            # the test orders each leave a gate record, allowed or not (M2 test 10)
            T_ = G.setdefault('tests', []); T_.append(dict(t=round(self.clock()), side=side, usd=usd_, kind=g.get('kind'), allow=bool(g.get('allow')), code=g.get('code'))); del T_[:-20]
        import pretrade as PT
        core_ = sl == 'core'
        E = g.get('E') or {}
        gap_ = None
        if core_ and side == 'buy' and _f(E.get('buy')) is not None and g.get('p_risk') is not None: gap_ = round((float(E['buy']) - float(g['p_risk'])) * px_, 2)
        x_ = dict(gate=g.get('mode'), kind=g.get('kind'), codes=[c for c, _ in (g.get('codes') or [])][:6], vs_v7ns=('away' if core_ else 'toward') if side == 'buy' else None,
                  dev_usd=usd_ if core_ else 0., v7_gap_usd=gap_)
        if not g.get('allow'):
            # the first reason found is the record in shadow ("the first denial wins"); an enforced answer is recorded under the first reason
            # whose own check is on (r_enf). V0.11 S2B second fix round: beside it, every other check that found something in this order (each of the 16,
            # and the headroom, the part of check 9 with a key of its own) keeps its first reason as its own would-record: the shadow counts are
            # the evidence for moving each switch on, so no finding hides another's (the first fix round did it for the mechanisms only: the gate's
            # own checks shared one owner, and only the first of them was counted). The order itself is one record, under the reason that
            # decided it (sent: whether the order went out; denied_by / beside: the record that decided)
            enf1_ = bool(g.get('enforce')) and g.get('code_enf') is not None
            vd_ = (g.get('verdict_enf') if enf1_ else None) or g.get('verdict')
            r0_ = (g.get('r_enf') if enf1_ else None) or next(iter(g.get('codes') or []), None)
            code_ = str((g['code_enf'] if enf1_ else g.get('code')) or 'G_SAFETY_INPUT'); why1_ = str((g.get('why_enf') if enf1_ else g.get('why')) or ''); why_ = PT.HE.get(code_, code_) + ': ' + why1_
            main_ = PT.who(r0_); K_ = G.setdefault('checks', {}); seen_ = {main_}; x_['check'] = main_

            def cnt_(w_, kind_): c_ = K_.setdefault(w_, {}); c_[kind_] = int(c_.get(kind_) or 0) + 1

            def key_(c_, w_, sfx='_would'):
                """one episode in the ledger per code and sleeve; a code that another check borrows (a missing input, a settle wait) is that check's own episode"""
                return None if w_ == PT.CODE_CHECK.get(c_) or c_ == 'G_HEADROOM' else (c_ + sfx, sl, w_)

            cnt_(main_, ('deny' if vd_ != 'wait' else 'hold') if g.get('enforce') else ('would' if vd_ != 'wait' else 'would_wait'))
            rs_ = ([(r_, 'would') for r_ in g.get('codes') or []] if g.get('verdict') != 'wait' else []) + [(r_, 'wait') for r_ in g.get('waits') or []]
            for r_, ck_ in rs_:
                m1_ = PT.who(r_)
                if m1_ in seen_: continue
                seen_.add(m1_); c_, w_ = r_; cnt_(m1_, 'would' if ck_ == 'would' else 'would_wait')
                k1_ = c_ + '_would' if ck_ == 'wait' else c_; G.setdefault(ck_, {})[k1_] = int((G.get(ck_) or {}).get(k1_) or 0) + 1
                self._block(c_ + '_would', PT.HE.get(c_, c_) + ': ' + str(w_ or ''), sleeve=sl, side=side, want_usd=usd_, got_usd=0., key=key_(c_, m1_),
                            extra=dict(x_, check=m1_, sent=not enf1_, **{'denied_by' if enf1_ else 'beside': code_}))
            if vd_ == 'wait':
                k_ = code_ if g.get('enforce') else code_ + '_would'; G.setdefault('wait', {})[k_] = int((G.get('wait') or {}).get(k_) or 0) + 1
                self._block(k_, why_, sleeve=sl, side=side, want_usd=usd_, got_usd=0., key=key_(code_, main_, k_[len(code_):]), extra=dict(x_, sent=not g.get('enforce')))
            elif g.get('enforce'):
                G.setdefault('deny', {})[code_] = int((G.get('deny') or {}).get(code_) or 0) + 1
                self._event('skip', f'שער לפני פקודה: {SLEEVE_HE.get(sl, sl)}: {why_}', code=code_, ctx=dict(sleeve=sl, side=side, want_usd=usd_, got_usd=0., extra=x_))
            else:
                G.setdefault('would', {})[code_] = int((G.get('would') or {}).get(code_) or 0) + 1
                # want_usd: what the gate would have kept back (priced by the gap ledger as kind 'would'); the order itself went out whole (sent)
                self._block(code_ + '_would', why_, sleeve=sl, side=side, want_usd=usd_, got_usd=0., key=key_(code_, main_), extra=dict(x_, sent=True))
            L_ = G.setdefault('last', []); L_.append(dict(t=round(self.clock()), sleeve=sl, side=side, code=code_, check=main_, usd=usd_, enforced=bool(g.get('enforce')), wait=vd_ == 'wait', why=why1_[:120]))
            del L_[:-20]
        for r_ in g.get('notes') or ():
            code_, why_ = r_
            if code_ == 'gate_ctx': continue                          # recorded where the context failed (_gate_ctx), once
            if code_ == 'gate_na': self._block('gate_na', str(why_), sleeve=sl, side=side, key=('gate_na', 'side_size', sl), every=86400.); continue
            k_ = code_ if (code_ == 'G_SIZE' and g.get('enforce_cut')) or (code_ == 'G_OPEN_CAP' and g.get('enforce_cancel')) else code_ + '_would'
            G.setdefault('notes', {})[k_] = int((G.get('notes') or {}).get(k_) or 0) + 1
            # what the note would have kept back: the cut part of an exit, the whole buy a state would hold; nothing for a warning (0 = not priced)
            if code_ == 'G_SIZE' and g.get('qty') is not None: kb_ = max(q_ - float(g['qty']), 0.) * px_
            elif code_ in ('G_HALTED', 'G_REDUCING') and side == 'buy': kb_ = usd_
            else: kb_ = 0.
            self._block(k_, (PT.HE.get(code_) or PT.HE_NOTE.get(code_, code_)) + ': ' + str(why_), sleeve=sl, side=side, want_usd=round(kb_, 2), got_usd=0., extra=dict(x_, check=PT.who(r_), cut=g.get('qty'), cancel_first=g.get('cancel_first'), order_usd=usd_))

    def _gate_cancel_first(self, cid):
        """M2 check 13 ('on' only): an exit at the open-order cap cancels the oldest resting risk-adding order first (the cancel reserve)"""
        r_ = self.st['orders'].get(cid)
        if r_ and not r_.get('final'): self._cancel(r_, why='שער: יציאה ב-20 פקודות פעילות')

    def _gate_step(self):
        """M2, once a step after the sync: the time each order was first seen final (the settle window of the in-flight projection), the n/a
        checks (one record a day each, counted for the control page), cancel-on-cut (D8.2: resting buys of a sleeve above its explained
        quantity + 1 lot; 'on' cancels them, 'shadow' records it) and the stop-sell invariant (resting stop-sells above the exchange's free BTC).
        Nothing here places an order; in 'shadow' nothing here cancels one either."""
        m_ = self._en('gate')
        if m_ == 'off': return
        import pretrade as PT
        G = self.st.setdefault('gate', {}); ft = G.setdefault('ft', {}); now = float(self.clock())
        st_ = float(__import__('policy').param('gate.settle_s', self.cfg))
        for k, r in self.st['orders'].items():
            if isinstance(r, dict) and r.get('final') and k not in ft and now - float(r.get('placed') or now) < 86400: ft[k] = round(now, 1)
        for k in [k for k, t in ft.items() if now - float(t or 0) > max(4 * st_, 300.)]: ft.pop(k, None)
        ctx = self._gate_ctx(dict(sleeve='core', side='sell', qty=0.))
        subs = {k: PT.sub_mode(m_, self._en('gate.' + k)) for k in PT.CHECKS}
        na_ = dict(ctx.get('na') or {}); na_.update({k: 'switched_off' for k, v in subs.items() if v == 'off'})
        N = G.setdefault('na', {})
        for k, why in sorted(na_.items()):
            N[k] = int(N.get(k) or 0) + 1
            self._block('gate_na', f'{k}: {why}', key=('gate_na', k), every=86400., extra=dict(check=k, why=why))
        if 'inflight' in na_: return
        ctx['orders'] = [o for o in ctx.get('orders') or () if not o.get('cancel_req')]
        for sl in sorted((ctx.get('explained') or {}).keys()):
            cl = PT.cut_list(sl, ctx)
            if not cl: continue
            on_ = subs.get('inflight') == 'on'
            for cid in cl:
                r_ = self.st['orders'].get(cid) or {}
                if on_: self._cancel(r_, why='שער: היעד ירד מתחת למה שבדרך')
                self._block('G_CUT' if on_ else 'G_CUT_would', PT.HE['G_CUT'] + f': {SLEEVE_HE.get(sl, sl)} {cid}', sleeve=sl, side='buy', want_usd=None, key=('G_CUT', cid), extra=dict(cid=cid))
        sb = PT.stop_breach(ctx)
        if sb:
            on_ = subs.get('inflight') == 'on'
            if on_: self._cancel(self.st['orders'].get(sb) or {}, why='שער: עצירות מכירה מעבר לביטקוין הפנוי')
            self._block('G_STOP_INV' if on_ else 'G_STOP_INV_would', 'עצירות מכירה מעבר לביטקוין הפנוי בבורסה', sleeve='*', side='sell', key=('G_STOP_INV', sb), extra=dict(cid=sb))

    def _eff(self, check, prov=None):
        """V0.11 S2B second fix round: the effective mode of a check, for the pages: the weakest of its whole chain of switches (pretrade.effective), and the
        switches that hold it there. The page showed a mechanism's own key alone, so with the gate in shadow it said 'enforces' and nothing did."""
        import pretrade as PT
        m_, by_ = PT.effective(self._en, check, prov); return dict(mode=m_, by=['enforce.' + k_ for k_ in by_])

    def gate_view(self):
        """M2: what the control page shows of the gate (its mode, counts by code and by check, each check's effective mode with the switch that holds it
        back, the n/a checks, the last records)"""
        import pretrade as PT
        G = self.st.get('gate') or {}
        return dict(eff={k: self._eff(k, PT.PROVIDER.get(k)) for k in PT.CHECKS}, checks=G.get('checks') or {}, mode=self._en('gate'), n=G.get('n') or 0, would=G.get('would') or {}, deny=G.get('deny') or {}, wait=G.get('wait') or {}, notes=G.get('notes') or {}, na=G.get('na') or {}, last=list(G.get('last') or [])[-10:])

    # ---------- V0.11 stage 2, batch S2A (M3): the trading states, a record only (enforce.states 'shadow'; integrity_mode 'stage0')
    def _rb(self):
        """D9.2's restart budget (tradestate.RestartBudget) on its own state: kept in memory under its own small lock (the hang check runs from the
        engine's supervisor and must never wait for the account's lock, which a hung step holds), loaded from st['tstate']['rb'] at the first use
        after a start, and copied back into the books by every step (_states_step) and by restart_note when the account's lock is free"""
        import tradestate as TS, policy as PL
        if getattr(self, '_rb_state', None) is None:
            self._rb_state = copy.deepcopy((self.st.get('tstate') or {}).get('rb') or {})
            # V0.11 S2A fix round: a process start is no failure and no hang. The hang clocks start now (the last completed step of the process
            # before says nothing about this one: read as it was, every start counted as a hang and four quick restarts escalated), and
            # only this account's supervised loop is kept (a name nothing reports steps for could only ever look hung)
            TS.RestartBudget(state=self._rb_state).started(self.clock(), loops=RB_LOOPS)
        return TS.RestartBudget(PL.param('states.restart_n', self.cfg), PL.param('states.restart_window_s', self.cfg), hang_s=max(90., 3 * float(self.cfg.get('poll_sec') or 10)), state=self._rb_state)

    def _rbl(self): return self.__dict__.setdefault('_rb_lock', threading.Lock())

    def _rb_persist(self, wait=None):
        """the restart budget's state into the books (the account's lock: held by the caller, or taken here when free within `wait` seconds)"""
        if wait is not None and not self.lock.acquire(timeout=wait): return False
        try:
            with self._rbl(): self.st.setdefault('tstate', {})['rb'] = copy.deepcopy(self._rb_state or {})
            return True
        finally:
            if wait is not None: self.lock.release()

    def restart_note(self, loop, why='restart'):
        """a supervised loop of this account failed or was restarted (the step's exception, the engine's thread supervisor, a hang): counted
        against the restart budget; the failure past it is a data-integrity REDUCING (recorded while the states are a record)"""
        if self._en('states') == 'off': return None
        try:
            # V0.11 S2A fix round: the account has one supervised loop, its own run(): a step that raised, a hang and a restart of its thread
            # by the engine's supervisor are failures of that one loop (counted apart, under a name of its own, a thread restart had no
            # completed step to follow it: the hang check escalated four minutes later with the executor healthy)
            loop = str(loop) if str(loop) in RB_LOOPS else RB_LOOPS[0]
            with self._rbl(): a_ = self._rb().failed(str(loop), self.clock(), why)
            if a_ == 'escalate': self._block('restart_budget_would', f'תקציב ההפעלות מחדש נגמר ({loop}: {why}): היה עובר להקטנה בלבד, יציאות ממשיכות', key=('restart_budget_would', str(loop)), extra=dict(loop=str(loop), why=str(why)[:80]))
            self._rb_persist(wait=.5)
            return a_
        except Exception: self.log('live restart budget', traceback.format_exc()[-300:]); return None

    def states_watch(self, now=None):
        """the hang check of the restart budget, run outside the account's own loop (the engine's supervisor calls it every 30 s); it never waits
        for the account's lock"""
        if self._en('states') == 'off' or getattr(self, 'stop', False): return []
        try:
            t_ = float(self.clock() if now is None else now)
            with self._rbl():
                rb_ = self._rb(); w0_ = getattr(self, '_rbw_t', None); self._rbw_t = t_
                if w0_ is not None and t_ - float(w0_) > rb_.hang_s:
                    # V0.11 S2A fix round: the watcher itself did not run for longer than a hang takes (it runs every 30 s): the whole process
                    # stood still (the computer slept, the interpreter stalled). That is not this loop's hang: the clocks start again
                    rb_.started(t_); return []
                out = rb_.watch(t_)
            for loop_, a_ in out:
                if a_ == 'escalate': self._block('restart_budget_would', f'תקציב ההפעלות מחדש נגמר ({loop_}: תקוע): היה עובר להקטנה בלבד, יציאות ממשיכות', key=('restart_budget_would', str(loop_)), extra=dict(loop=str(loop_), why='hang'))
            return out
        except Exception: return []

    def _states_step(self):
        """M3 (enforce.states, default 'shadow'): the state the policy would assign, a record only. The causes stage 0's books name now (its
        halts and pauses, the kill switch's block), the persisted guard state's causes (M7) and the restart budget go through
        tradestate.record_step, which applies the policy's own time rules: a data-integrity cause that is gone stays held for T_clear and
        then resumes by itself, at most N_resume times in a rolling day (the next one waits for the owner: resume_cap_would); a money-rule
        or halt cause that stage 0 ended by itself stays held until the owner's ticket (resume_owner_would): the record's own button on the
        control page (states_ticket), or the page's resume, which gives it too. Every change is a would_transition record (code state_would,
        and the audit journal with the step's events).
        Nothing here decides an order: the stage-0 paths decide every order as before, in every halt_mode."""
        if self._en('states') == 'off': return
        import tradestate as TS, policy as PL
        now = float(self.clock()); R_ = self.st.setdefault('tstate', {})
        R_.setdefault('state', TS.ACTIVE); R_.setdefault('since', round(now)); R_.setdefault('resumes', []); R_.setdefault('hist', [])
        cs = TS.stage0_causes(self.st, self._pauses(), self._entry_fresh)
        if self.clock() < float(getattr(self, '_exit_until', 0) or 0): cs.add('exit')
        if getattr(self, '_halt_now', None): cs.add('manual')
        G_ = self.st.get('guard_state') or {}
        for k_, c_ in (G_.get('causes') or {}).items():
            cs.add(k_ if k_ in TS.CAUSES else ('demand_integrity' if (c_ or {}).get('kind') == 'integrity' else 'demand_money'))
        with self._rbl(): esc_ = self._rb().escalated()
        if esc_: cs.add('restart_budget')
        self._rb_persist()
        # guard causes the owner himself lifted since the record last looked (M7 lists them in 'cleared', by 'user')
        seen_ = float(R_.get('seen_t') or 0.); oc_ = set()
        for x_ in (G_.get('cleared') or []):
            if isinstance(x_, dict) and x_.get('by') == 'user' and float(x_.get('t') or 0.) >= seen_: oc_ |= {x_.get('name')} if x_.get('name') in TS.CAUSES else {'demand_integrity', 'demand_money'}
        prev = R_.get('state') or TS.ACTIVE; prev_why = list(R_.get('why_c') or []); wait0 = bool(R_.get('wait'))
        nr_ = PL.param('states.n_resume', self.cfg); tc_ = PL.param('states.t_clear_s', self.cfg)
        evs = TS.record_step(R_, cs, now, nr_, tc_, owner_resume=bool(R_.pop('owner_resume', None)), owner_cleared=oc_)
        R_['seen_t'] = round(now, 3)
        st_ = R_['state']; why_ = list(R_.get('why_c') or []); wt_ = R_.get('wait') if isinstance(R_.get('wait'), dict) else None
        ex_ = dict(prev=prev, state=st_, causes=sorted(cs), why_c=sorted(why_), integrity_mode=self._en('integrity_mode'), enforced=False, events=[[e_, list(c_)] for e_, c_, _ in evs][:12],
                   wait=(wt_ or {}).get('why'))
        for e_, c_, x_ in evs:
            if e_ == 'auto_resume': ex_['resume'] = 'auto'
            elif e_ == 'owner_resume': ex_['resume'] = 'owner'
            elif e_ == 'needs_owner' and x_.get('why') == 'resume_cap':
                ex_['resume'] = 'needs_owner'
                self._block('resume_cap_would', f'תקרת החידושים האוטומטיים ({nr_} ב-24 שעות): החידוש הזה היה ממתין לך. זה רישום בלבד, שום דבר לא עצור בגללו; הכפתור "אשר את הרישום" בדף השליטה מנקה רק אותו', key=('resume_cap_would',), extra=ex_)
            elif e_ == 'needs_owner':
                self._block('resume_owner_would', f"סיבה של כלל כסף ({', '.join(c_)}) הסתיימה בשלב 0 בלי אישור שלך: מצבי המסחר היו נשארים בהקטנה בלבד עד שתאשר. זה רישום בלבד, שום דבר לא עצור בגללו; הכפתור \"אשר את הרישום\" בדף השליטה מנקה רק אותו", key=('resume_owner_would', ','.join(c_)), extra=ex_)
        if st_ != prev or sorted(why_) != prev_why:
            if st_ != prev or why_:
                self._block('state_would', f'מצב מסחר (רישום בלבד): {TS.HE_STATE.get(prev, prev)} → {TS.HE_STATE.get(st_, st_)}' + (f" ({', '.join(why_)})" if why_ else ''), key=('state_would', st_, ','.join(sorted(why_))), every=86400., extra=ex_)
            R_.update(since=round(now))
            R_['hist'] = (list(R_.get('hist') or []) + [dict(t=round(now), state=st_, causes=sorted(why_))])[-30:]
        if evs:
            try: self._audit('state', dict(ev='would_transition', prev=prev, state=st_, causes=sorted(why_), events=ex_['events'], wait=ex_['wait']))
            except Exception: pass
        R_['why'] = (', '.join(why_) or None) if not wt_ else (', '.join(why_) + ' · הרישום ממתין לאישור שלך')
        R_['causes'] = sorted(cs); R_['enforced'] = False; R_['integrity_mode'] = self._en('integrity_mode')
        R_['resumes_left'] = max(int(nr_) - len([x for x in R_.get('resumes') or [] if now - float(x) < 86400]), 0)
        if wt_ and not wait0: R_['waits'] = int(R_.get('waits') or 0) + 1

    def _states_owner_resume(self):
        """the owner's consent ticket for the record: given by the record's own button (states_ticket) and by the page's resume (LiveBot.resume).
        The next step releases what waited for him, and it ends an escalation of the restart budget. A record only."""
        self.st.setdefault('tstate', {})['owner_resume'] = round(float(self.clock()), 3)
        with self._rbl(): self._rb().owner_clear(self.clock())
        self._rb_persist()

    def states_ticket(self):
        """V0.11 stage 2 (S2A second fix round): the record's own ticket: the owner saw what the trading states would hold for him and releases it.
        It clears the record only: no halt, no entry block of another copy of the bot, no pause, no override, no pending mode and no order is
        touched (the page's resume lifts those; the first fix round sent the owner to that button for this record, and in warn mode it asks
        nothing). It needs no keys, so the record of a paper account can be cleared too. The answer names a real stage-0 block that is on."""
        if self._en('states') == 'off': return dict(ok=False, error='מצבי המסחר כבויים (enforce.states): אין רישום לאשר')
        with self.lock:
            R_ = self.st.get('tstate') or {}; w_ = R_.get('wait') if isinstance(R_.get('wait'), dict) else None
            with self._rbl(): esc_ = self._rb().escalated()
            cz_ = sorted(set((w_ or {}).get('causes') or []) | ({'restart_budget'} if esc_ else set())); bl_ = self._stage0_block()
            note_ = '' if bl_ is None else ' שים לב: המסחר עצמו חסום עכשיו, והאישור הזה לא נוגע בזה: ' + bl_['why'] + '.'
            if not cz_: return dict(ok=True, cleared=[], block=bl_, note='הרישום לא חיכה לאישור, ולכן לא השתנה דבר.' + note_)
            self._states_owner_resume(); self._states_step(); self.save()
        return dict(ok=True, cleared=cz_, state=(self.st.get('tstate') or {}).get('state'), block=bl_, note='הרישום של מצבי המסחר נוקה. שום עצירה או חסימה של המסחר לא הוסרה.' + note_)

    def _stage0_block(self):
        """the real block of stage 0 that holds new orders of the core now, for the page's words (a read, nothing is recorded): the halt that stops
        everything, or the first reason new buys are blocked (_entry_gate); None when nothing does. resume: the page's resume lifts it."""
        h_ = next(iter(self._hard()), None) or next((h for h in self.st.get('halts') or [] if self._entry_fresh(h)), None)
        if h_ is not None:
            k_ = h_.get('kind'); eo_ = bool(h_.get('entry_only') or k_ in HALT_ENTRY)
            return dict(code=k_, entry_only=eo_, resume=True, why=('קניות חדשות חסומות: ' if eo_ else 'המסחר עצור: ') + str(h_.get('reason') or WARN_HE.get(k_, k_))[:160])
        g_ = self._entry_gate('core', quiet=True)
        return None if g_ is None else dict(code=str(g_[0]), entry_only=True, resume=False, why='קניות חדשות חסומות: ' + str(g_[1])[:160])

    def states_view(self):
        import tradestate as TS
        R_ = self.st.get('tstate') or {}; wt_ = R_.get('wait') if isinstance(R_.get('wait'), dict) else None
        return dict(mode=self._en('states'), integrity_mode=self._en('integrity_mode'), state=R_.get('state') or TS.ACTIVE, he=TS.HE_STATE.get(R_.get('state') or TS.ACTIVE), causes=R_.get('why_c') or [],
                    since=R_.get('since'), resumes_left=R_.get('resumes_left'), restart_budget=((getattr(self, '_rb_state', None) or R_.get('rb') or {}) or {}).get('escalated'), enforced=False, hist=list(R_.get('hist') or [])[-8:],
                    wait=None if not wt_ else dict(since=wt_.get('since'), why=wt_.get('why'), causes=list(wt_.get('causes') or [])), waits=int(R_.get('waits') or 0),
                    held=sorted((R_.get('held') or {}).keys()) if isinstance(R_.get('held'), dict) else [], block=self._stage0_block() if wt_ else None)

    # ---------- V0.11 stage 2, batch S2A (M10): the temporal monitors, the exits-never-blocked watchdog, the level-triggered reconcile (D9.3)
    def _core_want(self, q, tgt=None):
        """the core's target in BTC at this quote (V7's fraction x the core's scale x the dial x the equity it is applied to / the mid)"""
        t_ = self.st['core'].get('target') if tgt is None else tgt
        if t_ is None or not (q or {}).get('mid'): return None
        return float(t_) * self.core_scale() * self.dial() * float(self.eq_used(q) or 0.) / float(q['mid'])

    def _scale_kept(self):
        """the core's scale while the plan has none (the conservative core's comes with the plan): the one of its last sizing"""
        if self.mod_off('core'): return 0.
        if ((self.plan or {}).get('twin') or {}).get('cons_scale') is not None: return self.core_scale()
        x_ = _f((((self.st['core'].get('sized') or {}).get('in') or {}) if isinstance(self.st['core'].get('sized'), dict) else {}).get('scale'))
        return self.core_scale() if x_ is None else min(max(x_, 0.), 1.)

    def _core_owes(self, q, tgt, eq=None, kept=False):
        """what _core would size the core to now, in BTC (a read: V7's target, or the experiment's own rule, with the loss stop's cap); None when it
        cannot be known (no balance yet, an experiment that waits for a plan). eq: with this equity instead of the account's now (stop_preview)"""
        eq = self.eq_used(q) if eq is None else eq; mid = _f((q or {}).get('mid'))
        if not eq or not mid: return None
        if self.st.get('core_mode') == 'experiment':
            w_ = self._ls_exp_btc(eq, q); return None if w_ is None else float(self._ls_exp_cap(w_, eq, q))
        if tgt is None: return None
        cap_ = self._ls_core_cap(float(tgt))
        return (float(tgt) if cap_ is None else float(cap_)) * (self._scale_kept() if kept else self.core_scale()) * self.dial() * float(eq) / mid

    def _core_answer(self, q, want):
        """V0.11 S2A third fix round: what _core would answer now to this target in BTC, by its own rules (a read; it changes nothing): (answer, the order's
        BTC), the answers of _core_sized: on_target, band, no_flip, small, nothing_to_sell, wait (a lost buy may still fill), buy, sell. The
        watchdog asks it when it compares the core with the plan's target itself: without it a gap the core leaves alone (no-flip, the band) was
        told as an exit that did not go out, and one it rounds up to a minimum sell (dollars set aside for the harvest) was not seen.
        tests/test_v011_third.py compares it with the answers the core gave on random states."""
        c = self.st['core']; btc = float(c.get('btc') or 0.); mid = float(q['mid']); lim = self.venue.limits(); delta = float(want) - btc
        if delta > 1e-12 and self.safe('lost_hold', True) and (lh_ := self._lost_held('core')) > 1e-12:
            if (delta - lh_) * mid < lim.min_usd(mid): return 'wait', 0.
            delta -= lh_
        v6_ = self.safe('core_v006', True); mn = lim.min_usd(mid) * (float(self.safe('min_buffer', 1.1)) if v6_ else 1.); gap = delta * mid
        mo_ = self._mod_min('core', q) if delta < 0 and self.mod_off('core') else None          # V0.11 stage 2 (S2E fix round): as _core
        if mo_: mn = 0. if mo_[2] else max(mo_[1], mo_[0] * 1.001)
        short_ = self.hv_reserve_short() if (delta < 0 and gap < -.01 and self.safe('hv_reserve_band', True)) else 0.
        if v6_:
            if abs(gap) < .01 and self.safe('core_retry', True): return 'on_target', 0.
            if abs(gap) < max(float(self.safe('core_band', .02)) * float(self.eq_used(q) or 0.), float(self.safe('core_band_min_usd', 10.))) and short_ <= .01 and not mo_: return 'band', 0.
        if delta < 0 and btc * mid < mn: return 'nothing_to_sell', 0.
        sd_ = 'buy' if delta > 0 else 'sell'
        if abs(gap) >= mn:
            qty = abs(delta) if delta > 0 else min(-delta, btc)
            if delta < 0 and v6_ and 0 < (btc - qty) * mid < 1.5 * mn: qty = btc
            return sd_, qty
        if abs(gap) >= .5 * mn or short_ > .01:
            ls_ = c.get('last_trade') or {}
            if short_ <= .01 and self.safe('no_min_flip', True) and ls_.get('side') and ls_['side'] != sd_ and self.clock() - float(ls_.get('t') or 0) < 3 * 86400: return 'no_flip', 0.
            x_ = lim.qty(mn * 1.02 / mid); return sd_, x_ if delta > 0 else min(x_, btc)
        return ('on_target' if abs(gap) < .01 and self.safe('core_retry', True) else 'small'), 0.

    def _core_sized(self, q, want, ans, qty=0.):
        """V0.11 stage 2 (S2A second fix round, M10): the core's own record of the target it last sized itself to, kept in its books (st['core']
        ['sized'], replaced at every sizing): t; day and tgt, the decision it served; mode; px and btc, the mid and the BTC held at that moment;
        want, the target in BTC; ans, its answer ('buy', 'buy_cut' = less than it asked, 'sell'; no trade: 'on_target', 'band', 'no_flip', 'small',
        'nothing_to_sell'; no order: 'wait' = the buy waits for a block or a lost order, 'blocked', 'cut_small'); to, the BTC its order leaves
        it with (None without an order); usd, the order's dollars; why, what made it size again: 'decision', 'mode', 'dial', 'cap', 'scale', 'harvest' (the
        harvest's money: its budget, a release, a reserve), 'flow' (a deposit or a withdrawal), else 'again' (its hourly look, a retry, a resolved order); more than
        one is possible. The exit watchdog and the reconcile compare the core with it, and it is the one record of what the core's own
        sizing did inside a day. A record: it decides nothing and never raises; not kept while both enforce.post_trade and
        enforce.flow_brake are off."""
        try:
            c = self.st['core']
            if self._en('post_trade') == 'off' and self._en('flow_brake') == 'off': c.pop('sized', None); return
            h_ = self.st.get('harvest') or {}; mode_ = self.st.get('core_mode') or 'v7'; btc = float(c.get('btc') or 0.); mid = float(q['mid'])
            in_ = dict(mode=[mode_, self.st.get('mode')], dial=self.dial(), cap=float(self.cfg.get('max_equity_usd') or 0), scale=self.core_scale(),
                       harvest=[h_.get('mode'), h_.get('budget'), round(float(self.hv_reserve() or 0.), 2), (h_.get('released') or {}).get('t')], flow=[len(self.st.get('flows') or []), ((self.st.get('flows') or [{}])[-1] or {}).get('t')])
            was = c.get('sized') if isinstance(c.get('sized'), dict) else {}; w0 = was.get('in') or {}
            why = (['decision'] if (was.get('day'), was.get('tgt')) != (c.get('day'), c.get('target')) else []) + [k_ for k_ in ('mode', 'dial', 'cap', 'scale', 'harvest', 'flow') if was and in_[k_] != w0.get(k_)]
            sg_ = {'buy': 1, 'buy_cut': 1, 'sell': -1}.get(ans)
            c['sized'] = dict(t=round(float(self.clock()), 3), day=c.get('day'), tgt=c.get('target'), mode=mode_, px=round(mid, 2), btc=round(btc, 8), want=round(float(want), 8), ans=ans,
                              to=None if sg_ is None else round(btc + sg_ * float(qty), 8), usd=round(float(qty) * mid, 2), why=why or ['again'], **{'in': in_})
        except Exception: self.log('live core record', traceback.format_exc()[-300:])

    def _monitors_step(self, q):
        """M10 (enforce.post_trade, default 'shadow': alerts and records only). Never places, changes or cancels an order."""
        if self._en('post_trade') == 'off' or not q or not q.get('mid'): return
        import monitors as MO, policy as PL
        M = self.st.setdefault('mon', {}); now = float(self.clock()); mid = float(q['mid'])
        lim = self.venue.limits(); lot = lim.min_usd(mid) / mid
        try:                                         # every risk-adding order reaches a final state in time
            told = set(M.get('term_told') or [])
            for cid, age in MO.terminal_late(self.st['orders'], now, PL.param('monitors.terminal_h', self.cfg), told):
                told.add(cid); self._block('mon_terminal', f'קנייה {cid} לא הגיעה למצב סופי אחרי {age:g} שעות', sleeve=(self.st['orders'].get(cid) or {}).get('sleeve') or '*', side='buy', key=('mon_terminal', cid), extra=dict(cid=cid, age_h=age))
            M['term_told'] = sorted(told)[-200:]
        except Exception: self.log('live monitors terminal', traceback.format_exc()[-300:])
        stop_ = [h for h in self.st['halts'] if h.get('kind') == 'manual']
        try:                                         # no bot buy after the owner's stop until a resume
            st_t = min(float(h.get('t') or now) for h in stop_) if stop_ else None
            told = set(M.get('bah_told') or [])
            for cid in MO.buys_after_stop(self.st['orders'], st_t):
                if cid in told: continue
                told.add(cid); self._block('mon_buy_after_halt', f'קנייה {cid} נשלחה אחרי העצירה שלך ולפני חידוש', sleeve=(self.st['orders'].get(cid) or {}).get('sleeve') or '*', side='buy', key=('mon_buy_after_halt', cid), extra=dict(cid=cid))
            M['bah_told'] = sorted(told)[-100:]
        except Exception: self.log('live monitors stop', traceback.format_exc()[-300:])
        try:
            # V0.11 S2A fix round: an exit attempt is an order, told by its id. The core's sells this monitor has not seen before are the new
            # attempts (at the first look: the ones still open). The first build compared each order's 'placed' with this step's clock read
            # for equality: true only under a test's frozen clock; with the running bot's clock no attempt was ever seen, and every
            # partial exit resting at the exchange paged "no first attempt was sent"
            O_ = {c_: r for c_, r in self.st['orders'].items() if isinstance(r, dict) and r.get('sleeve') == 'core' and r.get('side') == 'sell'}
            seen_ = M.get('exit_seen'); ss_ = set(seen_) if isinstance(seen_, list) else None
            new_ids = [c_ for c_ in O_ if (c_ not in ss_ if ss_ is not None else not O_[c_].get('final'))]
            M['exit_seen'] = sorted(O_)
            tw = (self.plan or {}).get('twin') or {}; D = M.setdefault('dec', {}); co_ = self.st['core']; S_ = co_.get('sized')
            day_, tg_ = tw.get('decision_day'), tw.get('core_target'); acct_ = self.st.get('mode'); cb = float(co_.get('btc') or 0.)
            # V0.11 S2A third fix round: the core takes a target once a decision day, so it is held to the target it TOOK for that day (its own record), not to
            # one the engine changes inside the day (oc_hold's kept target replaced by today's own value paged about an exit the core never
            # owed); and when the plan has no target at all, to the one it keeps, for what the owner's lower cap or dial makes it sell
            noplan_ = False
            if self.st.get('core_mode') != 'experiment' and co_.get('target') is not None:
                if day_ is None or tg_ is None: noplan_ = True; day_, tg_ = co_.get('day'), co_['target']
                elif co_.get('day') == day_ and tg_ != co_['target']:
                    if (M.get('plan_moved') or {}).get('day') != day_ or M['plan_moved'].get('plan') != tg_: M['plan_moved'] = dict(day=day_, plan=tg_, core=co_['target'], t=round(now))
                    tg_ = co_['target']
            down_ = bool(noplan_ and co_.get('pending') and co_.get('owner_down') and self.safe('cap_down_sells', True))
            def owes_():
                if not noplan_: return self._core_owes(q, tg_)
                w_ = self._core_owes(q, tg_, kept=True) if down_ else None; return None if w_ is None else min(w_, cb)          # sells only
            # V0.11 S2A second fix round: the core is held to the target it last sized itself to (its own record, LiveBot._core_sized), not to one
            # frozen at the day's decision: it sizes itself again inside a day (a deposit, cash the harvest gives back or takes, a lower capital
            # cap or risk dial). Against the frozen one the owner's phone was paged about a blocked exit after every deposit the core had
            # invested, and an exit he had caused himself by lowering his cap was never watched. The plan's target counts where the core has
            # not answered the plan's decision, or owes a sizing for longer than a plan period (monitors.core_ref)
            if self.st.get('core_mode') == 'experiment':                 # the experiment's own rule runs the core: V7's decision is not its target
                if not D.get('exp') or D.get('acct') != acct_: D.clear(); D.update(exp=True, acct=acct_, t=now, day=None, tgt=None, want=None)
            elif day_ is not None and tg_ is not None and (D.get('day') != day_ or D.get('tgt') != tg_ or D.get('acct') != acct_ or D.get('exp') or D.get('want') is None):
                w_ = owes_() if down_ or not noplan_ else cb; src_ = 'plan'
                if w_ is not None and not isinstance(S_, dict) and co_.get('day') == day_ and co_.get('target') == tg_ and not co_.get('pending') and self._chase_of('core') is None:
                    w_ = cb; src_ = 'held'                               # the core answered this decision before its answers were recorded (the first run of this build): what it holds is what it decided
                t_ = D.get('t') if (D.get('day'), D.get('tgt'), D.get('acct')) == (day_, tg_, acct_) and D.get('t') is not None else now
                D.clear(); D.update(day=day_, tgt=tg_, acct=acct_, t=t_, want=None if w_ is None else round(w_, 8), btc0=round(cb, 8), src=src_)
            ref_ = MO.core_ref(D, S_, now, bool(co_.get('pending')), owes_)
            # the plan's target is judged by the core's own rules (_core_answer): its band, no-flip and rounding, with the dollars set aside for the harvest
            if ref_ is not None and ref_['src'] == 'plan': a_ = self._core_answer(q, ref_['want']); ref_.update(ans=a_[0], to=cb if a_[0] not in ('buy', 'sell') else cb + (a_[1] if a_[0] == 'buy' else -a_[1]))
            eq_ = float(self.eq_used(q) or 0.)
            band = max(float(self.safe('core_band', .02)) * eq_, float(self.safe('core_band_min_usd', 10.))) if self.safe('core_v006', True) and not self.mod_off('core') else 0.          # (S2E fix round: the band is V7's; a core in shadow owes all it holds)
            tol = max(lot, band / mid) * (1 + 1e-6)
            hold_ = self._stage0_hold('sell')
            # V0.11 S2A third fix round: an attempt of this exit is an order sent after the exit was sized: the last fill of the exit before it, seen in the step where a
            # new decision starts, counted as the new one's first attempt (the page came after 5 minutes, not after 2 steps)
            z0_ = None if ref_ is None else _f(ref_['t'] if ref_['src'] == 'core' else D.get('t'))
            mine_ = lambda c_: z0_ is None or float(O_[c_].get('placed') or now) >= z0_ + (-.002 if ref_['src'] == 'core' else .002)
            new_ids = [c_ for c_ in new_ids if mine_(c_)]
            if ref_ is None: (M.get('exit') or {}).clear()             # no target is known (an experiment that has not sized yet): nothing is watched
            else:
                gap_ = MO.core_gap(ref_, cb)
                wsec = float(self._wait_h()) * 3600. + PL.param('monitors.terminal_h', self.cfg) * 3600.
                f_ = None if D.get('exp') else MO.decision_late(D, now, gap_ if abs(gap_) > tol else 0., lot, wsec, suspended=bool(stop_) or self.st.get('mode') != 'live' or hold_ in ('STOPPED', 'orderly_exit'))
                if f_ and self._en('slo') != 'off':
                    # V0.11 stage 2 (S2D, X3 (b)): a missed daily decision is one event a day, so it is told at once, never through a rate; while the
                    # owner's stop holds or real money is off it waits for the day's summary
                    n_ = getattr(self.notify, 'critical' if f_[0] == 'alert' else 'digest', None)
                    try: n_ and (n_('decision', '⚠️ ' + f_[1] + f' (חשבון {self.name}, יום {day_})') if f_[0] == 'alert' else n_(f'decision:{self.name}:{day_}', f'חשבון {self.name}: ' + f_[1]))
                    except Exception: self.log('live decision alert', traceback.format_exc()[-200:])
                if f_: self._block('mon_decision_late', f_[1], sleeve='core', side='buy' if gap_ > 0 else 'sell', key=('mon_decision_late', str(day_)), extra=dict(kind=f_[0], gap_btc=round(gap_, 8), day=day_))
                # V0.11 S2A third fix round: the core owes a sizing for longer than a plan period and wants no exit: said as what it is, once until it sizes
                # itself again (told as an exit that was late, the message was right that something was wrong and wrong about what)
                owe_ = not noplan_ and not D.get('exp') and day_ is not None and tg_ is not None and (bool(co_.get('pending')) or co_.get('day') != day_); K_ = M.get('stuck'); s_ = S_.get('t') if isinstance(S_, dict) else None
                if not owe_ or hold_ or not self.cfg['sleeves'].get('core', True): M.pop('stuck', None)
                elif not isinstance(K_, dict) or K_.get('s') != s_: M['stuck'] = dict(t=now, s=s_)          # a sizing (also one that waits) is the core running
                elif not K_.get('told') and now - float(K_['t']) > MO.P['plan_s'] and ref_['ans'] != 'sell':
                    K_['told'] = True; M['stuck_n'] = int(M.get('stuck_n') or 0) + 1; w_ = f"ליבה: לא הצליחה לחשב את עצמה כבר {(now - float(K_['t'])) / 60:.0f} דקות (אין יציאה שמחכה; הפער מהיעד {abs((ref_['want'] or cb) - cb) * mid:.2f}$)"
                    self._block('mon_core_stuck', w_, sleeve='core', side='*', key=('mon_core_stuck', K_['t']), extra=dict(want=ref_['want'], btc=round(cb, 8), ans=ref_['ans'], since=K_['t']))
                    if self.st.get('mode') == 'live':
                        try: (getattr(self.notify, 'critical', None) or (lambda k_, t_: self.notify(t_)))('decision', f'⚠️ {self.label}: {w_}')
                        except Exception: pass
                # the exits-never-blocked watchdog for the core's exits (the F24 / E23 / E25 class)
                W = M.setdefault('exit', {}); wanted, left_, M['exit_done'] = MO.core_exit(ref_, cb, lot, tol, M.get('exit_done'))
                # V0.11 S2A third fix round: a new exit starts its own clock: when the core sized itself again and the exit before it had reached its end by
                # then, that end is taken first (both can fall in one step, and the clock of the first then ran on into the second)
                if ref_['src'] == 'core' and W.get('sz') is not None and W['sz'] != ref_['t'] and W.get('to') is not None and _f((S_ or {}).get('btc')) is not None and float(S_['btc']) - float(W['to']) <= lot * (1 + 1e-6): W.clear()
                live_ = any(not r.get('final') for r in O_.values())
                mk_ids = [c_ for c_, r in O_.items() if (not r.get('final') or c_ in new_ids) and (r.get('tif') == 'IOC' or r.get('rest') is False)]
                phys_ = self._exit_physical(left_, cb, lim, mid)
                # the owner's own choices hold the exit like his stop does: the core sleeve switched off in the settings
                hold_w = hold_ or (None if self.cfg['sleeves'].get('core', True) else 'core_off')
                # the maker-first phase of the exit's chase against the chase's own waiting time (0.3-3; limit-only is the owner's choice: no bound)
                ch_ = self._chase_of('core')
                mage_ = (now - float(ch_.get('start') or now)) if (ch_ and ch_.get('side') == 'sell' and not ch_.get('urgent') and not ch_.get('market') and not self.st.get('limit_only')) else None
                F_ = MO.exit_check(W, now, float(self.cfg.get('poll_sec') or 10), wanted, live_, len(new_ids), bool(mk_ids), not wanted, physical=phys_, hold=hold_w,
                                                 n_exit_min=PL.param('monitors.n_exit_min', self.cfg), t_exit_min=PL.param('monitors.t_exit_min', self.cfg),
                                                 maker_age_s=mage_, maker_s=float(self._wait_h()) * 3600., old=not any(mine_(c_) for c_, r in O_.items() if not r.get('final')))
                if W.get('t_want') is not None: W['sz'] = ref_['t'] if ref_['src'] == 'core' else None; W['to'] = ref_['to']
                for kind_, why_ in F_:
                    if kind_ == 'page' and getattr(self, '_phys_lost', None): why_ += f". מכירה קודמת של הבוט ({self._phys_lost}) לא נמצאת בבורסה, והביטקוין שלה עדיין מוחזק שם: בדוק באתר של CEX.IO"
                    if kind_ == 'page':
                        real_ = self.st.get('mode') == 'live'          # the phone is paged for a real-money account only; a paper account's finding is a record
                        self._block('mon_exit_blocked', 'ליבה: ' + why_, sleeve='core', side='sell', key=('mon_exit_blocked', why_[:20]), extra=dict(want=ref_['to'] if ref_['ans'] else ref_['want'], btc=round(cb, 8), paged=real_, ref=ref_['src'], cause=ref_['why']))
                        M['pages'] = int(M.get('pages') or 0) + 1
                        if real_:
                            try: (getattr(self.notify, 'critical', None) or (lambda k_, t_: self.notify(t_)))('money', f'⚠️ {self.label}: יציאה של הליבה לא יצאה בזמן: {why_}')
                            except Exception: pass
                    else: M['held'] = int(M.get('held') or 0) + 1; M['held_last'] = dict(t=round(now), hold=hold_w)
                # the cadence alert counts the attempts that cross (1 + T_exit / N_exit of them per exit intent); a maker order re-priced through
                # the chase's waiting hours is not that cadence
                if W.get('t_want') is not None: W['mkt_n'] = int(W.get('mkt_n') or 0) + len([c_ for c_ in mk_ids if c_ in new_ids])
                if ch_ and ch_.get('side') == 'sell' and W.get('t_want') is not None: W['pcs'] = max(int(W.get('pcs') or 1), int(ch_.get('ioc_ok') or 0) + self._chase_slices(dict(ch_, qty=max(float(ch_.get('qty') or 0.) - float(ch_.get('filled') or 0.), 0.)), mid))          # an exit in pieces needs one order a piece: those that filled at least half so far, and the pieces of the rest
                if W.get('mkt_n') and MO.attempts_alert(int(W['mkt_n']) - int(W.get('pcs') or 1) + 1, PL.param('monitors.t_exit_min', self.cfg), PL.param('monitors.n_exit_min', self.cfg)) and not W.get('att_told'):
                    W['att_told'] = True; self._block('mon_exit_attempts', f"ליבה: {W['mkt_n']} ניסיונות יציאה במחיר מיידי, יותר ממה שהקצב מסביר", sleeve='core', side='sell', key=('mon_exit_attempts', str(day_)))
                # D9.3: desired (what the core's last sizing decided to hold: its order's end, or, when it wanted no order, what its books hold; else the
                # plan's target; + every typed reservation) against venue truth (BTC + open buys - open sells)
                b_ = self.last_bal or {}
                if b_:
                    res_ = self.hv_btc() + float(self.st['bid'].get('lot') or 0.) + float(self.st['swing'].get('lot') or 0.) + float(self.st['lab'].get('lot') or 0.) + float((self.st.get('manual') or {}).get('lot') or 0.)
                    opn_ = [r for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('final') and not r.get('external')]
                    act_ = float((b_.get('BTC') or {}).get('total') or 0.) + sum((float(r.get('qty') or 0.) - float(r.get('filled') or 0.)) * (1 if r.get('side') == 'buy' else -1) for r in opn_)
                    g2_ = (cb + MO.core_gap(ref_, cb) if ref_['src'] == 'plan' else cb if ref_['to'] is None else ref_['to']) + res_ - act_
                    work_ = bool(self._chase_of('core')) or any(r.get('sleeve') == 'core' for r in opn_) or bool(self.st['core'].get('pending'))
                    f2_ = MO.recon_step(M.setdefault('recon', {}), g2_ if abs(g2_) > tol else 0., work_, lot, PL.param('monitors.recon_cycles', self.cfg), PL.param('monitors.recon_lots', self.cfg))
                    if f2_: self._block('mon_recon', f2_, sleeve='core', side='*', key=('mon_recon', str(day_)), extra=dict(gap_btc=round(g2_, 8)))
        except Exception: self.log('live monitors', traceback.format_exc()[-400:])

    def _stage0_hold(self, side):
        """the stage-0 hold that keeps an exit now (M2 check 1 keeps them until a mechanism replaces them), or None: the owner's stop, a
        HALT_BLOCK halt, the orderly exit, a pause (the daily cap frees sells; the guards' pause frees them when its interlocks check out)"""
        if any(h.get('kind') == 'manual' and not h.get('entry_only') for h in self.st['halts']) or getattr(self, '_halt_now', None): return 'STOPPED'
        hb = next((h for h in self._hard() if h.get('kind') in HALT_BLOCK), None)
        if hb is not None: return 'halt_' + str(hb.get('kind'))
        if self.clock() < float(getattr(self, '_exit_until', 0) or 0): return 'orderly_exit'
        ps = dict(self._pauses())
        if side == 'sell' and self.safe('daycap_sells_free', True): ps.pop('daycap', None)
        if side == 'sell' and 'guards' in ps and self.safe('guards_failclosed', True) and getattr(self, '_guards_sells', True): ps.pop('guards')
        return ('pause_' + str(next(iter(ps)))) if ps else None

    def _exit_px(self, lim):
        """the price a sell of the core's chase would go out at now, as _chases prices it (a read; tests/test_v011_s2a_fix.py compares it with the
        orders the chase sent): through the bid for an urgent chase, one in its immediate phase or past its waiting time; else resting, one
        tick inside the spread (or the inside_peg policy's price while that is chosen). None without a book."""
        q = self.last_quote or {}; bid, ask = _f(q.get('bid')), _f(q.get('ask'))
        if not bid or not ask: return None
        ch = self._chase_of('core'); t = lim.tick
        if ch and ch.get('side') == 'sell' and not ch.get('urgent') and (self.st.get('limit_only') or self.clock() - float(ch.get('start') or 0.) < self._wait_h() * 3600):
            p = ask - t if ask - bid > 2 * t else ask
            a_ = self._quote_alt(ch, q, lim) if self.safe('quote_policy', 'current') == 'inside_peg' else None
            return lim.px_sell(p if a_ is None else a_)
        return lim.px_sell(bid * .997)

    def _exit_physical(self, excess, held, lim, mid):
        """a physical reason an exit cannot go now (0.3-3): below the minimum while not selling everything, no free BTC (beyond what the exit's
        own open orders lock), what is left free is the owner's BTC by the books, 20 active orders with none risk-adding, no readable books;
        None when there is none"""
        self._phys_lost = None
        if excess * mid < lim.min_usd(mid) and not (held * mid >= lim.min_usd(mid) and excess >= held - 1e-9): return 'below_min'
        b_ = self.last_bal or {}
        if b_:
            # V0.11 S2A second fix round: "too little to sell" is the order path's own test (lim.ok: the BTC minimum and the dollar minimum) at the
            # exit's own price. The first form looked at the BTC minimum only, so where the dollar minimum is the larger one (under about 38,500$ a
            # bitcoin at 0.00026 BTC and 10$) an exit the gate had cut below it was not sent, had no reason, and the owner was paged
            px_ = self._exit_px(lim) or mid; few_ = lambda x: not lim.ok(lim.qty(max(x, 0.)), px_)
            # V0.11 S2A fix round: the BTC the exit's own open orders lock is not "no free BTC" (the exit is going: read so, a full exit resting
            # at the exchange was a physical reason for ever, and the watchdog could not see it fail to complete); and what is left free
            # may be the owner's own BTC by the books (the manual lot his website sells do not already lock: 0.1-3)
            O_ = [r for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('final')]
            own_ = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in O_ if r.get('sleeve') == 'core' and r.get('side') == 'sell' and not r.get('external'))
            ext_ = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in O_ if r.get('external') and r.get('side') == 'sell')
            fb_ = float((b_.get('BTC') or {}).get('total', 0.)) - float((b_.get('BTC') or {}).get('hold', 0.))
            mu_ = max(float((self.st.get('manual') or {}).get('lot') or 0.) - ext_, 0.)
            # V0.11 S2A third fix round: a sell of the bot's own that was declared lost and that the exchange still holds BTC for (more on hold than the orders the
            # books know explain) is no "no free BTC": the exit is stuck in an order nobody can see, and the owner must look at the site
            kn_ = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for r in O_ if r.get('side') == 'sell')
            L_ = [(c_, max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.)) for c_, r in self.st['orders'].items() if isinstance(r, dict) and r.get('side') == 'sell' and not r.get('external') and r.get('final') and (r.get('lost') or r.get('status') == 'lost')]
            gl_ = min(sum(x for _, x in L_), max(float((b_.get('BTC') or {}).get('hold', 0.)) - kn_, 0.)); ns_ = few_(fb_ + own_); ow_ = few_(max(fb_ - mu_, 0.) + own_)
            if (ns_ or ow_) and gl_ > 0 and not few_(max(fb_ - mu_, 0.) + own_ + gl_): self._phys_lost = ', '.join(c_ for c_, x in L_ if x > 0)[:80]
            elif ns_: return 'no_free_btc'
            elif ow_: return 'owner_btc'
        opn_ = [r for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('final')]
        if len(opn_) >= 20 and not any(r.get('side') == 'buy' and not r.get('external') for r in opn_): return 'open_cap'
        if self.st.get('unreadable'): return 'no_books'
        return None

    def monitors_view(self):
        M = self.st.get('mon') or {}
        try: rest_ = __import__('monitors').resting(self.st.get('orders'))
        except Exception: rest_ = None
        return dict(mode=self._en('post_trade'), pages=M.get('pages') or 0, held=M.get('held') or 0, held_last=M.get('held_last'), decision=M.get('dec'), sized=(self.st.get('core') or {}).get('sized'), late=(self.st.get('core') or {}).get('late'), stuck=M.get('stuck'), exit=M.get('exit'), recon=M.get('recon'), resting=rest_)

    # ---------- V0.11 stage 2, batch S2B (B3: price, flow and headroom): M4 collar, X4 venue ladder and fee watchdog, D13.2 sentinel, M5, M6
    def _b3_step(self, q):
        """S2B, once a step after the guards and before any order: the collar's minute book, the venue ladder and the sentinel (_ref_step) and the
        flow brake's cycle (_flow_step). Each part runs only while its own switch is not off; none places, changes or cancels an order (they
        record what they would do while their switches are 'shadow'). The headroom record the guardian reads is written at the end of the step
        (_headroom_pub in step(); fix round: written here, a buy of a decision that arrived in this very step was not explained until the next)"""
        for nm_, fn_ in (('ref', lambda: self._ref_step(q)), ('flow', self._flow_step)):
            try: fn_()
            except Exception: self.log('live b3 ' + nm_, traceback.format_exc()[-400:])

    def _ref_p(self):
        import policy as PL
        return dict(c=PL.param('collar.c', self.cfg), m_hours=PL.param('collar.m_hours', self.cfg), w1_floor_bp=PL.param('collar.w1_floor_bp', self.cfg), w2_floor_bp=PL.param('collar.w2_floor_bp', self.cfg),
                    vel_pct=PL.param('collar.vel_pct', self.cfg), vel_min=PL.param('collar.vel_min', self.cfg), bs_max_age_s=PL.param('collar.bs_max_age_s', self.cfg),
                    bn_max_age_s=PL.param('collar.bn_max_age_s', self.cfg), quote_max_age_s=PL.param('collar.quote_max_age_s', self.cfg), cool_off_min=PL.param('collar.cool_off_min', self.cfg))

    def _ref_sources(self):
        """Bitstamp and Binance as (price, the source's own time): the engine's ref_live push (the recorder's mids, beside px_live), else
        px_live for Bitstamp (the time of its last trade) and the plan's 'ref' for Binance (as old as the plan)"""
        rl = getattr(self, 'ref_live', None) or {}
        bs = rl.get('bitstamp') if isinstance(rl, dict) else None
        if not bs: bs = getattr(self, 'px_live', None)
        bn = rl.get('binance') if isinstance(rl, dict) else None
        if not bn:
            b_ = _f(((self.plan or {}).get('ref') or {}).get('binance')) if isinstance(self.plan, dict) else None
            bn = (b_, self.plan_at) if (b_ and self.plan_at is not None) else None
        return (tuple(bs) if bs else None), (tuple(bn) if bn else None)

    def _ref_step(self, q):
        """M4 + X4 + D13.2: the step's CEX.IO quote, Bitstamp and Binance into the minute book (refprice), each completed minute into the venue
        ladder (venuewatch) and the sentinel. New ladder episodes are recorded (venue_l1a ... venue_l2a) and an L2 is said to the owner with the
        exit checklist (enforce.venue on: alerts only); the L2 buy freeze is a would-record (enforce.venue_freeze 'shadow'). Never an order."""
        mc, mv, ms = self._en('collar'), self._en('venue'), self._en('sentinel')
        if mc == 'off' and mv == 'off' and ms == 'off': return
        if not q or not q.get('bid') or not q.get('ask'): return
        import refprice as RF, venuewatch as VW, policy as PL
        now = float(self.clock()); p = self._ref_p()
        R = self.st.get('ref')
        if not RF.valid(R): R = self.st['ref'] = RF.fresh()
        L = self.st.get('venue_l')
        if not VW.valid(L): L = self.st['venue_l'] = VW.fresh()
        bs, bn = self._ref_sources()
        for row in RF.feed(R, now, q.get('bid'), q.get('ask'), bs=bs, bn=bn, p=p):
            f0 = dict(L['flags']); ep0 = dict(L['ep'])
            if mv != 'off' or mc != 'off': VW.on_minute(L, row)
            for k_ in ('l1a', 'l1b', 'l1c', 'l2a', 'l2a6'):
                if mv != 'off' and int(L['ep'].get(k_) or 0) > int(ep0.get(k_) or 0):          # venue off: the collar still reads the L1 flags, nothing is recorded
                    kk_ = 'l2a' if k_ == 'l2a6' else k_
                    self._block('venue_' + kk_, VW.HE[kk_] + f" (CEX.IO מול Bitstamp {L.get('last_g') if L.get('last_g') is not None else '—'} נ״ב)", sleeve='*', side='buy',
                                key=('venue_' + kk_, int(row['em']) // 60), extra=dict(level=kk_, g_bs=L.get('last_g'), g_bn=L.get('last_gn'), stale_min=L.get('stale_min')))
            R['n_src'] = 1 + (row.get('bs') is not None) + (row.get('bna') is not None)          # the sources of the last complete minute (the page)
            if mv != 'off' and L.get('ref_na') and R.get('_vna_day') != int(now // 86400):          # fix round: an hour without both references is said, once a UTC day
                R['_vna_day'] = int(now // 86400); self._block('venue_na', VW.HE['na'], sleeve='*', side='*', key=('venue_na', R['_vna_day']))
            if mv != 'off' and L['flags'].get('l2a') and not f0.get('l2a'): self._venue_l2('l2a', VW.HE['l2a'])
            elif not L['flags'].get('l2a') and f0.get('l2a'): self.venue_l2_clear('l2a')
            if mc != 'off':
                v_ = RF.real_jump(R, row, p)
                if v_ is not None and (R.get('_jump_told') or 0) < int(row['em']) - int(p['vel_min']):
                    R['_jump_told'] = int(row['em'])
                    self._block('collar_jump', f'קפיצה אמיתית בזירות הייחוס ({v_ * 100:.1f}% ב-{int(p["vel_min"])} דקות): קניות המסלולים היו ממתינות {p["cool_off_min"]:g} דקות; הליבה לא', sleeve='*', side='buy', extra=dict(move_pct=round(v_ * 100, 2)))
            if ms != 'off':
                r_ = RF.sentinel_step(R, row, self.plan.get('ref_vol') if isinstance(self.plan, dict) else None, PL.param('sentinel.z', self.cfg), p['cool_off_min'])
                if r_ and r_.get('kind'):
                    txt_ = ('זקיף קפיצות: תקלה ב-CEX.IO בלבד' if r_['kind'] == 'glitch' else 'זקיף קפיצות: קפיצה אמיתית בשתי זירות') + f" (z {', '.join(f'{k}={v:.1f}' for k, v in sorted((r_.get('z') or {}).items()))}; סף {r_['thr']:g}): רישום בלבד"
                    self._block('sentinel_' + r_['kind'], txt_, sleeve='*', side='buy', extra=dict(z={k: round(v, 2) for k, v in (r_.get('z') or {}).items()}, thr=r_['thr']))
                elif r_ and r_.get('na') and R.get('_na_day') != int(now // 86400):          # fix round: once a UTC day (the ledger's own episodes end after 5 quiet minutes, and this comes every 5)
                    R['_na_day'] = int(now // 86400)
                    self._block('sentinel_na', 'זקיף הקפיצות: אין עדיין תנודתיות צפויה מהמנוע (לא רלוונטי, לא עובר בשקט)', sleeve='*', side='*', key=('sentinel_na', R['_na_day']))

    def _venue_l2(self, lvl, why, tell=True, extra=None):
        """an L2 alarm (X4): the owner is told once per episode with the exit checklist (enforce.venue on; tell=False: the engine's watch told the
        owner itself, the executor records it); the buy freeze it asks for is a would-record while enforce.venue_freeze is 'shadow' (its 'on' waits
        for the owner's approval of the ladder, C10). An L2c (a legal page of the venue changed) carries its own words, and its freeze would be
        asked only when the owner says that the changed document is theirs (extra owner_check). The episode ends when its condition clears
        (venue_l2_clear). Never sells, never withdraws."""
        import venuewatch as VW
        V_ = self.st.setdefault('venue_w', {})
        if V_.get(lvl): return
        V_[lvl] = round(self.clock())
        if self._en('venue') == 'on':
            self._event('warn', f'⚠️ סולם הזירה: {why}' + ('' if lvl == 'l2c' else f'. {VW.CHECKLIST}'), push=bool(tell), code='venue_l2')
        if self._en('venue_freeze') != 'off':
            self._block('venue_freeze_would', f'סולם הזירה ({lvl}): היה מקפיא קניות חדשות (הקטנה בלבד); יציאות ממשיכות' + ('. רק אם תאשר שהמסמך שהשתנה הוא שלך' if lvl == 'l2c' else ''),
                        sleeve='*', side='buy', key=('venue_freeze_would', lvl), extra=dict(extra or {}, level=lvl))

    def venue_l2_clear(self, lvl):
        """an L2 condition that cleared: its episode ends (the next one is told again)"""
        (self.st.get('venue_w') or {}).pop(lvl, None)

    def _collar_ctx(self):
        """M4: the collar's context at an order (refprice.context on the persisted minute book), with the venue ladder's L1 flags"""
        import refprice as RF
        R = self.st.get('ref')
        if not RF.valid(R): R = self.st['ref'] = RF.fresh()
        L = self.st.get('venue_l') or {}; F_ = L.get('flags') or {}
        q = self.last_quote or {}; bs, bn = self._ref_sources()
        try: tick = float(self.venue.limits().tick) if self.venue is not None else .1
        except Exception: tick = .1
        return RF.context(R, self.clock(), q.get('bid'), q.get('ask'), q_t=q.get('t'), bs=bs, bn=bn, l1=dict(l1a=bool(F_.get('l1a')), l1b=bool(F_.get('l1b')), l1c=bool(F_.get('l1c')), stale_min=L.get('stale_min')),
                          p=self._ref_p(), tick=tick)

    def collar_view(self):
        R = self.st.get('ref') or {}; L = self.st.get('venue_l') or {}
        try:
            import refprice as RF
            w1, w2, w2b, nh = RF.bands(R, self._ref_p(), self.clock()) if RF.valid(R) else (None, None, None, 0)
        except Exception: w1 = w2 = w2b = None; nh = 0
        return dict(mode=self._en('collar'), eff=self._eff('collar', 'collar'), w1_bp=None if w1 is None else round(w1 * 1e4, 1), w2_bp=None if w2 is None else round(w2 * 1e4, 1), w2_bs_bp=None if w2b is None else round(w2b * 1e4, 1),
                    hours=nh, n_src=R.get('n_src'), cool_until=R.get('cool_until'), sentinel=dict(mode=self._en('sentinel'), n=R.get('sent_n'), last=list(R.get('sent') or [])[-5:]),
                    venue=dict(mode=self._en('venue'), freeze=self._en('venue_freeze'), na=L.get('ref_na'), flags=L.get('flags'), episodes=L.get('ep'), stale_min=L.get('stale_min'), g_bs=L.get('last_g'), g_bn=L.get('last_gn'),
                               log=list(L.get('log') or [])[-8:], fee=self.st.get('fee_watch'), l2=self.st.get('venue_w')))

    # ---------- M5: the flow brake (D9.6), conservation (D8.3) and the day's turnover; exit attempts feed none of them
    def _flow_cur(self):
        return self.__dict__.setdefault('_flow_acc', dict(sent=[], cancels=0, acks=[], cancel_acks=0, bad=0, echo=0, unexpl=0, exits=0, api=0))

    def _flow_note(self, kind, rec, ok=True, answered=False, new=None, was=None):
        """one message for the flow brake's current minute: 'sent' (a new order and whether the venue answered), 'cancel' (sent and confirmed, or
        answered by an error), 'fill' (a fill message: beyond its order's quantity it is an echo), 'resolved' (an unknown order found: its ack).
        Exit attempts (every sell: a sell is an exit, an owner action or, with the gate, a G_SIDE alert) and the owner's and test orders are
        counted for reporting only. Never raises; off = nothing."""
        try:
            if self._en('flow_brake') == 'off' or not isinstance(rec, dict): return
            A = self._flow_cur(); cid = str(rec.get('cid') or '')
            if rec.get('side') != 'buy' or rec.get('sleeve') in ('liq', 'manual', 'test', 'drill') or rec.get('external'):
                if kind == 'sent': A['exits'] += 1
                return
            if kind == 'sent':
                A['sent'].append(cid)
                if ok: A['acks'].append(cid)
                ch_ = rec.get('chase')
                if ch_ and any(r.get('chase') == ch_ and r.get('cid') != cid and not r.get('final') and not r.get('cancel_req') for r in self.st['orders'].values() if isinstance(r, dict)): A['unexpl'] += 1
            elif kind == 'cancel':
                A['cancels'] += 1
                if ok: A['cancel_acks'] += 1
                elif answered: A['bad'] += 1
            elif kind == 'fill':
                if new is not None and float(new) > float(rec.get('qty') or 0.) + 1e-9: A['echo'] += 1
            elif kind == 'resolved': A['acks'].append(cid)
        except Exception: pass

    def _flow_api(self, e):
        """M5 (a): the exchange's API is degraded now: no answer (a timeout, a 5xx) or its rate limit (HTTP 429). A trip of the brake in the next ten
        minutes is a data-integrity cause then, never an owner-only stop. Any other answered refusal (no funds, no such order) is no degradation.
        Fix round: a cancel that failed did not count, so an hour of 429s ended as a money rule."""
        if getattr(e, 'http', None) == 429 or not e.definite(): self._flow_api_t = self.clock()

    def _flow_p(self):
        import policy as PL
        return dict(h=PL.param('flow.h_min', self.cfg), r=PL.param('flow.r', self.cfg), s_min=PL.param('flow.s_min', self.cfg), theta=PL.param('flow.theta', self.cfg))

    def _flow_step(self):
        """M5, once a step: a minute that ended is one cycle of the brake (D9.6) with the messages of that minute (idle minutes decay it); a trip is
        recorded (flow_brake_would: a money-rule REDUCING, or data-integrity while the exchange API is degraded: its pause, a refusal or a timeout
        in the window) and the brake starts again (shadow counts episodes; 'on' waits for the enforced states). The day's turnover is checked
        against its cap (turnover_would, once a day), and the kill switch's count without exit attempts (what M5(d) would change) is recorded."""
        if self._en('flow_brake') == 'off': return
        import pretrade as PT, policy as PL
        now = float(self.clock()); m = int(now // 60)
        F = self.st.setdefault('flow', {})
        B = PT.FlowBrake(state=F.setdefault('brake', {}), **{k: v for k, v in self._flow_p().items()})
        last = F.get('m')
        if last is None: F['m'] = m
        elif m > int(last):
            A = self._flow_cur(); self.__dict__.pop('_flow_acc', None)
            if m - int(last) > 1: B.idle(m - int(last) - 1)
            O = [r for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('final') and not r.get('external') and r.get('side') == 'buy' and r.get('sleeve') not in ('liq', 'manual', 'test', 'drill')]
            chs = {r.get('chase') for r in O if r.get('chase')}
            intents = len(chs) + sum(1 for r in O if not r.get('chase'))
            why = B.cycle(now, A['sent'], A['cancels'], A['acks'], A['cancel_acks'], A['bad'], A['echo'], len(O), intents, A['unexpl'])
            F['m'] = m; F['n'] = int(F.get('n') or 0) + 1; F['exits'] = int(F.get('exits') or 0) + int(A['exits'])
            if why:
                api_ = 'api' in self.st['pauses'] or now - float(getattr(self, '_flow_api_t', 0) or 0) <= 10 * 60
                kind = 'integrity' if api_ else 'money'
                F['trip'] = dict(t=round(now), why=why, kind=kind, Es=round(B.s['Es'], 3), Ec=round(B.s['Ec'], 3), Eu=round(B.s['Eu'], 3))
                F['trips'] = int(F.get('trips') or 0) + 1
                self._block('flow_brake_would', f"בלם הזרימה ({'יחס שליחות לאישורים' if why == 'ratio' else 'שליחות ואישורים לא מותאמים'}): היה עובר להקטנה בלבד"
                            + (' (שלמות נתונים: ה-API של הבורסה במצוקה; חידוש אוטומטי בתקרה)' if kind == 'integrity' else ' (כלל כסף: רק אתה משחרר)'), sleeve='*', side='buy', extra=dict(F['trip']))
                B.reset()
        # the day's turnover (M5 c): risk-adding intents of the UTC day at their counted notional, against m x explained + k_lots lots
        d = time.strftime('%Y-%m-%d', time.gmtime(now)); T_ = F.setdefault('day', {})
        if T_.get('d') != d:
            # V0.11 S2B second fix round: h0, the core's BTC at the day's first look; open0, what each running buy chase still had to buy then
            T_.clear(); T_.update(d=d, expl=0., told=False, h0=round(self._held('core'), 8),
                                  open0={str(k_): round(max(float(c_.get('qty') or 0.) - float(c_.get('filled') or 0.), 0.), 8) for k_, c_ in self.st['chases'].items() if c_.get('side') == 'buy'})
        q = self.last_quote or {}; mid = _f(q.get('mid'))
        x_ = self._core_expl(T_, mid)
        if x_ is not None: T_.update(expl=round(float(T_.get('expl') or 0.) + x_[0], 2), want=x_[1], sz_t=x_[2])
        if mid:
            # V0.11 S2B fix round (M5 c): the approved sleeves' planned notional of the day: the largest amount the range buy and the swing planned, and
            # the sum of the lab's target changes (its rules may turn several times a day)
            S_ = T_.setdefault('sl', {}); P_ = self._sleeve_plan(q); eq_ = float(self.eq_used(q) or 0.)
            for k_ in ('bid', 'swing'): S_[k_] = round(max(float(S_.get(k_) or 0.), P_[k_]), 2)
            if eq_ > 0:                                                             # the lab's share of the account, so the equity's own moves are no target change
                f1_ = P_['lab'] / eq_; f0_ = T_.get('lab0'); f0_ = self._held('lab') * mid / eq_ if f0_ is None else float(f0_)
                if f1_ - f0_ > 1e-6: S_['lab'] = round(float(S_.get('lab') or 0.) + (f1_ - f0_) * eq_, 2)
                T_['lab0'] = round(f1_, 8)
        tu = self._turnover(now, mid)
        if tu and tu['used'] > tu['cap'] and not T_.get('told'):
            T_['told'] = True
            self._block('turnover_would', f"מחזור יומי {tu['used']:.0f}$ מעל התקרה {tu['cap']:.0f}$ (פי {PL.param('flow.turnover_m', self.cfg):g} מהמוסבר + מנות): היה עובר להקטנה בלבד (כלל כסף)", sleeve='*', side='buy', extra=tu)
        # M5 (d): the kill switch's hourly count without the exit attempts (with flow_brake on); a record of what it would change
        try:
            if self.safe('kill_switch', True) and self.st.get('mode') == 'live':
                Oh = [r for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('external') and now - float(r.get('placed') or 0) <= 3600]
                n_h = int(self.safe('kill_orders_h', 12)); n5 = sum(1 for r in Oh if r.get('side') == 'buy' and r.get('sleeve') not in ('liq',))
                if len(Oh) > n_h and n5 <= n_h and F.get('kill_told') != int(now // 3600):
                    F['kill_told'] = int(now // 3600)
                    self._block('kill_exits_would', f'מתג העצירה של שלב 0 סופר {len(Oh)} פקודות בשעה (התקרה {n_h}), מהן {len(Oh) - n5} ניסיונות יציאה: בלי ניסיונות היציאה (M5 d) הוא לא היה נדלק', sleeve='*', side='sell', extra=dict(all=len(Oh), m5=n5, cap=n_h))
        except Exception: pass

    def _core_expl(self, T_, mid):
        """V0.11 S2B second fix round (M5 c): what the core's last sizing explains beyond what the day's record T_ holds already: (dollars, the target in BTC,
        the sizing's time), or None. The core's own record of the target it last sized itself to (st['core']['sized'], _core_sized: the one the exit
        watchdog reads) moves with everything that makes it trade: a decision, a deposit, the dial, a harvest release, a lower cap. The first
        look of a day explains the way from the BTC held then to that target (what a chase over midnight still owes), each later sizing its
        change. Until this round only the plan's target was read, so the buy that invests a deposit looked like an owner-only stop. Read at
        an order too, so the buy of a sizing made in the same step is explained when it meets the gate."""
        z = self.st['core'].get('sized')
        w = _f(z.get('want')) if isinstance(z, dict) else None
        if w is None or T_.get('sz_t') == z.get('t'): return None
        b = next((x for x in (_f(T_.get('want')), _f(T_.get('h0')), _f(z.get('btc'))) if x is not None), 0.)
        if mid:
            # V0.11 S2B third fix round: with an owner's cap only the part of the target the cap allows: the cap less what the others hold and what is open of
            # them (a target above the cap explained target less cap on every quiet day, so a buy nothing explains of that size passed the
            # limit). An increase only, and never from what the core holds: an extra buy must not explain itself
            C = self._owner_cap(float(mid)) if self._plan_part('risk', 'risk_gate') else None
            if w > b and self._cap_why() is not None: w = b
            elif w > b and C is not None:
                cf_ = self.safe('cap_core_first', True); b_, o_ = self._cap_base(C, float(mid), lambda r: r.get('sleeve') == 'core' or (cf_ and r.get('sleeve') == 'bid'))
                w = max(b, min(w, self._held('core') + (b_ - o_) / float(mid)))
        return abs(w - b) * float(mid or z.get('px') or 0.), round(w, 8), z.get('t')

    def _turnover(self, now, mid):
        """M5 (c): used = the UTC day's risk-adding intents (a chase is one intent, its re-prices and IOC tries its children; any other buy is its
        own intent; a cancelled order counts what it filled, so a re-placement after a cancel is no new turnover) at max(intended, filled +
        live) x price, a chase that began before midnight UTC at what was still open at the day's first look (second fix round: it counted
        whole, also what it had filled the day before); cap = m x explained + k_lots x lot. Explained = the core's own target changes of
        the day in dollars, whatever caused them (_core_expl), + the approved sleeves' planned notional for the day: the harvest's budget
        while it trades real money, the range buy's and the swing's largest planned amount and the lab's target changes of that day (fix
        round: until then only the core and the harvest, so one normal range buy on a day with no V7ns change passed the cap)"""
        import policy as PL, pretrade as PT
        if not mid: return None
        d0 = (now // 86400) * 86400; F = self.st.get('flow') or {}; T_ = F.get('day') or {}
        I = {}
        for r in self.st['orders'].values():
            if not isinstance(r, dict) or r.get('side') != 'buy' or r.get('external') or r.get('sleeve') in ('liq', 'manual', 'test', 'drill') or float(r.get('placed') or 0) < d0: continue
            k_ = 'ch|' + str(r['chase']) if r.get('chase') else 'o|' + str(r.get('cid'))
            x = I.setdefault(k_, dict(c=0., px=float(r.get('price') or mid), q=0., f=0.)); x['f'] += float(r.get('filled') or 0.)
            x['c'] += PT.counted(dict(qty=r.get('qty'), filled=r.get('filled'), final=r.get('final')), now)          # a final order: what it filled, at once (a late fill is counted when it shows)
        for k_, x in I.items():
            if k_.startswith('ch|'):
                ch = self.st['chases'].get(k_[3:]) or {}
                x['q'] = float(ch.get('qty') or 0.)
                if ch and float(ch.get('start') or now) < d0:                          # began the day before: what was open at the day's first look (no record of it: all but what its earlier orders filled)
                    o0_ = _f((T_.get('open0') or {}).get(k_[3:])); x['q'] = o0_ if o0_ is not None else max(x['q'] - max(float(ch.get('filled') or 0.) - x['f'], 0.), 0.)
        used = sum(max(x['c'], x['q']) * x['px'] for x in I.values())
        hv_ = self.st.get('harvest') or {}
        expl = float(T_.get('expl') or 0.) + (self._core_expl(T_, mid) or (0.,))[0] + (float(hv_.get('budget') or 0.) if hv_.get('mode') == 'real' else 0.) + sum(float(x_ or 0.) for x_ in (T_.get('sl') or {}).values())
        lot = self.venue.limits().min_usd(mid) if self.venue is not None else 10.
        cap = PL.param('flow.turnover_m', self.cfg) * expl + PL.param('flow.turnover_k_lots', self.cfg) * lot
        return dict(used=round(used, 2), cap=round(cap, 2), expl=round(expl, 2), intents=len(I))

    def _chase_slices(self, ch, px):
        """M5 (b): into how many orders the chase's own code path may cut its quantity beside its re-prices: the market state's slice while it is
        enforced, max_order_usd, and the depth split (no slice under execution's minimum); each filled slice is followed by the next one"""
        n = 1; usd = float(ch.get('qty') or 0.) * float(px or 0.)
        try: s_ = self._num01((self._state_exec() or {}).get('slice', 1.))
        except Exception: s_ = 1.
        if 0. < s_ < 1.: n = max(n, math.ceil(1. / s_ - 1e-9))
        mx = float(self.cfg.get('max_order_usd') or 0.)
        if mx > 0 and usd > mx: n = max(n, math.ceil(usd / mx - 1e-9))
        if self.cfg.get('exec_split') and self.depth_fn is not None and ch.get('sleeve') == 'core': n = max(n, math.ceil(usd / float(EXE.MIN_SLICE_USD) - 1e-9))
        return max(int(n), 1)

    def _flow_ctx(self, order):
        """M5: check 12's context for one order: the brake's trip (held in the record of a 'shadow' run only for the episode's own step), the day's
        turnover and, for a chase's child, its intent's conservation (D8.3: filled + live, with the settle window's two views; k from the code
        path; the 10-minute notional window of risk-adding orders)"""
        import pretrade as PT, policy as PL
        now = float(self.clock()); F = self.st.get('flow') or {}; out = dict(tripped=None)
        tr = F.get('trip')
        if tr and now - float(tr.get('t') or 0) < 60: out['tripped'] = tr
        q = self.last_quote or {}; mid = _f(q.get('mid'))
        out['turnover'] = self._turnover(now, mid) or {}
        k_ = order.get('chase'); ch = self.st['chases'].get(k_) if k_ else None
        if ch and order.get('side') == 'buy':
            st_ = float(PL.param('gate.settle_s', self.cfg)); ft = (self.st.get('gate') or {}).get('ft') or {}
            kids = [dict(qty=r.get('qty'), filled=r.get('filled'), final=bool(r.get('final')), final_t=ft.get(r.get('cid')) or (r.get('cancel_t') if r.get('final') else None)) for r in self.st['orders'].values() if isinstance(r, dict) and r.get('chase') == k_]
            hi = sum(PT.counted(x, now, st_) for x in kids); lo = sum(PT.counted(dict(x, final_t=None), now, st_) for x in kids)
            lim = self.venue.limits() if self.venue is not None else Limits(None)
            px_ = _f(order.get('price')) or mid or 0.
            wu = 0.; wh = 0.; wp = 0.; seen = set(); w0 = now - PL.param('flow.window_s', self.cfg)
            for r in self.st['orders'].values():
                if not isinstance(r, dict) or r.get('side') != 'buy' or r.get('external') or float(r.get('placed') or 0) < w0 or r.get('sleeve') in ('liq', 'manual', 'test', 'drill'): continue
                x_ = dict(qty=r.get('qty'), filled=r.get('filled'), final=bool(r.get('final')), final_t=ft.get(r.get('cid')) or (r.get('cancel_t') if r.get('final') else None))
                wh += PT.counted(x_, now, st_) * float(r.get('price') or px_); wu += PT.counted(dict(x_, final_t=None), now, st_) * float(r.get('price') or px_)
                ck = r.get('chase') or r.get('cid')
                if ck not in seen:
                    seen.add(ck); c2 = self.st['chases'].get(r.get('chase')) if r.get('chase') else None
                    wp += (float(c2.get('qty') or 0.) if c2 else float(r.get('qty') or 0.)) * float(r.get('price') or px_)
            if k_ not in seen: wp += float(ch.get('qty') or 0.) * px_
            out['cons'] = dict(id=k_, intended=float(ch.get('qty') or 0.), used=lo, used_hi=hi, children=len(kids), k=PT.k_children(self._wait_h(), slices=self._chase_slices(ch, px_), slack=PL.param('flow.k_slack', self.cfg)),
                               win_used=wu, win_used_hi=wh, win_plan=wp, lot=(lim.min_usd(px_) / px_) if px_ else PT.LOT)
        return out

    def flow_view(self):
        F = self.st.get('flow') or {}; B = F.get('brake') or {}
        return dict(mode=self._en('flow_brake'), eff=self._eff('flow', 'flow_brake'), cycles=F.get('n') or 0, trips=F.get('trips') or 0, last_trip=F.get('trip'), exits_counted_apart=F.get('exits') or 0,
                    ewma=dict(send=round(float(B.get('Es') or 0.), 3), confirm=round(float(B.get('Ec') or 0.), 3), unmatched=round(float(B.get('Eu') or 0.), 3)),
                    turnover=self._turnover(float(self.clock()), _f((self.last_quote or {}).get('mid'))) if self._en('flow_brake') != 'off' else None)

    # ---------- M6: the headroom per sleeve (D8.6) and what the guardian's independent audit reads
    def _books_btc(self):
        """every BTC the books hold for this account: the core, the sleeves' lots, the harvest's, the owner's manual lot"""
        return sum(self._held(s_) for s_ in ('core', 'bid', 'swing', 'lab', 'harvest', 'manual'))

    def _held(self, s):
        if s == 'core': return float(self.st['core'].get('btc') or 0.)
        if s == 'harvest': return self.hv_btc() + self.hv_pending_btc()
        return float((self.st.get(s) or {}).get('lot') or 0.)

    def _open_buys(self):
        """the bot's buys that are not final (sent, acknowledged, unknown, resting, partly filled); a website order is not the bot's"""
        return [r for r in self.st['orders'].values() if isinstance(r, dict) and not r.get('final') and not r.get('external') and r.get('side') == 'buy']

    @staticmethod
    def _rest_btc(r):
        """what an open buy can still add: its unfilled rest, a stop-buy at full size"""
        q_ = float(r.get('qty') or 0.); return q_ if r.get('stop') else max(q_ - float(r.get('filled') or 0.), 0.)

    def _owner_cap(self, mid):
        """the owner's exposure cap of this account, H of M6 and check 9: dict(cap: dollars, room: what the Risk Authority left under it, since: the BTC
        bought since that decision), or None when no cap below the physical limit is set (the physical 100% gets no headroom). since is
        counted from the BTC the authority itself counted (rk['btc'], the exchange's total): the books now, or the exchange's total when that is
        more, beyond it. V0.11 S2B second fix round: it was counted from the BTC in the books when the decision was first seen here, so a buy
        that filled between the decision and that look was in neither number, and a second buy passed the cap. A decision without the field
        (an engine before it) is counted that way still. The cap is the authority's own number (risk.py cap_usd). Its room (max_buy_usd) is the cap less the BTC VALUE only: open
        orders are not in it, so an exposure that counts them is compared with the cap itself, never with 'exposure + room' (the first build
        did, and every resting buy older than one risk decision cancelled out of the comparison). A decision without cap_usd (an engine before
        it): the account's BTC value when the decision was first seen + its room."""
        rk = (self.plan or {}).get('risk') if isinstance(self.plan, dict) else None
        mb = _f(rk.get('max_buy_usd')) if isinstance(rk, dict) else None
        if mb is None or self._cap_why() is not None: return None          # (V0.11 S2B third fix round: a decision for other money has no amount for this one)
        H = self.__dict__.setdefault('_cap_seen', {}); k = (rk.get('t'), mb)
        if H.get('k') != k:
            tot = _f(((self.last_bal or {}).get('BTC') or {}).get('total')); btc = self._books_btc()
            H.clear(); H.update(k=k, btc0=btc, cap=(btc if tot is None else tot) * mid + mb)
        c = _f(rk.get('cap_usd')); b_ = _f(rk.get('btc')); bk = self._books_btc(); tot = _f(((self.last_bal or {}).get('BTC') or {}).get('total'))
        return dict(cap=H['cap'] if c is None else c, room=mb, since=max(bk - H['btc0'] if b_ is None else max(bk, tot or 0.) - b_, 0.))

    def _cap_none(self):
        """V0.11 S2B second fix round: does what is there say that no owner's cap applies to this account: a decision of the Risk Authority that says so
        (cap_set False), or the authority switched off (its part of the plan 'off', or live.safety.risk_gate off here). A plan that has not arrived,
        a bar whose decision failed, or a cap that is set while this account's share is not known yet, is no such answer."""
        if not self.safe('risk_gate', True): return True
        pl = self.plan if isinstance(self.plan, dict) else {}; pa = pl.get('parts'); rk = pl.get('risk')
        if isinstance(pa, dict) and pa.get('risk') == 'off': return True
        return isinstance(rk, dict) and rk.get('cap_set') is False

    def _core_room(self, mid, chase=None):
        """V0.11 S2B second fix round (live.safety.core_room_open_buys): the dollars a new order of the core may use under the owner's exposure cap when every
        resting buy fills too: the cap less the BTC held (and never more than the room the Risk Authority left, less the BTC bought since), less
        the open buys of the other sleeves at full size, less every buy S0-10 still holds as lost (its outcome is unknown: once; the core's want
        leaves out its own lost buys apart). Never the core's own order: chase, the chase this order serves; an open core buy of no chase that is
        there (its cancel is not confirmed yet, or a lost one that was found open) can still fill beside the new one, so it counts. Check 9 of the
        gate counts the same buys: without this the core asked for exactly the room that was left, one resting ladder order was enough to deny it
        whole, and the ladder always rests. None when no cap is set: nothing changes then. Returns (dollars, the dollars of those buys)."""
        if self.safe('cap_all_sleeves', True): return self._cap_room(mid, 'core', chase)          # V0.11 S2B third fix round: the one function of every sleeve
        C = self._owner_cap(mid) if self._plan_part('risk', 'risk_gate') else None
        if C is None: return None
        own_ = set(self.st.get('chases') or {}) if chase is None else {chase}
        ob = sum(self._rest_btc(r) * float(r.get('price') or mid) for r in self._open_buys() if not (r.get('sleeve') == 'core' and r.get('chase') in own_))
        ob += sum(self._rest_btc(r) * mid for r in self.st['orders'].values() if isinstance(r, dict) and self._lost_wait(r))
        return max(min(C['cap'] - self._books_btc() * mid, C['room'] - C['since'] * mid) - ob, 0.), ob

    # ---------- V0.11 S2B third fix round: the owner's cap, one function for every sleeve, for check 9 and for the records
    def _cap_money(self):
        """whose money the books are now: the mode and when it started, as risk.read_spot names it in a decision"""
        return f"{self.st.get('mode', 'off')}:{self.st.get('started_at')}"

    def _cap_set_now(self):
        """is a cap below the physical limit set in the owner's settings (cap_cfg, the engine's reading of config 'risk'): True or False; without the
        engine's reading, what the last decision seen here said of it; None when nothing says"""
        fn = getattr(self, 'cap_cfg', None)
        if fn is not None:
            try:
                x = fn() or {}
                return x.get('on') is not False and (float(x.get('pct', 100.)) < 100. or float(x.get('usd') or 0.) > 0)
            except Exception: pass
        return self.__dict__.get('_cap_told')

    def _cap_why(self):
        """live.safety.cap_unknown_waits: why the amount of the owner's cap is not known now, or None (it is known, or no cap applies). Unknown: a decision that
        says a cap is set and gives no amount (no balance when it was made: risk.py), one made for other money (money, acct: the paper balance
        before the click to real money), one whose numbers cannot be read, and none at all while the settings say a cap is set. Until this round
        each of them was read as 'no cap'. A read: it asks nothing and changes nothing."""
        if not self.safe('cap_unknown_waits', True) or not self.safe('risk_gate', True): return None
        pl = self.plan if isinstance(self.plan, dict) else {}; pa = pl.get('parts'); rk = pl.get('risk')
        if isinstance(pa, dict) and pa.get('risk') == 'off': return None
        ok_ = lambda x: x is not None and x == x and abs(x) != float('inf')
        if isinstance(rk, dict) and rk:
            if rk.get('cap_set') is False: self._cap_told = False; return None
            amt = [rk.get(k) for k in ('max_buy_usd', 'cap_usd')]
            if rk.get('cap_set') is True or any(x is not None for x in amt):
                self._cap_told = True
                if rk.get('money') is not None and str(rk['money']) != self._cap_money() or rk.get('acct') is not None and rk['acct'] != self.name:
                    return 'תקרת החשיפה: ההחלטה של רשות הסיכון נעשתה לכסף אחר (מצב קודם של החשבון); ממתינים להחלטה לכסף הזה'
                if not ok_(_f(amt[0])) or amt[1] is not None and not ok_(_f(amt[1])): return 'תקרת החשיפה מוגדרת, אבל הסכום שלה לחשבון הזה עוד לא ידוע; ממתינים להחלטה של רשות הסיכון'
                return None
        return 'תקרת החשיפה מוגדרת ואין החלטה של רשות הסיכון' if self._cap_set_now() else None

    def _cap_miss(self):
        """why check 9 and the headroom cannot compare with the owner's cap (a reason: they fail closed under their own switches), or None: the cap is not
        known (_cap_why), or its decision is older than two bars (cap.decision_max_s). The sizing itself goes on with an old amount less what is held now."""
        w = self._cap_why()
        if w is not None or not self.safe('cap_unknown_waits', True): return w
        rk = (self.plan or {}).get('risk') if isinstance(self.plan, dict) else None
        if not isinstance(rk, dict) or _f(rk.get('max_buy_usd')) is None or not self.safe('risk_gate', True): return None
        import policy as PL
        t = _f(rk.get('t')); t = self.plan_at if t is None else t; age = None if t is None else float(self.clock()) - float(t)
        return None if age is not None and age <= PL.param('cap.decision_max_s', self.cfg) else f"ההחלטה על תקרת החשיפה {'בלי שעה' if age is None else f'בת {age / 60:.0f} דקות'}"

    def _cap_ask(self):
        """the next decision is asked for at the next step, not at the next bar: while the cap of this money is not known (or its decision is two bars old) and
        the balance is read, the engine's risk_fn asks the Risk Authority again for this account (never a decision that blocks because the
        authority itself failed: that one stands until the next bar)"""
        fn = getattr(self, 'risk_fn', None)
        if fn is None or not self.last_bal or not isinstance(self.plan, dict) or not self.safe('cap_unknown_waits', True): return False
        rk = self.plan.get('risk'); rk = rk if isinstance(rk, dict) else {}
        if not self._cap_miss() or (rk and rk.get('cap_set') is None and rk.get('max_buy_usd') is None): return False
        k = (rk.get('money'), self._cap_money()); A = self.__dict__.setdefault('_cap_asked', {}); now = float(self.clock())
        import policy as PL
        if A.get('k') == k and 0 <= now - float(A.get('t') or 0.) < PL.param('cap.ask_s', self.cfg): return False
        A.update(k=k, t=now)
        try: d = fn(self)
        except Exception: self.log('live cap ask', traceback.format_exc()[-300:]); return False
        if not isinstance(d, dict): return False
        self.plan = dict(self.plan, risk=d); return True

    def _cap_base(self, C, mid, mine=None):
        """(the dollars the owner's cap leaves over the BTC held now, before any open buy: below 0 when more is held; the dollars of every buy of the bot that can
        still fill: open ones, a stop-buy at full size, and each one S0-10 holds as lost, once). mine(order): an open buy left out: the order that is replaced"""
        ob = sum(self._rest_btc(r) * float(r.get('price') or mid) for r in self._open_buys() if mine is None or not mine(r))
        ob += sum(self._rest_btc(r) * mid for r in self.st['orders'].values() if isinstance(r, dict) and self._lost_wait(r))
        return min(C['cap'] - self._books_btc() * mid, C['room'] - C['since'] * mid), ob

    def _core_due(self, mid):
        """live.safety.cap_core_first: the dollars V7's core still lacks to its own target, beyond the BTC it holds and its buys that can still fill"""
        if not self.safe('cap_core_first', True) or not (self.cfg.get('sleeves') or {}).get('core', True): return 0.
        w = self._core_owes(self.last_quote, self.st['core'].get('target'))
        if w is None: return 0.
        has = float(self.st['core'].get('btc') or 0.) * mid + sum(self._rest_btc(r) * (float(r.get('price') or mid) if not r.get('final') else mid) for r in self.st['orders'].values()
                                                                 if isinstance(r, dict) and r.get('sleeve') == 'core' and r.get('side') == 'buy' and not r.get('external') and (not r.get('final') or self._lost_wait(r)))
        return max(float(w) * mid - has, 0.)

    def _cap_room(self, mid, sleeve, chase=None, skip=()):
        """live.safety.cap_all_sleeves, the one rule of the owner's cap: (the dollars a buy of this sleeve may use, the dollars of the other buys that were taken
        off for it), or None when no cap is set (nothing changes then). The cap less the BTC held now (and never more than the room the Risk Authority
        left less the BTC bought since), less every other buy of the bot that can still fill, the core's own included, but never the order it
        replaces: chase, the chase this order serves; skip, the ids of the orders it replaces. The core's first sizing (chase None) leaves out
        its own chases' orders, and with cap_core_first the resting range buy, which gives way (_bid takes it back in the same step); the range
        buy leaves room for what the core's target still lacks. 0 while the amount of the cap is not known."""
        if self._cap_why() is not None: return 0., 0.
        C = self._owner_cap(mid) if self._plan_part('risk', 'risk_gate') else None
        if C is None: return None
        chs = self.st.get('chases') or {}; cf = sleeve == 'core' and chase is None and self.safe('cap_core_first', True)
        mine = lambda r: r.get('cid') in skip or (chase is not None and r.get('chase') == chase) or (chase is None and sleeve == 'core' and r.get('sleeve') == 'core' and r.get('chase') in chs) or (cf and r.get('sleeve') == 'bid')
        base, ob = self._cap_base(C, mid, mine)
        if sleeve == 'bid': ob += self._core_due(mid)
        return max(base - ob, 0.), ob

    def _cap_same(self, have, want, px, room, lot):
        """is a resting buy of `have` BTC still the size its sleeve wants (`want`, within 10% as always), or as much of it as the cap leaves (room: dollars with its
        own order left out, None = no cap)? The price moves the room all day: under a difference of one order of the exchange's minimum (lot, dollars)
        the resting order stays, so it is not cancelled and sent again on every move."""
        if want <= 0: return False
        if room is None or have >= .9 * want: return abs(have / want - 1) <= .10
        return (min(want, max(room, 0.) / px) - have) * px < lot

    def _end_now(self, rec):
        """a resting buy whose cancel was just sent, read back in the same step: True when the exchange says it ended (its fills are booked and the balance is
        read again, so its dollars are free for the smaller one); not confirmed: False, the next step's sync goes on with it"""
        if not rec.get('final') and rec.get('cancel_req') and not rec.get('cancel_err'):
            o, _ = self._order_lookup(rec['cid'], rec)
            if o is not None: self._update(rec, o)
            if rec.get('final'):
                try: self.last_bal = self.venue.balances(); self._bal_t = self.clock(); self._need_bal = False; self._bal_n += 1
                except Exception: self._need_bal = True
        return bool(rec.get('final'))

    def _cap_take(self, rec, keep, why):
        """takes a resting buy that is above the owner's cap back, to be sent again with at most `keep` dollars; True when the exchange confirmed it in this step"""
        if rec.get('cap_to') is None:
            u = self._rest_btc(rec) * float(rec.get('price') or 0.); s = rec.get('sleeve'); rec['cap_t'] = self.clock()
            self._event('skip', f"{SLEEVE_HE.get(s, s)}: קנייה של {u:.2f}$ שמחכה בבורסה מוקטנת ל-{keep:.2f}$: {why}", code='size_cut', ctx=dict(sleeve=s, side='buy', want_usd=u, got_usd=keep, parts=['risk_max_buy']))
        rec['cap_to'] = round(keep, 2); self._cancel(rec, why='תקרת החשיפה: ' + why); return self._end_now(rec)

    def _cap_fit(self, mid):
        """the resting buys against the owner's cap, once a step before the sleeves: when all of them filled they would pass it by more than one minimum order (a
        new decision, a cap that was lowered, a fill), the excess is taken back in this order: V7's range buy, the core (its chase sends the rest),
        the lab, the swing, the ladder from its deepest level up. What is taken back is sent again smaller by its own sleeve in the same step when
        the exchange confirms the cancel, else in the step that sees it. The owner's own orders are counted and never touched; no cap: nothing."""
        if not self.safe('cap_all_sleeves', True) or self._cap_why() is not None: return
        C = self._owner_cap(mid) if self._plan_part('risk', 'risk_gate') else None
        if C is None: return
        base, ob = self._cap_base(C, mid); over = ob - base; lot = self.venue.limits().min_usd(mid)
        if over <= lot: return
        deep = [d.get('cid') for d in (self.st.get('harvest') or {}).get('deep') or []]; U = lambda r: self._rest_btc(r) * float(r.get('price') or mid)
        rank = lambda r: ({'bid': 0, 'core': 1, 'lab': 2, 'swing': 3}.get(r.get('sleeve'), 4), -deep.index(r['cid']) if r.get('cid') in deep else 1)
        O = [r for r in self._open_buys() if r.get('sleeve') in ('bid', 'core', 'lab', 'swing', 'harvest')]
        over -= sum(U(r) for r in O if r.get('cancel_req'))
        for r in sorted([r for r in O if not r.get('cancel_req')], key=rank):
            if over <= .01: break
            u = U(r); keep = max(u - over, 0.); over -= u - keep
            self._cap_take(r, keep, f"התקרה ({C['cap']:.2f}$) פחות הביטקוין שמוחזק ופחות הקניות האחרות שמחכות")

    def _cap_step(self, q):
        """once a step, before the sleeves: a cap that is not known is asked for again, and the resting buys are kept under the one that is"""
        w0_ = self._cap_why()
        if self._cap_ask() and w0_ and self._cap_why() is None: self._event('risk', 'רשות הסיכון נשאלה שוב בצעד הזה: הסכום של תקרת החשיפה לחשבון הזה ידוע עכשיו')
        self._cap_fit(float(q['mid']))

    def _cap_again(self, rec, sleeve, price, exp):
        """a resting buy of the range buy or the swing that the owner's cap took back (rec['cap_to']) and that has ended: the rest of it, sent again at the same
        price until the same time (exp, seconds) with what the cap leaves now. Returns the new record, 'wait' (asked again in the next step) or
        None (no room for a minimum order, or its time is over: the sleeve goes on with what it holds)"""
        if rec.get('cap_to') is None or rec.get('replaced'): return None
        q = self.last_quote or {}; lim = self.venue.limits(); left = max(float(rec.get('qty') or 0.) - float(rec.get('filled') or 0.), 0.); R = self._cap_room(float(q['mid']), sleeve)
        if self._cap_why() is not None and self.clock() < exp - 300: return 'wait'
        qty = lim.qty(left if R is None else min(left, R[0] / price))
        if self.clock() < exp - 300 and lim.ok(qty, price):
            nr = self._place(sleeve, 'buy', qty, price, tif='GTD', expire_ms=exp * 1000)
            if nr: rec['replaced'] = True; return nr
            if self._waits(sleeve) or (not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True)): return 'wait'
        elif R is not None: self._block('cap_room', f"{SLEEVE_HE.get(sleeve, sleeve)}: אין מקום לקנייה מתחת לתקרת החשיפה ({R[0]:.2f}$ אחרי {R[1]:.2f}$ של קניות אחרות והיעד של הליבה; המינימום {lim.min_usd(price):.2f}$)", sleeve=sleeve, side='buy', want_usd=left * price, got_usd=0.)
        rec['replaced'] = True; return None

    def _sleeve_plan(self, q):
        """the planned notional now, in dollars, of the approved sleeves beside the core and the harvest (M5 c and M6: "the approved sleeves' planned
        notional"): the range buy's own amount while its window rests in the plan, the swing's share of the account while a signal above its
        threshold or a position is there (only when it trades this account), the lab's target share. A sleeve that is off plans nothing."""
        out = dict(bid=0., swing=0., lab=0.); sl_ = self.cfg.get('sleeves') or {}; pl = self.plan if isinstance(self.plan, dict) else {}
        eq = float(self.eq_used(q) or 0.); dl = self.dial(); tw = pl.get('twin') or {}; tb = tw.get('bid') or {}
        n_, v_ = _f(tb.get('notional')), _f(tw.get('value'))
        if sl_.get('bid', True) and tb.get('state') == 1 and n_ and v_: out['bid'] = min(max(n_ / v_, 0.), 1.) * eq * dl
        sw = pl.get('swing') or {}; p_ = _f(sw.get('p')); live_ = self.st.get('mode') == 'live'
        if sl_.get('swing', True) and (not live_ or self.swing_state()['real']) and ((p_ is not None and p_ >= float(sw.get('theta') or .65)) or self.st['swing'].get('state') not in (None, 'idle')):
            out['swing'] = (float(self.safe('swing_max_share', 0) or 0) or 1.) * eq * dl
        L = self.st['lab']; cap_ = float(self.safe('lab_share_cap', 0) or 0)
        if sl_.get('lab', True):
            t_ = sum(min(1., max(0., float(x or 0.))) for i_, x in (L.get('targets') or {}).items() if i_ in (self.cfg.get('lab_rules') or [])) * float(L.get('share') or 0.) * dl
            out['lab'] = (min(t_, cap_ * dl) if cap_ > 0 else t_) * eq
        return out

    def _explained(self, q, mid, cap, keep=False):
        """{sleeve: BTC} of the core and of the range buy, the swing and the lab that the plan explains (condition (ii) of M6). What it explains
        now is min(its target or planned notional, the owner's cap); what it explained at an earlier decision stays explained
        while it is still there (held or resting): the BTC was bought inside the plan and the cap, and only the price moved since, or an exit
        toward a lower target is under way. So a plan that sits at the cap by design is no breach however the price drifts, and an order
        nothing explained never becomes explained. BTC the core takes over with no order of its own (the owner's manual lot, a lot of a sleeve too
        small to sell: the books count both) comes explained. keep: this step's values are kept in the books (st['hr'], persisted with them);
        the first look of a cap, or of a new start of the account, takes what is held as explained."""
        A = self._sleeve_plan(q); want = self._core_want(q); room_ = max(cap, 0.) / mid; H = self.st.get('hr'); out = {}; now = float(self.clock())
        if not isinstance(H, dict) or H.get('from') != self.st.get('started_at'): H = None
        if self.st.get('core_mode') == 'experiment': want = min(want or 0., float((self.st.get('experiment') or {}).get('budget_usd') or 0.) / mid)
        lo_ = self.st.get('leftover') or {}; mv = float(lo_.get('merged_btc') or 0.) + float(lo_.get('hv_merged_btc') or 0.)
        now_ = dict(core=min(want or 0., room_), **{k: min(v / mid, room_) for k, v in A.items()}); O = self._open_buys()
        for s, x in now_.items():
            h_ = self._held(s); was = _f((H or {}).get(s))
            if was is not None and s == 'core': was += max(mv - float(H.get('mv') or 0.), 0.) + sum(float(a.get('btc') or 0.) for a in self.st.get('adopted') or [] if float(a.get('t') or 0.) > float(H.get('t') or 0.))
            out[s] = max(x, h_ if was is None else min(was, h_ + sum(self._rest_btc(r) for r in O if r.get('sleeve') == s)))
        if keep: self.st['hr'] = dict({k: round(v, 8) for k, v in out.items()}, mv=round(mv, 8), t=now, **{'from': self.st.get('started_at')})
        return out

    def _headroom_ctx(self, order=None, keep=False):
        """M6: the caps set below the physical limit, each with its exposure (books + every open buy at full size, stop-buys included), its largest
        single order and the plan's explained exposure: the owner's exposure cap (when set) for the whole account and, less the sleeves'
        budgets, as the core's share; the harvest's budget while it trades real money. The physical 100% cap gets no headroom. The explained
        side holds the core and the sleeves (_explained), the harvest within its budget, the books' manual lot, and the owner's own page and
        test orders."""
        q = self.last_quote or {}; mid = _f(q.get('mid'))
        if not mid: return None
        lim = self.venue.limits() if self.venue is not None else Limits(None)
        lot_usd = lim.min_usd(mid); O = self._open_buys(); usd_ = lambda r: self._rest_btc(r) * float(r.get('price') or mid)
        def ob(*s): return sum(usd_(r) for r in O if not s or r.get('sleeve') in s)
        caps = {}; of = {}
        hv_ = self.st.get('harvest') or {}; hv_b = 0.; hv_mo = 0.; hv_x = self._held('harvest') * mid + ob('harvest')
        if hv_.get('mode') == 'real' and _f(hv_.get('budget')):
            hv_b = float(hv_['budget'])
            hv_mo = max([float(r.get('qty') or 0.) * float(r.get('price') or mid) for r in O if r.get('sleeve') == 'harvest'] + [lot_usd * 1.1])
            caps['harvest'] = dict(cap_usd=hv_b, mo_usd=round(hv_mo, 2), exp_usd=round(hv_x, 2), expl_usd=hv_b, hard=True)
            of['harvest'] = ['harvest']
        C = self._owner_cap(mid)
        if C is None:
            # no cap: nothing to explain; the next cap starts from what is held then. V0.11 S2B second fix round: only when what is there says so
            # (_cap_none). Every new process steps before its first plan, and a missing plan counted as 'no cap': the memory was lost at every
            # start, everything held became explained, and an excess the guardian had just found was gone from its audit
            if keep and self._cap_none(): self.st.pop('hr', None)
        else:
            H0_ = self.st.get('hr'); H0_ = H0_ if isinstance(H0_, dict) and H0_.get('from') == self.st.get('started_at') else {}
            X = self._explained(q, mid, C['cap'], keep)
            exp_a = self._books_btc() * mid + ob(); exp_c = self._held('core') * mid + ob('core')
            mo_c = max([lot_usd, float(self.cfg.get('max_order_usd') or 0.)] + [usd_(r) for r in O if r.get('sleeve') != 'harvest'])        # the largest order the bot can send, or has open
            # V0.11 S2B third fix round (the owner session's answer to M6's letter): what the plan explains is cut at the cap for the whole account, the core's
            # part, the lots and the resting buys together: the sum passed the cap by the ladder's share, and an extra buy inside that share
            # was not found. The owner's own orders of the page stand beside it (the cap is then what they leave), and what was explained before
            # and is still held or resting stays explained (all, BTC, kept with the sleeves' own memory): the price may take it above the cap
            man_ = self._held('manual') * mid + ob('manual', 'test', 'drill'); now_ = max(exp_a - man_, 0.); was_ = _f(H0_.get('all'))
            if was_ is not None: was_ += sum(float(a.get('btc') or 0.) for a in self.st.get('adopted') or [] if float(a.get('t') or 0.) > float(H0_.get('t') or 0.))
            kept_ = now_ if was_ is None else min(was_ * mid, now_)
            tot_ = min(sum(X.values()) * mid + min(hv_x, hv_b), max(C['cap'] - man_, kept_)); expl_a = tot_ + man_
            if keep and isinstance(self.st.get('hr'), dict): self.st['hr']['all'] = round(tot_ / mid, 8)
            caps['acct'] = dict(cap_usd=round(C['cap'], 2), mo_usd=round(max(mo_c, hv_mo), 2), exp_usd=round(exp_a, 2), expl_usd=round(expl_a, 2), kept_usd=round(min(kept_, tot_) + man_, 2))
            caps['acct:core'] = dict(cap_usd=round(C['cap'] - hv_b, 2), mo_usd=round(mo_c, 2), exp_usd=round(exp_c, 2), expl_usd=round(X['core'] * mid, 2))
            of['core'] = ['acct:core']; of.setdefault('harvest', []).append('acct')
            for s_ in ('manual', 'test', 'bid', 'swing', 'lab'): of[s_] = ['acct']
        return dict(caps=caps, of=of, lot_usd=round(lot_usd, 2))

    def _headroom_pub(self):
        """M6: what the guardian's audit reads beside its own exchange reader (the explained side only: the exposure side is the venue's): the caps
        set below the physical limit with their largest order and the plan's explained exposure, the manual lot, the executor's booted stamp
        (None until this process's first sync read every order: a stamp of the process before says nothing about this one)"""
        if self._en('headroom') == 'off': self.st.pop('hr', None); return          # turned on again later, it starts from what is held then
        H = self._headroom_ctx(keep=True) or {}
        self.st['headroom_pub'] = dict(t=round(self.clock()), booted_t=getattr(self, '_booted_t', None), caps=H.get('caps') or {}, lot_usd=H.get('lot_usd'),
                                       manual_btc=round(float((self.st.get('manual') or {}).get('lot') or 0.), 8), ext_btc=0., mid=_f((self.last_quote or {}).get('mid')))

    def headroom_view(self):
        H = self.st.get('headroom_pub') or {}
        return dict(mode=self._en('headroom'), eff=self._eff('exposure', 'headroom'), caps=H.get('caps'), t=H.get('t'), booted_t=H.get('booted_t'))

    # ---------- X4 (L2d): the fee watchdog, from fills only
    def _fee_watch(self, rec, o, delta, px, fee_d):
        """L2d: every fill the executor books, counted per {resting, taker} x {weekday, weekend}; a fill whose own fee fields show feeAmount > 0 or
        tradingFeeBalanceAmount > 0 is the measured fee leaving 0% (the venue's Terms can make zero-fee pricing revocable): a record and, once a UTC day, an
        alert with the exit checklist's L2 meaning (enforce.venue on). It never changes an order."""
        if self._en('venue') == 'off' or delta <= 1e-12: return
        import venuewatch as VW
        F = self.st.setdefault('fee_watch', {})
        why = VW.fee_fill(F, o.get('fee_raw') or rec.get('fee_raw'), fee_d, delta * float(px or 0.), bool(rec.get('rest')) if rec.get('rest') is not None else rec.get('tif') not in ('IOC',), self.clock())
        if not why: return
        F['n'] = int(F.get('n') or 0) + 1
        d = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        self._block('venue_l2d', f"שומר העמלה: {VW.HE['l2d']} ({why})", sleeve=rec.get('sleeve') or '*', side=rec.get('side') or '*', key=('venue_l2d', d), every=86400., extra=dict(cid=rec.get('cid'), why=why))
        if F.get('told') != d and self._en('venue') == 'on':
            # VEN Q5: L2d re-runs the cost model and alerts; unlike L2a-L2c it freezes nothing ("it never changes an order")
            F['told'] = d; self._event('warn', f"⚠️ שומר העמלה: {VW.HE['l2d']} ({why}). העלויות בדף העלויות מחושבות מהעמלה שנמדדה; שום פקודה לא משתנה בגלל זה.", push=True, code='venue_l2')

    def _update(self, rec, o):
        """what the exchange says of one order, into the books. V0.11 stage 2 (S2C, M8 rule 4, live.safety.event_order): whole or not at all. What the
        exchange returns is cumulative, so an event that failed to apply leaves the order and the books as they were (rec['ev_q'] counts
        it) and the next read applies it with everything after it, in one piece: a later fill or cancel is never applied on top of a failed
        one. Journal lines, life records and messages are written after the books, once. An event that fails EV_TRIES times in a row (12, about
        the two minutes an exit may wait) is applied as in stage 1 (nothing may hold an order for good) and says so. Returns False when the event was not applied."""
        if not o: return
        if self._en('order_fsm') != 'off': self._fsm_note(rec, o)
        if (self.__dict__.get('_tx') is not None or not self.safe('event_order', True)
                or (abs(float(o.get('filled') or 0.) - float(rec.get('filled') or 0.)) <= 1e-12 and float(o.get('fee') or 0.) <= float(rec.get('fee_seen') or 0.) + 1e-12
                    and o.get('status') == rec.get('status'))): return self._update0(rec, o)
        r0 = copy.deepcopy(rec); s0 = copy.deepcopy({k: v for k, v in self.st.items() if k not in TX_SKIP}); nb_ = self._need_bal; jr_ = copy.copy(self.__dict__.get('_jr_cred')); self._tx_id = threading.get_ident(); W = self._tx = []
        try: self._update0(rec, o)
        except Exception as e:
            self._tx = None; n_ = int((r0.get('ev_q') or {}).get('n') or 0) + 1
            _put_back(rec, r0); _put_back(self.st, dict(s0, **{k: self.st[k] for k in TX_SKIP if k in self.st})); self._need_bal = nb_; self._jr_cred = jr_          # (S2C fix round: what journal.csv already holds of it is not used up either: _jr_take)
            rec['ev_q'] = dict(n=n_, t=round(self.clock()), err=f'{type(e).__name__}: {e}'[:160], status=o.get('status'), filled=o.get('filled'))
            self.log('live event', traceback.format_exc()[-500:])
            if n_ == 1: self._sync_fail = self.__dict__.get('_sync_fail') or 'book'          # as in stage 1, where the failure ended the step's sync: no new buy in this step ('book': the orders themselves were read, _boot_relink)
            if n_ in (1, 10): self._event('warn', f"רישום אירוע של פקודה {rec.get('cid')} נכשל ({rec['ev_q']['err'][:80]}); הספרים נשארו כמו שהיו והאירוע יירשם שוב בקריאה הבאה", push=True)
            if n_ < EV_TRIES: return False
            rec.pop('ev_q', None); self._event('error', f"אירוע של פקודה {rec.get('cid')} נכשל {n_} פעמים ונרשם חלקית; בדוק את היתרה מול הספרים", push=True)
            return self._update0(rec, o)
        self._tx = None; q_ = rec.pop('ev_q', None)
        for f_, a_, k_ in W:
            try: f_(*a_, **k_)
            except Exception: self.log('live record', traceback.format_exc()[-300:])
        if q_ and rec.get('old_fill') != r0.get('old_fill'): self._event('fix', f"האירוע של פקודה {rec.get('cid')} שהרישום שלו נכשל {q_.get('n')} פעמים נקרא שוב, והמילוי שבו לא נרשם בספרים (היתרה בבורסה לא מכילה אותו). בדוק באתר", push=True)
        elif q_: self._event('fix', f"האירוע של פקודה {rec.get('cid')} שנכשל {q_.get('n')} פעמים נרשם עכשיו במלואו")

    def _update0(self, rec, o):
        was_ = bool(rec.get('final')); new = float(o.get('filled') or 0.); old_ = float(rec.get('filled') or 0.)
        st_regress = rec.get('final') and o.get('status') not in ('filled', 'cancelled', 'expired', 'rejected')
        if self.safe('fills_monotonic', True) and (new < old_ - 1e-12 or st_regress):
            # 9.9.6: an older snapshot that arrives after a newer one (a lagging archive read, a retry): the filled quantity never goes down
            # and a final order does not become open again here (_sync reopens one only when the exchange lists it open). 9.9.5 wrote the
            # lower number, and the next snapshot counted the same fill a second time.
            rec['stale_snapshots'] = int(rec.get('stale_snapshots') or 0) + 1
            if new < old_: new = old_
            o = dict(o, avg=rec.get('avg') or o.get('avg'), fee=max(float(o.get('fee') or 0.), float(rec.get('fee_seen') or 0.)))     # its average and fee are older too
            if st_regress: o = dict(o, status=rec.get('status'))
        delta = new - old_
        fee_now = float(o.get('fee') or 0.)
        if self.safe('fills_monotonic', True): fee_now = max(fee_now, float(rec.get('fee_seen') or 0.))     # 9.9.6: a fee is booked once (9.9.5 booked it again after an old snapshot)
        fee_d = max(fee_now - float(rec.get('fee_seen') or 0.), 0.); rec['fee_seen'] = fee_now
        if o.get('fee_ccy') == 'BTC': fee_d = fee_d * float(o.get('avg') or rec.get('price') or 0.)
        if o.get('fee_ccy') == 'BTC' and rec['side'] == 'buy':
            fb = float(o.get('fee') or 0.)
            if self.safe('fills_monotonic', True): fb = max(fb, float(rec.get('fee_btc') or 0.))
            delta -= max(fb - float(rec.get('fee_btc') or 0.), 0.); rec['fee_btc'] = fb
        if rec.get('status') == 'unknown' and o.get('status') not in (None, 'unknown', 'sent'): self._flow_note('resolved', rec)      # V0.11 S2B (M5): an unknown send found: its ack
        rec.update(status=o['status'], avg=o.get('avg') or rec.get('avg'), fee=o.get('fee') or rec.get('fee'), final=o['status'] in ('filled', 'cancelled', 'expired', 'rejected'))
        rec['filled'] = new; lf_ = self.safe('late_fill_book', True)
        if rec['final'] and rec.get('final_t') is None and lf_: rec['final_t'] = round(float(self.clock()), 1)      # V0.11 stage 2 (S2C): when its end was first seen (_settle_due)
        if o.get('created') and not rec.get('created'): rec['created'] = o['created']          # 9.9.3: the exchange's create time, for later archive lookups
        if delta > 1e-12 and not rec.get('first_fill_at'): rec['first_fill_at'] = self.clock()
        if fee_d > 1e-9 and float(rec.get('fee_hidden') or 0.) > 0:
            # V0.02: a fee the balance check already booked (the exchange had not reported it yet) is not booked a second time when it is reported
            t_ = min(fee_d, float(rec['fee_hidden'])); rec['fee_hidden'] = float(rec['fee_hidden']) - t_; fee_d -= t_
        if delta <= 1e-12 and fee_d > 1e-9 and new > 0 and self.safe('late_fee', True): self._late_fee(rec, fee_d)    # 9.9.3: a fee shown a poll after its fill
        if rec.get('sleeve') == 'harvest' and rec['final'] and not rec.get('hv_done') and delta <= 1e-12: rec['hv_done'] = True; self._hv_final(rec)
        if rec['final'] and new > 0 and not rec.get('filled_at'): rec['filled_at'] = self.clock()
        if o.get('fee_raw'): rec['fee_raw'] = o['fee_raw']
        if delta > 1e-12:
            px = o.get('avg') or rec.get('price') or 0.
            if self.safe('fill_piece_px', True) and o.get('quote'):
                # V0.06: each new piece of a partial fill at its own price (the change of the cumulative quote over the change of the
                # cumulative amount); until V0.05 every piece was booked at the order's average so far
                q0 = rec.get('quote_seen')
                if q0 is None and new - delta <= 1e-12: q0 = 0.
                if q0 is not None:
                    p_ = (float(o['quote']) - float(q0)) / delta
                    if p_ > 0 and (not px or abs(p_ / px - 1) < .2): px = p_       # a piece far from the average is a data error: the average stays
            if o.get('quote'): rec['quote_seen'] = float(o['quote'])
            if self._old_fill_unsupported(rec, delta, old_):
                # V0.08: a fill of an order from before this start, long ago, that the balance does not hold (13.12: two harvest buys of 3.12,
                # left open by an install that stopped on 29.11, filled while another bot ran and was sold by it; V0.07 made lots of them and
                # booked a loss that never happened in this bot). Nothing goes into the books; the event says why.
                rec['old_fill'] = dict(qty=round(delta, 8), px=round(float(px or 0), 2), seen=self.clock())
                sent_ = time.strftime('%Y-%m-%d', time.gmtime(float(rec.get('created') or rec.get('placed') or self.clock())))
                self._event('fix', f"מילוי ישן של פקודה מלפני ההפעלה ({'קנייה' if rec['side'] == 'buy' else 'מכירה'} {delta:.8f} BTC ב-{float(px or 0):,.1f}$, נשלחה ב-{sent_}) "
                            'לא נרשם בספרים: היתרה בבורסה לא מכילה אותו, כנראה עותק אחר של הבוט כבר טיפל בו.', push=True)
                if rec.get('sleeve') == 'harvest' and rec['final'] and not rec.get('hv_done'): rec['hv_done'] = True; self._hv_final(rec)     # no lot (nothing filled in its books)
                return
            jq_ = self._jr_take(rec, delta)              # V0.11 (S0-01): a fill journal.csv already holds is booked, not written a second time
            h0_ = tuple(float(rec.get(k_) or 0.) for k_ in ('hv_q', 'hv_usd', 'hv_fee')) if was_ and rec.get('hv_done') else None; l0_ = float((self.st.get(rec.get('sleeve')) or {}).get('lot') or 0.) if rec.get('sleeve') in ('bid', 'swing') else 0.
            self._apply_fill(rec, delta, px, fee_d, **({} if jq_ is None else dict(jq=jq_))); self._need_bal = True
            if was_ and lf_: self._late_home(rec, delta, px, h0_, l0_)     # V0.11 stage 2 (S2C, live.safety.late_fill_book): it shows after the order's end
            self._flow_note('fill', rec, new=new)        # V0.11 stage 2 (S2B, M5): a fill message (beyond the order's quantity: an echo)
            try: self._fee_watch(rec, o, delta, px, fee_d)          # V0.11 stage 2 (S2B, X4 L2d): the fee watchdog, from the fill's own fee fields
            except Exception: self.log('live fee watch', traceback.format_exc()[-300:])
            if jq_ is None or jq_ > 1e-12: self._life(rec, 'fill', qty=round(delta, 8), px=round(float(px), 2), fee_usd=round(fee_d, 6), fee_raw=o.get('fee_raw'), maker=rec.get('rest'), cum=round(new, 8))
            if rec.get('sleeve') == 'harvest' and rec['final'] and not rec.get('hv_done'): rec['hv_done'] = True; self._hv_final(rec)
        if rec.get('final') and not rec.get('life_final'):
            rec['life_final'] = True; self._life(rec, 'final', status=rec.get('status'), filled=round(new, 8), avg=rec.get('avg'), fee=rec.get('fee'), note=str(rec.get('note') or o.get('reject') or '')[:160] or None)

    def _maker_of(self, fr):
        """Maker or taker from a fill's fee rate. 9.9.3: against the declared pair (below the middle of maker and taker = maker); with one
        declared rate only, a live fill is unknown (None): 9.9.2 compared it with that same rate and called every fill maker."""
        if fr is None: return None
        fees = self.st.get('fees') or [.0025, .0025]; fm, ft = float(fees[0]), float(fees[-1])
        if ft > fm + 1e-9: return bool(fr < (fm + ft) / 2)
        if self.safe('fee_pair_known', True) and self.st.get('mode') == 'live' and not self.st.get('fees_known'): return None
        return bool(fr <= fm + .0001)

    def _late_fee(self, rec, fee):
        """9.9.3 (K9): a fee the exchange reports a poll after the executed amount (9.9.2 moved fee_seen on and never booked it): into the harvest
        lot's cost or its sale, the cost record of the order, the journal (kind 'fee') and the flow check."""
        s = rec.get('sleeve'); rec['fee_late'] = round(float(rec.get('fee_late') or 0.) + fee, 8)
        if self.twin_feed is not None: self._twin_note(s, 0., 0., float(fee or 0.))          # V0.11 stage 2 (S2E)
        if s == 'harvest':
            if not rec.get('hv_done'): rec['hv_fee'] = rec.get('hv_fee', 0.) + fee
            else:
                R = (self.st.get('harvest') or {}).get('real')
                if R:
                    L = HV.Ladder(state=R); L.cash -= fee
                    if rec['side'] == 'buy':
                        lot = next((l for l in L.lots if l['id'] == rec.get('hv_lot_made')), None)
                        if lot is not None: lot['amt'] += fee
                    else:
                        c_ = next((c for c in reversed(L.closed) if c.get('id') == rec.get('hv_lot')), None)
                        if c_ is not None:
                            c_['usd'] = round(float(c_.get('usd') or 0.) - fee, 6)
                            if c_.get('amt'): c_['pnl'] = (float(c_['amt']) + c_['usd']) / float(c_['amt']) - 1
                    R.update(L.dump())
        for c in reversed(self.st.get('costs') or []):
            if c.get('cid') == rec['cid']:
                c['fee'] = round(float(c.get('fee') or 0.) + fee, 6); n_ = float(c.get('qty') or 0.) * float(c.get('px') or 0.)
                if n_ > 0: c['fee_rate'] = round(c['fee'] / n_, 6); c['maker'] = self._maker_of(c['fee'] / n_)
                break
        if self.st.get('mode') == 'live': self.st.setdefault('flow_fills', []).append((-fee, 0., rec.get('cid'), 0.))
        self._cash0_add(-fee, 0.)
        self._journal(kind='fee', sleeve=s, side=rec['side'], qty=0, price='', usd='', fee=round(fee, 6), cid=rec['cid'], cycle=rec.get('cycle') or '', note='עמלה שדווחה אחרי המילוי')

    def _jr_take(self, rec, delta):
        """V0.11 (S0-01, safety.wal_place): the part of this new fill to write to journal.csv and orders_life.jsonl (None = all of it, as V0.10).
        An order sent by an earlier run can have fills that run wrote to those files but never saved in the books: it stopped before the end of
        its step (the books were written before the send, with nothing filled), or the books came from an older copy (state_gens). The fill
        is booked again now (the books need it) but not written a second time (stats() and the cost report read the journal)."""
        if not self.safe('wal_place', True) or not (rec.get('cid') in (getattr(self, '_boot_cids', None) or ()) or rec.get('recovered')): return None
        J = self.__dict__.get('_jr_cred')
        if J is None:
            J = self._jr_cred = {}; bf_ = getattr(self, '_boot_filled', None) or {}
            for c_, q_ in self._jr_sums().items(): J[c_] = q_ - float(bf_.get(c_) or 0.)
        cid = rec.get('cid'); cr = float(J.get(cid) or 0.)
        if cr <= 1e-12: return None
        sk = min(delta, cr); J[cid] = cr - sk; left = delta - sk
        return left if left > max(1e-12, .01 * delta) else 0.

    def _jr_sums(self):
        """V0.11: the BTC of the 'fill' rows of each order id in the last 4 MB of journal.csv"""
        out = {}; p = f'{self.dir}/journal.csv'
        try:
            with open(p, encoding='utf-8', newline='') as f_: cols = next(csv.reader([f_.readline()]))
            ic, ik, iq = cols.index('cid'), cols.index('kind'), cols.index('qty'); sz = os.path.getsize(p)
            with open(p, 'rb') as f_:
                if sz > 4_000_000: f_.seek(sz - 4_000_000)
                f_.readline(); data = f_.read().decode('utf-8', 'replace')
            for row in csv.reader(data.splitlines()):
                if len(row) > max(ic, ik, iq) and row[ik] == 'fill' and row[ic]:
                    try: out[row[ic]] = out.get(row[ic], 0.) + abs(float(row[iq] or 0.))
                    except ValueError: pass
        except Exception: pass
        return out

    def _apply_fill(self, rec, delta, px, fee=0., jq=None):
        s = rec['sleeve']; sign = 1 if rec['side'] == 'buy' else -1
        if self.twin_feed is not None: self._twin_note(s, sign * delta, float(px or 0.), float(fee or 0.))          # V0.11 stage 2 (S2E)
        if s == 'core': self.st['core']['btc'] = max(self.st['core']['btc'] + sign * delta, 0.)
        elif s == 'test' and rec.get('verify') and self.safe('verify_books', True):
            # V0.11 (S0-01, safety.verify_books): a fill of the execution check's test orders is the core's (if the sell-back fails, the core holds
            # the BTC and trades it to its target; V0.10 left it outside every book: orphan BTC and a balance mismatch)
            self.st['core']['btc'] = max(self.st['core']['btc'] + sign * delta, 0.); self.st['core']['pending'] = True
        elif s in ('bid', 'swing'):
            x_ = float(self.st[s].get('lot', 0.) or 0.) + sign * delta; self.st[s]['lot'] = max(x_, 0.)
            if x_ < -1e-12 and sign < 0 and self.safe('lost_sell_book', True) and self._lost_sib(rec): self._sale_to_core(rec, -x_, px)     # V0.11 (B1 fix round)
        elif s in ('manual', 'stale'):                   # 8.2.1: an old order of the bot that fills before its cancel lands counts like a manual one
            if sign > 0:
                self.st['manual']['lot'] += delta
                # 9.9.18: bitcoin the user bought with the bot's own page ("manual order") is his decision and stays his: the core does not take it
                if s == 'manual' and str(rec.get('cid') or '').startswith('blma'): self.st['manual']['keep'] = float(self.st['manual'].get('keep') or 0.) + delta
            else:                                   # a manual sale takes the manual lot first, then the core
                m = min(self.st['manual']['lot'], delta); self.st['manual']['lot'] -= m; self.st['core']['btc'] = max(self.st['core']['btc'] - (delta - m), 0.)
                self.st['manual']['keep'] = min(float(self.st['manual'].get('keep') or 0.), self.st['manual']['lot'])
        elif s == 'lab': self.st['lab']['lot'] = max(self.st['lab'].get('lot', 0.) + sign * delta, 0.)
        elif s == 'harvest':                                              # 8.1: kept on the order until it is final; the lot is made or closed then
            rec['hv_q'] = rec.get('hv_q', 0.) + delta; rec['hv_usd'] = rec.get('hv_usd', 0.) + delta * px; rec['hv_fee'] = rec.get('hv_fee', 0.) + fee
        elif s == 'liq': pass
        try:                                                             # 7.8: what each fill really cost against the price when it was sent
            fr = fee / (delta * px) if delta * px > 0 else None; mk_ = self._maker_of(fr)
            self.st['costs'] = (self.st['costs'] + [dict(t=round(self.clock()), sleeve=s, side=rec['side'], qty=round(delta, 8), px=round(px, 2), mid=rec.get('mid'), fee=round(fee, 6), fee_raw=rec.get('fee_raw'),
                                                        fee_rate=None if fr is None else round(fr, 6), maker=mk_, post_only=bool(rec.get('post_only')), mode=self.st.get('mode'),
                                                        cid=rec.get('cid'), arr=rec.get('arr'), cycle=rec.get('cycle'), rest=rec.get('rest'))])[-1000:]
            if self.safe('exec_measure_v2', True):
                # V0.11 F4 (FB-19): the mid when this fill was seen (a level order's benchmark), the send mid's age and source, and a chase or not
                self.st['costs'][-1].update(mid_fill=(self.last_quote or {}).get('mid'), mid_age=rec.get('mid_age'), mid_src=rec.get('mid_src'), chase=bool(rec.get('chase')), limit=rec.get('price'))
            if rec.get('post_only') and mk_ is not None: self.st['post_only']['maker' if mk_ else 'taker'] = self.st['post_only'].get('maker' if mk_ else 'taker', 0) + 1
        except Exception as e_:
            if self.safe('plan_parts_gate', True): self._costs_err(e_)       # V0.11 (S0-15): counted and said, not lost in silence
        self.st.setdefault('churn_fill', {})[s] = self.clock()                 # V0.02: a fill of this sleeve (the churn count needs none in the hour)
        if s in LS_SLEEVES and self.st.get('mode') == 'live' and isinstance(self.st.get('loss_stop'), dict) and self._ls_mode() != 'off':
            # V0.11 F4 (FB-16): a sleeve fill for the loss stop's interval (as the core's growth index does)
            fl_ = self.st['loss_stop'].setdefault('fills', []); fl_.append((round(sign * delta, 10), round(float(px), 4), round(float(fee), 6))); del fl_[:-500]
        if s in LS_SLEEVES and self.st.get('mode') == 'live' and (self._en('sleeve_ctl') != 'off' or self._en('harm') != 'off'):
            fl_ = self._ctl().setdefault('fills', []); fl_.append([s, round(sign * delta, 10), round(float(px), 4), round(float(fee), 6)]); del fl_[:-500]      # V0.11 stage 2 (S2C, T1/T5)
        if self.st.get('mode') == 'live':                                # 9.9.3: known fills, for the deposit/withdrawal check
            self.st.setdefault('flow_fills', []).append((-sign * delta * px - fee, sign * delta, rec.get('cid'), delta * px))      # V0.02: and which fill, of what value
        self._cash0_add(-sign * delta * px - fee, sign * delta)
        if s in ('core', 'bid') and isinstance(self.st.get('core_idx'), dict) and self.safe('div_core_only', True):
            # V0.11 (S0-12): a fill of V7's own part, for its growth index (_core_ratio): the BTC it moved, its price and its fee
            fl_ = self.st['core_idx'].setdefault('fills', []); fl_.append((round(sign * delta, 10), round(float(px), 4), round(float(fee), 6))); del fl_[:-500]
        ch = self.st['chases'].get(rec.get('chase') or '')
        if ch: ch['filled'] = ch.get('filled', 0.) + delta; ch['filled_usd'] = ch.get('filled_usd', 0.) + delta * px
        if jq is None: self._journal(kind='fill', sleeve=s, side=rec['side'], qty=round(delta, 8), price=round(px, 2), usd=round(delta * px, 2), fee=round(fee, 4), cid=rec['cid'], cycle=rec.get('cycle') or '', note=rec.get('note') or '')
        elif jq > 1e-12: self._journal(kind='fill', sleeve=s, side=rec['side'], qty=round(jq, 8), price=round(px, 2), usd=round(jq * px, 2), fee=round(fee * jq / delta, 4) if delta > 0 else 0., cid=rec['cid'], cycle=rec.get('cycle') or '', note=rec.get('note') or '')
        self._event('fill', f"{SLEEVE_HE.get(s, s)}: {'קנייה' if sign > 0 else 'מכירה'} {delta:.6f} BTC ב-{px:,.1f}$", push=jq is None or jq > 1e-12)

    def _lost_sib(self, rec):
        """V0.11 (B1 fix round): this sale, or another sale of the same harvest lot (or of the same range/swing sleeve), was declared lost (not
        found on the exchange). A sale is never held while another is lost (an exit is never blocked), so both can fill."""
        if rec.get('side') != 'sell': return False
        if rec.get('lost_t'): return True
        s = rec.get('sleeve'); lv = rec.get('hv_lot')
        w_ = float(self.safe('lost_watch_days', 7) or 0) * 86400
        return any(r is not rec and r.get('lost_t') and r.get('side') == 'sell' and r.get('sleeve') == s and (s != 'harvest' or r.get('hv_lot') == lv)
                   and self.clock() - float(r['lost_t']) <= max(w_, 86400.) for r in self.st['orders'].values())

    def _sale_to_core(self, rec, q, px):
        """V0.11 (B1 fix round, safety.lost_sell_book): a sale filled after its lot was already sold (two sales went out because one was lost): the
        BTC it sold was not the lot's any more, so it is booked against the core (the rest of the account), which then trades back to its target.
        B1 dropped it: the books held BTC the exchange no longer had (a balance mismatch)."""
        c = self.st['core']; b0 = float(c.get('btc') or 0.); t_ = min(b0, float(q))
        if t_ <= 1e-12: return                         # the core's books hold nothing (an earlier repair already took it off): nothing to book
        c['btc'] = b0 - t_; c['pending'] = True; rec['sold_core'] = round(float(rec.get('sold_core') or 0.) + t_, 8)
        self._event('fix', f"{SLEEVE_HE.get(rec.get('sleeve'), rec.get('sleeve'))}: מכירה {rec.get('cid')} התמלאה ({float(q):.8f} BTC ב-{float(px or 0):,.1f}$) אחרי שהמנה שלה כבר נמכרה "
                    f"(מכירה קודמת לא נמצאה בבורסה ונשלחה שוב). {t_:.8f} BTC נרשמו כמכירה מהליבה, שחוזרת ליעד שלה.", push=True)

    def _costs_err(self, e):
        """V0.11 (S0-15, safety.plan_parts_gate): a fill whose cost record (the fee and the slippage the measured fee is learned from) could not
        be written: counted in st['costs_err'] (n, t, last; shown in status), with a message on the 1st and every 50th. The fill itself is booked."""
        c = self.st.get('costs_err') if isinstance(self.st.get('costs_err'), dict) else {}
        c['n'] = int(c.get('n') or 0) + 1; c['t'] = round(self.clock()); c['last'] = f'{type(e).__name__}: {e}'[:160]; self.st['costs_err'] = c
        if c['n'] == 1 or c['n'] % 50 == 0:
            self._event('warn', f"רישום העלות של מילוי נכשל ({c['n']} פעמים): {c['last']}. המילוי נרשם בספרים, אבל העמלה והחלקה שלו חסרות במדידה", push=True)

    def _cancel(self, rec, resend=False, why=None):
        if rec.get('final') and not rec.get('lost'): return
        if rec.get('cancel_req') and not resend: return
        try:
            self.venue.cancel(rec['cid']); first_ = not rec.get('cancel_req'); rec['cancel_req'] = True; rec['cancel_t'] = self.clock(); rec.pop('cancel_err', None)
            self._flow_note('cancel', rec, ok=True)                # V0.11 stage 2 (S2B, M5): a cancel sent and confirmed
            if first_: self._life(rec, 'cancel_req', why=str(why or rec.get('cancel_why') or '')[:120] or None, age_s=round(self.clock() - float(rec.get('placed') or self.clock())))
            if first_:
                try: self._cancel_note(rec, why or rec.get('cancel_why') or ('פקודה שנעלמה ממעקב' if rec.get('lost') else 'ביטול'))
                except Exception: pass
            return True
        except CX.CexError as e:
            # 9.9.2: the failure is kept on the order, so the next step tries again (9.9.1 logged it once and forgot it)
            if getattr(e, 'not_sent', False) and self.safe('cancel_notsent_nofail', True):
                rec['cancel_err'] = str(e)[:160]; return False          # 9.9.3 batch C7: never sent (local rate budget): not a failure of the exchange, no backoff
            rec['cancel_err'] = str(e)[:160]; rec['cancel_fails'] = int(rec.get('cancel_fails') or 0) + 1; rec['cancel_fail_t'] = self.clock()
            # 9.9.3 batch C7: did the exchange answer (a refusal such as 'not found', HTTP < 500), or was there no answer (timeout, 5xx: an outage)
            rec['cancel_answered'] = bool(e.definite() or (getattr(e, 'http', None) is not None and int(e.http) < 500))
            self._flow_api(e); self._flow_note('cancel', rec, ok=False, answered=rec['cancel_answered'])      # V0.11 stage 2 (S2B, M5): a cancel answered by an error, or not answered
            if rec['cancel_fails'] in (1, 5, 20): self._event('error', f"ביטול נכשל ({rec['cancel_fails']} פעמים) {rec['cid']}: {e}", push=rec['cancel_fails'] > 1)
            return False

    def _cancel_note(self, rec, why):
        """V0.02: one line per cancel sent (safety.cancel_log) in <account>/cancels.csv, with its reason and the order's age; and the churn
        count (safety.churn_alert): a sleeve that cancelled 6 or more orders with nothing filled in the last hour, with no fill of its own
        in that hour, gets a warning (the account keeps trading; it can be dismissed like every warning)."""
        now = self.clock(); s = rec.get('sleeve') or '?'
        if self.safe('cancel_log', True):
            p = f'{self.dir}/cancels.csv'; new = not os.path.exists(p)
            with open(p, 'a', encoding='utf-8', newline='') as f_:
                w = csv.writer(f_)
                if new: w.writerow(['t', 'sleeve', 'side', 'qty', 'price', 'filled', 'cid', 'age_s', 'why'])
                w.writerow([time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(now)), s, rec.get('side'), rec.get('qty'), rec.get('price'), rec.get('filled') or 0, rec.get('cid'),
                            round(now - float(rec.get('placed') or now)), str(why)[:160]])
        if not self.safe('churn_alert', True) or float(rec.get('filled') or 0.) > 0 or s in ('liq', 'test', 'manual', 'stale'): return
        C = self.st.setdefault('churn', {}); L = [t for t in (C.get(s) or []) if now - t < 3600] + [now]; C[s] = L[-50:]
        lf = float((self.st.get('churn_fill') or {}).get(s) or 0.)
        if len(L) >= 6 and now - lf >= 3600:
            txt = f'{SLEEVE_HE.get(s, s)}: {len(L)} פקודות בוטלו בשעה האחרונה בלי אף מילוי (קנייה-וביטול). הסיבות ב-cancels.csv'
            self._warn('churn_' + s, txt); self._block('churn', txt, sleeve=s, side=rec.get('side') or '*')

    def _cancel_targets(self):
        keep_ext = self.safe('keep_external', True)
        return [r for r in self.st['orders'].values() if (not r.get('final') or (r.get('lost') and self.safe('lost_watch', True))) and not (keep_ext and r.get('external'))]

    def _cancel_all_bot(self, why, resend=False, keep=None):
        if self.venue is None: return
        recs = [r for r in self._cancel_targets() if not (keep and keep(r))]; ok = 0
        for rec in recs:
            if rec.get('lost') and self.safe('lost_cancel_backoff', True) and resend and not self._lost_due(rec): ok += not rec.get('cancel_err'); continue
            if self._cancel(rec, resend=resend) or (rec.get('cancel_req') and not rec.get('cancel_err')): ok += 1
            if rec.get('lost'): rec['lost_cancels'] = int(rec.get('lost_cancels') or 0) + 1; rec['cancel_t'] = self.clock()
        # V0.11 (B2 fix round, live.safety.keep_sell_chases): an entry-only block keeps the sells (keep), and now their chases too, so V7's de-risking
        # sell and an exit go on being re-priced (and go to the market when their time runs out). Until now every chase was dropped here: the sell
        # rested unmanaged, and the core (pending) or the range-buy exit started a new sell for the same BTC, which the exchange refused. The
        # orderly exit's keep (_exit_keep) keeps no chased trade, so its chases are dropped as before.
        kc_ = {k_: c_ for k_, c_ in self.st['chases'].items() if keep and self.safe('keep_sell_chases', True) and keep(dict(side=c_.get('side'), sleeve=c_.get('sleeve'), chase=k_))}
        if any(c_.get('sleeve') == 'core' for k_, c_ in self.st['chases'].items() if k_ not in kc_) and self.safe('core_retry', True):
            self.st['core']['pending'] = True        # 9.9.8: the core's move is asked again when trading goes on (9.9.7: lost until the next daily decision)
        if kc_:
            for k_, c_ in list(self.st['chases'].items()):
                if k_ not in kc_: self._chase_end(c_, why or 'ביטול')
        else: self._chases_gone(why or 'ביטול')
        self.st['chases'] = kc_
        if not self.safe('cancel_verify', True):
            if why: self._event('cancel', f'כל הפקודות של הבוט בוטלו: {why}')
            return
        bad = len(recs) - ok
        self.st['cancel_all'] = dict(t=self.clock(), why=why, n=len(recs), confirmed=False) if recs else None
        if why: self._event('cancel', (f'נשלחו בקשות ביטול ל-{ok} פקודות של הבוט ({why}); הבוט יאשר מול הבורסה' if recs else f'אין פקודות פתוחות של הבוט ({why})')
                            + (f'. {bad} בקשות נכשלו, הבוט ינסה שוב בכל צעד' if bad else ''), push=bool(bad))

    def _enforce_cancels(self):
        """9.9.2: while a blocking halt is on, every order of the bot that is not final gets its cancel again until the exchange shows it
        final: after a failed cancel at once, after a sent one that is still open after 60 seconds. Reports once when all are confirmed."""
        if not self.safe('cancel_verify', True) or self.venue is None: return
        if not any(h['kind'] in HALT_BLOCK for h in self._hard()): return
        left = self._cancel_targets(); bo = self.safe('lost_cancel_backoff', True)
        for rec in left:
            if rec.get('lost') and bo:
                # 9.9.3 (Z10): an order the exchange does not show answers its cancel with an error, so 9.9.2 sent one every step (12 a minute for
                # 24 hours). Now: after 1, 2, 4 ... up to 60 minutes
                if self._lost_due(rec): self._cancel(rec, resend=True); rec['lost_cancels'] = int(rec.get('lost_cancels') or 0) + 1; rec['cancel_t'] = self.clock()
                continue
            if rec.get('cancel_err') and bo and int(rec.get('cancel_fails') or 0) >= 6:
                # 9.9.3: after 6 failures in a row (a minute of steps) the retries slow down: 1, 2, 4 ... up to 10 minutes apart
                # 9.9.3 batch C7 (review): at most halt_cancel_max_gap_s (30 s) apart, so after an outage of the cancel endpoint the halted
                # account's resting order is cancelled within seconds of the exchange answering again (before C7: up to 10 minutes later)
                # (only for failures without an answer; an order the exchange answers 'not found' for keeps the slow backoff, Z10)
                gap_ = min(600., 60. * 2 ** (int(rec['cancel_fails']) - 6)); mg_ = float(self.safe('halt_cancel_max_gap_s', 30) or 0)
                if mg_ > 0 and not rec.get('cancel_answered'): gap_ = min(gap_, mg_)
                if self.clock() - float(rec.get('cancel_fail_t') or 0) >= gap_: self._cancel(rec, resend=True)
                continue
            if rec.get('cancel_err') or not rec.get('cancel_req') or self.clock() - float(rec.get('cancel_t') or 0) >= 60: self._cancel(rec, resend=True)
        ca = self.st.get('cancel_all')
        if ca and not ca.get('confirmed') and not [r for r in left if not r.get('lost')]:
            lost_ = [r['cid'] for r in left if r.get('lost')]
            if lost_ and bo:
                # 9.9.3 (Z10): not 'confirmed' while an order lost from view is unresolved (9.9.2 announced it anyway)
                if ca.get('lost_noted') != len(lost_):
                    ca['lost_noted'] = len(lost_); self._event('cancel', f"הפקודות הגלויות של הבוט בוטלו, אבל {len(lost_)} פקודות נעלמו ממעקב ועדיין נבדקות מול הבורסה ({', '.join(lost_[:3])}). האישור יבוא כשיתבררו; בינתיים בדוק באתר.", push=True)
            else:
                ca['confirmed'] = True; self._event('cancel', f"כל הפקודות של הבוט בוטלו (אושר מול הבורסה, {ca.get('n')} פקודות): {ca.get('why')}", push=True)

    def _gen_hold(self):
        """V0.11 (B1 fix round, safety.state_gen_hold): True while new buys wait after the books were read from an older copy with real money on:
        until the backstop for own fills the books never saw has run (_orphan_done) or state_gen_hold_min minutes from the start"""
        t = getattr(self, '_gen_hold_t', None)
        if t is None: return False
        if (getattr(self, '_orphan_done', True) or not self.safe('state_gen_hold', True) or self.st.get('mode') != 'live' or not self.safe('orphan_recover', True)
                or not self.cfg.get('adopt_external', True) or self.clock() - t >= float(self.safe('state_gen_hold_min', 30) or 0) * 60):      # (no backstop to wait for)
            self._gen_hold_t = None; return False
        return True

    def _lost_due(self, rec):
        n = int(rec.get('lost_cancels') or 0); last = float(rec.get('cancel_t') or rec.get('lost_t') or 0)
        return self.clock() - last >= min(3600., 60. * 2 ** max(n - 1, 0))

    def _lost_wait(self, rec):
        """V0.11 (S0-10, safety.lost_hold): a BUY declared lost (not found on the exchange for 120 s) whose outcome is still unknown, for
        lost_hold_h hours from then. V0.10 treated 'not visible' as 'not working': the sleeve bought again at once, and when the first order
        showed up filled both were booked (two buys for one decision). Sells are never held (an exit is never blocked)."""
        if not rec or rec.get('side') != 'buy' or not (rec.get('lost') or rec.get('status') == 'lost') or not self.safe('lost_hold', True): return False
        # (V0.11 stage 2, S2C: 'absent' does not shorten it: a venue may list an order late; the lookup before the next buy comes after it)
        return self.clock() - float(rec.get('lost_t') or rec.get('placed') or 0.) < float(self.safe('lost_hold_h', 2.) or 0.) * 3600

    def _lost_held(self, sleeve, skip=None):
        """V0.11 (S0-10): the BTC of this sleeve's lost buys still waiting. By sleeve, not by chase: a chase replaced meanwhile (a new daily target,
        a halt that cleared the chases) must not send it again either. Fix round: skip = the lost buys a chase's size already left out (the core
        makes its new chase without them), so they are not taken off a second time."""
        sk_ = set(skip or ())
        return sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) for c_, r in self.st['orders'].items() if r.get('sleeve') == sleeve and c_ not in sk_ and self._lost_wait(r))

    def _lost_cids(self, sleeve):
        """V0.11 (S0-10 fix round): the ids of this sleeve's lost buys still waiting"""
        return sorted(c_ for c_, r in self.st['orders'].items() if r.get('sleeve') == sleeve and self._lost_wait(r))

    def _late_fill(self, rec, f0):
        """V0.11 (S0-10): a lost order of the core found filled later: the core trades back to its target (its books now hold the fill)"""
        if self.safe('lost_hold', True) and rec.get('sleeve') == 'core' and float(rec.get('filled') or 0.) > f0 + 1e-12: self.st['core']['pending'] = True

    def _late_keep(self, cid):
        """V0.11 (S0-10): a lost order still looked up (lost, or late_watch within lost_watch_days) is kept in the books (not archived or deleted
        after 3 days), so a fill that shows up late is booked."""
        r = (self.st.get('orders') or {}).get(cid) or {}
        # V0.11 stage 2 (S2C, late_fill_book): and one that ended with a rest and was not read again yet. The harvest's orders rest for days: one cancelled after
        # three days left the books in the same step, and a fill from just before the cancel was never seen
        if self.safe('late_fill_book', True) and __import__('sendpath').unsettled(r, self.clock(), 0.) is not None: return True
        if not (r.get('lost') or r.get('late_watch')) or not self.safe('lost_hold', True): return False
        return self.clock() - float(r.get('lost_t') or r.get('placed') or 0.) <= float(self.safe('lost_watch_days', 7) or 0) * 86400

    def _chases_gone(self, why):
        """9.9.3 (N10): a chase that ends without filling all of it is recorded with what the unfilled part would have cost against the mid
        when the chase began (positive = the price moved away, so not trading cost money)."""
        for ch in list((self.st.get('chases') or {}).values()): self._chase_end(ch, why)

    # ---------- 9.9.17: the waiting time of a limit, set by the execution study (the user's decision: automatic)
    def _wait_h(self):
        a = self.st.get('exec_auto') or {}
        try: return float(a['hours']) if a.get('hours') is not None and self.safe('exec_auto', True) else float(self.cfg['chase_max_hours'])
        except Exception: return float(self.cfg['chase_max_hours'])

    def set_exec_auto(self, hours, why, base_bp=None, fills=0):
        """The execution study found a waiting time cheaper than the current one, significantly, on events it had not seen."""
        with self.lock:
            h = min(24., max(0., float(hours))); old = self._wait_h()
            if abs(h - old) < 1e-9: return dict(ok=True, same=True)
            self.st['exec_auto'] = dict(hours=h, was=float(self.cfg['chase_max_hours']), since=self.clock(), why=str(why)[:200], base_bp=base_bp, fills0=int(fills))
            self._event('mode', f'זמן ההמתנה של לימיט שונה לבד מ-{old:g} ל-{h:g} שעות: {why}', push=True); self.save(); return dict(ok=True, hours=h, was=old)

    def clear_exec_auto(self, why='ביטלת'):
        with self.lock:
            a = self.st.pop('exec_auto', None)
            if a: self._event('mode', f"זמן ההמתנה של לימיט חזר ל-{float(self.cfg['chase_max_hours']):g} שעות: {why}", push=True); self.save()
            return dict(ok=True, was=a)

    def find_margin_key(self):
        """9.9.17 (the user's decision: no key by hand): when there is no margin key, the key the account already has is tried, read
        only (getPositions), against the margin API. If it answers, it is kept as the margin key too. Nothing is opened or changed.
        A key cannot be created from here: CEX.IO makes keys only on its site, for the account's owner."""
        k = self.keys()
        if k.get('margin_key') and k.get('margin_secret'): return dict(ok=True, found='כבר קיים', tried=False)
        if not (k.get('key') and k.get('secret')): return dict(ok=False, tried=False, why='אין מפתחות בכלל')
        try:
            d = CX.CexMargin(k['key'], k['secret']).positions()
            self.save_keys(margin_key=k['key'], margin_secret=k['secret'])
            r = dict(ok=True, tried=True, found='המפתח הקיים של החשבון עובד גם מול ממשק המרג\'ין', raw=str(d)[:200])
            self._event('mode', 'מרג\'ין: המפתח הקיים עובד גם מול ממשק המרג\'ין (קריאה בלבד נבדקה). נשמר כמפתח המרג\'ין; שום פוזיציה לא נפתחה.', push=True)
        except Exception as e:
            r = dict(ok=False, tried=True, why=str(e)[:160], todo='המפתח הקיים לא מורשה למרג\'ין. ב-CEX.IO: חשבון המרג\'ין, מפתח API חדש עם Read ו-Trade בלבד (בלי משיכה), ולהזין אותו בדף "כסף אמיתי". את זה הבוט לא יכול לעשות במקומך.')
        r['t'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))
        with self.lock:
            told = (self.st.get('margin_find') or {}).get('ok'); self.st['margin_find'] = r
            if r['ok'] is False and told is None: self._event('warn', 'מרג\'ין: ' + r['todo'], push=True)
            self.save()
        return r

    def _lo_cost(self, ch, mid):
        """9.9.11: what waiting in limit-only mode cost on this chase since the moment the rest would have gone at once (positive = the
        price moved away and waiting cost money; negative = waiting saved money). In dollars, on the part that was unfilled then."""
        if not ch.get('lo_mid') or not mid: return None
        return (1 if ch.get('side') == 'buy' else -1) * float(ch.get('lo_left') or 0.) * (float(mid) - float(ch['lo_mid']))

    def limit_only_cost(self, q=None):
        """9.9.11: dict(on, open: the chase waiting now past the 4 hours, total: every such chase that ended)."""
        mid = (q or self.last_quote or {}).get('mid'); tot = self.st.get('lo_cost') or {}; op = None
        for ch in (self.st.get('chases') or {}).values():
            c_ = self._lo_cost(ch, mid)
            if c_ is not None:
                op = dict(sleeve=ch.get('sleeve'), side=ch.get('side'), hours=round((self.clock() - float(ch['lo_t'])) / 3600, 1), usd=round(c_, 4),
                          moved_pct=round((float(mid) / float(ch['lo_mid']) - 1) * 100, 2), left_usd=round(float(ch.get('lo_left') or 0.) * float(mid), 2)); break
        return dict(on=bool(self.st.get('limit_only')), open=op, total=dict(n=int(tot.get('n') or 0), usd=round(float(tot.get('usd') or 0.), 4)))

    def _chase_end(self, ch, why):
        try:
            c_ = self._lo_cost(ch, (self.last_quote or {}).get('mid'))
            if c_ is not None and not ch.get('lo_done'):
                ch['lo_done'] = True; T = self.st.setdefault('lo_cost', dict(n=0, usd=0.)); T['n'] = int(T.get('n') or 0) + 1; T['usd'] = round(float(T.get('usd') or 0.) + c_, 4)
        except Exception: pass
        try:
            left = float(ch.get('qty') or 0.) - float(ch.get('filled') or 0.); m0 = ch.get('mid0'); m1 = (self.last_quote or {}).get('mid')
            if left <= 1e-10 or not m0 or not m1: return
            sg = 1 if ch.get('side') == 'buy' else -1; miss = sg * left * (float(m1) - float(m0))
            row = dict(t=round(self.clock()), sleeve=ch.get('sleeve'), side=ch.get('side'), qty=round(ch.get('qty') or 0., 8), filled=round(ch.get('filled') or 0., 8), left=round(left, 8),
                       mid0=round(float(m0), 2), mid1=round(float(m1), 2), missed_usd=round(miss, 4), why=str(why)[:60], mode=self.st.get('mode'), cycle=ch.get('cycle'))
            self.st['chase_log'] = ((self.st.get('chase_log') or []) + [row])[-300:]
            self._journal(kind='chase_end', sleeve=ch.get('sleeve'), side=ch.get('side'), qty=round(left, 8), price=round(float(m1), 2), usd=round(miss, 4), cid=ch.get('cid') or '',
                          cycle=ch.get('cycle') or '', note=f"arr={float(m0):.2f} {str(why)[:60]}")
        except Exception: pass

    # ---------- the loop
    def run(self):
        while not self.stop:
            t0 = time.time()
            try: self.step(); self._step_good()                   # V0.11 (S0-16): the step's health (step_ok, executor failing / working again)
            except Exception:
                self._step_bad(traceback.format_exc())
                try: self.restart_note('executor', 'exception')     # V0.11 stage 2 (S2A, M3, D9.2): the restart budget (a record while the states are)
                except Exception: pass
            time.sleep(max(1., float(self.cfg['poll_sec']) - (time.time() - t0)))

    def _step_good(self):
        """V0.11 (S0-16): a step that ran to its end. Stamps <account folder>/step_ok (its time; at most every 30 s) and st['step_ok'] (a record,
        always), which the guardian reads (guardian.watch_executor); when the steps had been failing, one message says the money path works again."""
        self._step_fails = 0
        with self.lock:
            if self._en('states') != 'off':
                try:
                    with self._rbl(): self._rb().ok('executor', self.clock())        # V0.11 stage 2 (S2A, D9.2): a completed step of the supervised loop
                except Exception: pass
            try:
                if time.time() - float(getattr(self, '_step_ok_t', 0) or 0) >= 30:
                    self._step_ok_t = time.time(); p_ = f'{self.dir}/step_ok'; open(p_, 'a').close(); os.utime(p_, None); self.st['step_ok'] = round(self.clock())
            except Exception: pass
            xf_ = self.st.pop('executor_failing', None)
            if xf_ is None: return
            self.status = dict(self.status or {}, executor='ok'); [self.status.pop(k_, None) for k_ in ('executor_error', 'executor_since', 'executor_fails')]
            try: self._event('resume', f"נתיב הכסף חזר לעבוד: הצעדים של החשבון {self.label} רצים שוב", push=False)
            except Exception: pass
        if isinstance(xf_, dict) and xf_.get('told'):
            try: self.notify(f"✅ {self.label}: נתיב הכסף חזר לעבוד (הצעדים של המבצע רצים שוב)")
            except Exception: pass

    def _step_bad(self, tb):
        """V0.11 (S0-16): a step that raised (V0.10: one log line, every step, and nothing else). After safety.step_fail_alert_n (3) in a row
        (0 = never): st['executor_failing'] and status executor 'failing' (with the error, since when and how many), saved; one message,
        at most once an hour (a step that fails, passes once and fails again does not send another)."""
        self.log('live step', tb[-600:]); self._step_fails = int(getattr(self, '_step_fails', 0) or 0) + 1
        try: n_ = int(float(self.safe('step_fail_alert_n', 3) or 0))
        except (TypeError, ValueError): n_ = 3
        if n_ <= 0 or self._step_fails < n_: return
        err_ = (tb.strip().splitlines() or [''])[-1][:200]
        with self.lock:
            xf_ = self.st.get('executor_failing'); new_ = not isinstance(xf_, dict)
            if not new_: xf_.update(n=self._step_fails, error=err_)
            else:
                xf_ = self.st['executor_failing'] = dict(since=round(self.clock()), error=err_, n=self._step_fails, told=False)
                if time.time() - float(self.st.get('_xf_told') or 0) >= 3600:
                    self.st['_xf_told'] = round(time.time()); xf_['told'] = True
                    try: (getattr(self.notify, 'critical', None) or (lambda k_, t_: self.notify(t_)))('money', f"⚠️ {self.label}: נתיב הכסף לא עובד: {self._step_fails} צעדים של המבצע נכשלו ברצף ({err_}). אין פקודות חדשות, אין יציאות, והמצב לא נשמר עד שזה יתוקן.")      # V0.11 F4 (FB-15): critical
                    except Exception: pass
            self.status = dict(self.status or {}, executor='failing', executor_error=xf_.get('error'), executor_since=xf_.get('since'), executor_fails=xf_.get('n'))
            if new_:                                     # once, when the episode starts (the page and a restart see it)
                try: self.save()
                except Exception: pass

    def _guards_safe(self, q):
        """V0.11 (S0-16, safety.guards_failclosed): the guards in their own try. An exception pauses new orders (pause 'guards', code
        pause_guards; forced exits and sales still go) and the step goes on to save and publish; the pause ends when the guards pass again.
        V0.10: the exception aborted the whole step, every step (no harvest, no core, no chases, no save, no page), with no message.
        B5 fix round: sales go past that pause only when the interlocks before an order check out, run once more on their own
        (_guards_sell_ok: the live price's age, the plan's age, the data quality, CEX.IO against Bitstamp). B5 let every sale through, so
        with the guards raising before their price check a V7 or harvest sale went out at a price far from Bitstamp's. Forced exits always go."""
        try: self._guards(q)
        except Exception as e:
            self.log('live guards', traceback.format_exc()[-600:])
            sl_ = self._guards_sell_ok(q); self._guards_sells = sl_
            why_ = f'בדיקות הבטיחות של הצעד נכשלו ({type(e).__name__}): אין פקודות קנייה חדשות עד שהן יעברו' + ('' if sl_ else '; גם מכירות ממתינות: המחיר מול Bitstamp, גיל התוכנית או איכות הנתונים לא תקינים או לא ידועים (יציאות מאולצות ממשיכות)')
            if 'guards' not in self.st['pauses']: self.st['pauses']['guards'] = why_; self._event('pause', why_, push=True, code='pause_guards')
            elif self.st['pauses']['guards'] != why_: self.st['pauses']['guards'] = why_
            return False
        if 'guards' in self.st['pauses']: self.st['pauses'].pop('guards'); self._event('resume', 'בדיקות הבטיחות של הצעד עוברות שוב', push=True)
        return True

    def _guards_sell_ok(self, q):
        """V0.11 (B5 fix round, safety.guards_failclosed): the guards' interlocks before an order, once more on their own and read
        defensively, for when the guards raised (perhaps before they ran them): the live Bitstamp price not older than px_max_age_s, the
        plan not older than plan_max_age_s, no data-quality block beyond the entry-only ones, and CEX.IO's mid within price_check_pct of the
        reference (the live price under 60 s old, else the plan's; no reference: no check, as in the guards). False when one fails or cannot
        be told."""
        try:
            pl = self.plan or {}; px = pl.get('px'); pxl = getattr(self, 'px_live', None); now = self.clock()
            if pxl and now - float(pxl[1] or 0) < 60 and pxl[0]: px = pxl[0]
            pxa = float(self.safe('px_max_age_s', 0) or 0)
            if pxa > 0 and pxl is not None and now - float(pxl[1] or 0) > pxa: return False
            pma = float(self.safe('plan_max_age_s', 0) or 0)
            if pma > 0 and self.plan_at is not None and now - float(self.plan_at) > pma: return False
            if self.safe('dq_pause', True):
                dq = pl.get('dq') if isinstance(pl.get('dq'), dict) else None; bl = (dq or {}).get('blocked') or []
                eo_ = (('clock', 'dq_error') if self.safe('plan_parts_gate', True) else ('clock',)) if self.safe('dq_clock_entry_only', True) else ()
                if isinstance(bl, (list, tuple)) and any(x for x in bl if x and not (isinstance(x, dict) and x.get('k') in eo_ + ('dq_monitor',))): return False      # V0.11 S2D: the monitor's cause never holds an exit
            if px:
                px = float(px)
                if px <= 0 or abs(float(q['mid']) / px - 1) * 100 > float(self.cfg['price_check_pct']): return False
            return True
        except Exception: return False

    def step(self):
        with self.lock:
            if self.st['mode'] == 'off' or self.venue is None: self._block('acct_off' if self.st['mode'] == 'off' else 'acct_no_keys', every=86400.); self._publish(None); return
            if self.twin_feed is not None:               # V0.11 stage 2 (S2E): what changed in the books since the last step's end was done from outside the rules
                try: self.twin_feed.begin(self)
                except Exception: self.log('live twin feed', traceback.format_exc()[-300:])
            if self._en('guard_persist') == 'on':          # V0.11 stage 1 (MB1A, M7): the demands of the guardian and the engine, before any order
                try: self._guard_step()
                except Exception: self.log('live guard step', traceback.format_exc()[-300:])
            if self.halt_mode() == 'warn' and any(self._warn_conv(h) for h in self.st['halts']): self._halts_to_warnings(); self.save()      # 9.9.15 (V0.11 S0-11: a twin stays an entry block)
            if self.halt_mode() == 'entry' and any(h.get('kind') in HALT_AUTO and not h.get('entry_only') for h in self.st['halts']):      # V0.06: a stop kept from 'stop' mode becomes an entry-only block
                for h in self.st['halts']:
                    if h.get('kind') in HALT_AUTO: h['entry_only'] = True; h['last'] = self.clock()
                self._halt_now = None; self.save()
            if self.safe('prune_entry_halts', True) and self._prune_entry_halts(): self.save()     # V0.11 (S0-02)
            v = self.venue; self._step_i = int(self.__dict__.get('_step_i') or 0) + 1; self._lk = {}          # V0.11 stage 2 (S2C, M8): the lookups of this step
            try: q = v.quote(); self.last_quote = q
            except Exception as e:
                self._api_fail(e); self._publish(None); return
            # 9.9.6 (safety.sync_gate): a step whose read of the exchange's orders failed sends no new buy (exits go on); the next step
            # that reads them again lifts it. 9.9.5 ran every part of the account on the books of the step before.
            self._sync_fail = False
            try: self._sync(); self._scan_external(); self._sync_ok = not self._sync_fail
            except Exception as e: self._api_fail(e); self._sync_ok = False; self._sync_fail = None          # (None: the orders were not read at all)
            if self._sync_fail is not None and not getattr(self, '_booted', True):
                # V0.11 stage 2 (S2C second fix round): exits go on in a step whose sync failed in part, so what the previous run left open is linked
                # in it too. Until now it waited for a sync with no failure at all: a booking or one lookup that failed was enough, and a chase sold
                # beside its own order that was still resting
                all_ = self._sync_ok or (self._sync_fail == 'book' and self._lkb_on())
                if all_:
                    self._booted = True                   # V0.11 (S0-01): once per process, after the first sync that read every order
                    self._booted_t = round(self.clock())  # V0.11 stage 2 (S2B, M6): when, for the guardian's grace (published in headroom_pub)
                if (all_ or self._lkb_on()) and self.safe('wal_place', True) and isinstance(v, RealVenue) and not isinstance(v, SimVenue):
                    try: self._boot_relink(link_only=not all_)
                    except Exception: self.log('live relink', traceback.format_exc()[-400:])
            if self._sync_ok: self._gate_since = None; self.st.pop('_gate_noted', None)
            elif self.safe('sync_gate', True):
                self._gate_since = getattr(self, '_gate_since', None) or self.clock()
                if self.clock() - self._gate_since > 600 and not self.st.get('_gate_noted'):
                    self.st['_gate_noted'] = True; self._event('warn', 'קניות חדשות עצורות כבר יותר מ-10 דקות: קריאת הפקודות מהבורסה נכשלת. יציאות ממשיכות. בדוק את החיבור ל-CEX.IO.', push=True)
            try: self._fsm_step()                        # V0.11 stage 2 (S2C, M8 rule 5): unknown for too long (a record)
            except Exception: self.log('live order fsm', traceback.format_exc()[-300:])
            try: self._enforce_cancels()
            except Exception: self.log('live cancels', traceback.format_exc()[-400:])
            try: self._gate_step()                       # V0.11 stage 2 (S2A, M2): settle times, n/a records, cancel-on-cut, the stop-sell invariant
            except Exception: self.log('live gate step', traceback.format_exc()[-400:])
            if self.st.get('pending_mode'):
                try:
                    if self._pending_mode_step(): self._publish(None); return
                except Exception: self.log('live pending mode', traceback.format_exc()[-400:])
            # 7.1: balances are read again after any fill (also fills that happened between steps), so the books are never compared with an old balance
            if self._need_bal or self.clock() - self._bal_t >= 30 or self.last_bal is None:
                try: self.last_bal = v.balances(); self._bal_t = self.clock(); self._need_bal = False; self._bal_n += 1
                except Exception as e: self._api_fail(e)
                else: self._gap_note()                                         # V0.11 stage 2 (S2C, M8 rule 2): the books against this read
            if self.safe('flow_known_fills', True):
                # 9.9.3: deposits and withdrawals are found before the guards, so the expectation floor never takes a withdrawal for a loss
                try: self._flows_check(q, self.last_bal)
                except Exception: self.log('live flows', traceback.format_exc()[-400:])
            if self.safe('guards_failclosed', True): self._guards_safe(q)      # V0.11 (S0-16)
            else:
                if 'guards' in self.st['pauses']:      # B5 fix round: the switch turned off while its pause was on (nothing else would end it): V0.10 has no such pause
                    self.st['pauses'].pop('guards'); self._event('resume', 'ההשהיה של בדיקות הבטיחות הוסרה: guards_failclosed כבוי', push=True)
                self._guards(q)
            try: self._kill_check()
            except Exception: self.log('live kill switch', traceback.format_exc()[-300:])
            self._b3_step(q)                             # V0.11 stage 2 (S2B): the collar's minute book, the venue ladder, the sentinel, the flow brake
            if self.st.get('liq_pending'):
                try: self._liq_followup(q)
                except Exception as e: self._api_fail(e) if isinstance(e, CX.CexError) else self.log('live liq', traceback.format_exc()[-400:])
            self._stop_step()                            # V0.11 stage 2 (S2C, T1): the stops the owner pressed, before the sleeves act
            self._hv_held_mark()
            if self.st.get('modules') or (self.st.get('harvest') or {}).get('rel') or (self.st.get('harvest') or {}).get('x_buys'):
                try: self._mod_step()                    # V0.11 stage 2 (S2E): the modules the owner moved to shadow: their buys off the exchange, the approved release
                except CX.CexError as e: self._api_fail(e)
                except Exception: self.log('live modules', traceback.format_exc()[-400:])
            try: self._cap_step(q)                       # V0.11 S2B third fix round (M6): the owner's cap: asked for while it is not known, the resting buys kept under it
            except CX.CexError as e: self._api_fail(e)
            except Exception: self.log('live cap', traceback.format_exc()[-400:])
            self._hv_lo = min(getattr(self, '_hv_lo', None) or q['ask'], q['ask']); self._hv_hi = max(getattr(self, '_hv_hi', None) or q['bid'], q['bid'])
            self._dorm_seen = set(); ran_ = {'harvest'}                # B3 fix round: the sleeves that ran this step to its end (_dormant_sweep)
            try: self._harvest(q)
            except CX.CexError as e: self._api_fail(e); ran_.discard('harvest')
            except Exception as e_: self.log('live harvest', traceback.format_exc()[-600:]); ran_.discard('harvest'); self._ctl_exc('harvest', e_)      # V0.11 stage 2 (S2C, T1): its own controller counts it
            self._hv_lo = self._hv_hi = None
            if not any(h['kind'] in HALT_BLOCK for h in self._hard()):
                for name, fn in (('core', self._core), ('bid', self._bid), ('swing', self._swing), ('lab', self._lab)):
                    if self.cfg['sleeves'].get(name, True):
                        ran_.add(name)
                        try: fn(q)
                        except CX.CexError as e: self._api_fail(e); ran_.discard(name)
                        except Exception as e_: self.log('live ' + name, traceback.format_exc()[-500:]); ran_.discard(name); self._ctl_exc(name, e_)
                try: self._chases(q)
                except CX.CexError as e: self._api_fail(e)
                except Exception: self.log('live chases', traceback.format_exc()[-500:])
            else: self._block('halt_' + str(next(h['kind'] for h in self._hard() if h['kind'] in HALT_BLOCK)), 'עצירה: ' + ' · '.join(str(h.get('reason') or h['kind']) for h in self._hard())[:200])
            if isinstance(v, RealVenue): self.st['gtd'] = dict(mode=v.api.expire_mode, ok=v.gtd)
            try:
                if self.st['mode'] == 'live' and not self.st.get('flows_v80'): self.reconstruct_flows()
                if not self.safe('flow_known_fills', True): self._flows_check(q, self.last_bal)
                self._holds_check(self.last_bal)
                if self.st['mode'] == 'live': self.exchange_history()
            except Exception: self.log('live flows/holds', traceback.format_exc()[-400:])
            if self.st['mode'] == 'live' and isinstance(v, RealVenue) and self.safe('fee_daily', True):
                try: self._fee_daily(v)
                except Exception: self.log('live fee daily', traceback.format_exc()[-300:])
            try:                                         # V0.11 (S0-16): the last plan this step applied (a record: the decision log keeps it per bar)
                cid_ = (self.plan or {}).get('cycle_id')
                if cid_ and (self.st.get('applied') or {}).get('cycle') != cid_: self.st['applied'] = dict(cycle=cid_, t=round(self.clock()), plan_t=(self.plan or {}).get('t'))
            except Exception: pass
            try: self._dormant_sweep(ran_)
            except Exception: self.log('live dormant', traceback.format_exc()[-300:])
            try: self._ctl_step(q, self.last_bal)        # V0.11 stage 2 (S2C, T1/T5): the sleeves' controllers and the harm monitors (records)
            except Exception: self.log('live sleeve ctl', traceback.format_exc()[-300:])
            try: self._states_step()                     # V0.11 stage 2 (S2A, M3): the state the policy would assign (a record only)
            except Exception: self.log('live states', traceback.format_exc()[-300:])
            try: self._monitors_step(q)                  # V0.11 stage 2 (S2A, M10): the temporal monitors and the exits-never-blocked watchdog
            except Exception: self.log('live monitors', traceback.format_exc()[-300:])
            try: self._headroom_pub()                    # V0.11 stage 2 (S2B, M6): what the guardian's audit reads, with this step's orders and decisions in it
            except Exception: self.log('live headroom', traceback.format_exc()[-400:])
            self._short(q); self._equity_log(q); self._publish(q); self.save()
            if self.twin_feed is not None:               # V0.11 stage 2 (S2E, enforce.twins): what this step saw, for the paper twin (twins.py; memory only, its own thread)
                try: self.twin_feed(self, q)
                except Exception: self.log('live twin feed', traceback.format_exc()[-300:])

    def set_safety(self, key, value, reason='', _ls=False):
        """V0.06 (the safety page): one switch of cfg['safety'] set by the user. Turning a safety switch off needs a reason; every change is
        kept with its reason and time (state: safety_set) and outlives a restart."""
        known = set((DEF.get('safety') or {}).keys()) | set(V006_SAFE)
        reg_ = self._en('registry'); PL = None
        if reg_ != 'off':
            # V0.11 stage 1 (MB1A, M1, enforce.registry): every switch the executor reads is declared (policy.py), so the 17 it read without a
            # declaration (deferred E45) can be set here too; a value is checked against its type and range (E46: kill_orders_h=0 blocked buys
            # forever, stale_hold_s=0 turned the V0.08 guard off, a negative hv_release_h released at once); widening a limit needs a reason
            import policy as PL
            if reg_ == 'on': known |= PL.live_keys()
            elif key not in known and key in PL.live_keys():
                # MB1A fix round: shadow records only: a switch stage 0 did not know stays unknown here, and the acceptance 'on' would give is journaled
                self._audit('registry', dict(op='would_accept', key=key, value=str(value)[:40]))
        if key not in known: return dict(ok=False, error='מתג לא מוכר')
        if key == 'loss_stop':
            # V0.11 F4 (FB-16): 'on' denies entries, so it comes only from the control page's button (set_loss_stop, with the click's approval)
            if str(value) not in ('off', 'shadow', 'on'): return dict(ok=False, error="ערך לא מוכר (off, shadow או on)")
            if str(value) == 'on' and not _ls: return dict(ok=False, error='אכיפת עצירת ההפסד רק בכפתור בדף הבקרה (באישור בלחיצה)')
            if str(value) == 'off' and str(self._ls_mode()) != 'off' and len(str(reason or '').strip()) < 4: return dict(ok=False, error='כיבוי עצירת ההפסד דורש סיבה (לפחות כמה מילים)')
            # V0.11 F4 fix round (FB-16): leaving 'on' lets the sleeves in again: only the control page's button (the click, a reason and the
            # governance wait of enforce.switch_gov), never the generic safety switch
            if self._ls_mode() == 'on' and str(value) != 'on' and not _ls: return dict(ok=False, error='יציאה מאכיפת עצירת ההפסד רק בכפתור בדף הבקרה (באישור בלחיצה ועם סיבה)')
        if key == 'expect_perf_base' and (not isinstance(value, str) or value not in ('off', 'shadow', 'on')): return dict(ok=False, code=BAD_VALUE, error='ערך לא מוכר (off, shadow או on)')          # (S2F: an unknown one would leave 'on' without its 24 hours)
        if key in ('loss_stop_pct', 'loss_stop_min_usd'):
            # V0.11 F4 fix round (FB-16): the stop's limits are checked here whatever enforce.registry says (new in F4: no stage-0 value to keep):
            # a number in range, a reason to loosen one, and none loosened while it enforces (it would end the enforcement while 'on' still shows)
            lo_, hi_ = LS_LIMITS[key]
            try: x_ = float(value)
            except (TypeError, ValueError): return dict(ok=False, code=BAD_VALUE, error='ערך לא מספרי')
            if not (lo_ <= x_ <= hi_): return dict(ok=False, code=BAD_VALUE, error=f'ערך מחוץ לטווח ({lo_:g} עד {hi_:g})')
            c_ = self.safe(key, V006_SAFE[key][0])
            try: up_ = x_ > float(c_)
            except (TypeError, ValueError): up_ = True
            if up_ and self._ls_mode() == 'on': return dict(ok=False, error='בזמן שעצירת ההפסד אוכפת אי אפשר להרחיב את הגבול שלה; החזר אותה לצל בדף הבקרה קודם')
            if up_ and len(str(reason or '').strip()) < 4: return dict(ok=False, error='הרחבה של גבול עצירת ההפסד דורשת סיבה (לפחות כמה מילים)')
            value = x_
        d0_ = (DEF.get('safety') or {}).get(key, V006_SAFE.get(key, (None,))[0])
        if d0_ is None and PL is not None: d0_ = (PL.spec('live.safety.' + key) or {}).get('default')
        cur = self.safe(key, d0_)
        if PL is not None:
            r_ = PL.validate('live.safety.' + key, value)
            if not r_['ok']:
                self._audit('registry', dict(op='refused' if reg_ == 'on' else 'would_refuse', key=key, value=str(value)[:40], code=r_['code']))
                if reg_ == 'on': return dict(ok=False, code=r_['code'], error=r_['error'])
            elif reg_ == 'on':
                value = r_['value']
                if key != 'loss_stop' and PL.loosens('live.safety.' + key, cur, value) and len(str(reason or '').strip()) < 4: return self._need_reason(key, cur, value)      # loss_stop keeps its own rules (F4: the click)
        if isinstance(cur, bool) or isinstance(value, bool): value = bool(value)
        if cur is True and value is False and len(str(reason or '').strip()) < 4: return dict(ok=False, error='כיבוי מתג בטיחות דורש סיבה (לפחות כמה מילים)')
        with self.lock:
            self.cfg.setdefault('safety', {})[key] = value
            self.st.setdefault('safety_set', {})[key] = dict(v=value, was=cur, reason=str(reason or '')[:200], t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())))
            if key in self.LOAD_SW:
                try: self._load_sw_save()           # V0.11 (S0-17 fix round): read at the next start before the state file itself
                except Exception as e_: self.log('live safety_load', f'{type(e_).__name__}: {e_}'[:200])
            self._event('safety', f"מתג בטיחות {key}: {cur} → {value}" + (f" (סיבה: {str(reason)[:120]})" if reason else ''), push=value is False and cur is True); self.save()
            self._approve_page('safety', {key: value, 'was': cur, 'reason': str(reason or '')[:120]})      # V0.11 stage 1 (MB1A, T4)
        return dict(ok=True, key=key, value=value, was=cur)

    @staticmethod
    def _need_reason(key, cur, value):
        """V0.11 stage 1 (MB1A fix round, enforce.registry): the answer to a change that raises risk and came without a reason, worded for what it
        is (a switch turned on whose ON raises risk: swing_real, expect_lift, hv_release_gate, manage_manual; a switch turned off; a limit widened),
        with need_reason so the control page asks for the reason and sends the change again (the first round said "widening a limit" for a switch
        and the page never asked when turning one on: every click on these switches failed)"""
        if value is True: e_ = f'הדלקת המתג {key} מגדילה סיכון, ולכן דורשת סיבה (לפחות כמה מילים)'
        elif value is False: e_ = f'כיבוי המתג {key} דורש סיבה (לפחות כמה מילים)'
        else: e_ = f'הרחבה של הגבול {key} ({cur} → {value}) מגדילה סיכון, ולכן דורשת סיבה (לפחות כמה מילים)'
        return dict(ok=False, need_reason=True, error=e_)

    def _approve_page(self, kind, limits):
        """V0.11 stage 1 (MB1A, T4, enforce.audit): a setting changed on the owner's page writes its approval record and the account's new
        manifest part in one step (auditlog.approve_part), so it never reads as a change by another path. A record: it never raises."""
        try:
            import auditlog as AL, policy as PL
            if not AL.on(self.cfg.get('enforce')): return None
            return AL.approve_part(self.home, 'live:' + self.name, PL.subset_live(self.cfg), kind, route='live:' + self.name, limits=limits, by='user', via='page', t=self.clock(), acct=self.name)
        except Exception: return None

    def _life(self, rec, ev, **kw):
        """V0.06 (safety.orders_life, the research: an order's whole life is the raw material of every cost and markout study): one line per
        event of each order of the bot in <account>/orders_life.jsonl: sent (with the book at the decision: bid, ask, spread, the Bitstamp
        price the engine gave, the time the exchange took to answer), fill (each piece: amount, price, fee, every raw fee field, maker or taker),
        cancel request (why, age) and final (status, filled, average, fee). The value in shekels for tax is added when the engine knows the rate
        (plan field 'usd_ils'). A record only: a failure here changes nothing."""
        if self._tx_defer(self._life, (dict(rec), ev), kw): return
        try:
            if not self.safe('orders_life', True): return
            now = float(self.clock()); q = self.last_quote or {}
            r = dict(t=round(now, 3), ts=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(now)), ev=ev, cid=rec.get('cid'), sleeve=rec.get('sleeve'), side=rec.get('side'),
                     qty=rec.get('qty'), price=rec.get('price'), mode=self.st.get('mode'), cycle=rec.get('cycle'))
            if ev == 'sent':
                bid, ask = _f(q.get('bid')), _f(q.get('ask'))
                pl_ = getattr(self, 'px_live', None) or (None, None)
                r.update(bid=bid, ask=ask, spread_bps=round((ask - bid) / ((ask + bid) / 2) * 1e4, 2) if bid and ask else None, mid=q.get('mid'), quote_age_s=round(now - float(q.get('t') or now), 1),
                         bitstamp=_f(pl_[0]) if pl_ and pl_[0] else None, bitstamp_age_s=round(now - float(pl_[1]), 1) if pl_ and pl_[1] else None,
                         binance=_f(((self.plan or {}).get('ref') or {}).get('binance')), arr=rec.get('arr'))
                ils = _f((self.plan or {}).get('usd_ils'))
                if ils and rec.get('price') and rec.get('qty'): r['ils'] = round(float(rec['price']) * float(rec['qty']) * ils, 2)
            r.update({k: v for k, v in kw.items() if v is not None})
            d = self.dir; os.makedirs(d, exist_ok=True)
            with open(f'{d}/orders_life.jsonl', 'a', encoding='utf-8') as f_: f_.write(json.dumps(r, ensure_ascii=False, default=str) + '\n')
        except Exception: pass

    def _kill_check(self):
        """V0.06 (safety.kill_switch, the research's automatic stop): activity no plan of this bot makes (more than 12 orders of the bot in an
        hour, or 5 refusals in 30 minutes) blocks new buys for 30 minutes and sends a message; sells and exits go on. The price far from
        Bitstamp and a balance that does not match the books have their own guards (pause 'price', the balance check)."""
        if not self.safe('kill_switch', True) or self.st.get('mode') != 'live': return
        now = float(self.clock()); O = self.st.get('orders') or {}
        placed = [r for r in O.values() if not r.get('external') and now - float(r.get('placed') or 0) <= 3600]
        rej = [r for r in placed if r.get('status') == 'rejected' and now - float(r.get('placed') or 0) <= 1800]
        n_h, n_r = int(self.safe('kill_orders_h', 12)), int(self.safe('kill_rejects_30m', 5)); why = None
        # V0.11 S2C fix round: the orders a stop of the owner's cancelled itself (stop_x) are his act, not activity without a plan: the stop of a full ladder held
        # the core's buy too. _stopping keeps them few; more of them than the limit in an hour is a loop, and then they count as well
        own_ = [r for r in placed if not r.get('stop_x')]
        if len(placed) - len(own_) <= n_h: placed = own_
        if len(placed) > n_h: why = f'{len(placed)} פקודות של הבוט בשעה האחרונה (התקרה {n_h})'
        elif len(rej) >= n_r: why = f'{len(rej)} פקודות נדחו ב-30 הדקות האחרונות (הסף {n_r})'
        h_ = next((h for h in self.st['halts'] if h['kind'] == 'kill'), None)
        if why is None:
            if h_ and now - float(h_.get('last') or h_['t']) > ENTRY_HALT_S: self.st['halts'] = [h for h in self.st['halts'] if h is not h_]; self._event('resume', 'מתג העצירה האוטומטי: הפעילות חזרה לרגיל, הקניות חוזרות')
            return
        if h_: h_['last'] = now; return
        self.st['halts'].append(dict(kind='kill', reason='מתג עצירה אוטומטי: ' + why, t=now, last=now, entry_only=True))
        self._cancel_all_bot('מתג עצירה אוטומטי', keep=lambda r: r.get('side') == 'sell')
        self._event('halt', f'מתג עצירה אוטומטי: {why}. קניות חדשות חסומות ל-30 דקות; מכירות ויציאות ממשיכות', push=True, code='kill_switch')

    def _fee_daily(self, v):
        """V0.06: the account's fee as the exchange states it, read once a UTC day and kept (60 days). The 0% maker fee measured from fills
        may come from a promotional fee balance; a change in the stated fee is told at once (the paper and the costs follow the measured fee)."""
        day = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); fd = self.st.setdefault('fee_daily', [])
        if fd and fd[-1].get('day') == day: return
        if not hasattr(v.api, 'prv'): return
        d = v.api.prv('get_my_current_fee', {'pairs': [PAIR]}) or {}
        x = ((d.get('tradingFee') or {}).get(PAIR)) or {}
        raw = {k: x.get(k) for k in x} if isinstance(x, dict) else {'value': str(x)[:80]}
        extra = {k: d.get(k) for k in d if k != 'tradingFee' and ('fee' in str(k).lower() or 'balance' in str(k).lower())}
        row = dict(day=day, raw=raw, extra=extra or None, percent=_f(raw.get('percent')))
        prev = next((r for r in reversed(fd) if r.get('percent') is not None), None)
        fd.append(row); del fd[:-60]
        if prev is not None and row['percent'] is not None and abs(row['percent'] - prev['percent']) > 1e-9:
            self._event('warn', f"העמלה שהבורסה מצהירה עליה השתנתה: {prev['percent']}% → {row['percent']}%. העלות הנמדדת מהמילויים ממשיכה לקבוע; בדוק את דף העלויות", push=True, code='fee_changed')

    def _pending_mode_step(self):
        """9.9.3 (Z9): a mode change that waits for the exchange to confirm the cancels. Returns True when the mode was changed."""
        pm = self.st['pending_mode']
        try: still = [o['cid'] for o in self.venue.open_orders() if o.get('cid') in self.st['orders'] and not (self.st['orders'][o['cid']].get('external') and self.safe('keep_external', True))]
        except Exception: return False
        if still: return False
        r = self._switch_mode(pm['mode'], self.st['mode'], pm.get('usd'), pm.get('prev'))
        if r.get('ok'): return True
        self.st['pending_mode'] = pm; self._event('warn', f"החלפת המצב לא הושלמה: {r.get('error')}"); return False

    def _api_fail(self, e):
        self._flow_api_t = self.clock()                  # V0.11 stage 2 (S2B, M5): a refusal, a timeout or no answer: the flow brake's window is API-degraded
        if getattr(e, 'http', None) == 401 and self.st.get('mode') == 'live' and self._en('security') != 'off' and self.clock() - float(getattr(self, '_t401', 0) or 0) > 86400:
            # V0.11 stage 2 (S2D, X7): the exchange refuses the key itself: told once a day (a revoked key, a changed permission, an address off its list)
            self._t401 = self.clock(); f_ = getattr(self.notify, 'critical', None)
            try: f_ and f_('money', f'🔐 הבורסה דוחה את המפתח של החשבון {self.name} (401). אם לא שינית אותו: היכנס לבורסה, בדוק את רשימת המפתחות והפעילות, והחלף מפתח.')
            except Exception: pass
        h = self.venue.health() if self.venue else {}
        if (h.get('consecutive_fails') or 0) >= 8 and 'api' not in self.st['pauses']:
            self.st['pauses']['api'] = f'הבורסה לא עונה ({e})'; self._event('pause', f'השהיה: הבורסה לא עונה ({e})', push=True, code='pause_api')

    def _sync(self):
        open_ = {o['cid']: o for o in self.venue.open_orders() if o.get('cid')}
        mine = self.st['orders']; unknown = [c for c in open_ if c not in mine]
        if unknown:
            if self.cfg.get('adopt_external', True):
                for c in unknown: self._adopt(open_[c])
            else: self.halt('unknown', f'נמצאו {len(unknown)} פקודות פתוחות שהבוט לא שלח ({", ".join(unknown[:3])})')
        may_ = self._lk_plan(open_)                                         # V0.11 stage 2 (S2C fix round, M8): which orders are looked up in this step when their points are short
        for cid, rec in mine.items():
            if rec.get('final') and rec.get('status') == 'rejected' and cid in open_: rec['final'] = False; self._event('warn', f'פקודה {cid} נרשמה כדחויה אבל פתוחה בבורסה; הבוט עוקב אחריה')
            if rec.get('lost') and cid in open_:            # 9.9.2: a 'lost' order that shows up open again is tracked (and cancelled if a halt is on)
                rec.update(final=False, lost=False, status='open'); self._event('warn', f'פקודה {cid} שנרשמה כאבודה נמצאה פתוחה בבורסה; הבוט עוקב אחריה', push=True)
            if may_ is not None and cid not in open_ and cid not in may_ and (not rec.get('final') or rec.get('lost') or rec.get('late_watch') or self._settle_due(rec, mark=False)):
                if not rec.get('final') and self._lk_skip(cid): self._sync_fail = True
                continue
            if rec.get('lost') and self.safe('lost_watch', True):
                if self.clock() - float(rec.get('lost_check') or 0) >= 60:
                    rec['lost_check'] = self.clock(); o_, g_ = self._order_lookup(cid, rec)
                    if g_ is None: continue                                 # 9.9.6: the lookup failed this step; nothing is decided on this order
                    if o_ is None: self._absent_note(rec)                   # V0.11 stage 2 (S2C, M8): an answered "not found" after the transit bound confirms it
                    if o_ is not None:
                        f0_ = float(rec.get('filled') or 0.)
                        if not self._booked(rec, o_, lost=False): rec['lost_check'] = 0; continue          # (S2C fix round: not booked: still on the watch, asked again at the next step)
                        self._event('warn', f"פקודה {cid} שנרשמה כאבודה נמצאה בבורסה ({o_.get('status')}); הספרים עודכנו", push=True)
                        self._late_fill(rec, f0_)
                        if not rec.get('final') and any(h['kind'] in HALT_BLOCK for h in self._hard()): self._cancel(rec, resend=True)
                    elif self.clock() - float(rec.get('lost_t') or rec['placed']) > 86400:
                        rec['lost'] = False
                        lw_ = self.safe('lost_hold', True) and float(self.safe('lost_watch_days', 7) or 0) > 1       # V0.11 (S0-10): looked up once an hour until lost_watch_days
                        if lw_: rec['late_watch'] = True
                        if self.safe('lost_cancel_backoff', True): self._event('warn', f'פקודה {cid} לא נמצאה בבורסה 24 שעות; הבוט מפסיק לחפש אותה. בדוק באתר שאינה פתוחה.'
                                                                              + (f" (הבוט עוד בודק אותה פעם בשעה עד {float(self.safe('lost_watch_days', 7)):g} ימים; מילוי מאוחר יירשם)" if lw_ else ''), push=True)
                continue
            if rec.get('late_watch'):
                # V0.11 (S0-10, safety.lost_hold): an order not found for 24 hours is still looked up once an hour until lost_watch_days (V0.10 stopped
                # at 24 hours, and a fill that showed up later was never booked: BTC the books did not know). Found: booked like any fill.
                if not self.safe('lost_hold', True) or self.clock() - float(rec.get('lost_t') or rec['placed']) > float(self.safe('lost_watch_days', 7) or 0) * 86400: rec['late_watch'] = False
                elif self.clock() - float(rec.get('lost_check') or 0) >= 3600:
                    rec['lost_check'] = self.clock(); o_, g_ = self._order_lookup(cid, rec)
                    if o_ is None: self._absent_note(rec)
                    if o_ is not None:
                        f0_ = float(rec.get('filled') or 0.)
                        if not self._booked(rec, o_, late_watch=False): rec['lost_check'] = 0; continue
                        self._event('warn', f"פקודה {cid} שלא נמצאה בבורסה יותר מיום נמצאה ({o_.get('status')}, בוצעו {float(rec.get('filled') or 0):.8f} BTC); הספרים עודכנו", push=True)
                        self._late_fill(rec, f0_)
                        if not rec.get('final') and any(h['kind'] in HALT_BLOCK for h in self._hard()): self._cancel(rec, resend=True)
                if rec.get('final'): continue
            if rec.get('final'):
                if self._settle_due(rec):
                    # V0.11 stage 2 (S2C, live.safety.late_fill_book): the read settle_s after a cancel or an expiry with a rest (a fill just before it)
                    o_, g_ = self._order_lookup(cid, rec)
                    # (no answer, an archive that does not list it yet, or an answer older than what is known here, open again or less filled: it is not read. The day
                    # after which it is given up is a day of reads, not of the clock: V0.11 S2C fix round, a bot that was off for days gave up at its first read)
                    done_ = (o_ is not None and o_.get('status') in ('filled', 'cancelled', 'expired', 'rejected') and float(o_.get('filled') or 0.) >= float(rec.get('filled') or 0.) - 1e-12) or (self.clock() - float(rec['final_t']) > 86400 and int(rec.get('settle_n') or 0) >= SETTLE_GIVE_UP)
                    if o_ is not None:
                        f0_ = float(rec.get('filled') or 0.)
                        if self._booked(rec, o_, **(dict(settled=True) if done_ else {})): self._late_fill(rec, f0_)
                        else: rec['settle_n'] = max(int(rec.get('settle_n') or 1) - 1, 0); rec['settle_t'] = 0.          # not booked: it is not read yet
                    elif done_: rec['settled'] = True
                    continue
                if (self.safe('late_fee', True) and float(rec.get('filled') or 0) > 0 and not float(rec.get('fee_seen') or 0) and int(rec.get('fee_polls') or 0) < 3
                        and self.clock() - float(rec.get('fee_poll_t') or rec.get('filled_at') or rec['placed']) >= 30 and self.clock() - float(rec['placed']) < 86400):
                    # 9.9.3: a filled order that shows no fee yet is read again (up to 3 times), so a fee the exchange reports late is still booked
                    rec['fee_polls'] = int(rec.get('fee_polls') or 0) + 1; rec['fee_poll_t'] = self.clock()
                    o_, g_ = self._order_lookup(cid, rec)
                    if o_ is not None and self._update(rec, o_) is False: rec['fee_polls'] -= 1; rec['fee_poll_t'] = 0.      # (S2C fix round: a fee that was not booked did not use the read up)
                continue
            if cid in open_:
                rec.pop('miss_t', None); self._update(rec, open_[cid])
                if rec.get('expire_at') and not rec.get('final') and not rec.get('cancel_req') and self.clock() >= rec['expire_at'] + 20:
                    rec['note'] = 'פג תוקף: בוטלה על ידי הבוט'; self._cancel(rec, why='פג תוקף')          # 7.2: the bot enforces the expiry itself (GTC fallback, or an exchange that expires late)
                continue
            o, g_ = self._order_lookup(cid, rec)
            if o is not None: rec.pop('miss_t', None)
            elif rec.get('miss_t') is None and self._lkb_on(): rec['miss_t'] = round(self.clock(), 1)      # V0.11 stage 2 (S2C, M8 rule 2b): since when the open orders do not show it and no lookup finds it
            if g_ is None and not self._exit_lost_due(rec): continue        # 9.9.6: the lookup failed this step; the other orders still sync (S2C, M8 rule 2b: an exit does not wait for 30 failures)
            if o is None:
                if (rec['status'] in ('sent', 'unknown') and self.clock() - rec['placed'] > self._lost_after(rec)) or self.clock() - rec['placed'] > 900 or self._exit_lost_due(rec):
                    rec.update(status='lost', final=True); self._event('warn', f'פקודה {cid} לא נמצאה בבורסה; ההתאמה ליתרה תבדוק אם בוצעה', push=True)
                    if self.safe('lost_watch', True):
                        # 9.9.2: cancel it by its id (if it is open but hidden from the queries, it dies, so the sleeve's next order is no duplicate)
                        rec.update(lost=True, lost_t=self.clock(), lost_check=self.clock()); self._cancel(rec, resend=True)
                    self._absent_note(rec)                              # V0.11 stage 2 (S2C, M8)
                continue
            was_req = rec.get('cancel_req'); self._update(rec, o)
            early = rec['status'] == 'expired' and rec.get('expire_at') and self.clock() < rec['expire_at'] - 300
            if rec['final'] and not was_req and rec['sleeve'] in ('bid', 'swing') and (rec['status'] == 'cancelled' or early):
                rec['exchange_cancel'] = True
                if early and hasattr(self.venue, 'gtd'): self.venue.gtd = False
                self._event('warn', f'הבורסה {"סגרה מוקדם" if early else "ביטלה"} פקודה של {SLEEVE_HE[rec["sleeve"]]}' + ('. הבוט יציב אותה מחדש עד סוף החלון.' if rec['sleeve'] == 'bid' and rec['side'] == 'buy' else '.'))
        for c in [c for c, r in mine.items() if r.get('final') and self.clock() - r['placed'] > 3 * 86400 and not self._referenced(c)]: del mine[c]

    def _order_lookup(self, cid, rec):
        """9.9.6 (safety.sync_isolate): one order's lookup. A failure is counted on that order and the others keep syncing; the step still
        counts as not confirmed (no new buy). After 30 failures in a row (about 5 minutes) the order is handled as not found (the 'lost' path:
        cancelled by its id and watched for 24 hours), so one lookup that always fails cannot block the buys for good. 9.9.5: the exception
        left the whole sync and the orders after it in the books were not synced. Returns (order or None, found: True/False, None = failed now)."""
        n0_ = getattr(getattr(self.venue, 'api', None), 'calls', None); at_ = self.__dict__.setdefault('_lk_at', {}); at_[cid] = (float(self.clock()), (at_.get(cid) or (0., 0.))[1])
        try:
            try: o = self.venue.order(cid, **self._lookup(rec))
            finally: self._lk_used(n0_, rec)                                     # V0.11 stage 2 (S2C fix round, M8): its points, in the lookups' share of the minute
            rec.pop('lookup_fails', None); at_[cid] = (at_[cid][0], float(self.clock()))
            # V0.11 stage 2 (S2C, M8): the exchange answered this step (an archive cut at its page limit is no answer about an order not in it)
            self.__dict__.setdefault('_lk', {})[cid] = (self.__dict__.get('_step_i'), o is not None or not getattr(getattr(self.venue, 'api', None), 'page_truncated', False), o is not None)
            return o, o is not None
        except Exception as e:
            if not self.safe('sync_isolate', True): raise
            rec['lookup_fails'] = int(rec.get('lookup_fails') or 0) + 1; rec['lookup_err'] = str(e)[:160]
            if rec['lookup_fails'] >= 30: return None, False                # decided as not found: it does not keep the buys blocked
            self._sync_fail = True; return None, None

    def _lookup(self, rec):
        """9.9.3 (K11): the archive window for one order: from when the bot sent it, or, for an order adopted from the website, open before the
        start or relinked after a restart (the bot's 'placed' is when it first saw it), from 7 days before it was first seen; and never later
        than the exchange's own create time when known. Off (safety.lookup_window): 9.9.2's window from 'placed'."""
        if not self.safe('lookup_window', True): return dict(since=rec['placed'])
        since = float(rec['placed'])
        if rec.get('adopted') or rec.get('external'): since = float(rec.get('first_seen') or rec['placed']) - 7 * 86400
        return dict(since=since, created=rec['created']) if rec.get('created') else dict(since=since)

    def _boot_relink(self, link_only=False):
        """V0.11 (S0-01, safety.wal_place): once after a start. The books are written before each order is sent, but its sleeve points to it only
        after the exchange answers; a crash in between leaves an order the books know that no sleeve points to, and the sleeve would send another
        (two harvest buys, two range buys). The first sync has already looked every order up by its id, so what is still open here is linked back
        to its sleeve where the order itself says where it belongs (the chase it was sent for, the harvest lot it sells, the harvest buy's level,
        the range buy's window, the swing's target or stop), and cancelled otherwise (its sleeve places it again; a fill before the cancel is
        booked as usual). The page's manual orders, the emergency sale, test orders and orders of the website are never touched.
        link_only (V0.11 S2C second fix round): some order could not be read yet: what the exchange lists open is linked, and nothing is cancelled."""
        h = self.st.get('harvest') or {}; R = h.get('real') or {}; done_ = []; gone_ = []
        live_ = lambda c_: c_ and (self.st['orders'].get(c_) or {}).get('final') is False
        for cid, rec in list(self.st['orders'].items()):
            if rec.get('final') or rec.get('external') or rec.get('adopted') or rec.get('sleeve') in ('manual', 'liq', 'test', 'stale'): continue
            if cid not in (getattr(self, '_boot_cids', None) or ()) or self._referenced(cid): continue          # only what the previous run left
            if link_only and rec.get('status') in ('sent', 'unknown'): continue
            s = rec.get('sleeve'); how = None; ch = self.st['chases'].get(rec.get('chase') or '')
            if ch is not None:
                if not live_(ch.get('cid')): ch['cid'] = cid; how = 'chase'
            elif s == 'harvest' and R and rec.get('side') == 'sell' and rec.get('hv_lot') is not None:
                L = HV.Ladder(state=R); lot = next((l for l in L.lots if l['id'] == rec['hv_lot']), None)
                if lot is not None and not live_(lot.get('sell_cid')): lot['sell_cid'] = cid; R.update(L.dump()); how = 'harvest_sell'
            elif s == 'harvest' and R and rec.get('side') == 'buy' and rec.get('hv_lv') is not None:
                if not live_((h.get('buy') or {}).get('cid')): h['buy'] = dict(cid=cid, lv=rec['hv_lv'], price=rec.get('price'), qty=rec.get('qty'), t=rec.get('placed')); how = 'harvest_buy'
            elif s == 'bid' and rec.get('side') == 'buy' and rec.get('bid_window') and self.st['bid'].get('state') == 'idle':
                self.st['bid'].update(state='resting', cid=cid, level=rec.get('price'), window=rec['bid_window'], last_window=rec['bid_window'], hold_days=int(rec.get('bid_hold') or 2),
                                      expire=float(rec.get('expire_at') or float(rec.get('placed') or self.clock()) + 86400)); how = 'bid'
            elif (s == 'bid' and rec.get('side') == 'buy' and rec.get('bid_window') and self.st['bid'].get('state') == 'resting' and self.st['bid'].get('window') == rec['bid_window']
                  and not live_(self.st['bid'].get('cid'))):
                # fix round: the range buy placed again in its window (the exchange had cancelled the first) just before the crash: the range buy rests on it
                o0_ = self.st['orders'].get(self.st['bid'].get('cid') or '')
                if o0_ is not None: o0_['replaced'] = True
                self.st['bid']['cid'] = cid; how = 'bid'
            elif s == 'swing' and rec.get('side') == 'sell' and self.st['swing'].get('state') == 'holding':
                k_ = 'sl_cid' if (rec.get('type') == 'Stop Limit' or rec.get('stop')) else 'tp_cid'
                if not live_(self.st['swing'].get(k_)): self.st['swing'][k_] = cid; how = 'swing'
            if how: rec['relinked'] = how; done_.append(cid); self._life(rec, 'relink', how=how)
            elif link_only or (rec.get('ev_q') or {}).get('status') in ('filled', 'cancelled', 'expired', 'rejected'): continue          # (ended at the exchange: only its booking waits)
            else: self._cancel(rec, why='אחרי הפעלה: פקודה של הריצה הקודמת שאף מסלול לא מצביע עליה'); gone_.append(cid)
        if done_ or gone_:
            self._event('fix', 'אחרי ההפעלה: ' + (f"{len(done_)} פקודות של הריצה הקודמת חוברו חזרה למסלול שלהן ({', '.join(done_[:3])})" if done_ else '')
                        + ('; ' if done_ and gone_ else '') + (f"{len(gone_)} פקודות שאף מסלול לא מצביע עליהן בוטלו ({', '.join(gone_[:3])}); המסלול יציב אותן מחדש אם צריך" if gone_ else ''))
        return dict(linked=done_, cancelled=gone_)

    def _orphan_scan(self, arch):
        """V0.11 (S0-01, safety.orphan_recover): once after a start, filled orders with the bot's prefix in the exchange's archive that the books never
        saw (a sale whose write before sending failed, or orders sent after the copy the books were read from: state_gens). Only orders sent
        between the previous run's last write less 120 s and the moment it stopped (that write plus state_gen_s plus two polls, or the time of the
        unreadable file it left) count: an order of another install during a long stop is not this run's. They are booked only when a fresh
        balance shows exactly them (exchange BTC less the books = their fills, within the reconciliation's tolerance), each into the sleeve its id
        names (a harvest buy becomes a lot paid by the ladder, a harvest sale closes the lot of its size, a range or swing sale its lot; anything
        else the core, which then trades to its target), and the balance is compared again afterwards. Otherwise nothing is booked, the ids are
        set aside and a warning names them. Returns what it did (None while it waits for the orders in flight)."""
        if getattr(self, '_orphan_done', True) or not self.safe('orphan_recover', True): return None
        ps_ = _f(getattr(self, '_prev_saved_at', None)); st0 = _f(self.st.get('started_at'))
        if not ps_ or self.st.get('mode') != 'live' or not st0 or st0 >= self._boot - 1: self._orphan_done = True; return None
        r_ = getattr(self, '_restored', None) or {}
        hi = ps_ + float(self.safe('state_gen_s', 300) or 300) + 2 * float(self.cfg.get('poll_sec') or 10)
        if r_.get('bad_mtime'): hi = max(hi, float(r_['bad_mtime']) + 2 * float(self.cfg.get('poll_sec') or 10))
        lo = ps_ - 120.; hi = min(hi, self._boot)
        known = set(self.st['orders']) | set(self.st['ext_seen']) | set(getattr(self, '_boot_cids', ()) or ()) | set(self._my_cids)
        cand = []
        for x in arch or []:
            o = RealVenue._o(x); c = str(o.get('cid') or '')
            if not c.startswith('bl') or c in known or float(o.get('filled') or 0.) <= 0: continue
            ts_ = self._cid_time(c) or _f(o.get('created'))
            if not ts_ or not (lo <= ts_ <= hi) or self._twin_of(o, archive=True): continue
            cand.append((o, ts_))
        if not cand: self._orphan_done = True; return dict(booked=[], refused=[])
        if any(not r.get('final') and r.get('status') in ('sent', 'unknown') for r in self.st['orders'].values()): return None
        try: b = self.venue.balances(); q = self.venue.quote()
        except Exception: return None
        self.last_bal = b; self._bal_t = self.clock(); self._bal_n += 1
        lim = self.venue.limits(); ex = float(b['BTC']['total']); books = self._books_btc()
        tol = max(lim.lot * 3, ex * float(self.cfg['reconcile_tolerance_pct']) / 100, 1. / float(q['mid']))
        h = self.st.get('harvest') or {}; R = h.get('real') or {}; lots_ = [dict(l) for l in (R.get('lots') or [])]
        hold = dict(core=float(self.st['core'].get('btc') or 0.), manual=float(self.st['manual'].get('lot') or 0.), bid=float(self.st['bid'].get('lot') or 0.), swing=float(self.st['swing'].get('lot') or 0.), lab=float(self.st['lab'].get('lot') or 0.))
        plan = []; ok = True; S = 0.
        for o, ts_ in sorted(cand, key=lambda z: z[1]):
            c = o['cid']; f_ = float(o['filled']); side = o.get('side'); pre = c[2:4]
            net = f_ - (float(o.get('fee') or 0.) if (o.get('fee_ccy') or '').upper() == 'BTC' and side == 'buy' else 0.)
            sl = 'core'; extra = {}
            if side == 'buy':
                if pre == 'ha' and R: sl = 'harvest'
                elif pre == 'ma': sl = 'manual'
                if sl in hold: hold[sl] += net
                S += net
            else:
                own = dict(bi='bid', sw='swing', la='lab', ma='manual').get(pre)
                lot = next((l for l in lots_ if pre == 'ha' and abs(float(l['q']) - f_) <= 1e-8 and not l.get('_used')), None)
                if lot is not None: lot['_used'] = True; sl = 'harvest'; extra = dict(hv_lot=lot['id'])
                elif own == 'manual' and hold['manual'] + hold['core'] >= f_ - 1e-9: sl = 'manual'; m_ = min(hold['manual'], f_); hold['manual'] -= m_; hold['core'] -= f_ - m_
                elif own in ('bid', 'swing', 'lab') and hold[own] >= f_ - 1e-9: sl = own; hold[own] -= f_
                elif hold['core'] >= f_ - 1e-9: hold['core'] -= f_
                else: ok = False
                S -= f_
            plan.append((o, ts_, sl, extra))
        gap_ = ex - books
        if not ok or abs(gap_ - S) > tol:
            ids_ = [o['cid'] for o, *_ in plan]
            self.st['ext_seen'] = (self.st['ext_seen'] + ids_)[-500:]; self._orphan_done = True
            self._event('warn', f"נמצאו {len(ids_)} פקודות מילוי של הבוט מלפני ההפעלה שלא בספרים ({', '.join(ids_[:3])}), אבל היתרה בבורסה לא מראה בדיוק אותן "
                        f"(הפער {gap_:+.8f} BTC, המילויים {S:+.8f}). לא נרשם דבר; בדוק את היתרה באתר.", push=True)
            return dict(booked=[], refused=ids_)
        booked = []
        for o, ts_, sl, extra in plan:
            rec = dict(cid=o['cid'], sleeve=sl, side=o.get('side') or 'buy', type=o.get('type'), qty=o.get('qty') or o.get('filled'), price=o.get('price'), tif=None, placed=ts_, status='sent', filled=0.,
                       avg=None, fee=0., final=False, chase=None, cancel_req=False, recovered=True, created=o.get('created'), first_seen=self.clock(), note='נרשמה אחרי הפעלה: לא הייתה בספרים', **extra)
            self.st['orders'][o['cid']] = rec; self._update(rec, o); booked.append(o['cid'])
            if sl == 'core': self.st['core']['pending'] = True
        after_ = self._books_btc(); self._orphan_done = True; self._need_bal = True
        self._event('fix', f"נרשמו בספרים {len(booked)} פקודות של הבוט שהתמלאו לפני ההפעלה ולא נשמרו ({', '.join(booked[:3])}); היתרה בבורסה הראתה בדיוק אותן."
                    + ('' if abs(ex - after_) <= tol else f' אבל אחרי הרישום הספרים ({after_:.8f}) עדיין לא תואמים לבורסה ({ex:.8f}): בדוק.'), push=True)
        return dict(booked=booked, refused=[])

    def _adopt(self, o, baseline=False):
        """An order placed outside the bot (on the website): tracked under the manual lot so the books keep matching the exchange."""
        cid = o['cid']
        if cid in self.st['orders'] or cid in self.st['ext_seen']: return
        if str(cid).startswith('bl') and self._own_stale(o, baseline): return
        rec = dict(cid=cid, sleeve='manual', side=o.get('side') or 'buy', type=o.get('type'), qty=o.get('qty') or o.get('filled') or 0., price=o.get('price'), tif=None, placed=self.clock(), status='open', filled=0., avg=None, fee=0., final=False, chase=None, cancel_req=False, external=True, note='נשלחה מחוץ לבוט',
                   adopted=True, first_seen=self.clock(), created=o.get('created'))
        self.st['orders'][cid] = rec; self.st['ext_seen'].append(cid); self.st['ext_seen'] = self.st['ext_seen'][-500:]
        if baseline:      # open before the start: what it already filled is in the starting balance; only later fills count
            rec.update(filled=float(o.get('filled') or 0.), fee_seen=float(o.get('fee') or 0.), note='פתוחה מלפני ההפעלה'); self._event('external', 'פקודה פתוחה מלפני ההפעלה נקלטה לחלק הידני'); return
        self._event('external', f"פקודה שלא נשלחה מהבוט ({'קנייה' if rec['side'] == 'buy' else 'מכירה'}) נקלטה לחלק הידני", push=True); self._update(rec, o)

    def _own_stale(self, o, baseline):
        """8.2.1: an open order with this bot's prefix that the books do not know, from before a restart or a restore. A harvest sell that a
        lot still points to is linked back to that lot; anything else of the bot's is cancelled (its sleeve places it again).
        Returns True when handled. In 8.1-8.2 such an order became 'manual', its BTC was counted twice and the account halted."""
        if self._twin_of(o): return True                  # 9.9.5: another copy's order is not cancelled; this copy stops instead
        cid = o['cid']; h = self.st.get('harvest') or {}; R = h.get('real') or {}; L = HV.Ladder(state=R) if R else None
        lot = next((l for l in (L.lots if L else []) if l.get('sell_cid') == cid), None)
        if lot is None and L and str(cid).startswith('blha') and (o.get('side') or '') == 'sell':
            lot = next((l for l in L.lots if abs(float(o.get('qty') or 0) - l['q']) <= 1e-8 and not l.get('sell_cid')), None)
        rec = dict(cid=cid, sleeve='harvest' if lot else 'stale', side=o.get('side') or 'buy', type=o.get('type'), qty=o.get('qty') or 0., price=o.get('price'), tif=None,
                   placed=self.clock(), status='open', filled=float(o.get('filled') or 0.) if baseline else 0., fee_seen=float(o.get('fee') or 0.) if baseline else 0., avg=None, fee=0., final=False,
                   adopted=True, first_seen=self.clock(), created=o.get('created'))
        if lot is not None:
            rec.update(hv_lot=lot['id'], note='פקודת המכירה של המנה מלפני ההפעלה'); lot['sell_cid'] = cid; R.update(L.dump())
            self.st['orders'][cid] = rec; self._hv_ev('relink', f'קציר טווח: פקודת המכירה של מנה {lot["id"]} ({lot["q"]:.8f} BTC ב-{float(o.get("price") or 0):,.1f}) נמצאה בבורסה וחוברה חזרה למנה')
            return True
        hold_s = float(self.safe('stale_hold_s', 900) or 0)
        if hold_s > 0 and self.clock() - max(self._boot, self._twin_after) < hold_s:
            # V0.08: in the first minutes after a start (or after real money is turned on) an unknown order with the bot's prefix is left alone: it
            # may be a leftover of this bot, or the resting order of another install that ran until a minute ago (13.12: V0.07 cancelled 9.9.22's
            # harvest sell). Nothing is booked for it; the twin check of the other installs has these minutes to speak first.
            hs = self.st.setdefault('stale_hold', {})
            if cid not in hs:
                hs[cid] = self.clock()
                self._event('external', f"פקודה של הבוט שלא בספרים ({'קנייה' if rec['side'] == 'buy' else 'מכירה'} {float(rec['qty'] or 0):.8f}) נמצאה בבורסה. "
                            f"היא לא מבוטלת ב-{int(hold_s // 60)} הדקות הראשונות: אם רץ עכשיו עותק אחר של הבוט, היא שלו. אחר כך היא תבוטל כפקודה ישנה.")
            return True
        (self.st.get('stale_hold') or {}).pop(cid, None)
        self.st['orders'][cid] = rec; self._cancel(rec)
        self._event('cancel', f"פקודה של הבוט מלפני ההפעלה ({'קנייה' if rec['side'] == 'buy' else 'מכירה'} {float(rec['qty'] or 0):.8f}) בוטלה; המסלול שלה יציב אותה מחדש אם צריך")
        return True

    def _scan_external(self):
        """Every 2 minutes: finished orders since the start that the bot did not send (e.g. filled at once on the website) are adopted too."""
        if self.clock() - self.st.get('_ext_scan', 0) < 120 or not isinstance(self.venue, RealVenue) or not self.cfg.get('adopt_external', True): return
        self.st['_ext_scan'] = self.clock(); t0 = self.st.get('started_at') or self.clock()
        try: arch = self.venue.api.orders(self.venue.account, archived=True, pair=PAIR, since_ms=int((t0 - 60) * 1000)) or []
        except Exception: return
        if not getattr(self, '_orphan_done', True):
            try: self._orphan_scan(arch)                 # V0.11 (S0-01): own fills the books never saw
            except Exception: self._orphan_done = True; self.log('live orphan scan', traceback.format_exc()[-400:])
        self.st['exchange_orders'] = [dict(cid=x.get('clientOrderId'), side=(x.get('side') or '').lower(), type=x.get('orderType'), status=norm_status(x.get('status')), qty=_f(x.get('requestedAmountCcy1') or x.get('amountCcy1')),
                                           filled=_f(x.get('executedAmountCcy1'), 0.), avg=_f(x.get('averagePrice')), fee=_f(x.get('feeAmount'), 0.), t=x.get('serverCreateTimestamp'), mine=(x.get('clientOrderId') in self.st['orders'] or str(x.get('clientOrderId') or '').startswith('bl'))) for x in arch[:200]]
        for x in arch:
            o = RealVenue._o(x); c = o.get('cid')
            if c and str(c).startswith('bl') and c not in self.st['orders'] and c not in self.st['ext_seen'] and (o.get('filled') or 0) > 0:
                if self._twin_of(o, archive=True): continue  # 9.9.5: a filled order of another copy of the bot (it may never have been open long enough to be seen)
            if not c or c in self.st['orders'] or c in self.st['ext_seen'] or str(c).startswith('bl'): continue
            try: ts_ = float(x.get('serverCreateTimestamp') or 0) / 1000.
            except Exception: ts_ = 0.
            if ts_ and ts_ < t0: continue
            if (o.get('filled') or 0) > 0: self._adopt(o)
            else: self.st['ext_seen'].append(c)

    # ---------- manual orders from the page
    def manual_order(self, side, kind, usd=None, btc=None, price=None):
        with self.lock:
            if self.st['mode'] == 'off' or self.venue is None: return dict(ok=False, error='המסחר כבוי')
            side = 'buy' if side == 'buy' else 'sell'; hb_ = [h for h in self.st['halts'] if h['kind'] in HALT_BLOCK]
            if hb_ and self.safe('manual_sell_free', True):
                # V0.11 (B2 fix round, live.safety.manual_sell_free): only a halt that stops everything refuses a manual order. An entry-only block
                # (another copy of the bot in warn or entry mode, the books in mode entry) refuses a manual BUY while it holds, never a sell: V0.10
                # refused both for as long as such a block was stored (and S0-11 stores one in warn mode too, refreshed by every new order of the copy)
                if any(not h.get('entry_only') for h in hb_): return dict(ok=False, error='המסחר עצור. לחץ "המשך מסחר" קודם.')
                fh_ = next((h for h in hb_ if self._entry_fresh(h)), None)
                if side == 'buy' and fh_ is not None:
                    return dict(ok=False, error='קניות חדשות חסומות: ' + str(fh_.get('reason') or WARN_HE.get(fh_['kind'], fh_['kind']))[:160] + '. מכירה מותרת; "המשך מסחר" מסיר את החסימה.')
            elif hb_: return dict(ok=False, error='המסחר עצור. לחץ "המשך מסחר" קודם.')
            lim = self.venue.limits()
            try: q = self.venue.quote(); self.last_quote = q; b = self.venue.balances(); self.last_bal = b; self._bal_n += 1
            except Exception as e: return dict(ok=False, error=f'אין מחיר או יתרה מהבורסה: {e}')
            if kind == 'limit':
                p = _f(price)
                if not p or p <= 0: return dict(ok=False, error='חסר מחיר')
                if abs(p / q['mid'] - 1) > .2: return dict(ok=False, error='המחיר רחוק יותר מ-20% מהמחיר בבורסה')
                p = lim.px_buy(p) if side == 'buy' else lim.px_sell(p); tif = 'GTC'
            else: p = lim.px_buy(q['ask'] * 1.003) if side == 'buy' else lim.px_sell(q['bid'] * .997); tif = 'IOC'
            qty = _f(btc) if btc not in (None, '') else (_f(usd) or 0.) / p
            free_btc = b['BTC']['total'] - b['BTC']['hold']; sellable = min(free_btc, self.st['manual']['lot'] + self.st['core']['btc'])
            if side == 'buy' and qty * p * 1.003 > b['USD']['total'] - b['USD']['hold']: return dict(ok=False, error=f"אין מספיק דולרים פנויים ({b['USD']['total'] - b['USD']['hold']:.2f}$)")
            if side == 'sell' and qty > sellable + 1e-12: return dict(ok=False, error=f'אפשר למכור עד {sellable:.8f} BTC (החלק הידני והליבה; קניית טווח ותנודה שמורים לפקודות שלהן)')
            if not lim.ok(lim.qty(qty), p): return dict(ok=False, error=f'מתחת למינימום של הבורסה ({lim.min_usd(p):.2f}$)')
            rec = self._place('manual', side, qty, p, tif=tif, force=True)
            self.save(); self._publish(q)
            return dict(ok=bool(rec and rec['status'] != 'rejected'), error=None if rec and rec['status'] != 'rejected' else (rec or {}).get('note') or 'נדחתה', cid=(rec or {}).get('cid'))

    def cancel_order(self, cid):
        with self.lock:
            rec = self.st['orders'].get(cid)
            if not rec or rec.get('final'): return dict(ok=False, error='אין פקודה פתוחה כזו')
            self._cancel(rec); self._event('cancel', f"בוטלה ידנית: {SLEEVE_HE.get(rec['sleeve'], rec['sleeve'])}"); self.save(); return dict(ok=True)

    def _referenced(self, cid):
        h = self.st.get('harvest') or {}; R = h.get('real') or {}
        if (h.get('buy') or {}).get('cid') == cid or any(l.get('sell_cid') == cid for l in R.get('lots') or []) or any(d.get('cid') == cid for d in h.get('deep') or []): return True
        ks_ = ('cid', 'tp_cid', 'sl_cid') if self.safe('wal_place', True) else ('cid', 'tp_cid')          # V0.11 (S0-01): the swing's exchange stop too
        if any(self.st[s].get(k) == cid for s in ('bid', 'swing') for k in ks_) or any(ch.get('cid') == cid for ch in self.st['chases'].values()): return True
        return self._late_keep(cid)                                                                 # V0.11 (S0-10)

    # ---------- 8.1: range harvest (the frozen D HARVEST lots) with its own budget, in shadow and in real money
    def _hv(self):
        h = self.st.setdefault('harvest', dict(HV_DEF))
        for k, v in HV_DEF.items(): h.setdefault(k, v if not isinstance(v, (dict, list)) else type(v)(v))
        return h

    def hv_btc(self):
        R = (self.st.get('harvest') or {}).get('real') or {}
        return sum(float(l.get('q') or 0.) for l in R.get('lots') or []) if (self.st.get('harvest') or {}).get('mode') in ('real', 'paused') or R.get('lots') else 0.

    def hv_pending_btc(self):
        """9.9.3 (K7): BTC that harvest orders have filled but that is not in a lot yet (the lot is made or closed when the order is final):
        + for a partly filled buy, - for a partly filled sell. The balance check counts it, so a partial fill is no mismatch."""
        if not self.safe('hv_partial_reconcile', True): return 0.
        return sum(float(r.get('hv_q') or 0.) * (1 if r.get('side') == 'buy' else -1) for r in self.st['orders'].values()
                   if r.get('sleeve') == 'harvest' and not r.get('hv_done') and not r.get('hv_liq') and r.get('hv_q'))

    def hv_pending_usd(self):
        """Dollars harvest orders have moved that the ladder's cash does not show yet: - for a partly filled buy, + for a partly filled sell."""
        return sum((-(float(r.get('hv_usd') or 0.) + float(r.get('hv_fee') or 0.)) if r.get('side') == 'buy' else (float(r.get('hv_usd') or 0.) - float(r.get('hv_fee') or 0.)))
                   for r in self.st['orders'].values() if r.get('sleeve') == 'harvest' and not r.get('hv_done') and not r.get('hv_liq') and r.get('hv_q'))

    def hv_value(self, px):
        h = self.st.get('harvest') or {}; R = h.get('real')
        if not R or (h.get('mode') not in ('real', 'paused') and not R.get('lots')): return 0.
        return float(R.get('cash') or 0.) + self.hv_btc() * float(px or 0.)

    def hv_reserved(self, booked=False):
        """The real ladder's cash that is not on a resting buy order (the order's own money is already held by the exchange).
        V0.11 (S0-06, live.safety.one_free_usd): and not spent by a partly filled buy either (hv_pending_usd: the ladder's cash shows that
        spend only when the order is final; V0.10 counted it as free while the exchange's total had already paid it, so the other sleeves
        were short by it), and also in shadow or off while real lots are open (V0.10: 0, so that cash was free for the other sleeves while
        eq_used kept it out of the core). It is what _hv_cash_check claims, less what rests on the exchange.
        booked (B4 fix round; the paths that take cash out of the ladder: the release, hv_release_cash, a budget cut): a partly filled sell's
        dollars are not counted. They are the ladder's (the other sleeves still may not spend them), but they reach its cash only when the
        sell is final, with its lot's close, so taking them out now drove the cash below 0 (and the lot's whole cost stayed in the budget: a
        false loss-cap stop and a budget left with no money). One_free_usd off: V0.10 (no partly filled order counted at all)."""
        h = self.st.get('harvest') or {}; R = h.get('real'); v2_ = self.safe('one_free_usd', True)
        if not R or (h.get('mode') not in ('real', 'paused') and not (v2_ and R.get('lots'))): return 0.
        on = 0.
        for b in [h.get('buy') or {}] + list(h.get('deep') or []):
            rec = self.st['orders'].get(b.get('cid') or '')
            if rec and not rec.get('final'): on += (float(rec['qty']) - float(rec.get('filled') or 0.)) * float(rec.get('price') or 0.) * (1 + self._hv_fee())
        pu_ = self.hv_pending_usd() if v2_ else 0.
        if booked: pu_ = min(pu_, 0.)          # B4 fix round: only what partly filled buys spent; a partly filled sell's dollars come with its lot's close
        return max(float(R.get('cash') or 0.) + pu_ - on, 0.)

    def _bal_key(self):
        """V0.11 (S0-06): which balance read the books stand on: this process's id and the count of its reads (every assignment of
        last_bal). A count, not a time: the tests freeze the clock. The id keeps a record of an earlier run from matching a read of this one."""
        return f"{getattr(self, '_bal_id', '')}.{getattr(self, '_bal_n', 0)}"

    def _unbooked_buys(self):
        """V0.11 (S0-06, live.safety.one_free_usd): the dollars of the bot's buys sent after the last balance read: neither their hold nor
        their fill is in last_bal yet (it is read at most every 30 s, before this step's orders), so the free dollars it shows still hold
        them. A filled part costs what it paid with its fee; a part still open holds its price with the fee."""
        k = self._bal_key(); fee = self._hv_fee(); out = 0.
        for r in self.st['orders'].values():
            if r.get('side') != 'buy' or r.get('external') or r.get('bal_n') != k or r.get('status') == 'rejected': continue
            f_ = float(r.get('filled') or 0.)
            out += f_ * float(r.get('avg') or r.get('price') or 0.) + float(r.get('fee') or 0.)
            if not r.get('final'): out += max(float(r.get('qty') or 0.) - f_, 0.) * float(r.get('price') or (self.last_quote or {}).get('ask') or 0.) * (1 + fee)
        return out

    @staticmethod
    def _hv_new_ladder(h):
        """the harvest turned to real money makes a new ladder (its budget comes out of the free dollars), not a paused one that goes on"""
        return not h.get('real') or (not h['real'].get('lots') and h.get('mode') not in ('real', 'paused'))

    def hv_reserve(self):
        """V0.10: dollars set aside for a request to turn the harvest to real money that waits its 24 hours (the engine's governance sets it
        with hv_set_reserve): the budget it will take, with the fee of selling BTC to free it. The core does not plan with them and the other
        sleeves do not spend them (eq_used, free_usd), so they are there when the request comes due. 0 when nothing waits."""
        h = self.st.get('harvest') or {}; r = h.get('reserve')
        if not r or not self._hv_new_ladder(h) or not self.safe('hv_reserve', True): return 0.
        b = r.get('budget') if r.get('budget') is not None else h.get('budget')
        try: return max(float(b or 0.), 0.) * (1 + 2 * self._hv_fee())
        except Exception: return 0.

    def hv_reserve_short(self):
        """V0.10: the dollars a waiting harvest request still lacks: what is set aside for it (hv_reserve) less the free dollars no other sleeve
        holds (what set_harvest will compare its budget with when the request comes due). 0 when nothing waits or the dollars are there."""
        rv = self.hv_reserve()
        if rv <= 0 or not self.last_bal: return 0.
        return max(rv - self.free_usd(exclude='harvest'), 0.)

    def _hv_reserve_same(self, on, budget):
        """V0.11 (live.safety.hv_reserve_nolock): would hv_set_reserve change nothing? Read without the account's lock and without creating
        anything (the engine asks every minute for every account, in the heartbeat thread; V0.10 took the lock first, so a step holding it
        through exchange calls held the heartbeat too). A change, or any doubt, goes on to the locked path, which checks again."""
        try:
            h = self.st.get('harvest') or {}; old = h.get('reserve')
            new = dict(budget=None if budget is None else max(0., float(budget))) if on and self._hv_new_ladder(h) and self.safe('hv_reserve', True) else None
            return (old or None) == new
        except Exception: return False

    def hv_set_reserve(self, on, budget=None):
        """V0.10: a request to turn the harvest to real money waits (on) or ended (applied, cancelled, failed: off). The core is sized again now."""
        if self.safe('hv_reserve_nolock', True) and self._hv_reserve_same(on, budget): return False       # V0.11: nothing changes, no lock taken
        with self.lock:
            h = self._hv(); old = h.get('reserve')
            new = dict(budget=None if budget is None else max(0., float(budget))) if on and self._hv_new_ladder(h) and self.safe('hv_reserve', True) else None
            if (old or None) == new: return False
            if new: h['reserve'] = new
            else: h.pop('reserve', None)
            if self.safe('core_resize_on_budget', True): self.st['core']['pending'] = True
            b_ = (new or old or {}).get('budget'); b_ = h.get('budget') if b_ is None else b_
            self._hv_ev('reserve', f'קציר טווח: {float(b_ or 0):.2f}$ שמורים לבקשה להפעיל בכסף אמיתי; הליבה לא משתמשת בהם עד שהיא נכנסת לתוקף' if new
                        else 'קציר טווח: הבקשה להפעיל בכסף אמיתי הסתיימה; הדולרים ששמרו לה חזרו לליבה')
            self.save()
            try: self._publish(self.last_quote)
            except Exception: pass
            return True

    def hv_snapshot(self):
        """V0.10: the harvest's state as it is now, so a change made under the lock can be undone before any step runs (hv_restore): the
        engine's governance applies a due request this way, and undoes it when the request was cancelled during the attempt"""
        with self.lock: return dict(copy.deepcopy(self._hv()), **({'_mod': copy.deepcopy(self._mod('harvest'))} if self._mod('harvest') else {}))          # (V0.11 S2E: with its move to shadow)

    def hv_restore(self, snap, why):
        """V0.10: the harvest back to snap (hv_snapshot), its events kept and the undo added; the core is sized again"""
        with self.lock:
            ev = list(self._hv().get('events') or []); h = copy.deepcopy(snap); m_ = h.pop('_mod', None); h['events'] = ev; self.st['harvest'] = h
            if m_ and not self._mod('harvest'): self.st.setdefault('modules', {})['harvest'] = m_
            self._mod_line('harvest', by='governance')          # S2E second fix round: the journal's last line said real money: what it is again now, whole, or a start on older books would bring the cancelled act back
            if self.safe('core_resize_on_budget', True): self.st['core']['pending'] = True
            self._hv_ev('mode', why, push=True); self.save()
            try: self._publish(self.last_quote)
            except Exception: pass
            return True

    def _hv_fee(self):
        try:
            r_ = self.fee_model().get('rate')
            return float(r_) if r_ is not None else .0025                # V0.02: a measured 0 is 0 (`or .0025` read it as missing)
        except Exception: return .0025

    def _hv_ev(self, kind, text, push=False, code=None, ctx=None):
        h = self._hv(); h['events'] = (h.get('events') or [])[-199:] + [dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), kind=kind, text=text)]
        self._event('harvest', text, push=push, code=code, ctx=ctx)

    def set_harvest(self, mode=None, budget=None, confirm=None, max_loss_pct=None, shadow_budget=None, depth=None, by='owner'):
        """Modes: off (nothing), shadow (paper lots on live CEX.IO prices), real (orders), paused (real lots keep their sells, no new buys).
        real needs the account in live mode and the typed phrase once. The budget comes out of the free dollars of the sub-account.
        V0.11 (B0 fix round, live.safety.hv_refuse_whole; off = V0.10): a request that is refused, or raises, changes nothing: the harvest goes
        back to how it was before the call (the approval given and the events stay). Every refusal comes before any order is cancelled or saved,
        so only the values in memory needed it: V0.10 kept those read before the refusal (a max loss sent with a budget that is not a number;
        a budget raise, the real ladder's cash included, sent with mode real on an account that is not live), and the next step saved them."""
        with self.lock:
            snap_ = copy.deepcopy(self._hv()) if self.safe('hv_refuse_whole', True) else None; op_ = (self.st.get('ctl') or {}).get('op')
            try: r_ = self._set_harvest(mode, budget, confirm, max_loss_pct, shadow_budget, depth, by)
            except BaseException:
                if snap_ is not None: self._hv_unrefuse(snap_)
                if (self.st.get('ctl') or {}).get('op') != op_: self._mod_line('harvest', by=by)          # S2E second fix round: its line is in the journal already: what the harvest is after all
                raise
            if snap_ is not None and not (r_ or {}).get('ok'): self._hv_unrefuse(snap_)
            return r_

    def _hv_unrefuse(self, snap):
        """V0.11 (live.safety.hv_refuse_whole): the harvest back to snap (taken by set_harvest before the request), in place (whoever holds
        st['harvest'] sees it), keeping the approval given (confirmed, as V0.10) and the events"""
        h = self._hv(); keep_ = {k: h[k] for k in ('confirmed', 'events') if k in h}
        h.clear(); h.update(snap); h.update(keep_)

    def _set_harvest(self, mode=None, budget=None, confirm=None, max_loss_pct=None, shadow_budget=None, depth=None, by='owner'):
        """set_harvest's body (V0.10's set_harvest, unchanged)"""
        with self.lock:
            h = self._hv(); q = self.last_quote or {}; px = q.get('mid'); fee = self._hv_fee(); was_ = self._mod_facts('harvest')
            if self.safe('hv_bad_value', True):           # V0.11: every value checked before any is set (live.safety.hv_bad_value; off = V0.10)
                bv_ = self.hv_values_why(max_loss_pct, depth, shadow_budget)
                if bv_: return dict(ok=False, **bv_)
            if max_loss_pct is not None: h['max_loss_pct'] = min(90., max(5., float(max_loss_pct)))
            if depth is not None: h['depth'] = max(1, min(3, int(depth)))          # 9.1: how many buy levels rest at once (1 = as tested)
            if shadow_budget is not None and float(shadow_budget) > 0:
                h['shadow_budget'] = float(shadow_budget)
                if h.get('shadow') and not (h['shadow'].get('lots')): h['shadow'] = None          # a fresh paper ladder with the new size
            if budget is not None:
                try: budget = max(0., float(budget))
                except (TypeError, ValueError): return dict(ok=False, code='bad_budget', error='היתרה שנשלחה אינה מספר: כתוב סכום בדולרים')      # V0.10: not a bare 'ValueError'
                fx_ = self.safe('hv_budget_fix', True)
                # 9.9.3 (K8): free_usd(exclude='harvest') already holds the sleeve's unspent cash; 9.9.2 added hv_reserved() on top, counting it twice
                free = self.free_usd() if fx_ else self.free_usd(exclude='harvest') + (self.hv_reserved() if h.get('real') else 0.)
                if h.get('real') and h['mode'] in ('real', 'paused'):
                    R = h['real']; add = budget - float(R.get('budget_in') or 0.)
                    if add > 0 and add > free + 1e-9: return dict(ok=False, code='no_free', error=f'יש רק {free:.2f}$ פנויים בתת-החשבון (שלא שייכים לליבה או למסלולים אחרים)')
                    cut_max = self.hv_reserved(booked=True) if fx_ else float(R.get('cash') or 0.)          # 9.9.3: not the money on a resting buy (B4 fix round: nor a partly filled sell's)
                    if add < -.01 and (kp_ := self._hv_keep()) and (kp_ == 'mod' or h['mode'] != 'real'):          # V0.11 stage 2 (S2E): its money goes to the core only by the owner's approved release
                        return dict(ok=False, code='hv_cash_held', error=HV_HELD)
                    if add < 0 and -add > cut_max + 1e-9: return dict(ok=False, code='cut_max', error=f'אפשר להקטין עד {cut_max:.2f}$: השאר כבר במנות פתוחות' + (' או בפקודת קנייה שממתינה בבורסה' if fx_ else ''))
                    if add < -.01 and h['mode'] != 'real' and self._en('hv_move_cash') == 'shadow': self._hv_would(-add, 'cut')          # V0.11 stage 2 (S2E)
                    R['cash'] = float(R.get('cash') or 0.) + add; R['budget_in'] = budget
                elif h.get('reserve') and self._hv_new_ladder(h) and self.safe('hv_reserve', True):
                    e_ = self._hv_budget_room(budget, wait=True)          # V0.10: a waiting request takes the new budget when it comes due
                    if e_: return dict(ok=False, code='no_room', error=e_)
                h['budget'] = budget
            if mode is not None:
                if mode not in ('off', 'shadow', 'real', 'paused'): return dict(ok=False, code='bad_mode', error='מצב לא מוכר')
                if mode == 'real':
                    if self.mod_off('harvest'): return dict(ok=False, code='module_shadow', error='העברת את הקציר לצל: הוא חוזר לכסף אמיתי רק בבקשה שלך (24 שעות), בדף הכללים או בדף החשבון')      # V0.11 stage 2 (S2E): nothing automatic takes the owner's move back
                    if self.st.get('mode') != 'live': return dict(ok=False, code='not_live', error='החשבון לא במצב "כסף אמיתי". הפעל קודם את החשבון עצמו.')
                    if not h.get('confirmed'):
                        if not _consent('harvest_real', confirm): return dict(ok=False, code='need_confirm', error=_consent_err('harvest_real'), need_confirm=HV_CONFIRM)
                        h['confirmed'] = True
                    if not h.get('budget'): return dict(ok=False, code='no_budget', error='קבע יתרה למסלול (בדולרים) לפני ההפעלה')
                    lim = self.venue.limits() if self.venue else None; mn = lim.min_usd(px) if (lim and px) else 12.5
                    if not h.get('real') or (not h['real'].get('lots') and h['mode'] not in ('real', 'paused')):
                        free = self.free_usd(exclude='harvest')
                        if h['budget'] > free + 1e-9: return dict(ok=False, code='no_room', error=self._hv_budget_room(h['budget'], wait=False) or f'היתרה שביקשת ({h["budget"]:.2f}$) גדולה מהדולרים הפנויים ({free:.2f}$)')
                        if h['budget'] < mn * 1.02: return dict(ok=False, code='below_min', error=f'היתרה קטנה ממנה אחת: המינימום של הבורסה עכשיו {mn:.2f}$')
                        L = HV.Ladder(cash=h['budget'], fee=fee); L.mark(px) if px else None
                        h['real'] = dict(L.dump(), budget_in=h['budget'], started=self.clock(), peak=h['budget'])
                        h.pop('reserve', None)          # V0.10: the dollars set aside for the waiting request are the ladder's cash now
                    h['stop_buys'] = None; h.pop('rel', None); h.pop('held', None)
                if mode in ('off', 'shadow') and (c_ := self._hv_leaving()) >= .01:
                    # V0.11 stage 2 (S2E, enforce.hv_move_cash): with no open lot the harvest's cash went to the core at this step, with no approval; held: the
                    # harvest is paused instead, its cash still its own, until the owner's release (hv_move_release)
                    if self._hv_keep(): self._hv_ev('mode', f'קציר טווח: {c_:.2f}$ נשארים שמורים בצד ולא עוברים לליבה. העברה לליבה: בדף הכללים, באישור שלך'); mode = 'paused'
                    elif self._en('hv_move_cash') == 'shadow' and not (h.get('real') or {}).get('lots'):
                        self._hv_would(c_, 'mode')
                if mode == 'off' and (h.get('real') or {}).get('lots'):
                    mode = 'paused'; self._hv_ev('mode', 'קציר טווח: יש מנות פתוחות, לכן המסלול מושהה ולא כבוי. כל מנה נשארת עם פקודת המכירה שלה. כדי לסגור עכשיו: "מכור את כל המנות".')
                self._mod_line('harvest', by=by, mode=mode)          # V0.11 stage 2 (S2E second fix round): the act in the journal: after the last refusal, before the first cancel
                if mode in ('off', 'shadow', 'paused') and h.get('buy'):
                    rec = self.st['orders'].get(h['buy'].get('cid') or '')
                    if rec and not rec.get('final'): self._cancel(rec)
                if mode in ('off', 'shadow', 'paused'):
                    for d_ in h.get('deep') or []:
                        rr = self.st['orders'].get(d_.get('cid') or '')
                        if rr and not rr.get('final'): self._cancel(rr)
                if mode in ('shadow', 'real') and not h.get('shadow'):
                    S = HV.Ladder(cash=float(h.get('shadow_budget') or 100.), fee=fee); S.mark(px) if px else None; h['shadow'] = dict(S.dump(), started=self.clock())
                old = h['mode']; h['mode'] = mode; h['since'] = self.clock()
                self._hv_ev('mode', {'off': 'קציר טווח: כבוי', 'shadow': 'קציר טווח: צל (מנות על נייר במחירי CEX.IO)', 'real': f'קציר טווח: כסף אמיתי, יתרה {h["budget"]:.2f}$',
                                     'paused': 'קציר טווח: מושהה (אין קניות חדשות, המנות הפתוחות נשארות עם פקודת המכירה שלהן)'}[mode] + (f' (היה: {old})' if old != mode else ''), push=mode == 'real')
            elif self._mod_facts('harvest') != was_: self._mod_line('harvest', by=by)          # (a budget, a loss cap or a depth alone; no order is touched by it)
            if self.safe('core_resize_on_budget', True) and (budget is not None or mode is not None):
                # 9.9.11: the harvest budget comes out of the core's capital, so the core is sized again now (an open core chase is
                # cancelled and sent again at the new size) instead of at the next daily target
                self.st['core']['pending'] = True
            warn_ = self.alloc_warning(planned=budget) if budget is not None and self.safe('alloc_warn', True) else None
            self.save()
            # V0.10: the page reads bot.status, which only the 10-second step published; the old mode and budget came back on screen for 8-13 s
            try: self._publish(self.last_quote)
            except Exception: self.log('harvest publish', traceback.format_exc()[-300:])
            return dict(ok=True, harvest=self.hv_view(self.last_quote), **({'warning': warn_} if warn_ else {}))

    @staticmethod
    def hv_values_why(max_loss_pct=None, depth=None, shadow_budget=None):
        """V0.11 (live.safety.hv_bad_value): a harvest value that is not a number, with its sentence (code bad_value), or None. Each is read
        as set_harvest reads it (float, int, float), so what it took before it still takes. V0.10's set_harvest raised a bare ValueError on
        the first bad one (after setting the ones before it), and the 24-hour path queued such a request: at due it raised, and was retried
        every minute for 30 minutes with its dollars set aside."""
        for v_, cast_, he_ in ((max_loss_pct, float, 'תקרת ההפסד (%) שנשלחה אינה מספר: כתוב אחוז בין 5 ל-90'),
                               (depth, int, 'מספר הרמות שנשלח אינו מספר שלם: כתוב 1, 2 או 3'),
                               (shadow_budget, float, 'יתרת הצל שנשלחה אינה מספר: כתוב סכום בדולרים')):
            if v_ is None: continue
            try: cast_(v_)
            except (TypeError, ValueError, OverflowError): return dict(code='bad_value', error=he_)
        return None

    def hv_value_check(self, max_loss_pct=None, depth=None):
        """V0.11: the values of a 24-hour harvest request checked when it is made (the engine's pre=, with hv_real_check); None = fine"""
        if not self.safe('hv_bad_value', True): return None
        w_ = self.hv_values_why(max_loss_pct, depth)
        return w_['error'] if w_ else None

    def hv_real_check(self, budget=None, wait=True):
        """V0.10: what set_harvest(mode='real') would refuse, checked without changing anything (the 24-hour governance path asks this
        before it queues the change, so a request that cannot apply is refused when it is made, not a day later). None = it would apply.
        wait: the request waits 24 hours with its budget set aside (hv_reserve), so the core can free the dollars by then (its BTC counts)."""
        w_ = self.hv_real_why(budget, wait)
        return w_['error'] if w_ else None

    def hv_real_why(self, budget=None, wait=True):
        """V0.10: hv_real_check with its reason code (HV_CODES): None, or dict(code=..., error=...), the codes set_harvest answers with"""
        with self.lock:
            h = self._hv(); q = self.last_quote or {}; px = q.get('mid')
            if self.st.get('mode') != 'live': return dict(code='not_live', error='החשבון לא במצב "כסף אמיתי". הפעל קודם את החשבון עצמו.')
            try: bud = h.get('budget') if budget is None else max(0., float(budget))
            except (TypeError, ValueError): return dict(code='bad_budget', error='היתרה שנשלחה אינה מספר: כתוב סכום בדולרים')
            # without the dollars set aside (live.safety.hv_reserve off) the core does not free them by then: only the free dollars count
            wait = wait and bool(self.safe('hv_reserve', True))
            if (w_ := self._hv_back_why(budget)): return dict(code='hv_cash_held', error=w_)          # V0.11 stage 2 (S2E)
            if not bud: return dict(code='no_budget', error='קבע יתרה למסלול (בדולרים) לפני ההפעלה (בדף "חשבון אמיתי", קציר טווח: "עדכן יתרה")')
            if self._hv_new_ladder(h):
                lim = self.venue.limits() if self.venue else None; mn = lim.min_usd(px) if (lim and px) else 12.5
                e_ = self._hv_budget_room(bud, wait=wait)
                if e_: return dict(code='no_room', error=e_)
                if bud < mn * 1.02: return dict(code='below_min', error=f'היתרה קטנה ממנה אחת: המינימום של הבורסה עכשיו {mn:.2f}$')
            return None

    def _hv_budget_room(self, bud, wait=True):
        """V0.10: is there room for a new harvest budget of bud dollars? The free dollars, and with wait also the core's BTC (the dollars set
        aside for a waiting request are taken out of the core's capital, so the core sells to free them before it comes due). None = room;
        else the reason, with where the dollars are and what to do (V0.09 said only that it is bigger than the free dollars)."""
        q = self.last_quote or {}; px = float(q.get('mid') or 0.)
        free = self.free_usd(exclude='harvest'); core_usd = float(self.st['core'].get('btc') or 0.) * px; seen_ = set()
        held_ = lambda r_: max(float(r_.get('qty') or 0.) - float(r_.get('filled') or 0.), 0.) * float(r_.get('price') or 0.) * (1 + self._hv_fee())
        for ch in self.st['chases'].values():           # and the dollars its resting buy holds (a maker order can wait minutes before it fills)
            rec = self.st['orders'].get(ch.get('cid') or '') if ch.get('sleeve') == 'core' and ch.get('side') == 'buy' else None
            if rec and not rec.get('final'): core_usd += held_(rec); seen_.add(ch.get('cid'))
        if wait and self.safe('hv_room_cancelling', True):
            # V0.11 stage 1 (integration; live.safety.hv_room_cancelling, default on): and the core's buys whose chase has already ended but
            # whose cancel the exchange has not confirmed yet (a halt, "turn off all real money", a mode change). Until the next read of the
            # orders (up to one step, 10 s) the exchange still holds their dollars, so they were neither free nor the core's, and a request made
            # in those seconds was refused ("0.05$ free, 0.00$ of the core") though every dollar was the core's. Counted at the order's price,
            # as a resting buy above; the cancel returns them to the free dollars, a fill turns them into the core's BTC (an order the books
            # mark lost is not held by the exchange: not counted). Off: stage 0 (only the buy of a live chase).
            for cid_, rec in self.st['orders'].items():
                if cid_ not in seen_ and rec.get('sleeve') == 'core' and rec.get('side') == 'buy' and not rec.get('final') and not rec.get('lost'): core_usd += held_(rec)
        need = bud * (1 + 2 * self._hv_fee()) if wait else bud
        if need <= free + (core_usd if wait else 0.) + 1e-9: return None
        if wait:
            top = max(int((free + core_usd) / (1 + 2 * self._hv_fee()) * 100) / 100, 0.)
            return (f'היתרה שביקשת ({bud:.2f}$) גדולה מהדולרים הפנויים ({free:.2f}$) ומהכסף של הליבה (ביטקוין וקנייה שממתינה, {core_usd:.2f}$) יחד. '
                    f'אפשר לבקש עד {top:.2f}$ (שאר הכסף בחשבון שייך למסלולים אחרים או מוחזק בפקודות), או להפקיד.')
        return (f'היתרה שביקשת ({bud:.2f}$) גדולה מהדולרים הפנויים ({free:.2f}$). השאר בביטקוין של הליבה ({core_usd:.2f}$) ושל המסלולים האחרים. '
                'כדי לפנות דולרים: "תקרת הון $" קטנה יותר (בדף "חשבון אמיתי", בחלק "סיכון ונתב": הליבה מוכרת עד התקרה מיד), יתרה קטנה יותר, או הפקדה.')

    def alloc_warning(self, q=None, planned=None):
        """V0.02: the money the harvest takes leaves the core below what it needs to trade (one whole step of V7, 25%, at least half the
        exchange minimum: 2 x the minimum), the same rule as explain() 'too_small'. A warning only; nothing is refused."""
        try:
            q = q or self.last_quote or {}; px = q.get('mid')
            if not px: return None
            eq = float(self.eq_used(q) or 0.); mn = float(self.venue.limits().min_usd(px)) if self.venue else 10.
            if planned is not None and (self.st.get('harvest') or {}).get('mode') not in ('real', 'paused') and not self.hv_reserve(): eq = max(eq - float(planned), 0.)     # a budget set before the harvest runs (V0.10: a waiting request's is already out of eq_used)
            if eq * .25 >= .5 * mn: return None
            return (f'אזהרה: אחרי התקציב הזה לליבה של V7 נשארים {eq:.2f}$. היא צריכה לפחות {2 * mn:.2f}$ כדי לסחור (צעד של 25% מול מינימום של {mn:.2f}$ בבורסה), '
                    'ולכן היא לא תסחור. המסלול שעבר את המבחן (V7) יישאר בלי כסף.')
        except Exception: return None

    def hv_sell_all(self, confirm):
        """Sells every open real lot now (a marketable limit), on the user's request."""
        with self.lock:
            if not _consent('harvest_sell_all', confirm): return dict(ok=False, error=_consent_err('harvest_sell_all'))
            h = self._hv(); R = h.get('real') or {}; n = 0
            if h.get('mode') == 'real': self._mod_line('harvest', mode='paused')
            for lot in R.get('lots') or []:
                rec = self.st['orders'].get(lot.get('sell_cid') or '')
                if rec and not rec.get('final'): self._cancel(rec)
                lot['sell_now'] = True; n += 1
            if h.get('mode') == 'real': h['mode'] = 'paused'
            self._hv_ev('sell_all', f'קציר טווח: ביקשת למכור {n} מנות עכשיו; המסלול מושהה'); self.save(); return dict(ok=True, lots=n)

    def _hv_final(self, rec):
        """A harvest order became final: a buy makes a lot (with what was really filled), a sell closes (part of) its lot."""
        h = self._hv(); R = h.get('real')
        if not R: return
        if rec.get('hv_liq'):                    # 9.9.3: sold with everything in the emergency sale; the harvest was closed then
            if (h.get('buy') or {}).get('cid') == rec['cid']: h['buy'] = None
            h['deep'] = [d for d in h.get('deep') or [] if d.get('cid') != rec['cid']]; return
        L = HV.Ladder(state=R); q = float(rec.get('hv_q') or 0.); usd = float(rec.get('hv_usd') or 0.); fee = float(rec.get('hv_fee') or 0.); P = (self.plan or {}).get('harvest') or {}
        if rec['side'] == 'buy':
            if (h.get('buy') or {}).get('cid') == rec['cid']: h['buy'] = None
            h['deep'] = [d for d in h.get('deep') or [] if d.get('cid') != rec['cid']]
            if q > 1e-12:
                avg = usd / q; amt = usd + fee; lv = float(rec.get('hv_lv') or avg)
                if rec.get('hv_tmin'): L.tmin = float(rec['hv_tmin'])           # 9.9.24: the measured minimum target this buy was sent with (a promoted lesson); never under the rule's own
                # V0.11 stage 1 (P58, move_policy): the floor of the target is the policy's minimum move when it decides ('on' / 'measured');
                # off and shadow keep the rule's 2 x fee + 0.3% exactly (shadow records what the policy would have set)
                mm_ = self._mm('hv_target', 2 * L.fee + .003)
                if mm_['mode'] in ('on', 'measured'): L.mfloor = mm_['use']
                vol_, m_ = float(rec.get('hv_vol') or P.get('vol') or .02), float(rec.get('hv_m') or P.get('m') or 2.)
                lot = L.open_lot(rec.get('first_fill_at') or self.clock(), lv, amt, vol_, m_, q=q, ent=avg)
                lot['tp'] = max(lot['tp'], avg * (1 + 2 * L.fee + .003) if L.mfloor is None else avg * (1 + L.floor()))          # never a target that loses after fees, even after a better fill
                if mm_['mode'] == 'shadow' and mm_['differs']:
                    w_ = max(lv * (1 + max(m_ * vol_, mm_['policy'], float(L.tmin or 0.))), avg * (1 + mm_['policy']))
                    if abs(w_ - lot['tp']) > 1e-9: self._mm_rec('hv_target', 2 * L.fee + .003, mm_['policy'], key=f"real:{lot['id']}:{rec.get('cid')}", ctx=dict(real=True, lot=lot['id'], tp=round(lot['tp'], 2), would_tp=round(w_, 2), lv=round(lv, 2), fill=round(avg, 2)))
                rec['hv_lot_made'] = lot['id']
                self._hv_ev('buy', f'קציר טווח: מנה {lot["id"]} נקנתה, {q:.6f} BTC ב-{avg:,.1f}$; יעד המכירה {lot["tp"]:,.1f}$', push=True)
            elif rec['status'] == 'rejected' and rec.get('post_only') and any(w in str(rec.get('note') or '').lower() for w in ('post', 'liquidity', 'maker')):
                self.st['post_only']['rejected'] = self.st['post_only'].get('rejected', 0) + 1     # V0.02: the book moved; sent again at the next step, no back-off
            elif rec['status'] == 'rejected':
                # 9.9.3: a refused buy (e.g. not enough dollars on the exchange) waits 10 minutes, and its message is sent at most once an hour
                bo = self.safe('hv_cash_cap', True)
                if bo:
                    n_ = int(h.get('_rej_n') or 0) + 1 if self.clock() - float(h.get('_rej_t') or 0) < 7200 else 1; h['_rej_n'] = n_; h['_rej_t'] = self.clock()
                    h['buy_backoff_until'] = self.clock() + (min(600 * 2 ** (n_ - 1), 3600) if self.safe('hv_reject_backoff', True) else 600)      # 9.9.10: 10, 20, 40, 60 minutes (was: every 10 minutes, 20 refusals a day)
                psh = not bo or self.clock() - float(h.get('_rej_push') or 0) >= 3600
                if psh and bo: h['_rej_push'] = self.clock()
                self._hv_ev('reject', f'קציר טווח: הבורסה דחתה את פקודת הקנייה ({rec.get("note")})' + (f"; ינסה שוב בעוד {max(1, round((h.get('buy_backoff_until', self.clock()) - self.clock()) / 60))} דקות" if bo else ''), push=psh)
        else:
            lot = next((l for l in L.lots if l['id'] == rec.get('hv_lot')), None) or next((l for l in L.lots if l.get('sell_cid') == rec['cid']), None)
            if lot is not None:
                lot['sell_cid'] = None; lot.pop('sell_now', None) if q >= lot['q'] - 1e-12 else None
                if q > 1e-12:
                    px = usd / q; qq = min(q, lot['q']); cost_ = float(lot.get('amt') or 0.) * (qq / lot['q'] if lot['q'] > 0 else 1.)
                    pnl = L.close_lot(lot, self.clock(), px, q=qq, proceeds=usd - fee, keep_partial=self.safe('hv_partial_closed', True))
                    done = not any(l['id'] == lot['id'] for l in L.lots)
                    got_ = (usd - fee - cost_) if self.safe('hv_partial_closed', True) else (usd - fee - (lot.get("amt", 0) if not done else 0))      # 9.9.3: the result of this part
                    self._hv_ev('sell', f'קציר טווח: מנה {lot["id"]} ' + ('נמכרה' if done else 'נמכרה חלקית') + f', {q:.6f} BTC ב-{px:,.1f}$, רווח {pnl*100:+.2f}% ({got_:+.4f}$ על החלק הזה)', push=True)
            elif q > 1e-12 and self.safe('lost_sell_book', True) and self._lost_sib(rec):
                self._sale_to_core(rec, q, usd / q)          # V0.11 (B1 fix round): the lot was already sold by the other sale (one of them was lost)
        R.update(L.dump())

    def _harvest(self, q):
        h = self._hv(); mode = h.get('mode') or 'off'
        try:                                            # H61 fix round: a step with the ledger off (in memory only): an episode left open is stale
            if not self._hv_gate_modes()[0]: self._hv_led_off = self.clock()
        except Exception: pass
        if mode == 'off' and not (h.get('real') or {}).get('lots'):
            if h.get('gate') is not None:               # V0.11 stage 1 (H61): the ledger's episode ends with it (fix round: never raises here)
                try: self._hv_gate_off(h, q)
                except Exception: self.log('harvest gate', traceback.format_exc()[-300:])
            return
        P = (self.plan or {}).get('harvest') or {}; vol = P.get('vol'); k = float(P.get('k') or 1.); m = float(P.get('m') or 2.); w = float(P.get('widen') or 1.); gate = bool(P.get('gate', True))
        lim = self.venue.limits(); mn = lim.min_usd(q['mid']); fee = self._hv_fee(); why = []
        # the shadow ladder: the same rule on live prices, always running (it is the live evidence)
        if not h.get('shadow'):
            S = HV.Ladder(cash=float(h.get('shadow_budget') or 100.), fee=fee); S.mark(q['mid']); h['shadow'] = dict(S.dump(), started=self.clock())
        S = HV.Ladder(state=h['shadow']); lo = getattr(self, '_hv_lo', None) or q['ask']; hi = getattr(self, '_hv_hi', None) or q['bid']
        mm_ = self._mm('hv_target', 2 * S.fee + .003)          # V0.11 stage 1 (P58): the paper ladder follows the same floor as the real one
        if mm_['mode'] in ('on', 'measured'): S.mfloor = mm_['use']
        sq_ = S.seq
        S.step_bar(self.clock(), hi, lo, q['mid'], 1., vol if vol is not None else float('nan'), gate, k, m, w, n_allowed=S.n_allowed(q['mid'], mn), cap=1e9)
        h['shadow'].update(S.dump())
        if mm_['mode'] == 'shadow' and mm_['differs']:
            for l_ in [x for x in S.lots if int(x.get('id') or 0) > sq_]:
                try:
                    w_ = float(l_['lv']) * (1 + max(m * float(l_.get('vol') or 0.), mm_['policy'], float(S.tmin or 0.)))
                    if abs(w_ - float(l_['tp'])) > 1e-9: self._mm_rec('hv_target', 2 * S.fee + .003, mm_['policy'], key=f"paper:{h['shadow'].get('started')}:{l_['id']}", ctx=dict(real=False, lot=l_['id'], tp=round(float(l_['tp']), 2), would_tp=round(w_, 2), lv=round(float(l_['lv']), 2)))
                except Exception: pass
        try:
            # 9.9.24 (safety.meas_paper): a second paper ladder beside the first, the same rule with the measured minimum target (measure.py, through
            # the engine: plan['harvest']['target_min']). It is the with-and-without evidence; the first ladder and real money are untouched by it
            tm_ = P.get('target_min')
            if tm_ is not None and self.safe('meas_paper', True) and 0 < float(tm_) <= 1.:
                if not h.get('shadow_meas'):
                    S2 = HV.Ladder(cash=float(h.get('shadow_budget') or 100.), fee=fee); S2.mark(q['mid']); h['shadow_meas'] = dict(S2.dump(), started=self.clock())
                S2 = HV.Ladder(state=h['shadow_meas']); S2.tmin = float(tm_)
                if mm_['mode'] in ('on', 'measured'): S2.mfloor = self._mm('hv_target', 2 * S2.fee + .003)['use']        # V0.11 stage 1 (P58)
                S2.step_bar(self.clock(), hi, lo, q['mid'], 1., vol if vol is not None else float('nan'), gate, k, m, w, n_allowed=S2.n_allowed(q['mid'], mn), cap=1e9)
                h['shadow_meas'].update(S2.dump(), target_min=float(tm_))
        except Exception: pass
        if self._hv_gate_on():
            # V0.11 stage 1 (H61, hvgate.py): the R3 gate measured on paper (the ledger's twin of the real ladder, the gated / buying / softened
            # paper ladders). Paper state and records only: the real ladder below reads nothing it writes
            try: self._hv_gate(h, q, vol, k, m, w, gate, lo, hi, mn, fee, mm_['use'] if mm_['mode'] in ('on', 'measured') else None)
            except Exception: self.log('harvest gate', traceback.format_exc()[-400:])
        tmr_ = None
        try:
            if P.get('target_real') is True and P.get('target_min') is not None and 0 < float(P['target_min']) <= 1.: tmr_ = float(P['target_min'])      # real money: only a lesson the user promoted
        except Exception: tmr_ = None
        self._hv_tmr = tmr_
        if vol is None: why.append('אין עדיין תנודתיות של 30 יום')
        if not gate: why.append('השער היומי של D סגור היום: אין קניות חדשות')
        h['why'] = why
        if not h.get('real') or (mode not in ('real', 'paused') and not h['real'].get('lots')): return      # real lots keep their sells in every mode
        if self.st.get('mode') != 'live':
            if h.get('_nolive') != self.st.get('mode'): h['_nolive'] = self.st.get('mode'); self._hv_ev('warn', 'קציר טווח: החשבון לא בכסף אמיתי, המסלול לא שולח פקודות')
            return
        h['_nolive'] = None; R = h['real']; L = HV.Ladder(state=R)
        # 1) every open lot rests as a sell at its target (or a marketable sell when asked to sell now)
        bfree = (self.last_bal or {}).get('BTC', {}); bfree = float(bfree.get('total', 0.)) - float(bfree.get('hold', 0.))
        find = lambda L_, i_: next((l for l in L_.lots if l['id'] == i_), None)
        for lid in [l['id'] for l in HV.Ladder(state=R).lots]:
            L = HV.Ladder(state=R); lot = find(L, lid)
            if lot is None: continue
            rec = self.st['orders'].get(lot.get('sell_cid') or '')
            if rec and not rec.get('final'): continue
            if rec and rec.get('final'): lot['sell_cid'] = None
            qty = lim.qty(min(lot['q'], max(bfree, 0.)))
            px_ = lim.px_sell(q['bid'] * .998) if lot.get('sell_now') else lim.px_sell(lot['tp'])
            if not lim.ok(qty, px_) and not lim.ok(lim.qty(lot['q']), px_) and self.safe('hv_merge_small', True):
                # 9.9.3 (K7): a lot below the exchange minimum (what a partial fill leaves) can never be sold alone; it moves to the core at the bid,
                # which sells or keeps it with its next change (as the range buy and swing do with theirs). 9.9.2 promised a merge that did not exist
                bid_ = float(q['bid']); qq = float(lot['q']); self.st['core']['btc'] += qq
                L.close_lot(lot, self.clock(), bid_, q=qq, proceeds=qq * bid_, keep_partial=self.safe('hv_partial_closed', True))
                self.st['leftover']['hv_merged_btc'] = round(self.st['leftover'].get('hv_merged_btc', 0.) + qq, 8)
                self._hv_ev('merge', f'קציר טווח: מנה {lid} ({qq:.8f} BTC) קטנה מהמינימום למכירה ועברה לליבה במחיר {bid_:,.1f}$')
                R.update(L.dump()); continue
            if not lim.ok(qty, px_):
                if not lot.get('_small_noted'):
                    lot['_small_noted'] = True
                    if bfree < lot['q'] - 1e-12 and lim.ok(lim.qty(lot['q']), px_):
                        self._hv_ev('skip', f'קציר טווח: מנה {lot["id"]} לא נשלחה למכירה: רק {max(bfree, 0.):.8f} BTC פנויים, השאר מוחזק בפקודה אחרת. ינוסה שוב בכל צעד.', code='hv_btc_held', ctx=dict(sleeve='harvest', side='sell', want_usd=lot['q'] * px_))
                    else: self._hv_ev('skip', f'קציר טווח: מנה {lot["id"]} ({lot["q"]:.8f} BTC) קטנה מהמינימום למכירה; תמכר יחד עם מנה אחרת', code='exch_min', ctx=dict(sleeve='harvest', side='sell', want_usd=lot['q'] * px_))
                R.update(L.dump()); continue
            R.update(L.dump())                                        # the lot as it is now: the order may be final at once (its fill then closes the lot)
            r = self._place('harvest', 'sell', qty, px_, 'Limit', 'GTC', force=bool(lot.get('sell_now')), meta=dict(hv_lot=lid))
            L = HV.Ladder(state=R); lot = find(L, lid)
            if r and not r.get('final') and lot is not None: lot['sell_cid'] = r['cid']; bfree -= qty
            R.update(L.dump())
        # 2) the next buy level rests as a limit buy. 9.1: a deeper resting buy whose turn came becomes the main one
        deep = [d for d in (h.get('deep') or []) if (self.st['orders'].get(d.get('cid') or '') or {}).get('final') is False]
        b0 = h.get('buy') or {}; r0 = self.st['orders'].get(b0.get('cid') or '')
        if deep and (not b0.get('cid') or r0 is None or r0.get('final')): h['buy'] = deep.pop(0)
        h['deep'] = deep
        b = h.get('buy') or {}; rec = self.st['orders'].get(b.get('cid') or '')
        if rec and rec.get('final'): h['buy'] = None; rec = None
        L = HV.Ladder(state=R); L.mark(q['mid'])
        N = self._hv_n(h, L, q['mid'], lim); lv = L.level(vol, k, w) if vol is not None else None; amt = L.buy_size(q['mid'], N)
        val = L.value(q['bid']); R['peak'] = max(float(R.get('peak') or 0.), val); R['value'] = round(val, 4)
        floor_ = float(R.get('budget_in') or h.get('budget') or 0.) * (1 - float(h.get('max_loss_pct') or 50.) / 100)
        if val < floor_ and not h.get('stop_buys') and not self._ov('hv_stop'):
            h['stop_buys'] = f'השווי של המסלול ({val:.2f}$) ירד מתחת לתקרת ההפסד ({floor_:.2f}$): אין קניות חדשות. המנות הפתוחות נשארות עם פקודת המכירה שלהן.'
            self._hv_ev('stop', 'קציר טווח: ' + h['stop_buys'], push=True, code='hv_stop', ctx=dict(sleeve='harvest', side='buy'))
        no = None; nc = None                        # 9.9.24: nc = the gate code of the reason (gapaudit.GATES)
        og_ = self.safe('one_gate', True)           # V0.11 (S0-02): the halts, the Risk Authority, the clock and the lessons through the one entry gate
        if self.mod_off('harvest'): no = MOD_WHY; nc = 'module_shadow'          # V0.11 stage 2 (S2E)
        elif mode != 'real': no = 'מושהה' if mode == 'paused' else 'המסלול לא בכסף אמיתי'; nc = 'hv_paused' if mode == 'paused' else 'hv_not_real'
        elif h.get('stop_buys'): no = 'תקרת ההפסד'; nc = 'hv_stop'
        elif not gate: no = 'השער היומי סגור'; nc = 'hv_gate_closed'
        elif lv is None: no = 'אין תנודתיות'; nc = 'hv_no_vol'
        elif N <= len(L.lots): no = f'כל {N} המנות פתוחות'; nc = 'hv_all_lots'
        elif self.safe('hv_test_gate', True) and (tn_ := self._hv_test_now()) and tn_.get('passed') is False:
            # V0.08 (the goal: money only in routes whose test holds): no NEW real buy while the pre-registered test of the harvest fails at
            # today's price (13.12: t=0.02 < 2.4, and the page still showed a next buy). The open lots keep their sells; buys come back by
            # themselves when the test holds again. Off: V0.07 (a warning only).
            no = f"המבחן שנקבע מראש (R3) לא עובר במחיר של היום ({tn_.get('why')}). המנות הפתוחות נשארות עם פקודת המכירה; הקניות יחזרו לבד כשהמבחן יעבור"; nc = 'hv_test_fail'
        elif amt < mn * 1.0: no = f'אין מספיק מזומן במסלול למנה ({amt:.2f}$ מול מינימום {mn:.2f}$)'; nc = 'hv_no_cash'
        elif og_ and (g_ := self._entry_gate('harvest', pauses=False, sync=False)): no = g_[1]; nc = g_[0]      # (pauses and the sync keep the resting buy: below and in _place)
        elif not og_ and any(x['kind'] in HALT_BLOCK + HALT_ENTRY for x in self.st['halts']): no = 'עצירה של החשבון'; nc = self._entry_code('harvest')
        elif not og_ and self._risk_block_why(): no = self._risk_block_why(); nc = 'risk_block'            # 9.9.3 batch C5: the Risk Authority's entry block
        elif not og_ and self.st.get('dq_entry'): no = 'איכות הנתונים: ' + str(self.st['dq_entry']); nc = 'dq_entry'      # 9.9.3 batch C7: the PC clock is off (entries only)
        elif self.safe('hv_cash_cap', True) and self.clock() < float(h.get('buy_backoff_until') or 0): no = 'הבורסה דחתה את הקנייה האחרונה; ממתין 10 דקות'; nc = 'hv_backoff'
        elif not og_ and self._lesson_block('harvest'): no = self._lesson_block('harvest')['why']; nc = 'lesson_block'      # 9.9.24: a lesson in force (new buys only; the lots keep their sells)
        elif not og_ and (g2_ := self._ls_gate_safe('harvest')): no = g2_[1]; nc = g2_[0]       # V0.11 F4 (FB-16): the account loss stop, 'on' only
        if not no and self.safe('lost_hold', True) and any(r_.get('sleeve') == 'harvest' and self._lost_wait(r_) for r_ in self.st['orders'].values()):
            # V0.11 (S0-10): a harvest buy was not found on the exchange and may still fill; nothing new is bought until it is resolved (up to
            # lost_hold_h hours). The resting orders and the lots' sells stay as they are.
            h['no_buy'] = 'הקנייה הקודמת לא נמצאה בבורסה; ממתין שתתברר'; h['no_buy_code'] = 'lost_wait'; self._dormant_keep('harvest')
            self._block('lost_wait', 'קציר טווח: ' + h['no_buy'], sleeve='harvest', side='buy', want_usd=amt); R.update(L.dump()); return
        if no:
            h['no_buy'] = no; self._block(nc, 'קציר טווח: אין קנייה חדשה (' + str(no) + ')', sleeve='harvest', side='buy', want_usd=amt)
            if self._nbc_on(): h['no_buy_code'] = nc          # V0.11 (S0-08, S0-05): the reason's gate code goes with it
            # B3 fix round: the record stays while the reason says nothing of the harvest's size (no cash for a lot, a closed gate, a halt, a
            # refusal's 10 minutes...); it goes when the harvest stopped buying (paused, not in real money, its loss cap) or all its lots are open
            if nc not in HV_DORMANT_END: self._dormant_keep('harvest')
            if rec and not rec.get('final'): self._cancel(rec, why=f'קציר: אין קנייה חדשה ({no})')
            for d_ in h.get('deep') or []:
                rr = self.st['orders'].get(d_.get('cid') or '')
                if rr and not rr.get('final'): self._cancel(rr, why=f'קציר: אין קנייה חדשה ({no})')
            R.update(L.dump()); return
        if (cw_ := self._cap_why()):                 # V0.11 S2B third fix round: the owner's cap is set and its amount is not known: like a pause
            h['no_buy'] = cw_; self._block('cap_unknown', 'קציר טווח: ' + cw_, sleeve='harvest', side='buy', want_usd=amt)
            if self._nbc_on(): h['no_buy_code'] = 'cap_unknown'
            self._dormant_keep('harvest'); R.update(L.dump()); return
        if self._pauses():                           # a pause (API, price check, order cap) keeps the resting buy; nothing new is sent
            h['no_buy'] = 'השהיה: ' + ' · '.join(self._pauses().values()); self._block('pause_' + str(next(iter(self._pauses()))), 'קציר טווח: ' + h['no_buy'], sleeve='harvest', side='buy', want_usd=amt)
            # V0.11 (S0-05): a pause passes (no release). B3 fix round: with fit_min on and hv_release_v2 off too (the earlier reason's code stayed)
            if self._nbc_on(): h['no_buy_code'] = 'pause_' + str(next(iter(self._pauses())))
            self._dormant_keep('harvest'); R.update(L.dump()); return
        h['no_buy'] = None
        if self._nbc_on(): h.pop('no_buy_code', None)
        px_lv = lv
        if self.safe('hv_px_market', True) and q.get('ask') and lv >= float(q['ask']):
            # V0.08: the level is above the market (a flat ladder's anchor is the highest price since its last lot: 62,068$ from 26.11, the price
            # 47,880$ on 13.12). The rule buys now; the order is priced and SIZED at the market. Sized at the level, a small lot came out just
            # under the exchange's 0.00026 minimum, and the harvest was stuck with "the lot is under the minimum" for good.
            px_lv = float(q['ask'])
        price = lim.px_buy(px_lv); qty = lim.qty(amt / (price * (1 + fee)))
        if not lim.ok(qty, price) and self.safe('fit_min', True):
            # V0.11 (S0-08, safety.fit_min): the gate above checks the cash against the minimum at the mid; the order is priced at the ask or the
            # level and pays the fee, so 10.02$ of cash made a 9.99$ order the exchange refuses, written as exch_min every step. Typed now as no
            # cash for a lot (hv_no_cash, the money the release can give back) and recorded as dormant; a resting buy that the exchange holds stays.
            why_ = self._fit_min(amt, price, fee=fee, lim=lim)[1]; h['no_buy'] = why_; h['no_buy_code'] = 'hv_no_cash'
            self._block('hv_no_cash', 'קציר טווח: ' + why_, sleeve='harvest', side='buy', want_usd=amt); self._dormant('harvest', qty * price, lim.min_usd(price)); R.update(L.dump()); return
        if not lim.ok(qty, price):
            h['no_buy'] = f'המנה ({qty * price:.2f}$) מתחת למינימום של הבורסה'; self._block('exch_min', 'קציר טווח: ' + h['no_buy'], sleeve='harvest', side='buy', want_usd=qty * price)
            if self.safe('hv_release_v2', True): h['no_buy_code'] = 'exch_min'          # V0.11 (S0-05): with fit_min off, a lasting reason too
            R.update(L.dump()); return
        qk_ = qty; cap_ = float(self.cfg.get('max_order_usd') or 0)
        if self.safe('cap_min_floor', True) and cap_ > 0 and qty * price > cap_:
            # V0.11 (S0-04): the resting buy is compared with what _place sends under max_order_usd (V0.10 compared it with the uncut size, so a
            # binding cap cancelled the buy and sent it again every other step, up to the harvest's daily cap)
            qk_ = self._cap_qty(qty, price, cap_, lim, 'buy', False)
        # V0.11 S2B third fix round (live.safety.cap_all_sleeves): the ladder's buy too takes only what the owner's cap leaves now
        rm_ = self._cap_room(q['mid'], 'harvest', skip={rec['cid']} if rec and not rec.get('final') else ()) if self.safe('cap_all_sleeves', True) else None
        if rm_ is not None and qty * price > rm_[0] + .01:
            u0_ = qty * price; qty = lim.qty(rm_[0] / price)
            if not lim.ok(qty, price) and not (rec and not rec.get('final')):
                h['no_buy'] = f'אין מקום לקנייה מתחת לתקרת החשיפה ({rm_[0]:.2f}$ אחרי {rm_[1]:.2f}$ של קניות אחרות שמחכות; המינימום {lim.min_usd(price):.2f}$)'
                if self._nbc_on(): h['no_buy_code'] = 'cap_room'
                self._block('cap_room', 'קציר טווח: ' + h['no_buy'], sleeve='harvest', side='buy', want_usd=u0_, got_usd=0.); self._dormant_keep('harvest'); R.update(L.dump()); return
        if rec and not rec.get('final'):
            # 8.1: re-priced only when the level moved by more than 0.5% (a rising anchor would otherwise re-send it on every new high);
            # until then it rests up to 0.5% under the tested level, so it fills a little later and a little lower than the rule
            # (B3 fix round: a cap under one lot cuts the size to 0, e.g. 0.0001$ from a file: no division by it; the resting buy is then over the
            # cap, as under any cap below the exchange's minimum, and is not kept)
            if abs(float(rec.get('price') or 0) / price - 1) <= .005 and self._cap_same(float(rec['qty']), qk_, price, None if rm_ is None else rm_[0], mn):
                R.update(L.dump()); self._hv_deep(h, R, vol, k, m, w, lim, fee, q['mid'], mn); return
            if not self._hv_room(rec, amt):
                R.update(L.dump()); return                           # 9.9.24 (hv_cap_keep): the cap would not let the new level go out: the old one stays
            if float(rec.get('filled') or 0) <= 0: self._cancel(rec, why=f"קציר: תמחור מחדש (מחיר {float(rec.get('price') or 0):,.1f} -> {price:,.1f}, כמות {float(rec['qty']):.8f} -> {qty:.8f})")
            R.update(L.dump()); return                           # the new level is sent after the exchange confirms the cancel
        R.update(L.dump())
        r = self._place('harvest', 'buy', qty, price, 'Limit', 'GTC', meta=dict(hv_lv=lv, hv_vol=vol, hv_m=m, **(dict(hv_tmin=tmr_) if tmr_ else {})))
        if r and not r.get('final'): h['buy'] = dict(cid=r['cid'], lv=lv, price=price, qty=qty, t=self.clock())

    def _hv_n(self, h, L, mid, lim, band=.005):
        """9.9.24 (safety.hv_n_sticky): the number of lots N of the real ladder, kept while the price stays inside +-band of where it would
        still be allowed. HV.Ladder.n_allowed is int(value / (minimum x 1.02)): the real account's budget put the boundary between
        3 and 4 lots exactly at the price of two days (8-9.12), so the buy's size changed by a third and back on 0.05% moves and
        every flip cancelled it (85 buys, all cancelled, a median life of 80 s, the daily cap of 40 spent by 02:28 and 03:46 UTC). The band is
        the re-price band of the level itself (0.5%); the 2% margin of n_allowed keeps each lot above the minimum inside it, and lim.ok still
        checks every order. The rule of harvest.py (the tested one) and the paper ladders are unchanged."""
        N = L.n_allowed(mid, lim.min_usd(mid))
        if not self.safe('hv_n_sticky', True): h.pop('n_keep', None); return N
        k_ = h.get('n_keep')
        if k_ is not None:
            ns = [L.n_allowed(p_, lim.min_usd(p_)) for p_ in (mid * (1 - band), mid * (1 + band))]
            if min(ns) <= int(k_) <= max(ns): N = int(k_)
        h['n_keep'] = N; return N

    def _hv_room(self, rec, usd):
        """9.9.24 (safety.hv_cap_keep): True when the harvest's daily order cap leaves room to send the order that would replace `rec`.
        When it does not, the resting order is kept (a buy a little off the rule's level beats no buy on the book until the next day) and
        the gate is written with its code."""
        if not self.safe('hv_cap_keep', True) or rec is None or rec.get('final'): return True
        d = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); n = int((self.st.get('hv_day') or {}).get(d, 0))
        if n < int(self.cfg.get('harvest_orders_per_day') or 40): return True
        self._block('hv_daycap', 'קציר טווח: הפקודה הקיימת נשארת בבורסה, כי התקרה היומית לא מאפשרת לשלוח אותה מחדש ברמה החדשה', sleeve='harvest', side=rec.get('side') or 'buy', want_usd=usd)
        return False

    def _hv_deep(self, h, R, vol, k, m, w, lim, fee, mid, mn):
        """9.1: up to depth-1 more resting buys under the main one, each at the level and size the ladder would have after the ones above it
        fill. The levels and sizes are the rule's own; they only rest earlier, so a fast drop through several levels is caught at each level.
        One new order per step. Depth 1 (the default) is the rule exactly as it was tested."""
        depth = max(1, min(3, int(h.get('depth') or 1))); deep = h.get('deep') or []; b = h.get('buy') or {}
        rec_of = lambda d: self.st['orders'].get(d.get('cid') or '')
        if depth <= 1 or not b.get('cid') or vol is None:
            for d in deep:
                r_ = rec_of(d)
                if r_ and not r_.get('final') and float(r_.get('filled') or 0) <= 0: self._cancel(r_)
            return
        L = HV.Ladder(state=R); L.mark(mid); N = int(h['n_keep']) if self.safe('hv_n_sticky', True) and h.get('n_keep') is not None else L.n_allowed(mid, mn); want = []
        L.open_lot('sim', float(b['lv']), float(b['qty']) * float(b['price']) * (1 + fee), vol, m)
        room_ = lambda skip=(): self._cap_room(mid, 'harvest', skip=skip) if self.safe('cap_all_sleeves', True) else None          # V0.11 S2B third fix round: under the owner's cap
        for _ in range(depth - 1):
            lv = L.level(vol, k, w)
            if lv is None or len(L.lots) >= N: break
            amt = L.buy_size(mid, N); price = lim.px_buy(lv); qty = lim.qty(amt / (price * (1 + fee)))
            if amt < mn or not lim.ok(qty, price): break
            want.append((lv, price, qty)); L.open_lot('sim', lv, amt, vol, m)
        for i, d in enumerate(list(deep)):
            if i >= len(want) or abs(float(d['price']) / want[i][1] - 1) > .005 or not self._cap_same(float(d['qty']), want[i][2], want[i][1], (room_({d.get('cid')}) or (None,))[0], mn):
                r_ = rec_of(d)
                if r_ and i < len(want) and not self._hv_room(r_, want[i][1] * want[i][2]): return     # 9.9.24 (hv_cap_keep): kept, as for the main buy
                if r_ and not r_.get('final') and float(r_.get('filled') or 0) <= 0: self._cancel(r_, why='קציר: תמחור מחדש של קנייה עמוקה' if i < len(want) else 'קציר: קנייה עמוקה שכבר לא נדרשת')
                return                                           # the new level is sent after the exchange confirms the cancel
        if len(deep) < len(want) and not self._pauses():
            lv, price, qty = want[len(deep)]; rm_ = room_()
            if rm_ is not None and qty * price > rm_[0] + .01:
                qty = lim.qty(rm_[0] / price)
                if not lim.ok(qty, price): self._block('cap_room', f'קציר טווח: אין מקום לקנייה עמוקה מתחת לתקרת החשיפה ({rm_[0]:.2f}$)', sleeve='harvest', side='buy', want_usd=want[len(deep)][2] * price, got_usd=0.); return
            tm_ = getattr(self, '_hv_tmr', None)
            r = self._place('harvest', 'buy', qty, price, 'Limit', 'GTC', meta=dict(hv_lv=lv, hv_vol=vol, hv_m=m, **(dict(hv_tmin=tm_) if tm_ else {})))
            if r and not r.get('final'): h['deep'] = deep + [dict(cid=r['cid'], lv=lv, price=price, qty=qty, t=self.clock())]

    def _xp_scan(self):
        """9.1: every real order that became final goes once to the experience store (the engine sets self.xp)."""
        fn = getattr(self, 'xp', None)
        if not fn: return
        for cid, r in self.st['orders'].items():
            if r.get('final') and not r.get('xp'):
                r['xp'] = True
                try: fn('real_order', account=self.name, cid=cid, **{k_: r.get(k_) for k_ in ('sleeve', 'side', 'type', 'qty', 'price', 'avg', 'filled', 'fee', 'status', 'placed', 'first_fill_at')})
                except Exception: pass

    def _hv_test_now(self):
        """9.9.8: the harvest's own pre-registered test (R3) computed again at the price now (the engine sets test_check). The page
        showed the stored verdict "passed" also when the recheck no longer holds. dict(passed, why) or None."""
        fn = getattr(self, 'test_check', None)
        if fn is None: return None
        try:
            r = fn('R3') or {}; return dict(passed=r.get('passed'), why=r.get('why'), t=r.get('t'))
        except Exception: return None

    # ---------- V0.11 stage 1, batch H61 (the owner's decision, task 61): the R3 gate measured on paper (hvgate.py)
    def _hv_gate_modes(self):
        """(the ledger on, the buying shadow on, the softened gate on): live.safety.hv_gate_ledger, hv_buy_shadow, hv_soft_gate. A value that
        is not 'shadow' is off for the two modes ('on' is not a value of them in this version: a proposal the owner approved comes first)."""
        return bool(self.safe('hv_gate_ledger', True)), str(self.safe('hv_buy_shadow', 'shadow')) == 'shadow', str(self.safe('hv_soft_gate', 'shadow')) == 'shadow'

    def _hv_gate_on(self):
        try: return any(self._hv_gate_modes())
        except Exception: return False

    def _fill_audit(self):
        """the engine's fill audit summary (fills.FillAudit: levels followed trade by trade on the live tape), or None"""
        fn = getattr(self, 'fill_audit_fn', None)
        try: return fn() if fn is not None else None
        except Exception: return None

    def _hv_gate(self, h, q, vol, k, m, w, gate, lo, hi, mn, fee, mfloor=None):
        """H61, paper only (h['gate']): never sends, cancels, sizes, delays or denies a real order.
        H61-1 (hv_gate_ledger): while the R3 gate holds the real ladder's buys (real money, the account live, hv_test_gate on, the recheck
        failing), a twin of the real ladder as it was when the gate closed buys on live prices with the measured fill model; each lot it buys
        is a skipped buy, written once as a what-would-have-happened record (code hv_test_would). When the gate opens the episode is kept.
        H61-2/3 (hv_buy_shadow, hv_soft_gate): the paper ladders 'gated', 'buy' and 'soft' (hvgate.trio_step) and one row a day of the gate.
        Fix round: the paper state is checked first (hvgate.repair: a damaged part is dropped and logged once, never raised every step); the
        ledger's own step is _hv_ledger."""
        import hvgate as HVG
        led, buy_, soft_ = self._hv_gate_modes()
        G = self._hv_gate_G(h); now = self.clock(); px = float(q['mid'])
        F = HVG.fills(self.fee_model(), self._fill_audit()); G['fills'] = F
        tn = self._hv_test_now(); p_, t_ = HVG.r3_of(tn)
        G['r3'] = dict(passed=p_, t=t_, why=(tn or {}).get('why'), at=now)
        if led: self._hv_ledger(h, G, q, vol, k, m, w, gate, lo, hi, mn, mfloor, tn, p_, F)
        want = (({'gated', 'buy'} if buy_ else set()) | ({'gated', 'soft'} if soft_ else set()))
        T = G.setdefault('trio', {})
        HVG.trio_sync(T, want, float(h.get('shadow_budget') or 100.), fee, px, now, mfloor)
        if want:
            HVG.trio_step(T, now, q, lo, hi, vol, gate, k, m, w, mn, tn, F, counts=G.setdefault('counts', {}), mfloor=mfloor)
            HVG.r3_log(G, time.strftime('%Y-%m-%d', time.gmtime(now)), tn)

    def _hv_ledger(self, h, G, q, vol, k, m, w, gate, lo, hi, mn, mfloor, tn, p_, F):
        """H61-1, one step of the gate ledger (fix round). An episode ends:
        - at once when the real ladder bought a lot during it (its seq moved: the gate was open, or a buy placed before it closed filled; the
          twin no longer matches the real ladder), the harvest left real money, the account left live, or hv_test_gate was turned off;
        - when the gate stayed open hvgate.HOLD_S (R3 flaps near its bar, or at the re-mark's validity edge: one episode, not one per flip);
          it ends at the moment it opened, valued at the price then;
        - as stale when the ledger did not watch it (its switch was off at a step of this run since the twin's last step, or the previous run
          went on hvgate.STALE_S after it): what happened meanwhile is unknown, so a new episode starts if the gate is closed now.
        A new episode starts from the block ledger's start of the closure (closed_since). The twin buys only where the real ladder would buy
        with R3 passing: the other gates of its chain (_hv_twin_gate) stop it or hold its resting buy, N is kept as the real ladder keeps it
        (hv_n_sticky) and its target takes the promoted measured minimum. A skipped lot already in the block files is not written again."""
        import hvgate as HVG
        now = self.clock(); px = float(q['mid'])
        R = h.get('real'); mode = h.get('mode'); E = G.get('episode')
        st_ = self._hv_stale(E)
        if E and st_:
            self._hv_gate_end(h, q, st_, until=E.get('open_at') or E.get('last') or E.get('since'), px=E.get('open_px') or E.get('last_px')); E = None
        if E and int((R or {}).get('seq') or 0) != int(E.get('seq0') or 0):
            op_ = bool(E.get('open_at'))
            self._hv_gate_end(h, q, 'המבחן לא סוגר והסולם האמיתי קנה מנה' if op_ else 'קנייה של הסולם האמיתי מלפני שהשער נסגר התמלאה: התאום מתחיל מחדש ממנו',
                              until=E.get('open_at'), px=E.get('open_px'), opened=op_); E = None
        end_ = ('הקציר לא בכסף אמיתי' if not (R and mode == 'real') else 'החשבון לא בכסף אמיתי' if self.st.get('mode') != 'live'
                else 'שער המבחן (hv_test_gate) כבוי' if not self.safe('hv_test_gate', True) else None)
        closed = end_ is None and p_ is False
        if E and end_: self._hv_gate_end(h, q, end_, until=E.get('open_at'), px=E.get('open_px')); return
        if not closed and not E: return
        if closed:
            if E and E.get('open_at'): E.pop('open_at', None); E.pop('open_px', None); E['reopened'] = int(E.get('reopened') or 0) + 1
            if not E:
                E = G['episode'] = HVG.episode_start(R, now, px, tn, h.get('n_keep'), closed_since=self._hv_closed_since(h, now)); self._hv_wr = (E['since'], set())
                self._hv_ev('gate', f"קציר טווח: המבחן R3 סגר את הקניות ({(tn or {}).get('why') or ''}). מעכשיו נרשמות על נייר הקניות שהשער מדלג עליהן; כסף אמיתי לא זז בגללן")
            og_ = self._hv_twin_gate(h); E['also'] = None if og_ is None else dict(code=og_[0], why=str(og_[1])[:160], how=og_[2])
        else:                                          # the gate is open, within the hold: the real ladder buys by itself; the twin's lots still sell
            if not E.get('open_at'): E['open_at'] = now; E['open_px'] = px
            og_ = ('r3_open', 'המבחן לא סוגר עכשיו', 'stop'); E['also'] = None
        Lt = HVG.load(E['twin'], mfloor); lim = self.venue.limits()
        N, E['n_keep'] = HVG.n_sticky(Lt, px, lim.min_usd, E.get('n_keep', E.get('n')), on=bool(self.safe('hv_n_sticky', True)))
        P_ = (self.plan or {}).get('harvest') or {}
        try: tmr_ = float(P_['target_min']) if (P_.get('target_real') is True and P_.get('target_min') is not None and 0 < float(P_['target_min']) <= 1.) else None
        except Exception: tmr_ = None
        wr_ = self._hv_wrote(E)
        for r_ in HVG.episode_step(E, now, q, lo, hi, vol, gate, k, m, w, N, F, min_usd=mn, stop=bool(h.get('stop_buys')) or (og_ is not None and og_[2] == 'stop'),
                                   mfloor=mfloor, tmin=tmr_, hold=og_ is not None and og_[2] == 'hold'):
            if int(r_['id']) in wr_: continue
            wr_.add(int(r_['id']))
            self._block('hv_test_would', f"קציר טווח (צל): קנייה של {r_['usd']:.2f}$ ב-{r_['px']:,.1f}$ שהמבחן R3 עצר" + (f" (מדרגה {r_['lv']:,.1f}$, יעד {r_['tp']:,.1f}$)" if r_.get('lv') else ''),
                        sleeve='harvest', side='buy', want_usd=r_['usd'], key=('hv_test_would', E['since'], r_['id']),
                        extra=dict(lv=r_.get('lv'), px_fill=r_['px'], tp=r_.get('tp'), lot=r_['id'], episode=E['since'], how=r_['how']))
        E['last_px'] = px
        if not closed and now - float(E['open_at']) >= HVG.HOLD_S:
            self._hv_gate_end(h, q, 'המבחן עובר שוב' if p_ is True else 'למבחן אין תוצאה תקפה עכשיו (הסימון מחדש לא תקף), והשער לא סוגר', until=E['open_at'], px=E.get('open_px'), opened=True)

    def _hv_gate_G(self, h):
        """H61 fix round: h['gate'] with its shape (hvgate.repair). A damaged part is dropped and logged once per process, so it never
        raises every step (and the harvest's own step, its dormant record included, goes on)"""
        import hvgate as HVG
        G0 = h.get('gate'); G, bad = HVG.repair(G0 if G0 is not None else {})
        if G is None: G = {}
        if bad:
            seen_ = self.__dict__.setdefault('_hv_bad_noted', set())
            if not set(bad) <= seen_: seen_.update(bad); self.log('harvest gate', 'the paper state of the R3 gate had a damaged part, dropped: ' + ', '.join(bad))
        h['gate'] = G; return G

    def _hv_gate_off(self, h, q):
        """H61 fix round: the harvest is off with no real lot: the ledger's episode ends with it (the ledger on only)"""
        if not self._hv_gate_modes()[0]: return
        G = self._hv_gate_G(h); E = G.get('episode'); st_ = self._hv_stale(E)
        if E: self._hv_gate_end(h, q, st_ or 'הקציר כבוי', until=(E.get('open_at') or E.get('last') or E.get('since')) if st_ else E.get('open_at'), px=E.get('open_px') or (E.get('last_px') if st_ else None))

    def _hv_stale(self, E):
        """H61 fix round: why the open episode was not watched by the ledger since the twin's last step, or None. In this run: a step of the
        harvest with the ledger off (an in-memory mark, taken here); across a restart: the previous run saved its state more than
        hvgate.STALE_S after the twin's last step (it ran without the ledger). A restart alone (the PC off) is no gap: nothing was bought."""
        import hvgate as HVG
        off_ = self.__dict__.pop('_hv_led_off', None); first_ = not getattr(self, '_hv_led_seen', False); self._hv_led_seen = True
        if not isinstance(E, dict): return None
        last_ = float(E.get('last') or E.get('since') or 0.)
        if off_ is not None: return 'פנקס השער היה כבוי בינתיים: לא ידוע מה קרה בזמן הזה'
        ps_ = getattr(self, '_prev_saved_at', None)
        try:
            if first_ and ps_ is not None and float(ps_) - last_ > HVG.STALE_S: return 'פנקס השער לא רץ בסוף ההפעלה הקודמת: לא ידוע מה קרה בזמן הזה'
        except Exception: pass
        return None

    def _hv_twin_gate(self, h):
        """H61 fix round: the reasons of the real ladder's chain after R3 that would stop its buy now as well, read with no record written:
        (code, why, 'stop') for those that cancel its resting buy (the entry gate: halts, the Risk Authority, the PC clock, a lesson, the loss
        stop when it is on; the refusal's backoff), (code, why, 'hold') for those that keep it but send nothing (a lost buy still unresolved, a
        pause, an order read that failed); None when none holds. The reasons before R3 (paused, the loss cap, D's gate, the volatility, all
        lots open, the cash for a lot) are the twin's own rule (hvgate.step)."""
        og_ = self.safe('one_gate', True)
        if og_:
            g_ = self._entry_gate('harvest', pauses=False, sync=False, quiet=True)
            if g_: return g_[0], g_[1], 'stop'
        else:
            if any(x['kind'] in HALT_BLOCK + HALT_ENTRY for x in self.st['halts']): return self._entry_code('harvest'), 'עצירה של החשבון', 'stop'
            rw_ = self._risk_block_why()
            if rw_: return 'risk_block', rw_, 'stop'
            if self.st.get('dq_entry'): return 'dq_entry', 'איכות הנתונים: ' + str(self.st['dq_entry']), 'stop'
        if self.safe('hv_cash_cap', True) and self.clock() < float(h.get('buy_backoff_until') or 0): return 'hv_backoff', 'הבורסה דחתה את הקנייה האחרונה', 'stop'
        if not og_:
            lb_ = self._lesson_block('harvest')
            if lb_: return 'lesson_block', lb_['why'], 'stop'
            g2_ = self._ls_gate_safe('harvest', quiet=True)
            if g2_: return g2_[0], g2_[1], 'stop'
        if self.safe('lost_hold', True) and any(r_.get('sleeve') == 'harvest' and self._lost_wait(r_) for r_ in self.st['orders'].values()): return 'lost_wait', 'הקנייה הקודמת לא נמצאה בבורסה', 'hold'
        ps_ = self._pauses()
        if ps_: return 'pause_' + str(next(iter(ps_))), 'השהיה: ' + ' · '.join(str(x) for x in ps_.values()), 'hold'
        if not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True) and not self._ov('sync'): return 'sync_unconfirmed', 'מצב הפקודות בבורסה לא אושר בצעד הזה', 'hold'
        return None

    def _hv_blocks(self, t0, code=None):
        """H61 fix round: this account's block lines of the harvest's buys from t0 (the block files of the months since), oldest first"""
        out = []; d = f'{self.dir}/blocks'; now = float(self.clock())
        if not os.path.isdir(d): return out
        mths = sorted({time.strftime('%Y-%m', time.gmtime(t_)) for t_ in [float(t0) + 86400. * i_ for i_ in range(int(max(0., now - float(t0)) // 86400.) + 2)] + [now]})
        for m_ in mths:
            p_ = f'{d}/{m_}.jsonl'
            if not os.path.isfile(p_): continue
            with open(p_, encoding='utf-8', errors='replace') as f_:
                for ln_ in f_:
                    if '"harvest"' not in ln_ or (code and f'"{code}"' not in ln_): continue
                    try: r_ = json.loads(ln_)
                    except Exception: continue
                    if r_.get('sleeve') == 'harvest' and r_.get('side') in ('buy', '*') and float(r_.get('t') or 0) >= float(t0) and (code is None or r_.get('code') == code) and r_.get('acct') in (None, self.name): out.append(r_)
        out.sort(key=lambda r_: float(r_.get('t') or 0)); return out

    def _hv_last_real_buy(self, h):
        """H61 fix round: the last time the real ladder sent or filled a buy (its orders, the archive's tail, its lots), or 0"""
        t_ = 0.; R = h.get('real') or {}
        for l_ in list(R.get('lots') or []):
            try: t_ = max(t_, float(l_.get('t') or 0))
            except Exception: pass
        for c_ in list(R.get('closed') or []):
            try: t_ = max(t_, float(c_.get('t0') or 0))
            except Exception: pass
        rows = list(self.st['orders'].values())
        try:
            p_ = f'{self.dir}/orders_archive.jsonl'
            if os.path.isfile(p_):
                with open(p_, 'rb') as f_:
                    f_.seek(0, 2); n_ = f_.tell(); f_.seek(max(0, n_ - 262144)); tail_ = f_.read().decode('utf-8', 'replace').split('\n')[1 if n_ > 262144 else 0:]
                for ln_ in tail_:
                    if '"harvest"' in ln_:
                        try: rows.append(json.loads(ln_))
                        except Exception: pass
        except Exception: pass
        for r_ in rows:
            if isinstance(r_, dict) and r_.get('sleeve') == 'harvest' and r_.get('side') == 'buy':
                try: t_ = max(t_, float(r_.get('placed') or 0))
                except Exception: pass
        return t_

    def _hv_closed_since(self, h, now):
        """H61 fix round: when the R3 gate began to close the real ladder's buys, from the block ledger: the start of the latest unbroken run of
        hv_test_fail lines of the harvest (a line of another reason of its buys ends it; the shadow records do not), never before the harvest
        last changed mode nor before its last real buy was sent or filled; None when the latest line is not hv_test_fail (it closes them now)"""
        try:
            fl_ = max(float(h.get('since') or 0.), self._hv_last_real_buy(h)); st_ = None
            for r_ in reversed(self._hv_blocks(max(fl_, float(now) - 62 * 86400.))):
                c_ = str(r_.get('code') or '')
                if c_.endswith('_would'): continue
                if c_ != 'hv_test_fail': fl_ = max(fl_, float(r_.get('t') or 0)); break
                t_ = float(r_.get('t') or 0); st_ = min(t_, float(r_.get('since') or t_)) if st_ is None else min(st_, t_, float(r_.get('since') or t_))
            return None if st_ is None else min(max(st_, fl_), float(now))
        except Exception: return None

    def _hv_wrote(self, E):
        """H61 fix round: the lots of this episode already written as hv_test_would (a restart after the line was written but before the state
        was saved buys the same lot again; the dedupe of _block lives in memory). Read from the block files once per process and episode."""
        W = getattr(self, '_hv_wr', None)
        if W is None or W[0] != E.get('since'):
            ids_ = set()
            try:
                for r_ in self._hv_blocks(float(E['since']) - 60., code='hv_test_would'):
                    if r_.get('episode') == E.get('since') and r_.get('lot') is not None: ids_.add(int(r_['lot']))
            except Exception: pass
            W = self._hv_wr = (E.get('since'), ids_)
        return W[1]

    def _hv_gate_end(self, h, q, why, until=None, px=None, opened=False):
        """H61-1: the ledger's episode ends; its summary is kept (the last 20). until/px: when it ended and the price then (fix round: the
        moment the gate opened when it then stayed open, the twin's last step for a stale one); opened: it ended because R3 no longer closes"""
        import hvgate as HVG
        G = h.get('gate') or {}; E = G.get('episode') if isinstance(G, dict) else None
        if not E: return None
        t_ = self.clock() if until is None else float(until); px_ = (q or {}).get('mid') if px is None else px
        S_ = HVG.episode_close(E, t_, px_, G.get('fills'), why); G.setdefault('episodes', []).append(S_); G['episodes'] = G['episodes'][-HVG.KEEP_EPISODES:]; G.pop('episode', None)
        self._hv_ev('gate', ("קציר טווח: שער המבחן R3 נפתח (" if opened else "קציר טווח: פרק של פנקס שער המבחן R3 נסגר (") + f"{why}). בזמן הפרק דולגו {S_.get('n') or 0} קניות של {float(S_.get('usd') or 0):.2f}$"
                            + (f", שוות אז {float(S_['worth']):.2f}$ (נייר)" if S_.get('worth') is not None else ''))
        return S_

    def _hv_r3_binding(self, h, R, G):
        """H61 fix round: R3 is the reason the real ladder does not buy now (no earlier reason of its chain holds): the stored gate code, or,
        with fit_min and hv_release_v2 both off (no code stored), the earlier reasons read from the state"""
        if self._nbc_on(): return h.get('no_buy_code') == 'hv_test_fail'
        P = (self.plan or {}).get('harvest') or {}
        return bool((G.get('r3') or {}).get('passed') is False and self.safe('hv_test_gate', True) and h.get('mode') == 'real' and not h.get('stop_buys') and P.get('gate', True)
                    and P.get('vol') is not None and int((R or {}).get('n_allowed') or 0) > len((R or {}).get('lots') or []))

    def _hv_gate_view(self, h, px, R):
        """the panel's part of H61 (None when every H61 switch is off: the panel of stage 0)"""
        led, buy_, soft_ = self._hv_gate_modes()
        if not (led or buy_ or soft_): return None
        import hvgate as HVG
        G = h.get('gate'); G = G if isinstance(G, dict) else {}; F = G.get('fills') if isinstance(G.get('fills'), dict) else None
        out = dict(r3=G.get('r3') if isinstance(G.get('r3'), dict) else None, fills=F, modes=dict(ledger=led, buy='shadow' if buy_ else 'off', soft='shadow' if soft_ else 'off'), t_sig=HVG.T_SIG, soft_size=HVG.SOFT_SIZE)
        if led:
            try: out['ledger'] = HVG.episode_view(G.get('episode'), px, F, now=self.clock())
            except Exception: out['ledger'] = None
            out['episodes'] = [e_ for e_ in (G.get('episodes') if isinstance(G.get('episodes'), list) else [])[-5:][::-1] if isinstance(e_, dict)]
            if R and h.get('mode') == 'real' and self._hv_r3_binding(h, R, G):
                # the next buy if the test passes: the real ladder's own next level and lot (hv_view's numbers), and the cash a release gave back;
                # fix round: only while R3 is the reason (not all lots open, D's gate, the loss cap...), with another gate that would still stop it
                out['next_if_pass'] = dict(level=R.get('next_level'), size=R.get('next_size'), now=R.get('next_now'), n_allowed=R.get('n_allowed'), cash=R.get('cash'),
                                           released=(h.get('released') or {}).get('usd'), also=((G.get('episode') or {}).get('also') if isinstance(G.get('episode'), dict) else None))
        if buy_ or soft_:
            T = G.get('trio') if isinstance(G.get('trio'), dict) else {}; tv = {}
            for v in HVG.VARIANTS:
                try:
                    if isinstance(T.get(v), dict): tv[v] = dict(HVG.ladder_view(T[v], px) or {}, last_code=T[v].get('last_code'), code_he=HVG.CODE_HE.get(T[v].get('last_code')), he=HVG.V_HE[v], family=HVG.FAM_KEY[v])
                except Exception: pass
            out['trio'] = tv; out['counts'] = G.get('counts'); out['r3_days'] = (G.get('r3_days') if isinstance(G.get('r3_days'), list) else [])[-60:]
        return out

    def hv_view(self, q):
        h = self.st.get('harvest') or dict(HV_DEF); P = (self.plan or {}).get('harvest') or {}; px = (q or self.last_quote or {}).get('mid')
        def side(D, real):
            if not D: return None
            L = HV.Ladder(state=D); lv = L.level(P.get('vol'), float(P.get('k') or 1.), float(P.get('widen') or 1.)) if P.get('vol') is not None else None
            try: mn = self.venue.limits().min_usd(px) if (self.venue and px) else None
            except Exception: mn = None
            N = L.n_allowed(px, mn) if px else None
            lots = [dict(id=l['id'], t=time.strftime('%d.%m %H:%M', time.gmtime(float(l['t']))) if isinstance(l.get('t'), (int, float)) else str(l.get('t')), q=round(l['q'], 8), ent=round(l['ent'], 1), tp=round(l['tp'], 1),
                         amt=round(l['amt'], 2), mtm_pct=None if not px else round((px * (1 - L.fee) / (l['ent'] * (1 + L.fee)) - 1) * 100, 2), to_target_pct=None if not px else round((l['tp'] / px - 1) * 100, 2),
                         sell=(self.st['orders'].get(l.get('sell_cid') or '') or {}).get('status') if real else None) for l in L.lots]
            st = HV.stats(L.closed, L.lots, px, L.fee) if px else None
            return dict(cash=round(L.cash, 4), value=None if not px else round(L.value(px), 4), budget=D.get('budget_in') or (h.get('shadow_budget') if not real else None), lots=lots, n_allowed=N,
                        next_level=None if lv is None else round(lv, 1), next_size=None if not px else round(L.buy_size(px, N or 0), 2), anchor=None if L.anchor is None else round(L.anchor, 1),
                        next_now=bool(lv is not None and px and lv >= px),          # V0.08: the level is above the price: the rule buys now, at the market
                        closed=[dict(c, t0=time.strftime('%d.%m %H:%M', time.gmtime(float(c['t0']))) if isinstance(c.get('t0'), (int, float)) else c.get('t0'), t1=time.strftime('%d.%m %H:%M', time.gmtime(float(c['t1']))) if isinstance(c.get('t1'), (int, float)) else c.get('t1'),
                                     pnl=round(c['pnl'] * 100, 3)) for c in L.closed[-50:]][::-1],
                        stats=st, started=None if not D.get('started') else time.strftime('%Y-%m-%d %H:%M', time.gmtime(D['started'])),
                        pnl_usd=None if not px else round(L.value(px) - float(D.get('budget_in') or (h.get('shadow_budget') if not real else 0) or 0) + (float(D.get('paid_out') or 0.) if real else 0.), 4),
                        paid_out=round(float(D.get('paid_out') or 0.), 2) if real and D.get('paid_out') else None)       # B4 fix round: the profit a release paid out to the core (hv_release_cash)
        b = h.get('buy') or {}; rec = self.st['orders'].get(b.get('cid') or '') if b else None
        rs_ = side(h.get('real'), True)
        o_ = dict(mode=h.get('mode'), budget=h.get('budget'), shadow_budget=h.get('shadow_budget'), max_loss_pct=h.get('max_loss_pct'), confirmed=bool(h.get('confirmed')), confirm_text=HV_CONFIRM,
                    reserve=round(self.hv_reserve(), 2) or None,          # V0.10: dollars set aside for a waiting request to go real
                    stop_buys=h.get('stop_buys'), no_buy=h.get('no_buy'), why=h.get('why') or [], inputs=P, real=rs_, shadow=side(h.get('shadow'), False),
                    buy=None if not rec else dict(price=rec.get('price'), qty=rec.get('qty'), status=rec.get('status'), filled=rec.get('filled'), lv=b.get('lv')),
                    depth=int(h.get('depth') or 1), n_keep=h.get('n_keep'), deep=[dict(price=d.get('price'), qty=d.get('qty'), lv=d.get('lv')) for d in h.get('deep') or []],
                    events=(h.get('events') or [])[-40:][::-1], since=None if not h.get('since') else time.strftime('%Y-%m-%d %H:%M', time.gmtime(h['since'])),
                    test=dict(now=self._hv_test_now(), verdict='עבר', period='2022-01-01 עד 2026-11-08', closed=246, mean_closed_pct=4.39, mean_all_pct=2.03, t=3.83, sleeve_pct=24.5, hold_pct=58.2, max_dd_pct=-47.1,
                              years={'2022': -41.2, '2023': 92.0, '2024': 18.3, '2025': 3.9, '2026': -12.6}, small=dict(n=4, budget=60, ret_pct=24.4, t=1.67, max_dd_pct=-59.4),
                              note='כלל של D בלי שינוי: קנייה במדרגות מתחת לשיא, כל מנה נמכרת רק ביעד שלה, בלי עצירה. עמלה 0.25%.'))
        try:                                    # V0.11 stage 1 (H61): the R3 gate's ledger, the next level if the test passes, the paper ladders (switches on only)
            gv_ = self._hv_gate_view(h, px, rs_)
            if gv_ is not None: o_['gate'] = gv_
        except Exception: self.log('harvest gate view', traceback.format_exc()[-300:])
        return o_

    # ---------- guards
    def _guards(self, q):
        b = self.last_bal; pl = self.plan or {}; px = pl.get('px')
        pxl = getattr(self, 'px_live', None)           # 8.1: the live Bitstamp price (every 5 s) instead of the last 5-minute bar, so a fast move is not a false mismatch
        if pxl and self.clock() - pxl[1] < 60 and pxl[0]: px = pxl[0]
        # 9.9.2: freshness. The engine stamps px_live with the time of the last Bitstamp trade (9.9.1 stamped it with 'now', so a dead
        # stream looked fresh); a stale reference or a stale plan pauses non-urgent orders until they are fresh again (urgent exits still go)
        pxa = float(self.safe('px_max_age_s', 0) or 0)
        if pxa > 0 and pxl is not None:
            age_ = self.clock() - float(pxl[1] or 0)
            if age_ > pxa and 'feed' not in self.st['pauses']: self.st['pauses']['feed'] = f'אין מחיר חי מ-Bitstamp כבר {age_/60:.0f} דקות'; self._event('pause', self.st['pauses']['feed'], push=True, code='pause_feed')
            elif age_ <= pxa and 'feed' in self.st['pauses']: self.st['pauses'].pop('feed'); self._event('resume', 'המחיר החי חזר')
        pma = float(self.safe('plan_max_age_s', 0) or 0)
        if pma > 0 and self.plan_at is not None:
            age_ = self.clock() - self.plan_at
            if age_ > pma and 'plan' not in self.st['pauses']: self.st['pauses']['plan'] = f'התוכנית מהמנוע ישנה ({age_/60:.0f} דקות): המנוע לא החליט לאחרונה'; self._event('pause', self.st['pauses']['plan'], push=True, code='pause_plan')
            elif age_ <= pma and 'plan' in self.st['pauses']: self.st['pauses'].pop('plan'); self._event('resume', 'תוכנית חדשה מהמנוע')
        if (self.venue.health().get('consecutive_fails') or 0) == 0 and 'api' in self.st['pauses']: self.st['pauses'].pop('api'); self._event('resume', 'הבורסה עונה שוב', push=True)
        if self.safe('dq_pause', True):
            # 9.9.3 (stage 1.6, engine batch C3): the plan's data-quality record. A plan the engine marked blocked (clock off against the
            # server, candles too old) pauses new orders like a stale plan; read defensively (an older engine sends no 'dq')
            dq = pl.get('dq') if isinstance(pl.get('dq'), dict) else None; bl = (dq or {}).get('blocked') or []
            # V0.11 stage 2 (S2D, X1): the data monitor's cause (enforce.dq 'on') holds what adds risk and nothing else, whatever the two switches
            # below say: a bad candle or a late source is never a reason to hold a sale or an exit
            mo_ = [x for x in bl if isinstance(x, dict) and x.get('k') == 'dq_monitor'] if isinstance(bl, (list, tuple)) else []
            if mo_: bl = [x for x in bl if not (isinstance(x, dict) and x.get('k') == 'dq_monitor')]
            if (self.safe('dq_clock_entry_only', True) or mo_) and isinstance(bl, (list, tuple)):
                # 9.9.3 batch C7 (review): the clock cause only. The exchange calls use their own measured offset and the bar clock is corrected,
                # so a PC clock 31 s off is no reason to stop V7's sales, take-profits and exits: it blocks new entries (like the Risk Authority)
                # V0.11 (S0-13, safety.plan_parts_gate): a data-quality check that failed in the engine (k 'dq_error') blocks new entries the same
                # way: what is unknown is whether to buy; V7's sales, the take-profits and the exits go on (never held by a failed check)
                eo_ = () if not self.safe('dq_clock_entry_only', True) else ('clock', 'dq_error') if self.safe('plan_parts_gate', True) else ('clock',)
                clk = [x for x in bl if isinstance(x, dict) and x.get('k') in eo_] + mo_; bl = [x for x in bl if not (isinstance(x, dict) and x.get('k') in eo_)]
                cw = ' · '.join(str(x.get('why') or x.get('k')) for x in clk)
                if cw and self.st.get('dq_entry') != cw:
                    new_ = not self.st.get('dq_entry'); self.st['dq_entry'] = cw
                    if new_: self._event('pause', f'איכות הנתונים: {cw}. אין כניסות חדשות עד ' + ('שהשעון יסונכרן' if all(x.get('k') == 'clock' for x in clk) else 'שהנתונים יתוקנו, או שתאשר אותם בדף הבקרה' if mo_ and len(clk) == len(mo_) else 'שהבדיקה תעבוד שוב') + '; מכירות, יעדים ויציאות ממשיכים', push=True, code='dq_entry', ctx=dict(side='buy'))
                elif not cw and self.st.get('dq_entry'): w0_ = str(self.st['dq_entry']); self.st['dq_entry'] = None; self._event('resume', ('הנתונים תקינים שוב' if w0_.startswith('ניטור הנתונים') else 'שעון המחשב תקין שוב') + ': כניסות חדשות מותרות')
            elif self.st.get('dq_entry'): self.st['dq_entry'] = None
            why = ' · '.join(str((x or {}).get('why') or (x or {}).get('k') or x) for x in bl if x) if isinstance(bl, (list, tuple)) else ''
            if why and self.st['pauses'].get('dq') != f'איכות הנתונים: {why}':
                new_ = 'dq' not in self.st['pauses']; self.st['pauses']['dq'] = f'איכות הנתונים: {why}'
                if new_: self._event('pause', self.st['pauses']['dq'], push=True, code='pause_dq')
            elif not why and 'dq' in self.st['pauses']: self.st['pauses'].pop('dq'); self._event('resume', 'איכות הנתונים תקינה שוב')
        elif self.st.get('dq_entry'): self.st['dq_entry'] = None
        if px:
            dev = abs(q['mid'] / px - 1) * 100
            if dev > float(self.cfg['price_check_pct']) and 'price' not in self.st['pauses']: self.st['pauses']['price'] = f'מחיר CEX.IO רחוק {dev:.1f}% מ-Bitstamp'; self._event('pause', self.st['pauses']['price'], push=True, code='pause_price')
            elif dev < float(self.cfg['price_check_pct']) / 2 and 'price' in self.st['pauses']: self.st['pauses'].pop('price'); self._event('resume', 'המחירים התיישרו')
        d = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        if 'daycap' in self.st['pauses'] and self.st['day'].get(d, 0) < int(self.cfg['max_orders_per_day']): self.st['pauses'].pop('daycap')
        if not b: return
        if self._need_bal: self._streak = 0; return            # a fill after the last balance read: compare next time
        hp_ = self.hv_pending_btc()                    # 9.9.3 (K7): partly filled harvest orders
        lots = self.st['core']['btc'] + self.st['bid'].get('lot', 0.) + self.st['swing'].get('lot', 0.) + self.st['manual'].get('lot', 0.) + self.st['lab'].get('lot', 0.) + self.hv_btc() + hp_; diff = b['BTC']['total'] - lots
        tol = max(self.venue.limits().lot * 3, b['BTC']['total'] * float(self.cfg['reconcile_tolerance_pct']) / 100, 1. / q['mid'])
        pending = any(not r.get('final') and r['status'] in ('sent', 'unknown') for r in self.st['orders'].values())
        hv_ = self.hv_btc()
        known = abs(diff) > tol and not pending and hv_ > 0 and abs(diff + hv_) <= tol and abs(self.st['core']['btc'] - b['BTC']['total']) <= tol
        if self.safe('hv_autofix_confirm', True):
            # 9.9.3 (K9): the 8.2.1 fix looks the same as a harvest sale that filled between the order poll and the balance read, and as harvest BTC
            # that is gone (core at 0). It now needs a core that holds the BTC and the same picture on a second, fresh balance read
            if known and self.st['core']['btc'] <= tol: known = False
            if known:
                fx = self.st.get('_hvfix') or {}
                if fx.get('bal_t') is None or fx.get('bal_t') == self._bal_t:
                    if fx.get('bal_t') is None: self.st['_hvfix'] = dict(bal_t=self._bal_t)
                    self._need_bal = True; known = False
            else: self.st.pop('_hvfix', None)
        if known:
            # 8.2.1: a known cause, fixed on the spot: the core's books hold all the exchange BTC and the harvest lots hold theirs again
            old_ = self.st['core']['btc']; self.st['core']['btc'] = max(b['BTC']['total'] - hv_ - (lots - old_ - hv_), 0.)
            self.st['halts'] = [h_ for h_ in self.st['halts'] if h_['kind'] != 'balance']; self._streak = 0
            psh = True
            if self.safe('hv_autofix_confirm', True):
                self.st.pop('_hvfix', None); psh = self.clock() - float(self.st.get('_hvfix_push') or 0) >= 86400
                if psh: self.st['_hvfix_push'] = self.clock()
            self._event('fix', f'ספרי הליבה תוקנו מ-{old_:.8f} ל-{self.st["core"]["btc"]:.8f} BTC: הביטקוין של קציר הטווח ({hv_:.8f}) נספר גם בליבה. המסחר ממשיך.', push=psh)
            lots = lots - old_ + self.st['core']['btc']; diff = b['BTC']['total'] - lots
        if self.st.get('liq_pending'): self._streak = 0                     # 9.9.3: an emergency sale is still selling what its cancels released
        elif abs(diff) > tol and not pending:
            self._streak += 1
            if self._streak >= 3: self.halt('balance', f'הביטקוין בבורסה ({b["BTC"]["total"]:.8f}) לא תואם לספרי הבוט ({lots:.8f})')
        else: self._streak = 0
        self.st['reconcile'] = dict(exchange_btc=b['BTC']['total'], books_btc=lots, diff=diff, ok=abs(diff) <= tol, hv_pending_btc=round(hp_, 8) if hp_ else 0.)
        if self.safe('usd_reconcile', True) and self.st.get('mode') == 'live':
            # V0.11 (S0-09): the dollars the books do not explain (_usd_drift), with the bitcoin; over max(0.25$, 0.2% of the value) one warning a
            # day and a line in the block ledger (code usd_drift). A warning only: nothing is blocked or changed
            ud_ = float(self.st.get('usd_drift') or 0.); self.st['reconcile']['usd_drift'] = round(ud_, 4)
            if abs(ud_) > max(.25, .002 * float(self.equity(q, b) or 0.)) and self.st.get('_usd_drift_day') != d:
                self.st['_usd_drift_day'] = d
                self._event('warn', f'הדולרים בבורסה שונים מהספרים של הבוט ב-{ud_:+.2f}$: עמלה שלא נרשמה, העברה קטנה, או עסקה מחוץ לבוט. המסחר ממשיך. '
                            'אם זו הפקדה או משיכה: רשום אותה בדף, ו"יישר ספרים ליתרה" מאפס את הפער.', push=True, code='usd_drift', ctx=dict(sleeve='*', side='*'))
        if self.safe('hv_cash_cap', True): self._hv_cash_check(b, pending)
        eq = self.equity(q, b); se = self.st.get('start_equity'); st0 = self.st.get('started_at')
        r = self.perf_ratio(eq) if (eq and se) else None              # 9.9.3 (N6): deposits and withdrawals are not gains or losses
        if eq and se and st0 and self.curves:
            days = (self.clock() - st0) / 86400; hf = floor_at(self.curves['halt']['curve'], days); wf = floor_at(self.curves['warn']['curve'], days)
            k_ = self.dial_own()                               # (S2F: the owner's dial, not the glide: its lines have no measured curve)  7.8: at a lower dial the expected falls are smaller, so the lines move up in proportion
            hf = None if hf is None else 1 - (1 - hf) * k_; wf = None if wf is None else 1 - (1 - wf) * k_
            lvl = (lambda f_: se * f_) if (r is None or r <= 0 or not self.st.get('flows')) else (lambda f_: eq * f_ / r)      # the value at which a line is crossed
            try: by_ = self._expect_by(r, days, hf, wf, k_, lvl, d)          # V0.11 S2F second fix round (S2F-N1): the same two lines by the last starting point
            except Exception: self.log('live expect base', traceback.format_exc()[-300:]); by_ = None
            if by_ and by_['mode'] == 'on': days, hf, wf = by_['point']['days'], by_['point']['halt_floor'], by_['point']['warn_floor']
            self.st['guard'] = dict(days=round(days, 2), ratio=round(r, 4), halt_floor=hf, warn_floor=wf, halt_usd=None if hf is None else round(lvl(hf), 2), warn_usd=None if wf is None else round(lvl(wf), 2), **({'by': by_} if by_ else {}))
            if hf is not None and r < hf and self.st.get('flow_cand') and self.safe('flows_in_guards', True): pass      # a deposit/withdrawal being confirmed: decide on the next read
            elif hf is not None and r < hf: self.halt('expect', f'השווי {eq:.2f}$ מתחת לרצפת הציפייה ({lvl(hf):.2f}$): המציאות גרועה ממה שהמודל מאפשר. אין כניסות חדשות; יציאות ממשיכות.', cancel=False)
            elif wf is not None and r < wf and self.st.get('_warned') != d: self.st['_warned'] = d; self._event('warn', f'אזהרה: השווי {eq:.2f}$ מתחת לקו האזהרה ({lvl(wf):.2f}$). המסחר ממשיך.', push=True, crit='loss')      # F4 fix round (FB-15): a real-money loss
            if self.safe('expect_lift', False): self._expect_lift(r, wf)        # V0.11 (S0-02): off by default (stop mode waits for the user)
        tw = (pl.get('twin') or {}); ci_ = None
        if self.safe('div_core_only', True):
            try: ci_ = self._core_ratio(q, b, r)          # V0.11 (S0-12): the growth of V7's own part, once money outside V7 was seen
            except Exception: self.log('live core index', traceback.format_exc()[-300:]); ci_ = None
        else: self.st.pop('core_idx', None)
        if self._ls_mode() != 'off':
            try: self._loss_stop_step(q, b)               # V0.11 F4 (FB-16): the account loss stop (shadow by default: records only)
            except Exception: self.log('live loss stop', traceback.format_exc()[-300:])
        tb_ = None          # what the twin's growth is divided by (_div_base); None = no gap to show
        if self.mod_off('core') or self.mod_off('bid'):          # V0.11 stage 2 (S2E): the owner took V7 (or its range buy) out of real money: the gap from V7's paper twin is his own act
            for k_ in ('divergence_pct', 'div_raw', 'div_raw_t', 'div_raw_pa'): self.st.pop(k_, None)
        elif eq and se and tw.get('value') and tw.get('capital'):
            r_ = r if ci_ is None else ci_; tb_ = self._div_base(r_, tw['value'] / tw['capital'], tw.get('basis'))
            if tb_ is None:          # V0.11 S2F fix round (issue 1): a new starting point, and no plan that came after it yet: no gap (never one of two periods)
                for x_ in self.GAP_KEYS: self.st.pop(x_, None)
        if tb_ is not None:
            dv = (r_ - tw['value'] / tw['capital'] / tb_) * 100
            # 9.9.5 (safety.div_rebase): when the engine's on-chain data changed on purpose (plan twin.basis), the twin's whole past is replayed
            # with the new core target while this account held the old one; the jump of that moment is kept as an offset, the rest is real
            if self.safe('div_rebase', True):
                b_ = tw.get('basis'); raw0 = self.st.get('div_raw'); now_ = self.clock(); pa_ = self.plan_at
                if b_ and self.st.get('div_basis') != b_:
                    # the jump is measured only against the gap of a step at most DIV_RAW_MAX_S before, taken against a plan that arrived at most
                    # DIV_RAW_MAX_S before this one (normally the previous 5-minute plan). An older value (the engine or this copy was stopped,
                    # mode off, or the engine sent no new plan for a while, so the old twin stood still while the price moved) would also take in
                    # the real gap built up meanwhile, so then the new basis is only recorded and the jump stays in the gap shown (as in 9.9.4)
                    rpa_ = self.st.get('div_raw_pa')
                    fresh_ = (raw0 is not None and abs(now_ - float(self.st.get('div_raw_t') or 0.)) <= DIV_RAW_MAX_S
                              and rpa_ is not None and pa_ is not None and abs(pa_ - float(rpa_)) <= DIV_RAW_MAX_S)
                    if fresh_: self.st['div_offset'] = round(float(self.st.get('div_offset') or 0.) + (dv - raw0), 4)
                    elif raw0 is not None: self._event('info', 'נתוני ה-on-chain השתנו כשהבוט לא רץ או לא קיבל תוכנית עדכנית מהמנוע: הפער מול התאום כולל גם את הקפיצה של השינוי')
                    self.st['div_basis'] = b_
                self.st['div_raw'] = round(dv, 4); self.st['div_raw_t'] = now_; self.st['div_raw_pa'] = pa_; dv -= float(self.st.get('div_offset') or 0.)
            self.st['divergence_pct'] = round(dv, 2)
            if ci_ is not None: self.st['divergence_core'] = True
            else: self.st.pop('divergence_core', None)
            if abs(dv) > float(self.cfg['divergence_alert_pct']) and self.st.get('_div') != d:
                self.st['_div'] = d; tx_ = f'פער של {dv:+.1f} נקודות מול התאום על נייר'
                if ci_ is not None:
                    # V0.11 (S0-12): measured on V7's part only; a range buy under the exchange's minimum (S0-08's dormant record) is a known cause
                    tx_ += ' (ליבה בלבד, בלי הקציר)'
                    if ((self.st.get('dormant') or {}).get('bid')): tx_ += '. קניית הטווח רדומה (קטנה מהמינימום של הבורסה), והתאום מניח שהיא נקנית'
                self._event('warn', tx_, push=True)
        try: self._hv_release()
        except Exception: self.log('live hv release', traceback.format_exc()[-300:])
        if self.safe('hv_test_alert', True) and (self.st.get('harvest') or {}).get('mode') == 'real':
            # 9.9.8: real harvest whose own test no longer holds on today's price: said once when it changes (nothing is switched off: your choice)
            tn = self._hv_test_now()
            if tn and tn.get('passed') is False and self.safe('hv_test_alert', True):
                # V0.02: also a warning in the list of stops, with a button that moves the harvest to the shadow (the page), every day
                # while it lasts (a dismissed warning comes back after 24 hours); the choice stays the user's
                self._warn('hv_test', f"קציר הטווח בכסף אמיתי, והמבחן שלו (R3) לא עובר במחיר של היום: {tn.get('why')}", push=bool(self.st.get('_hv_stale')))   # the first day's message is the one below
            if tn and tn.get('passed') is False and not self.st.get('_hv_stale'):
                self.st['_hv_stale'] = True
                self._event('warn', f"קציר הטווח רץ בכסף אמיתי, והמבחן שלו (R3) כבר לא עובר במחיר של היום: {tn.get('why')}. הבוט לא מכבה אותו לבד. שקול להעביר אותו לצל בדף הזה.", push=True)
            elif tn and tn.get('passed') is True and self.st.get('_hv_stale'): self.st['_hv_stale'] = False; (self.st.get('warnings') or {}).pop('hv_test', None)
        if self.safe('under_target_alert', True):
            # 9.9.8: the core under V7's target by more than 10% of its capital (and the minimum order) for 6 hours: one push a day, with the reason
            try:
                ex = self.explain(q); g_ = ex.get('gap_usd'); now_ = self.clock()
                if ex.get('state') == 'too_small':                # 9.9.16: said once (and again if the needed amount changes)
                    if self.st.get('_small_told') != ex.get('need_usd'): self.st['_small_told'] = ex.get('need_usd'); self._event('warn', ex['text'], push=True)
                elif self.st.get('_small_told'): self.st['_small_told'] = None
                if g_ is not None and g_ > max(float(ex.get('min_usd') or 10.), .10 * float(ex.get('eq_used') or 0.)) and ex.get('state') != 'moving':
                    self.st.setdefault('under_since', now_)
                    if now_ - self.st['under_since'] > 6 * 3600 and self.st.get('_under') != d:
                        self.st['_under'] = d; self._event('warn', f"הליבה מתחת ליעד של V7 כבר {(now_ - self.st['under_since']) / 3600:.0f} שעות, חסרים {g_:.2f}$. {ex.get('text')}", push=True)
                else: self.st.pop('under_since', None)
            except Exception: pass

    def _hv_cash_check(self, b, pending):
        """9.9.3 (K9): the harvest's dollar claim (its cash, less what partly filled buys already spent) is at most the dollars on the exchange.
        After a withdrawal that leaves less, the claim is cut to what exists (and its budget with it, so the cut is not a loss); 9.9.2 let the
        core sell BTC to cover a claim on dollars that were gone. Needs the same picture on two fresh balance reads."""
        h = self.st.get('harvest') or {}; R = h.get('real')
        if not R or (h.get('mode') not in ('real', 'paused') and not R.get('lots')) or pending: self.st.pop('_hvcash', None); return
        usd = float(b['USD']['total']); claim = float(R.get('cash') or 0.) + self.hv_pending_usd(); over = claim - usd
        if over <= max(.5, .001 * usd): self.st.pop('_hvcash', None); return
        c = self.st.get('_hvcash') or {}
        if c.get('bal_t') is None or c.get('bal_t') == self._bal_t:
            if c.get('bal_t') is None: self.st['_hvcash'] = dict(bal_t=self._bal_t)
            self._need_bal = True; return
        bud_ = max(float(R.get('budget_in') or 0.) - over, 0.); self._mod_line('harvest', by='bot', budget=round(bud_, 8), budget_set=bud_, cash=round(float(R.get('cash') or 0.) - over, 8))
        self.st.pop('_hvcash', None); R['cash'] = float(R.get('cash') or 0.) - over
        R['budget_in'] = bud_; h['budget'] = R['budget_in']
        self._hv_ev('cash', f'קציר טווח: המזומן של המסלול ({claim:.2f}$) גדול מהדולרים בבורסה ({usd:.2f}$), כנראה אחרי משיכה. המסלול הוקטן ב-{over:.2f}$ (גם התקציב), והליבה לא מוכרת ביטקוין כדי לכסות אותו.', push=True)

    # ---------- free cash
    def free_usd(self, exclude=None):
        b = self.last_bal
        if not b: return 0.
        res = sum((ch['qty'] - ch.get('filled', 0.)) * (self.last_quote or {}).get('ask', 0) * 1.01 for ch in self.st['chases'].values() if ch['side'] == 'buy' and ch['id'] != exclude and not self._live_order(ch))
        if exclude != 'harvest': res += self.hv_reserved() + self.hv_reserve()          # 8.1: the harvest sleeve's unspent cash is its own (V0.10: and a waiting request's budget)
        elif res > 0 and self.safe('hv_reserve_chase', True):
            # V0.10: the harvest's own view while dollars are set aside for a waiting request (hv_reserve): a buy chase between two orders is
            # counted at ask x 1.01 for its whole size, but its next order is sized from free_usd(exclude=its id), which keeps the set-aside
            # dollars out, so it can never take them. Counted in full, a core chase sized at the mid (on eq_used, which leaves the reserve out)
            # ate about 1% of its size from the reserve's 0.5% cushion, and a due request was refused ("bigger than the free dollars") while
            # the exchange showed the dollars free. Off: counted in full, as V0.09.
            rv_ = self.hv_reserve()
            if rv_ > 0: res = min(res, max(b['USD']['total'] - b['USD']['hold'] - rv_, 0.))
        # V0.11 (S0-06, live.safety.one_free_usd): and the buys sent since the balance was read (a harvest buy of 13.30$ left 53.33$ "free" for
        # the other sleeves against 40.00$ that were: their buys in the same step or the next 30 s were refused for missing funds, refusals
        # that count toward the chase's stop, the kill switch and the range buy's window)
        if self.safe('one_free_usd', True): res += self._unbooked_buys()
        return max(b['USD']['total'] - b['USD']['hold'] - res, 0.)

    def _live_order(self, ch):
        r = self.st['orders'].get(ch.get('cid') or ''); return r is not None and not r.get('final')

    # ---------- chases (non-urgent trades at the best price, then market)
    def _new_id(self, pre, held):
        """9.9.3 (safety.unique_cid): the id of a new order or chase: prefix, clock in ms and two random digits, drawn again while that id is
        already held. 9.9.2 drew once, so two orders of one step in the same millisecond got the same id 1 time in 90 and the second record
        replaced the first in the books (a flaky test showed it). Off: one draw, as 9.9.2."""
        ms = int(self.clock() * 1000); cid = f'{pre}{ms}{random.randint(10, 99)}'
        if not self.safe('unique_cid', True): self._my_cids.add(cid); return cid
        n = 0
        while cid in held:
            n += 1; cid = f'{pre}{ms}{random.randint(10, 99)}' if n < 200 else f'{pre}{ms}{random.randint(10, 99)}{n}'
        self._my_cids.add(cid); return cid

    @staticmethod
    def _cid_time(cid):
        """9.9.5: the send time (seconds) written into a bot order id: 'bl' + two letters + the clock in ms + random digits. None when it has none."""
        m_ = re.match(r'^bl[a-z]{2}(\d{13})\d{2,}$', str(cid or ''))
        return int(m_.group(1)) / 1000. if m_ else None

    def _books_btc(self):
        """V0.08: the BTC every sleeve's books hold (as the reconciliation counts it)."""
        return (float(self.st['core'].get('btc') or 0.) + self.st['bid'].get('lot', 0.) + self.st['swing'].get('lot', 0.) + self.st['manual'].get('lot', 0.) +
                self.st['lab'].get('lot', 0.) + self.hv_btc() + self.hv_pending_btc())

    def _old_fill_unsupported(self, rec, delta, old_):
        """V0.08 (safety.old_fill_guard): the first fill seen of an order sent by an earlier run more than old_fill_h hours ago, when a fresh
        balance does not show it (a buy whose BTC is not there, a sell whose BTC is still there). Fills of this run are never questioned."""
        if not self.safe('old_fill_guard', True) or old_ > 1e-12 or not self.venue: return False
        placed = float(rec.get('placed') or 0.); created = float(rec.get('created') or placed or 0.)
        if not placed or placed >= self._boot - 60: return False
        if self.clock() - min(placed, created or placed) < float(self.safe('old_fill_h', 24) or 24) * 3600: return False
        b = self.last_bal; set_ = self.safe('old_fill_set', True); age_ = self.clock() - float(self._bal_t or 0)
        if not b or age_ > 120 or set_ and (age_ > 0 or self._need_bal):
            # V0.11 stage 2 (S2C): the balance is read after the order's answer and after the last fill that was booked. An order from before the start can also
            # have rested on and filled just now: a balance from seconds before does not show it yet, and its sale was sent again
            try: b = self.venue.balances(); self.last_bal = b; self._bal_t = self.clock(); self._bal_n += 1
            except Exception:
                if set_ and self.__dict__.get('_tx') is not None: raise      # no answer: the event waits for the next step (event_order)
                if not b or age_ > 120: return False
        try: ex = float(b['BTC']['total'])
        except Exception: return False
        books = self._books_btc(); tol = max(1e-8, .02 * delta)
        if not ((ex + tol < books + delta) if rec.get('side') == 'buy' else (ex - tol > books - delta)): return False
        return not self._old_fill_set(rec, delta, ex - books, tol)

    def _old_fill_set(self, rec, delta, gap, tol):
        """V0.11 stage 2 (S2C, M8, live.safety.old_fill_set): the balance shows the sum of everything that filled while no bot ran, so one fill alone can look
        as if it were not there (a buy and a sale of two sleeves in an outage of more than old_fill_h hours: neither was booked and both were sent
        again). The other orders whose fill the books may not know are looked up now, and a fill that explains the difference between the exchange and
        the books together with some of theirs is booked. One that another copy of the bot undid still matches nothing. While what one of them
        still hides could explain the difference this event waits for the next step (event_order)."""
        if not self.safe('old_fill_set', True): return False
        import sendpath as SP
        st_ = getattr(self, '_step_i', 0); C = self.__dict__.get('_old_seen') or (None, {}); D = []; W = []
        if C[0] != st_: C = self._old_seen = (st_, {})
        for c, r in list(self.st['orders'].items()):
            if r is rec or (r.get('final') and not r.get('lost') and not r.get('late_watch') and SP.unsettled(r, self.clock(), 0.) is None): continue      # (ended with a rest and not read again since: it can have filled too)
            if c not in C[1]:
                try: C[1][c] = self.venue.order(c, **self._lookup(r)) or {}
                except Exception: C[1][c] = {}                              # no answer: all that is left of it is in doubt (below)
            o = C[1][c]; d = float(o.get('filled') or 0.) - float(r.get('filled') or 0.) - (float(o.get('fee') or 0.) - float(r.get('fee_btc') or 0.) if o.get('fee_ccy') == 'BTC' and r.get('side') == 'buy' else 0.)
            if d > 1e-12: D.append(d if r.get('side') == 'buy' else -d)
            w = max(float(r.get('qty') or 0.) - max(float(o.get('filled') or 0.), float(r.get('filled') or 0.)), 0.); W.append(w if r.get('side') == 'buy' else -w)      # (what is left of it)
        D = D[:10]; need = gap + float(((self.st.get('gap0') or {}).get('ok') or [0.])[0]) - (delta if rec.get('side') == 'buy' else -delta)      # (gap0: BTC at the exchange that the books never held)
        S_ = [need - sum(x for i, x in enumerate(D) if m >> i & 1) for m in range(1 << len(D))]
        if any(abs(x) <= tol for x in S_): return True
        # V0.11 S2C fix round: an answer that does not find another of these orders, or shows it with a rest (still open, or ended just now), can be older than the
        # balance, which already holds its fill. While what is left of them could explain the difference the event waits, and "no" is said only when it is still so
        # after EV_TRIES reads (event_order: one to two minutes). Without it a sale that was filled in full was taken for one another copy of the bot undid, for good
        lo_, hi_ = sum(w for w in W if w < 0), sum(w for w in W if w > 0)
        if self.__dict__.get('_tx') is not None and any(lo_ - tol <= x <= hi_ + tol for x in S_): raise RuntimeError('המילוי ממתין: פקודה אחרת לא נמצאת או נראית עם שארית, וייתכן שהיתרה כבר כוללת את המילוי שלה')
        return False

    def perf_restart(self, confirm=None, why='ביקשת', auto=False):
        """V0.08: a new starting point for the profit, the time-weighted return and the peak: the start value is the value now, and the
        deposits and withdrawals so far are kept aside (perf_segments). Nothing is sent to the exchange and no book changes."""
        with self.lock:
            if not auto and not _consent('perf_restart', confirm): return dict(ok=False, error=_consent_err('perf_restart'))
            q = self.last_quote or {}; b = self.last_bal
            if not b or not q.get('mid'): return dict(ok=False, error='אין עדיין יתרה ומחיר מהבורסה')
            eq = self.equity(q, b); seg = self.st.setdefault('perf_segments', [])
            seg.append(dict(frm=self.st.get('perf_from') or self.st.get('started_at'), to=self.clock(), start_equity=self.st.get('start_equity'), flows=list(self.st.get('flows') or []), equity_end=round(eq, 4), why=why))
            del seg[:-10]
            self.st['start_equity'] = round(eq, 6); self.st['start_price'] = q['mid']; self.st['perf_from'] = self.clock(); self.st['flows'] = []
            self.st['flow_ref'] = dict(usd=b['USD']['total'], btc=b['BTC']['total'], t=self.clock())
            for k_ in ('usd_drift', 'usd_carry', 'core_idx'): self.st.pop(k_, None)      # V0.11 (S0-09, S0-12): a new starting point for them too
            if self.safe('div_perf_base', True):          # S2F second fix round (S2F-r4): the gap of the older point is no number of this one, on any page
                for k_ in self.GAP_KEYS + ('div_from',): self.st.pop(k_, None)
            g = self.st.get('governance')
            if isinstance(g, dict): g.update(peak=eq, reference_equity=eq, day_start=eq, current_adjusted=eq, drawdown_pct=0.)
            moved_ = []
            if self.safe('perf_restart_archive', True):
                # V0.08: the value log and the twin record start again too (13.12: they held rows merged from three or four installs and two
                # accounts); the old files stay next to them under _before_<time>
                stamp_ = time.strftime('%Y%m%d_%H%M%S', time.gmtime(self.clock()))
                for n_ in ('equity.csv', 'history_twin.csv'):
                    p_ = os.path.join(self.dir, n_)
                    if os.path.exists(p_):
                        try: os.replace(p_, os.path.join(self.dir, n_[:-4] + f'_before_{stamp_}.csv')); moved_.append(n_)
                        except Exception: pass
            seg[-1]['archived'] = moved_
            self._event('mode', f'נקודת התחלה חדשה לביצועים ({why}): השווי {eq:.2f}$ הוא נקודת הפתיחה. הקודם נשמר בצד; שום פקודה לא נשלחה.', push=True); self.save()
            try: self._st_c = None; self._publish(self.last_quote)          # (S2F second fix round: the pages follow at once, not at the next step)
            except Exception: self.log('live publish', traceback.format_exc()[-300:])
            return dict(ok=True, start_equity=round(eq, 2))

    def _twin_lifted(self):
        """9.9.5: a twin halt is removed (the phrase, \"המשך מסחר\" without resume_needs_kind, or a mode change). From now on an order of the
        other copy is a leftover of a closed copy: every one already seen (st['twin_ext'], not only the last 50 the page shows) leaves ext_seen,
        so the next step looks at it again and cancels it as stale, as after a restart; only orders sent after this moment count as a twin."""
        self._twin_after = self.clock(); tw_ = set(self.st.get('twin_ext') or []) | {x.get('cid') for x in self.st.get('twin_seen') or []}
        self.st['ext_seen'] = [c_ for c_ in self.st['ext_seen'] if c_ not in tw_]; self.st['twin_ext'] = []

    def _twin_of(self, o, archive=False):
        """9.9.5 (safety.twin_guard): an order with this bot's prefix that the books do not know, that this process did not send, and that was
        sent more than twin_slack_s after this process started (the time in its id, else the exchange's create time). Only another copy of the
        bot on the same account sends such an order: an old folder still running after an upgrade, the autostart copy next to a manual start,
        another PC with the same keys. Up to 9.9.4 each copy cancelled the other's orders as 'stale' and both kept trading against one balance.
        Now its orders are left alone, this copy stops (a blocking halt that cancels only its own orders) and you get a message. A twin halt is
        lifted with its own phrase, after you close the other copy; orders sent before that moment are then handled as stale again.
        archive=True (a finished order from the archive scan): only the time rule, never the 'halted' one. A filled order needs no protection,
        and this copy's own filled orders from an earlier run are in that archive too (not in the books after 3 days, not in _my_cids)."""
        if not self.safe('twin_guard', True): return False
        cid = str(o.get('cid') or '')
        if cid in self._my_cids: return False
        # V0.11 (S0-11, live.safety.twin_entry_always): in warn mode an entry-only twin block uses the time rule, as V0.10's warn mode did (it
        # stored no halt), so this copy's own leftovers from before its start are still handled as stale (they would otherwise be kept as the
        # other copy's, and keep the block alive). Fix round: in modes entry and stop the 9.9.5 rule below holds again, as in V0.10 (B2 used the
        # time rule there too, and cancelled as stale the orders the other copy had sent while this copy was down)
        twe_ = self.safe('twin_entry_always', True); wm_ = twe_ and self.halt_mode() == 'warn'
        halted_ = any(h['kind'] == 'twin' and not (wm_ and h.get('entry_only')) for h in self.st['halts'])
        t = self._cid_time(cid) or o.get('created')
        try: t = float(t)
        except (TypeError, ValueError): t = None
        # while a twin halt holds (also after a restart of this copy, when _twin_after starts again), the other copy may still run: nothing of
        # the bot's prefix that this process did not send is cancelled until the phrase is typed
        if (archive or not halted_) and (not t or t <= self._twin_after + float(self.safe('twin_slack_s', 120) or 0)): return False
        nw_ = bool(t) and t > self._twin_after + float(self.safe('twin_slack_s', 120) or 0)     # sent after this process started: what stop mode halts on
        t = t or self.clock()
        seen = self.st.setdefault('twin_seen', [])
        if cid not in [x.get('cid') for x in seen]:
            seen.append(dict(cid=cid, t=t, side=o.get('side'), qty=o.get('qty'), price=o.get('price'), seen=self.clock())); del seen[:-50]
        self.st['ext_seen'].append(cid); self.st['ext_seen'] = self.st['ext_seen'][-500:]
        tx_ = self.st.setdefault('twin_ext', [])
        if cid not in tx_: tx_.append(cid); del tx_[:-500]
        why = ('עותק נוסף של הבוט שולח פקודות לאותו חשבון בבורסה (פקודה ' + cid + ' נשלחה ב-' + time.strftime('%Y-%m-%d %H:%M', time.gmtime(t)) +
               ' UTC, אחרי שהעותק הזה עלה, ולא ממנו). סגור את העותק השני (תיקייה ישנה, הפעלה אוטומטית, מחשב אחר עם אותם מפתחות) ואז הקלד: ' + TWIN_CONFIRM)
        if not any(h['kind'] == 'twin' for h in self.st['halts']): self.halt('twin', why)
        elif twe_ and nw_ and self.halt_mode() == 'stop' and any(h['kind'] == 'twin' and h.get('entry_only') for h in self.st['halts']): self.halt('twin', why)      # V0.11 (S0-11 fix round)
        elif twe_: self._twin_fresh(t)
        return True

    def _twin_fresh(self, t):
        """V0.11 (S0-11, live.safety.twin_entry_always): an order of the other copy sent after its entry-only block was last refreshed is new
        evidence that it still runs, so the block's 30 minutes start again. Orders that merely rest are no evidence (a closed copy leaves its
        take-profit sells and stops on the exchange): the block then ends 30 minutes after the last new order (live.safety.prune_entry_halts).
        engine.twins_tick refreshes it too, every 10 minutes while a copy on this computer runs (halt('twin'))."""
        h_ = next((h for h in self.st['halts'] if h.get('kind') == 'twin' and h.get('entry_only')), None)
        if h_ is None: return False
        try: t = float(t)
        except (TypeError, ValueError): t = self.clock()
        if t <= float(h_.get('last') or h_.get('t') or 0) - float(self.safe('twin_slack_s', 120) or 0): return False
        h_['last'] = self.clock(); return True

    def _new_chase(self, sleeve, side, qty, urgent=False):
        cid = self._new_id('ch', self.st['chases'])
        if sleeve == 'core': self.st['core']['last_trade'] = dict(side=side, t=self.clock())
        self.st['chases'][cid] = dict(id=cid, sleeve=sleeve, side=side, qty=qty, filled=0., start=self.clock(), cid=None, urgent=urgent, last=0., market=False,
                                      mid0=(self.last_quote or {}).get('mid'), cycle=self._cycle() or None)        # 9.9.3: the mid when the chase began, the decision cycle
        return cid

    def _quote_alt(self, ch, q, lim):
        """V0.06 (live.safety.quote_policy, the research's test 9): the resting price of the 'inside_peg' policy, recorded beside each chase
        order (orders_life 'alt_px') so the two can be compared on the replay venue and then forward, order against order:
        one tick inside the spread, never through the reference mid (Binance/Bitstamp from the engine) less 1 bp, and moving toward the
        far side as the waiting time runs out (half the spread at the end). None when there is no book."""
        try:
            bid, ask, t = float(q['bid']), float(q['ask']), float(lim.tick)
            if not (bid > 0 and ask > bid): return None
            rf_ = (self.plan or {}).get('ref') or {}
            ref = [v for v in (_f(rf_.get(k_)) for k_ in ('binance', 'bitstamp')) if v]      # V0.11 S2B fix round: the two prices by name, so another field there can never pass for one
            refm = sum(ref) / len(ref) if ref else None
            u = min(1., max(0., (self.clock() - float(ch.get('start') or self.clock())) / max(self._wait_h() * 3600, 1.)))
            room = max(ask - bid - 2 * t, 0.)
            if ch['side'] == 'buy':
                p = bid + t + u * room * .5
                if refm: p = min(p, refm * (1 - 1e-4))
                return min(p, ask - t) if ask - t > bid else bid
            p = ask - t - u * room * .5
            if refm: p = max(p, refm * (1 + 1e-4))
            return max(p, bid + t) if bid + t < ask else ask
        except Exception: return None

    def _chases(self, q):
        lim = self.venue.limits(); limit_only = bool(self.st.get('limit_only'))
        ex_ = self._state_exec()                    # 9.9.3 batch C5: the market state's execution settings (only when enforced)
        try: rpm_ = float(ex_.get('reprice_minutes')) if ex_ and ex_.get('reprice_minutes') else None
        except Exception: rpm_ = None
        try: sl_ = self._num01(ex_.get('slice', 1.)) if ex_ else 1.
        except Exception: sl_ = 1.
        for k, ch in list(self.st['chases'].items()):
            alt_ = None
            rec = self.st['orders'].get(ch.get('cid') or '')
            left = lim.qty(ch['qty'] - ch.get('filled', 0.))
            if ch['side'] == 'sell':
                hold = self.st['core']['btc'] if ch['sleeve'] == 'core' else self.st.get(ch['sleeve'], {}).get('lot', 0.)
                left = lim.qty(min(left, hold))
            if limit_only and not ch.get('lo_mid') and not ch['urgent'] and self.clock() - ch['start'] >= self._wait_h() * 3600:
                ch['lo_mid'] = q['mid']; ch['lo_t'] = self.clock(); ch['lo_left'] = float(max(0., ch['qty'] - ch.get('filled', 0.)))      # 9.9.11: here the rest would have gone at once; from now the wait has a price
            if rec and rec.get('final') and rec.get('status') == 'rejected' and not rec.get('counted') and rec.get('post_only') and any(w in str(rec.get('note') or '').lower() for w in ('post', 'liquidity', 'maker')):
                rec['counted'] = True; self.st['post_only']['rejected'] = self.st['post_only'].get('rejected', 0) + 1; ch['cid'] = None; rec = None      # the book moved; placed again at the new best price
                if self.safe('daycap_decisions', True): ch.pop('day_n', None)       # V0.11 (B2 fix round): the re-send after a refusal counts (and meets the cap), as in V0.10
            if rec and rec.get('final') and rec.get('status') == 'rejected' and not rec.get('counted'):
                rec['counted'] = True; ch['rejects'] = ch.get('rejects', 0) + 1
                if self.safe('daycap_decisions', True): ch.pop('day_n', None)       # V0.11 (B2 fix round): likewise
                if ch['rejects'] >= 3:
                    self._chase_end(ch, 'נדחתה 3 פעמים'); del self.st['chases'][k]; self._core_retry(ch, 3600); self._event('warn', f"{SLEEVE_HE.get(ch['sleeve'], ch['sleeve'])}: הבורסה דחתה 3 פעמים ({rec.get('note') or ''}); הבוט הפסיק לנסות", push=True); continue
            if rec and not rec.get('final'):
                stale = self.clock() - rec['placed'] >= float(rpm_ or self.cfg.get('reprice_minutes') or self.cfg['chase_minutes']) * 60 * (1 if ch.get('reprices', 0) < 6 else 4)
                at_best = (ch['side'] == 'buy' and rec['price'] >= q['bid']) or (ch['side'] == 'sell' and rec['price'] <= q['ask'])
                if (stale and not at_best) or (not limit_only and not ch['market'] and self.clock() - ch['start'] >= self._wait_h() * 3600): self._cancel(rec)
                continue
            if ch['side'] == 'buy' and self.safe('lost_hold', True):
                held_ = self._lost_held(ch['sleeve'], skip=ch.get('lost_net'))           # V0.11 (S0-10): this sleeve's buy that was not found may still fill (fix round: once)
                if held_ > 1e-12:
                    left = lim.qty(max(left - held_, 0.))
                    if not lim.ok(left, q['mid']):
                        if ch.get('lost_note') != round(held_, 8):
                            ch['lost_note'] = round(held_, 8); self._event('skip', f"{SLEEVE_HE.get(ch['sleeve'], ch['sleeve'])}: קנייה קודמת ({held_:.8f} BTC) לא נמצאה בבורסה; לא קונים שוב עד שתתברר (עד {float(self.safe('lost_hold_h', 2.)):g} שעות)", code='lost_wait', ctx=dict(sleeve=ch['sleeve'], side='buy', want_usd=held_ * q['mid']))
                        continue
            if not lim.ok(left, q['mid']):
                if left > 0 and ch['sleeve'] == 'core': lo_ = self.st['leftover']; lo_[f"core_{ch['side']}"] = round(lo_.get(f"core_{ch['side']}", 0.) + left, 8)
                self._chase_end(ch, 'שארית מתחת למינימום'); del self.st['chases'][k]; self._done_chase(ch); continue
            if ch['side'] == 'sell' and self.safe('exit_pieces', True):
                # V0.11 S2B third fix round (live.safety.exit_pieces): an exit cut into pieces (the owner's largest order, the depth split) counts as one of its five
                # tries only an immediate order that filled less than half: five filled pieces ended the exit, and nothing was on the exchange for
                # an hour. At most as many immediate orders as were sent, as the rest still needs pieces, and five more (counted again at every one of
                # them since the fix round after it), so what ends an exchange that fills nothing is the five tries. A buy counts as before
                if rec and rec.get('final') and rec.get('tif') == 'IOC' and not rec.get('piece') and float(rec.get('filled') or 0.) >= .5 * float(rec.get('qty') or 0.) > 0: rec['piece'] = True; ch['ioc_tries'] = max(int(ch.get('ioc_tries') or 0) - 1, 0); ch['ioc_ok'] = int(ch.get('ioc_ok') or 0) + 1
                if ch.get('ioc_n') and int(ch['ioc_n']) >= int(ch.get('ioc_max') or 0): ch['ioc_tries'] = max(int(ch.get('ioc_tries') or 0), 5)
            if ch.get('ioc_tries', 0) >= 5:
                self._chase_end(ch, '5 ניסיונות מיידיים'); del self.st['chases'][k]; self._core_retry(ch, 3600); self._event('warn', f"{SLEEVE_HE.get(ch['sleeve'], ch['sleeve'])}: לא התמלא אחרי 5 ניסיונות מיידיים; נשאר {left:.6f} BTC", push=True); continue
            if ch['urgent'] or (not limit_only and self.clock() - ch['start'] >= self._wait_h() * 3600):
                ch['market'] = True; p = lim.px_buy(q['ask'] * 1.003) if ch['side'] == 'buy' else lim.px_sell(q['bid'] * .997); tif = 'IOC'
            else:
                ew = self.event_window() if ch['side'] == 'buy' and not self._relaxed('event_window') else None
                if ew:                                                    # 7.8: no new non-urgent buys around a macro release (exits go on)
                    if ch.get('ev_note') != ew['t']: ch['ev_note'] = ew['t']; self._event('skip', f"{SLEEVE_HE.get(ch['sleeve'], ch['sleeve'])}: קנייה ממתינה עד אחרי {ew['name']} ({ew['t']} UTC)", code='event_window', ctx=dict(sleeve=ch['sleeve'], side='buy', want_usd=left * q['mid']))
                    continue
                t = lim.tick; spread = q['ask'] - q['bid']
                p = (q['bid'] + t if spread > 2 * t else q['bid']) if ch['side'] == 'buy' else (q['ask'] - t if spread > 2 * t else q['ask'])
                alt_ = self._quote_alt(ch, q, lim)          # V0.06: the price the 'inside_peg' policy would send (shadow; it sends it only when chosen)
                if alt_ is not None and self.safe('quote_policy', 'current') == 'inside_peg': p = alt_
                p = lim.px_buy(p) if ch['side'] == 'buy' else lim.px_sell(p); tif = 'GTD' if self.safe('chase_gtd', True) else 'GTC'      # V0.06: the exchange ends a resting order the bot can no longer manage (the bot down)
            if ch['side'] == 'buy':
                usd = self.free_usd(exclude=k); left = lim.qty(min(left, usd / (p * 1.003)))
                if not lim.ok(left, p):
                    why_ = f'אין מספיק דולרים פנויים לקנייה ({usd:.2f}$ פנויים, המינימום {lim.min_usd(p):.2f}$). דולרים שמוחזקים בפקודות אחרות או בקציר לא זמינים.'
                    if ch.get('no_usd') != why_[:40]:
                        ch['no_usd'] = why_[:40]; ch['no_usd_why'] = why_; self._event('skip', f"{SLEEVE_HE.get(ch['sleeve'], ch['sleeve'])}: {why_}", code='no_cash', ctx=dict(sleeve=ch['sleeve'], side='buy', want_usd=float(ch['qty'] - ch.get('filled', 0.)) * p, got_usd=0.))
                    continue
                ch.pop('no_usd', None); ch.pop('no_usd_why', None)
                if self.safe('core_room_open_buys' if ch['sleeve'] == 'core' else 'cap_all_sleeves', True):
                    # V0.11 S2B second fix round: every next order of the chase keeps under the owner's cap too (the ladder may have placed or filled a buy
                    # since the chase was sized). With less than a minimum order left, the chase ends and the core looks at its gap in an hour, as after any cut
                    # V0.11 S2B third fix round: the same for every sleeve's chase (the lab's); a core order waits (cap.core_wait_s at most) for the exchange to confirm
                    # that the range buy it comes before was taken back: together they would pass the cap
                    import policy as PL
                    if ch['sleeve'] == 'core' and any(r_.get('sleeve') == 'bid' and r_.get('cap_to') is not None and 0 <= self.clock() - float(r_.get('cap_t') or 0.) < PL.param('cap.core_wait_s', self.cfg) for r_ in self._open_buys()): continue
                    try: rm_ = self._core_room(q['mid'], chase=k) if ch['sleeve'] == 'core' else self._cap_room(q['mid'], ch['sleeve'], chase=k)
                    except Exception: rm_ = None
                    pv_ = max(p, q['mid'])                   # the exposure is worth the mid; an immediate order is judged at its limit, as check 9 does
                    if rm_ is not None and left * pv_ > rm_[0] + .01:
                        l1_ = lim.qty(rm_[0] / pv_); u0_, u1_ = left * pv_, l1_ * pv_ if lim.ok(l1_, p) else 0.
                        why_ = f"{SLEEVE_HE.get(ch['sleeve'], ch['sleeve'])}: הפקודה הבאה הוקטנה ל-{u1_:.2f}$ במקום {u0_:.2f}$: תקרת החשיפה פחות הביטקוין שמוחזק ופחות {rm_[1]:.2f}$ בקניות אחרות שמחכות בבורסה"
                        if u0_ - u1_ > max(1., .01 * u0_) and ch.get('room_note') != round(u1_):          # the price's own drift inside a chase is no news
                            ch['room_note'] = round(u1_); self._event('skip', why_, code='size_cut', ctx=dict(sleeve=ch['sleeve'], side='buy', want_usd=u0_, got_usd=u1_, parts=['risk_max_buy']))
                        if u1_ <= 0:
                            self._chase_end(ch, 'אין מקום מתחת לתקרת החשיפה'); del self.st['chases'][k]
                            if ch['sleeve'] == 'core': self.st['core'].update(gap_usd=round(u0_, 2), gap_why=why_, recheck_at=self.clock() + 3600)
                            continue
                        left = l1_
            if sl_ < 1. and not ch['urgent'] and not ch['market']:
                # a smaller slice of the chase per order (the chase sends the rest after it fills); never below the exchange minimum
                s_ = lim.qty(max(ch['qty'] * sl_, lim.min_usd(p) * 1.02 / p))
                if 0 < s_ < left: left = s_
            po = tif in ('GTC', 'GTD') and self.cfg.get('use_post_only', True) and (self.st.get('order_types') or {}).get('post_only') in ('accepted_unproven', 'proven')   # 7.8: only if the exchange accepted the flag (V0.06: or a deliberate order proved it)
            rec = self._place(ch['sleeve'], ch['side'], left, p, tif=tif, chase=k, force=ch['urgent'], extra={'postOnly': True} if po else None, meta=dict(alt_px=round(alt_, 2)) if alt_ is not None else None,
                              expire_ms=int((self.clock() + float(self.safe('chase_gtd_h', 2.)) * 3600) * 1000) if tif == 'GTD' else None)
            if rec:
                ch['cid'] = rec['cid']; ch['last'] = self.clock(); ch['reprices'] = ch.get('reprices', -1) + 1
                if tif == 'IOC':
                    ch['ioc_tries'] = ch.get('ioc_tries', 0) + 1
                    if ch['side'] == 'sell' and self.safe('exit_pieces', True):
                        # counted again at every immediate order: a piece that filled only in part, or a largest order the owner lowered on the way, needs more orders
                        ch['ioc_max'] = int(ch.get('ioc_n') or 0) + max(self._chase_slices(dict(ch, qty=left), p), math.ceil(left / float(rec['qty']) - 1e-9) if float(rec.get('qty') or 0.) > 0 else 1) + 5
                        ch['ioc_n'] = int(ch.get('ioc_n') or 0) + 1

    def _merge_small(self, s):
        """7.8: a lot left in the range-buy or swing part that is below the exchange minimum is moved to the core, which sells or keeps it
        with its next change, instead of staying stuck in a part that can never trade it."""
        x = self.st[s]; lot = x.get('lot', 0.); q = self.last_quote or {}
        if lot > 0 and q.get('mid') and not self.venue.limits().ok(lot, q['mid']):
            self.st['core']['btc'] += lot; x['lot'] = 0.; x['state'] = 'idle'; self.st['leftover']['merged_btc'] = round(self.st['leftover'].get('merged_btc', 0.) + lot, 8)
            self._event('merge', f'{SLEEVE_HE.get(s, s)}: יתרה של {lot:.8f} BTC (מתחת למינימום) עברה לליבה'); return True
        return False

    def _done_chase(self, ch):
        s = ch['sleeve']
        if s in ('bid', 'swing') and self.st[s].get('state') == 'exiting' and self._merge_small(s): return
        if s == 'bid' and self.st['bid']['state'] == 'exiting' and self.st['bid'].get('lot', 0.) * (self.last_quote or {}).get('mid', 0) < self.venue.limits().min_usd((self.last_quote or {}).get('mid', 1)): self.st['bid'].update(state='idle', lot=0.)
        if s == 'swing' and self.st['swing']['state'] == 'exiting' and self.st['swing'].get('lot', 0.) * (self.last_quote or {}).get('mid', 0) < self.venue.limits().min_usd((self.last_quote or {}).get('mid', 1)): self.st['swing'].update(state='idle', lot=0.)

    def _chase_of(self, sleeve): return next((c for c in self.st['chases'].values() if c['sleeve'] == sleeve), None)

    # ---------- sleeves
    def _adopt_manual(self, q):
        """9.9.18 (the user's decision after the fall of 29.11-3.12): bitcoin in the sub-account that the bot did not buy (an order from the
        site, an old order that filled) is managed by the core like its own, so when V7's target is 0% it is sold with the rest. Until
        9.9.17 it sat in a 'manual' lot the bot never touched: V7 said 0% and the account held mostly bitcoin on the way down.
        live.safety.manage_manual off = as before."""
        tot = float((self.st.get('manual') or {}).get('lot') or 0.); keep = min(tot, float((self.st.get('manual') or {}).get('keep') or 0.)); lot = tot - keep
        if lot <= 1e-9 or not self.safe('manage_manual', True): return False
        if self.mod_off('core'): return False          # V0.11 stage 2 (S2E): the core is in shadow and sells what it holds: bitcoin the owner bought himself stays his
        if any(not r.get('final') and r.get('sleeve') == 'manual' for r in self.st['orders'].values()): return False       # a manual order of the page is still working
        self.st['core']['btc'] = float(self.st['core'].get('btc') or 0.) + lot; self.st['manual']['lot'] = keep; self.st['core']['pending'] = True
        self.st['adopted'] = ((self.st.get('adopted') or []) + [dict(t=self.clock(), btc=round(lot, 8), px=q.get('mid'))])[-50:]
        self._event('core', f"הליבה לקחה לניהול {lot:.8f} BTC ({lot * q['mid']:.2f}$) שנקנו מחוץ לבוט. מעכשיו הם חלק מהליבה: יוחזקו או יימכרו לפי היעד. כדי שהבוט לא ייגע במה שלא קנה: live.safety.manage_manual = false.", push=True)
        return True

    def _core(self, q):
        try: self._adopt_manual(q)
        except Exception: pass
        try: self._dial_seen()
        except Exception: self.log('live dial', traceback.format_exc()[-300:])
        try: self._glide_step(q)          # V0.11 stage 2 (S2F, enforce.glide): before the decision of the day is sized
        except Exception: self.log('live glide', traceback.format_exc()[-300:]); self._glide_failed()
        tw = (self.plan or {}).get('twin') or {}; t = tw.get('core_target'); day = tw.get('decision_day'); c = self.st['core']
        if self.st.get('core_mode') == 'experiment':                             # 9.9: the experiment's own rule instead of V7's target
            ex_ = self.st.get('experiment') or {}
            if ex_.get('state') == 'on' and ex_.get('start_equity') is not None:  # the loss cap is checked every cycle, not only when the core rebalances
                eq_ = self.eq_used(q)
                if eq_ and float(ex_['start_equity']) - float(eq_) > float(ex_['budget_usd']) * float(ex_['loss_cap_pct']) / 100:
                    self._experiment_target(eq_); c['pending'] = True; c['target'] = None
            by_, t, day = self._exp_src(); by_ = f"experiment:{(self.st.get('experiment') or {}).get('id')}" if by_ == 'experiment' else by_
        else: by_ = None
        own_ = False
        if t is None or day is None:
            # V0.11 S2B third fix round (live.safety.cap_down_sells): the owner lowered his cap or his dial and the plan has no target of V7 now: the core is sized to
            # the target it keeps, and only to sell (without a plan it never buys: the rest waits for the plan's target)
            if self.mod_off('core'):          # V0.11 stage 2 (S2E): moved to shadow: it sells what it holds without waiting for a plan
                if not c.get('pending'): return
                if c.get('target') is None: c.update(target=0.)
            elif not (self.safe('cap_down_sells', True) and self.st.get('core_mode') != 'experiment' and c.get('pending') and c.get('owner_down') and c.get('target') is not None and c.get('by') == by_): return
            own_ = True; t, day = c['target'], c.get('day')
        if c.get('by') != by_ and self.safe('exp_end_v7ns', True):
            # V0.11 S2C fix round: who sets the target changed inside the day (an experiment that started, was stopped or refused by the envelope, the core set back
            # to V7): that is a decision of its own. Until then the core of V7 kept the experiment's target, on the whole account, until the next day
            c['target'] = None
            if by_ is None: c.pop('by', None)
            else: c['by'] = by_
        if c.get('day') != day or c.get('target') is None:
            c.update(target=float(t), day=day, pending=True); c.pop('late', None)
            if self._en('late_target') != 'off' and self._standin(tw, by_): c['standin'] = True          # V0.11 S2A third fix round (enforce.late_target)
            else: c.pop('standin', None)
            if self._en('envelope') != 'off': c['env_t'] = _f(((self.plan or {}).get('envelope') or {}).get('target'))      # V0.11 stage 2 (S2C, M9): what the envelope gave for this decision
            else: c.pop('env_t', None)
            self._event('core', f'יעד ליבה ליום {day}: {float(t)*100:.0f}%', code='core_target_zero' if float(t) <= 0 else None, ctx=dict(sleeve='core', side='buy'))
        elif not own_ and c.get('standin') and self._late_target(q, tw, t, day): pass
        elif self._en('envelope') != 'off' and c.get('env_t') is None and isinstance((self.plan or {}).get('envelope'), dict): c['env_t'] = _f(self.plan['envelope'].get('target'))      # V0.11 stage 2 (S2C, M9): a decision of today taken before the envelope (an upgrade, or it was off)
        if self.safe('lost_hold', True):
            # V0.11 (S0-10 fix round): a lost core buy that resolved (final: found filled or cancelled, or its hold ended without it): the core looks at
            # its target again, so a move made without it is completed (or a late fill traded back) now, not at the next daily target. One found open
            # again is watched until it is final (a new move beside it could buy twice).
            lc_ = set(self._lost_cids('core')); tr_ = set(c.get('lost_cids') or ())
            dn_ = {x_ for x_ in tr_ - lc_ if (self.st['orders'].get(x_) or {}).get('final', True)}
            if dn_: c['pending'] = True
            kp_ = sorted(lc_ | (tr_ - lc_ - dn_))
            if kp_: c['lost_cids'] = kp_
            else: c.pop('lost_cids', None)
        if not c.get('pending'):
            # 8.0: a gap below the minimum is kept and looked at again every hour (price and value move), instead of waiting a whole day
            if c.get('gap_usd') and abs(c['gap_usd']) > 0 and self.clock() >= c.get('recheck_at', 0) and not self._chase_of('core'): c['pending'] = True
            else: return
        ch = self._chase_of('core')
        if ch:
            rec = self.st['orders'].get(ch.get('cid') or '')
            if rec and not rec.get('final'):
                self._cancel(rec)
                try: w_ = self._core_owes(q, c.get('target'), kept=own_)
                except Exception: w_ = 0.                                # (not known: read as if a sale waited for it)
                if w_ is not None and w_ < float(c['btc']) - 1e-12: self._lk_for_exit(rec)          # V0.11 S2C second fix round: a sale waits for it
                return
            self._chase_end(ch, 'יעד חדש'); del self.st['chases'][ch['id']]
        eq = self.eq_used(q)
        if not eq: return
        if self.st.get('core_mode') == 'experiment':
            et = self._experiment_target(eq)
            if self.mod_off('core'): et = (0., 0.)          # V0.11 stage 2 (S2E): the core in shadow, whoever sets its target
            if et is None: c['pending'] = False; return
            want = et[0] * et[1] / q['mid']
            try: want = self._ls_exp_cap(want, eq, q)            # V0.11 F4 fix round (FB-16): 'on' and breached: never above V7ns (never raised)
            except Exception: pass
        else:
            t_ = c['target']
            try: cap_ = self._ls_core_cap(t_)               # V0.11 F4 (FB-16): 'on' and breached: a core above V7ns comes down to it (never up)
            except Exception: cap_ = None
            if cap_ is not None: t_ = cap_
            want = t_ * (self._scale_kept() if own_ else self.core_scale()) * self.dial() * eq / q['mid']
        if own_ and want > c['btc'] - 1e-12: return                     # nothing to sell: it goes on owing the sizing until the plan has a target
        delta = want - c['btc']; lim = self.venue.limits(); lnet_ = None
        def sz_(ans, qty=0.): self._core_sized(q, want, ans, qty)          # V0.11 stage 2 (S2A, M10): the target this sizing gave and its answer (a record)
        if delta > 1e-12 and self.safe('lost_hold', True) and (lh_ := self._lost_held('core')) > 1e-12:
            # V0.11 (S0-10, safety.lost_hold): a core buy not found on the exchange may still fill; a new move buys only what is left beyond it,
            # and waits (pending stays on) while that is under the minimum. A sale is never held.
            if (delta - lh_) * q['mid'] < lim.min_usd(q['mid']):
                if c.get('lost_note') != round(lh_, 8): c['lost_note'] = round(lh_, 8); self._event('skip', f'ליבה: קנייה קודמת ({lh_:.8f} BTC) לא נמצאה בבורסה; הקנייה הבאה ממתינה שתתברר', code='lost_wait', ctx=dict(sleeve='core', side='buy', want_usd=delta * q['mid']))
                c['pending'] = True; sz_('wait'); return
            delta -= lh_; lnet_ = self._lost_cids('core')          # fix round: the new chase is made without them (its own wait does not take them off again)
        if delta > 0 and self.blocked(entry=True, sleeve='core') and self.safe('keep_pending_on_pause', True):
            # 9.9.2: the buy waits (pending stays on) and runs when the block ends; 9.9.1 dropped it until the next daily target and blamed the floor
            why = self._entry_why('core')
            if c.get('blocked_why') != why: c['blocked_why'] = why; self._event('skip', f'ליבה: הקנייה ממתינה ({why}); תבוצע כשהחסימה תוסר', code=self._entry_code('core'), ctx=dict(sleeve='core', side='buy', want_usd=delta * q['mid']))
            sz_('wait'); return
        c['pending'] = False; c.pop('blocked_why', None); c.pop('owner_down', None)
        if delta > 0 and self.blocked(entry=True, sleeve='core'): self._event('skip', f"ליבה: קנייה נדחתה ({self._entry_why('core')})", code=self._entry_code('core'), ctx=dict(sleeve='core', side='buy', want_usd=delta * q['mid'])); sz_('blocked'); return
        mn = lim.min_usd(q['mid']) * (float(self.safe('min_buffer', 1.1)) if self.safe('core_v006', True) else 1.)      # V0.06: a learned minimum can sit just under the real one
        mo_ = self._mod_min('core', q) if delta < 0 and self.mod_off('core') else None          # V0.11 stage 2 (S2E fix round): in shadow it sells all it holds: no band of V7, no rounding rule, only the exchange's own minimum
        if mo_: mn = 0. if mo_[2] else max(mo_[1], mo_[0] * 1.001)
        gap = delta * q['mid']; c.update(gap_usd=round(gap, 2), gap_t=self.clock())
        # V0.10: a sell that frees dollars a waiting harvest request still lacks is not held back by the band or the minimum's rounding rules
        short_ = self.hv_reserve_short() if (delta < 0 and gap < -.01 and self.safe('hv_reserve_band', True)) else 0.
        if self.safe('core_v006', True):
            self._cliff_check(eq)
            band = max(float(self.safe('core_band', .02)) * eq, float(self.safe('core_band_min_usd', 10.)))
            if abs(gap) < .01 and self.safe('core_retry', True): c.update(gap_usd=0., gap_why=None, recheck_at=0); sz_('on_target'); return      # on target (also 0%): nothing to say
            if abs(gap) < band and short_ <= .01 and not mo_:
                # V0.06: the frozen V7 does not trade a change under 2% of the account or under $10 (reverse_bot_v7.py); the live core rebalanced
                # every daily drift, at the exchange minimum, and so traded more than the V7 it follows
                c.update(gap_why=f'ליבה: הפער ({abs(gap):.2f}$) קטן מהרצועה של V7 ({band:.2f}$): לא סוחרים, כמו V7', recheck_at=self.clock() + 3600); sz_('band'); return
        if delta < 0 and c['btc'] * q['mid'] < mn:
            c.update(gap_usd=0., gap_why=f'ליבה: יש פחות מ-{mn:.0f}$ ביטקוין בליבה, אין מה למכור' if not mo_ else f'ליבה בצל: {mo_[0]:.2f}$ שאי אפשר למכור, מתחת למינימום של הבורסה ({mo_[1]:.2f}$)'); sz_('nothing_to_sell'); return
        if abs(gap) >= mn:
            qty = abs(delta) if delta > 0 else min(-delta, c['btc'])
            if delta < 0 and self.safe('core_v006', True) and 0 < (c['btc'] - qty) * q['mid'] < 1.5 * mn:
                qty = c['btc']        # V0.06: a sell that would leave less than 1.5 x the minimum sells it all (the rest could never be sold)
        elif abs(gap) >= .5 * mn or short_ > .01:
            # 8.0: from half the minimum, one minimum-size order brings the core closer to the target than doing nothing (|gap - min| < |gap|)
            ls_ = c.get('last_trade') or {}
            if short_ <= .01 and self.safe('no_min_flip', True) and ls_.get('side') and ls_['side'] != ('buy' if delta > 0 else 'sell') and self.clock() - float(ls_.get('t') or 0) < 3 * 86400:
                # 9.9.10: a gap under the minimum is not rounded up to an order that undoes the core's last trade of the last 3 days
                # (real account, 14.11-2.12: 10 of 19 core fills were minimum-size, 11 of 18 reversed the one before within 36 hours)
                why = f'ליבה: פער של {abs(gap):.2f}$ קטן מהמינימום ({mn:.0f}$), והפקודה האחרונה של הליבה הייתה בכיוון ההפוך: לא מעגלים לפקודה שמבטלת אותה (נבדק כל שעה)'
                if c.get('gap_why') != why: self._event('skip', why, code='core_min_flip', ctx=dict(sleeve='core', side='buy' if delta > 0 else 'sell', want_usd=abs(gap)))
                c.update(gap_why=why, recheck_at=self.clock() + 3600); sz_('no_flip'); return
            qty = lim.qty(mn * 1.02 / q['mid']) if delta > 0 else min(lim.qty(mn * 1.02 / q['mid']), c['btc'])
            self._event('core', f'ליבה: פער של {abs(gap):.2f}$ עוגל לפקודה בגודל המינימום ({mn:.0f}$)')
        else:
            if abs(gap) < .01 and self.safe('core_retry', True): c.update(gap_usd=0., gap_why=None, recheck_at=0); sz_('on_target'); return      # 9.9.8: on target (also 0%): nothing to say, nothing to recheck
            why = f'ליבה: פער של {abs(gap):.2f}$ מהיעד נצבר; יבוצע כשיגיע ל-{.5 * mn:.0f}$ ומעלה (נבדק כל שעה)'
            if c.get('gap_why') != why and (c.get('gap_logged') or 0) < self.clock() - 6 * 3600: self._event('skip', why, code='core_gap_small', ctx=dict(sleeve='core', side='buy' if delta > 0 else 'sell', want_usd=abs(gap))); c['gap_logged'] = self.clock()
            c.update(gap_why=why, recheck_at=self.clock() + 3600); sz_('small'); return
        c.update(gap_usd=0., gap_why=None, recheck_at=0); cut_ = False
        if delta > 0:
            # 9.9.3 batch C5: a new core buy is at most what the Risk Authority, the allocator (enforced) and the market state (enforced) allow
            u0 = qty * q['mid']; u1, nt = self._entry_usd('core', u0)
            if u1 < u0 - .01:
                q1 = lim.qty(u1 / q['mid'])
                c.update(gap_usd=round(gap - q1 * q['mid'], 2), gap_why='ליבה: ' + ' · '.join(nt), recheck_at=self.clock() + 3600)
                if c.get('cut_note') != nt: c['cut_note'] = nt; self._event('skip', f'ליבה: הקנייה הוקטנה ל-{q1 * q["mid"]:.2f}$ במקום {u0:.2f}$ (' + ' · '.join(nt) + ')', code='size_cut', ctx=dict(sleeve='core', side='buy', want_usd=u0, got_usd=q1 * q['mid'], parts=self._cut_parts))
                if not lim.ok(q1, q['mid']): sz_('cut_small'); return
                qty = q1; cut_ = True
        self._scen('core', delta_btc=qty if delta > 0 else -qty, target_pct=float(c.get('target') or 0.) * 100, target_btc=want)
        k_ = self._new_chase('core', 'buy' if delta > 0 else 'sell', qty); sz_(('buy_cut' if cut_ else 'buy') if delta > 0 else 'sell', qty)
        if lnet_ and delta > 0: self.st['chases'][k_]['lost_net'] = lnet_
        if self._en('gate') != 'off': self.st['chases'][k_].update(dec=c.get('day'), want=round(float(want), 8))      # V0.11 S2A (M2): the decision it serves (D8.1's id) and its target

    @staticmethod
    def _standin(tw, by_=None):
        """is this plan's core target a stand-in: the kept target of the on-chain hold (the prep has no fresh on-chain data yet), with nobody else's
        target over it (the AI brain, the champion, the one decision, an experiment)"""
        h_ = tw.get('onchain_hold'); return bool(by_ is None and isinstance(h_, dict) and h_.get('held') and h_.get('target') is not None and not any(tw.get(k_) for k_ in ('ai', 'champion', 'one', 'lead_end')))

    def _late_target(self, q, tw, t, day):
        """V0.11 S2A third fix round (enforce.late_target, 'shadow' by default): the core takes a target once a decision day. When the one it took today was a
        stand-in (_standin) and V7's own value for the same day has come since and is lower, 'on' (only by the owner's click) takes it at once;
        'shadow' records, once a day, what the core would have sold and when. A higher one is never taken early, and a target the champion or
        the one decision changed is not V7's own value: both wait for the next decision day, as before."""
        c = self.st['core']; mode_ = self._en('late_target'); h_ = tw.get('onchain_hold')
        if mode_ == 'off' or c.get('by') is not None or self._standin(tw) or (isinstance(h_, dict) and (h_.get('held') or h_.get('released') or h_.get('error'))) or any(tw.get(k_) for k_ in ('ai', 'champion', 'one', 'lead_end')): return False
        if float(t) >= float(c['target']) - 1e-9:
            if float(t) > float(c['target']) + 1e-9: c.pop('standin', None)          # today's own value came and it is not lower: nothing is late
            return False
        if mode_ == 'on':
            was_ = float(c['target']); c.update(target=float(t), pending=True, late=dict(day=day, was=was_, own=float(t), t=round(self.clock()), taken=True)); c.pop('standin', None)
            self._event('core', f'יעד ליבה ליום {day}: {was_*100:.0f}% היה יעד מוחזק (נתוני on-chain ישנים); הערך של היום הגיע והוא נמוך יותר: {float(t)*100:.0f}%', code='core_target_zero' if float(t) <= 0 else None, ctx=dict(sleeve='core', side='buy')); return True
        L_ = c.get('late') or {}
        if L_.get('day') == day and L_.get('own') == float(t): return False
        w_ = self._core_owes(q, t)
        if w_ is None: return False
        a_, x_ = self._core_answer(q, w_); mid = float(q['mid']); c['late'] = dict(day=day, was=float(c['target']), own=float(t), t=round(self.clock()), ans=a_, qty=round(x_, 8), usd=round(x_ * mid, 2), px=round(mid, 2))
        self._block('late_target_would', f'(צל) ליבה: היעד של {day} היה יעד מוחזק ({float(c["target"])*100:.0f}%, נתוני on-chain ישנים) והערך של היום הגיע: {float(t)*100:.0f}%. ' + (f'הייתה מוכרת עכשיו {x_:.8f} BTC ({x_ * mid:.2f}$); בפועל מחר' if a_ == 'sell' else 'לא הייתה מוכרת עכשיו (הפער קטן מהסף שלה)'),
                    sleeve='core', side='sell', want_usd=round(x_ * mid, 2) if a_ == 'sell' else 0., got_usd=0., key=('late_target_would', str(day), float(t)), extra=dict(c['late']))
        return False

    def _hv_release(self):
        """V0.09 (safety.hv_release): the harvest's free cash goes back to the core of V7 (the tested route) when the harvest cannot take a new
        real buy for a reason that lasts: paused for hv_release_paused_h hours, or its own pre-registered test failing at today's price for
        hv_release_h hours. 13.12 (the real state replayed): about half of the account was held by a harvest that could not buy, and the core of V7
        traded only the other half. The open lots keep their sells; the budget becomes what the lots hold, and giving it back is one click on the page.
        Until V0.08 only the authority did this, after 3 days, and only when it was on."""
        if not self.safe('hv_release', True): return None
        h = self.st.get('harvest') or {}; R = h.get('real') or {}; v2_ = self.safe('hv_release_v2', True); code_ = h.get('no_buy_code')
        # V0.11 (S0-05, live.safety.hv_release_v2): a harvest in shadow (or off) that still has real lots holds real cash too: it counts as paused
        if not R or (h.get('mode') not in ('real', 'paused') and not (v2_ and R.get('lots'))): h.pop('blocked_since', None); return None
        if v2_:
            # the reason's gate code (stored by _harvest), not the letters 'R3' in one Hebrew message: the loss cap, no cash for a lot, a halt
            # that lasts, the exchange's minimum never released (13.12 and after); the account's mode must be live for the code to be fresh
            paused = h.get('mode') != 'real'; failing = not paused and self.st.get('mode') == 'live' and self._hv_lasting(code_)
        else: paused = h.get('mode') == 'paused'; failing = 'R3' in str(h.get('no_buy') or '') and h.get('mode') == 'real'
        if not (paused or failing): h.pop('blocked_since', None); h.pop('blocked_kind', None); return None
        kind = 'paused' if paused else ('test' if not v2_ or code_ == 'hv_test_fail' else 'other')
        if h.get('blocked_kind') != kind: h['blocked_since'] = self.clock(); h['blocked_kind'] = kind
        wait_h = float(self.safe('hv_release_paused_h', 1.) if paused else self.safe('hv_release_h', 24.))
        free = self.hv_reserved(booked=True)          # B4 fix round: the cash the ladder holds now (a partly filled sell's dollars come with its lot)
        if self.clock() - float(h['blocked_since']) < wait_h * 3600 or free < .5: return None
        bi = float(R.get('budget_in') or h.get('budget') or 0.); new_b = round(max(bi - free, 0.), 2)
        if v2_:
            r = self.hv_release_cash(free, save=False)          # the cash itself moves (once); the budget never under what the open lots cost
            if r.get('ok'): new_b = float(r.get('budget') or 0.); free = float(r.get('usd') or free)
        elif self._hv_keep(): return None          # V0.11 stage 2 (S2E): held until the owner's release (with v2 the same: hv_release_cash refuses)
        else: r = self.set_harvest(budget=new_b, by='bot')
        if r.get('ok'):
            if self.safe('fit_min', True): self._dormant_clear('harvest')      # B3 fix round: released (hv_release_v2 off too): no dormant record left behind
            why = 'הוא מושהה' if paused else 'המבחן שלו (R3) לא עובר במחיר של היום'
            if v2_ and paused and h.get('mode') != 'paused': why = 'הוא לא בכסף אמיתי ויש לו מנות פתוחות'
            elif v2_ and kind == 'other': why = 'הוא לא יכול לקנות: ' + str(h.get('no_buy') or code_)[:120]
            self._hv_ev('release', f'קציר טווח: {free:.2f}$ שלא שימשו לקניות ({why}, {wait_h:g} שעות ומעלה) הוחזרו לליבה של V7. המנות הפתוחות נשארות עם פקודת המכירה; '
                                   f'התקציב עכשיו {new_b:.2f}$. להחזיר תקציב: בדף הזה.', push=True)
            h['blocked_since'] = self.clock(); h['released'] = dict(t=self.clock(), usd=round(free, 2), why=kind)
        return r

    def _outside_v7(self, mid):
        """V0.11 (S0-12): money in the account that V7 (the core and the range buy) does not trade: the harvest's (its cash and lots, or the
        dollars set aside for a waiting request), the manual lot, the short swing's and the lab's lots"""
        lots_ = float(self.st['manual'].get('lot', 0.) or 0.) + float(self.st['swing'].get('lot', 0.) or 0.) + float(self.st['lab'].get('lot', 0.) or 0.)
        return self.hv_value(mid) >= .01 or self.hv_reserve() >= .01 or lots_ * float(mid or 0.) >= .01

    def perf_base(self):
        """V0.11 S2F fix round (issue 1): the one base of every own number that starts again with a new starting point (date, days, return, holding, drawdown, gap):
        (its time, True when it is a point after the account's real start). perf_from counts only when it is later than started_at: a fresh live start is newer"""
        t0 = _num(self.st.get('started_at')) or 0.; p = _num(self.st.get('perf_from')) or 0.
        return (max(t0, p) or None), p > t0

    def gap_view(self):
        """V0.11 S2F second fix round (S2F-r4): the gap from the paper twin as a page may show it: (the time both sides are measured from, the gap). After a new starting
        point that time is st['div_from'], and only when it belongs to the present point (its t): until then (None, None), never the gap of an older point. With
        live.safety.div_perf_base off the gap is the one of before, and it has no common base after a new point: (None, gap)"""
        at, new = self.perf_base(); v = self.st.get('divergence_pct'); D = self.st.get('div_from')
        if not new: return at, v
        if not self.safe('div_perf_base', True): return None, v
        return (_num(D.get('since')), v) if isinstance(D, dict) and D.get('t') == at and (_num(D.get('twin')) or 0.) > 0 and _num(D.get('since')) is not None else (None, None)

    def bases(self):
        """V0.11 S2F second fix round (S2F-r5): from which date each number of the live page's comparison counts: the account (its last starting point), the twin (the first
        day of the engine's replay: the account's real start, whatever the point) and the gap, in words (goalcards.gap_words, as on the risk page)"""
        import goalcards as GC
        t0 = _num(self.st.get('started_at'))
        if not t0: return dict(account=None, twin=None, gap=None, gap_he=None)          # (the account is off: nothing is compared)
        at, new = self.perf_base(); tw = (self.plan or {}).get('twin') or {}; ts = str(tw.get('start') or '')[:10] or None; since, v = self.gap_view(); acct = _utc_day(at)
        if new and not self.safe('div_perf_base', True): he = f'החשבון נספר מ-{acct}, והתאום מ-{ts or _utc_day(t0)}: שתי תקופות שונות (המתג div_perf_base כבוי)'
        elif at is None or v is None and (not new or self.mod_off('core') or self.mod_off('bid')): he = None          # (no gap, for another reason: V7 is not in real money, or no plan yet)
        else: he = GC.gap_words(_utc_day(since), new)
        return dict(account=acct, twin=ts, gap=_utc_day(since) if v is not None else None, gap_he=he)

    GAP_KEYS = ('divergence_pct', 'divergence_core', 'div_raw', 'div_raw_t', 'div_raw_pa')          # the gap's own numbers in the books

    def _div_base(self, r, tr, basis):
        """V0.11 S2F fix round (live.safety.div_perf_base): what the paper twin's growth is divided by, so that the gap covers one period on both sides. The engine
        replays the twin from the account's real start; the account's growth starts again at a new starting point. st['div_from'] keeps the twin's growth
        of the first step with a plan that arrived after the point (the gap is 0 there) and the time of that step, which is the gap's own base. 1.0 while
        there is no newer point, or with the switch off (as before). None until that plan is here."""
        at, new = self.perf_base(); D = self.st.get('div_from')
        if not new or not self.safe('div_perf_base', True): self.st.pop('div_from', None); return 1.
        if isinstance(D, dict) and D.get('t') == at and (_num(D.get('twin')) or 0.) > 0: return float(D['twin'])
        if self.plan_at is None or float(self.plan_at) < at or self.clock() - float(self.plan_at) > DIV_RAW_MAX_S or not r or r <= 0 or tr <= 0: return None
        self.st['div_from'] = dict(t=at, twin=round(tr / r, 10), since=round(self.clock()))
        for k_ in ('div_offset', 'div_raw', 'div_raw_t', 'div_raw_pa', 'div_basis'): self.st.pop(k_, None)          # (an offset of the old period says nothing of this one)
        if basis: self.st['div_basis'] = basis
        return float(self.st['div_from']['twin'])

    def _core_ratio(self, q, b, r):
        """V0.11 (S0-12, live.safety.div_core_only): the growth of V7's own part of the account (the core and the range buy), from its positions,
        for the gap from the paper twin. On each fresh balance read (_bal_key) the interval's result is chained in: the BTC it held times the
        price change, plus each of its fills (sign x BTC x (price now - fill price) - fee), over the equity it planned on (eq_used). Deposits,
        withdrawals and harvest budget moves change that equity, never the result, so the harvest's profit and its idle cash are not an
        'execution gap'. V0.10 compared the whole account (perf_ratio) with V7 on all of it: a harvest +5$ on 100$ fired the alert '+5.0
        points from the paper twin'. The index runs from the first read; it is used once money outside V7 is seen (from then on, also after
        that money is gone, so switching back never brings the harvest's result in: the checker's case), starting at the whole account's ratio
        of that moment (no jump). None while it is not used (the gap is then the whole account's, exactly as V0.10)."""
        I = self.st.get('core_idx')
        if not isinstance(I, dict): I = self.st['core_idx'] = dict(fills=[])
        mid = float(q['mid']); key = self._bal_key()
        pnl = float(I.get('btc') or 0.) * (mid - float(I.get('px') or mid)) + sum(float(f_[0]) * (mid - float(f_[1])) - float(f_[2]) for f_ in I.get('fills') or [])
        eq0 = float(I.get('eq') or 0.); g_ = pnl / eq0 if (I.get('px') and eq0 >= 1.) else 0.
        if I.get('n') == key:                                     # no new balance read: the interval goes on (its result so far, not chained)
            return float(I['v']) * (1 + g_) if I.get('on') else None
        if I.get('on'): I['v'] = round(float(I.get('v') or 1.) * (1 + g_), 10)
        elif r is not None and self._outside_v7(mid): I.update(on=True, v=float(r), since=self.clock())
        I.update(n=key, px=mid, btc=float(self.st['core']['btc']) + float(self.st['bid'].get('lot', 0.) or 0.), eq=round(float(self.eq_used(q, b) or 0.), 6), fills=[], t=self.clock())
        return float(I['v']) if I.get('on') else None

    # ---------- V0.11 stage 1, batch F4 (FB-16): the account-level loss stop for the real-money sleeves and the deviations from V7ns
    def _ls_mode(self):
        m = str(self.safe('loss_stop', 'shadow') or 'off').lower()
        return m if m in ('off', 'shadow', 'on') else 'shadow'

    def _ls_lim(self, key):
        """F4 fix round (FB-16): loss_stop_pct or loss_stop_min_usd as the stop uses it: the set value within LS_LIMITS, the default when it is not a number"""
        lo_, hi_ = LS_LIMITS[key]
        try: x_ = float(self.safe(key, V006_SAFE[key][0]))
        except (TypeError, ValueError): x_ = float(V006_SAFE[key][0])
        return min(max(x_ if x_ == x_ else float(V006_SAFE[key][0]), lo_), hi_)

    def _ls_on_breached(self):
        """the loss stop enforces now: 'on' (the owner's click), breached, real money"""
        try: return self._ls_mode() == 'on' and bool((self.st.get('loss_stop') or {}).get('breached')) and self.st.get('mode') == 'live'
        except Exception: return False

    def _ls_cancel_buys(self):
        """V0.11 F4 fix round (FB-16): 'on' and breached: the sleeves fall back to V7ns, as if they were in shadow for new risk: their resting buys
        are cancelled (a swing entry resting up to 24 hours, a lab chase's order) and their buy chases end; the harvest cancels its own (no_buy).
        Sells, exits and the lots' take-profits stay. Returns how many orders were cancelled."""
        n = 0; usd = 0.
        def left_usd(r): return max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) * float(r.get('price') or 0.)
        for k, ch in list(self.st['chases'].items()):
            if ch.get('side') == 'buy' and ch.get('sleeve') in LS_SLEEVES:
                rec = self.st['orders'].get(ch.get('cid') or '')
                if rec and not rec.get('final'): usd += left_usd(rec); self._cancel(rec, why='עצירת הפסד בחשבון'); n += 1
                self._chase_end(ch, 'עצירת הפסד בחשבון'); del self.st['chases'][k]
        for rec in list(self.st['orders'].values()):
            if rec.get('side') == 'buy' and rec.get('sleeve') in ('swing', 'lab') and not rec.get('final') and not rec.get('external') and not rec.get('cancel_req'):
                usd += left_usd(rec); self._cancel(rec, why='עצירת הפסד בחשבון'); n += 1
        if n: self._block('loss_stop', f'עצירת הפסד בחשבון: {n} פקודות קנייה של השרוולים בוטלו', sleeve='*', side='buy', want_usd=usd)
        return n

    def _ls_positions(self, q, b):
        """the sleeves' BTC (LS_SLEEVES) and the core's BTC away from the plain V7ns target (its target, with the conservative scale and the dial,
        less V7ns's with the dial; 0 when either is unknown or the core runs an experiment), at this mid"""
        sl = dict(swing=float(self.st['swing'].get('lot', 0.) or 0.), lab=float(self.st['lab'].get('lot', 0.) or 0.), harvest=float(self.hv_btc() + self.hv_pending_btc()))
        tw = (self.plan or {}).get('twin') or {}; v7 = tw.get('v7_target'); ct = (self.st.get('core') or {}).get('target'); dev = 0.
        if v7 is not None and self.st.get('core_mode', 'v7') == 'experiment':
            # F4 fix round (FB-16): an experiment runs the core away from V7ns with real money: its BTC (the experiment's target on its budget,
            # read without changing the experiment's state) against V7ns's on the account counts too, and 'on' caps it (_ls_exp_cap)
            eq = float(self.eq_used(q, b) or 0.); dl = float(self.dial() or 1.); xb = self._ls_exp_btc(eq, q)
            if xb is not None: dev = xb - float(v7) * dl * eq / float(q['mid'])
        elif v7 is not None and ct is not None and self.st.get('core_mode', 'v7') != 'experiment':
            eq = float(self.eq_used(q, b) or 0.); dl = float(self.dial() or 1.); sc = float(self.core_scale() or 1.)
            cap = self._ls_core_cap(ct)                    # 'on' and breached: the core follows V7ns from then (its deviation is what is left)
            dev = ((float(cap) if cap is not None else float(ct)) * sc - float(v7)) * dl * eq / float(q['mid'])
        if self.mod_off('core'): dev = 0.          # V0.11 stage 2 (S2E): out of real money by the owner's click: not a deviation some route made
        return sl, dev

    def _loss_stop_step(self, q, b):
        """V0.11 F4 (FB-16, safety.loss_stop): on each fresh balance read (_bal_key), the interval's result of what the plain V7ns account would
        not have had: the sleeves' BTC (swing, harvest, lab) and the core's BTC above or below the V7ns target, times the price change, plus each
        sleeve fill (sign x BTC x (mid now - fill price) - fee), chained into cum (USD, since the stop's start or the owner's reset), with its
        best point (peak). Breached when peak - cum reaches the limit (max(loss_stop_min_usd, loss_stop_pct % of the equity the core plans on)).
        A breach stays until the owner resets it (no automatic restart). shadow: one would-stop record (event, block ledger code loss_stop_would,
        with the cost against V7ns) and nothing changes; 'on': see _loss_stop_gate and _core. Real money only (mode live)."""
        mode = self._ls_mode()
        if mode == 'off' or self.st.get('mode') != 'live' or not q or not b: return None
        L = self.st.get('loss_stop')
        if not isinstance(L, dict): L = self.st['loss_stop'] = dict(cum=0., peak=0., fills=[], since=self.clock())
        mid = float(q['mid']); key = self._bal_key()
        if L.get('n') == key: return L
        if L.get('px'):
            px0 = float(L['px']); pnl = sum(float(v or 0.) for v in (L.get('sl') or {}).values()) * (mid - px0) + float(L.get('dev') or 0.) * (mid - px0)
            pnl += sum(float(f_[0]) * (mid - float(f_[1])) - float(f_[2]) for f_ in L.get('fills') or [])
            L['cum'] = round(float(L.get('cum') or 0.) + pnl, 6); L['peak'] = round(max(float(L.get('peak') or 0.), L['cum']), 6)
        sl, dev = self._ls_positions(q, b); eq = float(self.eq_used(q, b) or self.equity(q, b) or 0.)
        lim = max(self._ls_lim('loss_stop_min_usd'), self._ls_lim('loss_stop_pct') / 100. * eq)       # F4 fix round: within LS_LIMITS (a hand-edited file)
        dd = round(float(L.get('peak') or 0.) - float(L.get('cum') or 0.), 6)
        L.update(n=key, px=mid, sl={k: round(v, 10) for k, v in sl.items()}, dev=round(dev, 10), fills=[], t=self.clock(), dd=dd, limit=round(lim, 4), eq=round(eq, 2), mode=mode)
        h = L.setdefault('hist', [])
        if not h or self.clock() - float(h[-1][0]) >= 3600: h.append([round(self.clock()), round(L['cum'], 4), dd]); del h[:-200]
        if not L.get('breached') and lim > 0 and dd >= lim:
            L['breached'] = dict(t=self.clock(), ts=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), dd=dd, limit=round(lim, 2), cum=L['cum'], mode=mode)
            act_ = [s for s in LS_SLEEVES if self._ls_active(s)]; cx_ = dev * mid
            tx_ = (f"עצירת הפסד בחשבון: השרוולים בכסף אמיתי והסטיות מ-V7ns ירדו {dd:.2f}$ מהשיא שלהם (הגבול {lim:.2f}$; מאז ההתחלה {L['cum']:+.2f}$ מול V7ns). "
                   + ('בצל: לא השתנה דבר. היה עוצר: ' if mode == 'shadow' else 'השרוולים לא נכנסים לפוזיציות חדשות, והליבה חוזרת ליעד של V7ns אם היא מעליו: ')
                   + (', '.join(SLEEVE_HE.get(s, s) for s in act_) or 'אין שרוול פעיל') + (f'; הליבה {cx_:+.2f}$ מול V7ns' if abs(cx_) >= .01 else '')
                   + '. יציאות ממשיכות תמיד. איפוס: בדף הבקרה.')
            # F4 fix round (FB-16/FB-20): the breach is a note in the block ledger (loss_stop_breach: not a blocked buy of the drop's dollars);
            # the would-deny lines of the sleeves (loss_stop_would) and the denials (loss_stop) are written where an entry asks
            self._event('warn' if mode == 'shadow' else 'halt', tx_, push=True, code='loss_stop_breach', crit='loss' if mode == 'on' else None,
                        ctx=dict(sleeve='*', side='*', extra=dict(ls_mode=mode, dd=round(dd, 2), limit=round(lim, 2), cum=round(float(L['cum']), 2))))
            if mode == 'on': self.st['core']['pending'] = True
        if mode == 'on' and L.get('breached'): self._ls_cancel_buys()
        return L

    def _ls_active(self, s):
        """a sleeve that can trade real money now (for the would-stop text)"""
        if s == 'harvest': return (self.st.get('harvest') or {}).get('mode') == 'real'
        if s == 'swing': return bool(self.swing_state().get('real')) if hasattr(self, 'swing_state') else False
        if s == 'lab': return bool(self.cfg.get('lab_rules'))
        return False

    def _loss_stop_gate(self, sleeve, quiet=False):
        """V0.11 F4 (FB-16): the loss stop's answer for a new entry of `sleeve`: ('loss_stop', why) when it is 'on' and breached and the sleeve is
        one of LS_SLEEVES; None otherwise. In shadow a breached stop writes the would-deny line (code loss_stop_would, at most one per sleeve in 5
        minutes, as every gate line) and allows. Never for the core, the range buy, a sale or an exit (only new entries ask here)."""
        if sleeve not in LS_SLEEVES: return None
        mode = self._ls_mode(); L = self.st.get('loss_stop') or {}
        if mode == 'off' or not L.get('breached') or self.st.get('mode') != 'live': return None
        why = f"עצירת הפסד בחשבון: ירידה של {float(L['breached'].get('dd') or 0):.2f}$ מול V7ns (הגבול {float(L['breached'].get('limit') or 0):.2f}$)"
        if mode == 'shadow' and quiet: return None                     # H61 fix round: asked by the paper twin (no record)
        if mode == 'shadow': self._block('loss_stop_would', '(צל) ' + why, sleeve=sleeve, side='buy'); return None
        return ('loss_stop', why)

    def _ls_gate_safe(self, sleeve, quiet=False):
        """_loss_stop_gate that never raises: an error is no answer in shadow (nothing changes) and a denial when the stop is 'on' (fail closed:
        a broken safety input never adds risk; exits never ask here)"""
        try: return self._loss_stop_gate(sleeve, quiet=quiet)
        except Exception:
            try: return ('loss_stop', 'עצירת הפסד בחשבון: הבדיקה נכשלה') if self._ls_mode() == 'on' and sleeve in LS_SLEEVES and self.st.get('mode') == 'live' else None
            except Exception: return None

    def _ls_core_cap(self, t):
        """V0.11 F4 (FB-16): with the loss stop 'on' and breached, the core's target (as a fraction, after the conservative scale) is at most
        the plain V7ns target; a core below it stays below (never raised by the stop). None in every other case (the target as it is)."""
        if self._ls_mode() != 'on' or not (self.st.get('loss_stop') or {}).get('breached') or self.st.get('mode') != 'live': return None
        v7 = ((self.plan or {}).get('twin') or {}).get('v7_target')
        if v7 is None or t is None: return None
        sc = float(self.core_scale() or 1.)
        return float(v7) / sc if float(t) * sc > float(v7) + 1e-12 and sc > 0 else None

    def _ls_exp_btc(self, eq, q):
        """the experiment's BTC as _core sizes it (its target on min(equity, budget)), read only; None when it waits for a plan"""
        ex = self.st.get('experiment') or {}; pe = (self.plan or {}).get('experiment') or {}; src, t, _ = self._exp_src()
        if src == 'end': return 0.
        if t is None or (src == 'experiment' and pe.get('id') != ex.get('id')): return None
        use = min(float(eq), float(ex.get('budget_usd') or 0.) or float(eq))
        return float(min(1., max(0., t))) * (self.dial() if src == 'v7ns' else 1.) * use / float(q['mid'])

    def _ls_exp_cap(self, want, eq, q):
        """F4 fix round (FB-16): 'on' and breached: an experiment's BTC above the V7ns target comes down to it (never raised); else want as it is"""
        if not self._ls_on_breached(): return want
        v7 = ((self.plan or {}).get('twin') or {}).get('v7_target')
        if v7 is None: return want
        cap = float(v7) * float(self.dial() or 1.) * float(eq) / float(q['mid'])
        return cap if want > cap + 1e-12 else want

    def loss_stop_view(self):
        L = dict(self.st.get('loss_stop') or {}); L.pop('fills', None); L['mode'] = self._ls_mode(); L['sleeves'] = list(LS_SLEEVES)
        L['pct'] = self.safe('loss_stop_pct', 3.); L['min_usd'] = self.safe('loss_stop_min_usd', 1.); L['hist'] = (L.get('hist') or [])[-60:]
        return L

    def set_loss_stop(self, mode, confirm=None, reason=''):
        """V0.11 F4 (FB-16): the owner's choice for the account loss stop: 'shadow' (the default: records only), 'on' (enforces; only with the
        click's approval, consent kind 'loss_stop') or 'off' (stage 0; with a reason). Leaving 'on' raises risk again, so it needs the click too."""
        m = str(mode or '').lower()
        if m not in ('off', 'shadow', 'on'): return dict(ok=False, error="ערך לא מוכר (off, shadow או on)")
        if m == 'on' and not _consent('loss_stop', confirm): return dict(ok=False, error=_consent_err('loss_stop'), need_confirm=True)
        if self._ls_mode() == 'on' and m != 'on' and not _consent('loss_stop', confirm):
            return dict(ok=False, error=_consent_err('loss_stop'), need_confirm=True)      # leaving 'on' lets the sleeves in again: the owner's click too
        if self._ls_mode() == 'on' and m != 'on' and len(str(reason or '').strip()) < 4:
            return dict(ok=False, error='יציאה מאכיפת עצירת ההפסד דורשת סיבה (לפחות כמה מילים)', need_reason=True)      # F4 fix round: section 0.2
        r = self.set_safety('loss_stop', m, reason, _ls=True)
        if r.get('ok') and m == 'on' and (self.st.get('loss_stop') or {}).get('breached'): self.st['core']['pending'] = True
        return r

    def loss_stop_reset(self, confirm=None):
        """the owner's reset: the measure starts again from now (cum and peak 0) and a breach ends; in 'on' the sleeves may enter again"""
        if self._ls_mode() == 'on' and (self.st.get('loss_stop') or {}).get('breached') and not _consent('loss_stop', confirm):
            return dict(ok=False, error=_consent_err('loss_stop'), need_confirm=True)      # the sleeves enter again: the owner's click
        with self.lock:
            L = self.st.get('loss_stop') or {}; was = L.get('breached')
            self.st['loss_stop'] = dict(cum=0., peak=0., fills=[], since=self.clock(), resets=int(L.get('resets') or 0) + 1, last_breach=was)
            self._event('safety', 'עצירת ההפסד בחשבון אופסה (בלחיצה): המדידה מול V7ns מתחילה מעכשיו' + (' והשרוולים רשאים להיכנס שוב' if was and self._ls_mode() == 'on' else ''), push=bool(was)); self.save()
        return dict(ok=True, was_breached=bool(was))

    def _hv_lasting(self, code):
        """V0.11 (S0-05): a gate code of the real harvest's last step that does not pass by itself, so the cash it holds is released to the
        core after hv_release_h hours: not a transient one (a refusal's 10 minutes, the daily cap, an unconfirmed order sync, a lost order, a
        pause), not a full ladder (it is working: the cash waits for the next lot), and a closed D gate or missing volatility only with
        live.safety.hv_release_gate (off: normal days of a working ladder)."""
        if not code or code in HV_TRANSIENT or str(code).startswith('pause_') or code == 'hv_all_lots': return False
        if code in ('hv_gate_closed', 'hv_no_vol') and not self.safe('hv_release_gate', False): return False
        return True

    def _nbc_on(self):
        """V0.11: the harvest stores the gate code of why it does not buy (no_buy_code) for S0-08 (fit_min) and for the release (S0-05)"""
        return bool(self.safe('fit_min', True) or self.safe('hv_release_v2', True))

    def hv_release_cash(self, free=None, save=True, approved=False, by='bot', rel=None):
        """V0.11 (S0-05, live.safety.hv_release_v2): the real harvest's free cash (hv_reserved: not on a resting buy, not spent by a partly
        filled one; at most `free`) moves to the core of V7: the ladder's cash goes down by exactly that and its budget by as much, but not
        under what its open lots cost (so its loss cap, budget x (1 - max loss), still means something for them) and never up. The core is
        sized again. V0.10 moved it through set_harvest(budget=max(budget - free, 0)): a ladder in profit kept its profit behind, and every
        later release 'returned' it again and set core.pending again (an open core chase cancelled and sent again every hour). The release
        after hv_release_h hours and the authority's demotion both use it.
        V0.11 stage 2 (S2E): it is the one door out of the harvest's money, so the hold is here: refused while the owner has the harvest in shadow, or with
        enforce.hv_move_cash 'on', unless approved (hv_move_release, the owner's request that waited its 24 hours); 'shadow' records what it would have held."""
        with self.lock:
            h = self.st.get('harvest') or {}; R = h.get('real')
            if not R: return dict(ok=False, error='אין קציר בכסף אמיתי')
            fr_ = self.hv_reserved(booked=True); free = fr_ if free is None else min(max(float(free), 0.), fr_)
            if free < .01: return dict(ok=False, error='אין מזומן פנוי בקציר')
            if not approved and self._hv_keep():
                self._block('hv_cash_held', f'קציר טווח: {free:.2f}$ נשארים שמורים בצד ולא עוברים לליבה עד שתאשר שחרור', sleeve='harvest', side='*', want_usd=free, got_usd=0.); return dict(ok=False, code='hv_cash_held', error=HV_HELD)
            if not approved and self._en('hv_move_cash') == 'shadow':
                self._hv_would(free, 'release')
            bi = float(R.get('budget_in') or h.get('budget') or 0.); cost_ = sum(float(l.get('amt') or 0.) for l in R.get('lots') or [])
            bn_ = round(max(bi - free, min(cost_, bi), 0.), 2); po0_ = free - (bi - bn_)
            if not approved: rel = copy.deepcopy(h.get('rel'))
            self._mod_line('harvest', by=by, budget=bn_, budget_set=bn_, cash=round(float(R.get('cash') or 0.) - free, 8), paid=round(float(R.get('paid_out') or 0.) + (po0_ if abs(po0_) >= 1e-9 else 0.), 8), rel=rel)          # S2E second fix round: the journal first (rel: what is left of the owner's approved release)
            R['cash'] = float(R.get('cash') or 0.) - free
            R['budget_in'] = bn_; h['budget'] = R['budget_in']
            # B4 fix round: what left the cash beyond the budget's cut (the ladder's realized profit, when the budget stays at what its open lots
            # cost, and the cent of rounding) is paid out to the core, a flow like the cut: the books (hv_view's result, the envelope's day loss and
            # drawdown, the loop's ladder) read budget_in less paid_out, so a release changes the value and the budget by the same amount and
            # books no loss. Without it the release of a ladder in profit showed that profit as a loss (and could breach the envelope)
            po_ = free - (bi - R['budget_in'])
            if abs(po_) >= 1e-9: R['paid_out'] = round(float(R.get('paid_out') or 0.) + po_, 6)
            self.st['core']['pending'] = True
            if self.safe('fit_min', True): self._dormant_clear('harvest')      # B3 fix round: its cash went to the core; nothing waits under the minimum
            if save:
                self.save()
                try: self._publish(self.last_quote)
                except Exception: pass
            return dict(ok=True, usd=round(free, 2), budget=R['budget_in'])

    def _cliff_check(self, eq):
        """V0.06: below about $52 a 25-point step of V7 is under the exchange minimum and the core cannot follow V7; a message a day under $60"""
        lim_ = float(self.safe('cliff_alert_usd', 60.)); d_ = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        if eq and eq < lim_ and self.st.get('cliff_day') != d_:
            self.st['cliff_day'] = d_
            hr_ = self.hv_reserved()
            if hr_ >= .01 and self.safe('cliff_names_harvest', True):
                # V0.09: the value here is the core's (the account less the harvest's money); 13.12 showed the core's value as the account's value while about half of the account was held by the harvest
                self._event('warn', f'ההון של הליבה {eq:.2f}$, מתחת ל-{lim_:.0f}$: עוד {hr_:.2f}$ שמורים לקציר הטווח. מתחת לכ-52$ צעד של 25% ב-V7 קטן מהמינימום של הבורסה '
                            'והליבה לא יכולה לעקוב אחריו. הקטנת התקציב של הקציר, או הפקדה, מרחיקות מהצוק.', push=True, code='cliff')
                return
            self._event('warn', f'שווי החשבון {eq:.2f}$, מתחת ל-{lim_:.0f}$. מתחת לכ-52$ צעד של 25% ב-V7 קטן מהמינימום של הבורסה והליבה לא יכולה לעקוב אחריו. הפקדה מרחיקה מהצוק.', push=True, code='cliff')

    def _scen(self, kind, **ctx):
        """9.9.6 (safety.scen_shadow): the scenario planner beside the existing rule, in its own thread (scenlive.Live.shadow): its plan, the
        actions it compared and its choice go to data/scen/decisions.jsonl. It never changes, delays or blocks the order of this step."""
        sc = getattr(self, 'scen', None)
        if sc is None or not self.safe('scen_shadow', True): return
        try: sc.shadow(self, kind, ctx)
        except Exception: pass

    def _bid(self, q):
        tb = ((self.plan or {}).get('twin') or {}).get('bid') or {}; b = self.st['bid']; now = self.clock(); lim = self.venue.limits()
        if b['state'] == 'idle':
            w = tb.get('placed'); w0_ = b.get('wait') or {}
            if w0_ and ((w and w != w0_.get('k')) or now > (_ts(w0_.get('k')) or now) + 86400): b['last_window'] = w0_.get('k'); self._wait_missed(b, 'bid'); w0_ = {}      # V0.11 S2C fix round
            if tb.get('state') == 1 and w and w != b.get('last_window'):
                wt_ = b.get('win_try') or {}
                if wt_.get('w') == w and now < float(wt_.get('next') or 0) and self.safe('bid_window_retry', True): return      # V0.11 (S0-08): the next try comes later
                gate_ = not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True)      # 9.9.6: a failed order read waits like a pause
                cap_ = self._cap_why()                                                            # V0.11 S2B third fix round: the owner's cap, its amount not known yet: likewise
                if (self._pauses() or self.st.get('dq_entry') or gate_ or cap_) and not any(h['kind'] in HALT_ENTRY for h in self.st['halts']) and self.safe('bid_window_pause_retry', True):
                    # 9.9.3 (Z13): a short pause (feed, plan, API, price check) at the moment the window opens no longer uses the day's window up
                    # (C7: nor does the clock's entry block)
                    if b.get('pause_note') != w: b['pause_note'] = w; self._event('skip', 'קניית טווח: ממתינה לסוף ההשהיה (' + ' · '.join(list(self._pauses().values()) + ([str(self.st['dq_entry'])] if self.st.get('dq_entry') else []) + (['מצב הפקודות בבורסה לא אושר בצעד הזה'] if gate_ else []) + ([cap_] if cap_ else [])) + ')', code=self._entry_code('bid'), ctx=dict(sleeve='bid', side='buy'))
                    return
                lw0_ = b.get('last_window'); b['last_window'] = w; b.pop('wait', None); say_ = w0_.get('k') != w          # (say_: the notes of the size once, not at every step of a wait)
                if self.blocked(entry=True, sleeve='bid'): self._event('skip', f"קניית טווח: לא הוצבה ({self._entry_why('bid')})", code=self._entry_code('bid'), ctx=dict(sleeve='bid', side='buy')); return
                tw_ = (self.plan or {}).get('twin') or {}; RL = self.cfg.get('rules') or {}
                if RL.get('bid_no_buy_core0') and not self._relaxed('rule_a1_core0'):
                    c0 = tw_.get('v7_target', tw_.get('core_target'))
                    if c0 is not None and float(c0) <= 0:
                        self._event('skip', 'קניית טווח: לא הוצבה, כי יעד הליבה המאושר היום 0% (כלל A1)', code='rule_a1_core0', ctx=dict(sleeve='bid', side='buy')); return
                tv = tw_.get('value'); eq = self.equity(q)
                if not tv or not eq or not tb.get('notional') or not tb.get('level'): self._block('bid_no_level', 'קניית טווח: חלון נפתח בלי רמה או בלי סכום בתוכנית', sleeve='bid', side='buy'); return
                eq = self.eq_used(q) or eq; usd = min(float(tb['notional']) / float(tv) * eq * self.dial(), self.free_usd() * .995); level = lim.px_buy(float(tb['level']))
                cs_ = float(RL.get('bid_cap_share') or 0.)
                if cs_ > 0 and usd > cs_ * eq * self.dial() and not self._relaxed('rule_a2_cap'):
                    if say_: self._event('bid', f'קניית טווח: הסכום הוגבל ל-{cs_*100:.0f}% מהחשבון ({cs_ * eq * self.dial():.2f}$ במקום {usd:.2f}$, כלל A2)', code='rule_a2_cap', ctx=dict(sleeve='bid', side='buy', want_usd=usd, got_usd=cs_ * eq * self.dial()))
                    usd = cs_ * eq * self.dial()
                sc_ = float(RL.get('surprise_bid_scale') if RL.get('surprise_bid_scale') is not None else 1.)
                if sc_ != 1. and self._surprise_active() and not self._relaxed('rule_d1_surprise'):
                    if say_: self._event('bid', f'קניית טווח: הפתעה כלפי מטה ב-24 השעות האחרונות, הסכום ×{sc_:g} (כלל D1)', code='rule_d1_surprise' if sc_ < 1. else None, ctx=dict(sleeve='bid', side='buy', want_usd=usd, got_usd=usd * max(sc_, 0.)))
                    usd = usd * max(sc_, 0.)
                u1_, nt_ = self._entry_usd('bid', usd)
                if u1_ < usd - .01:
                    if say_: self._event('bid', f'קניית טווח: הסכום הוקטן ל-{u1_:.2f}$ במקום {usd:.2f}$ (' + ' · '.join(nt_) + ')', code='size_cut', ctx=dict(sleeve='bid', side='buy', want_usd=usd, got_usd=u1_, parts=self._cut_parts))
                    usd = u1_
                qty = lim.qty(usd / (level * 1.0026))
                if 'risk_max_buy' in (self._cut_parts or ()) and not lim.ok(qty, level) and self.safe('cap_all_sleeves', True):
                    # V0.11 S2B third fix round: the size is under the exchange's minimum because of the owner's cap, not of the account: said so, not 'dormant'
                    self._block('cap_room', f"קניית טווח: אין מקום לקנייה מתחת לתקרת החשיפה ({' · '.join(nt_)}; המינימום {lim.min_usd(level):.2f}$)", sleeve='bid', side='buy', want_usd=float(tb['notional']) / float(tv) * eq * self.dial(), got_usd=0.); return
                if self.safe('fit_min', True) and not lim.ok(qty, level):
                    # V0.11 (S0-08): the range buy's share of this account is under one order the exchange takes: dormant (the window is used; V0.10
                    # sent it anyway, to be refused as exch_min)
                    self._dormant('bid', usd, lim.min_usd(level)); return
                w_ts = _ts(w); exp = (w_ts + 86400 - 120) * 1000 if w_ts else (now + 86400 - 120) * 1000
                if exp <= now * 1000 + 60000: self._block('bid_expired', 'קניית טווח: החלון נגמר לפני שהפקודה הוצבה', sleeve='bid', side='buy', want_usd=usd); return
                if say_: self._scen('bid', level=level, usd=usd, window_s=max(exp / 1000. - now, 60.), hold_days=int(tb.get('hold_days') or 2))
                rec = self._place('bid', 'buy', qty, level, tif='GTD', expire_ms=exp)
                if rec and rec['status'] not in ('rejected',): b.update(state='resting', cid=rec['cid'], level=level, window=w, expire=exp / 1000, hold_days=int(tb.get('hold_days') or 2)); b.pop('win_try', None); self._event('bid', f'קניית טווח הוצבה: {qty:.6f} BTC ב-{level:,.1f}$ עד {time.strftime("%d.%m %H:%M", time.gmtime(exp/1000))} UTC', push=True)
                elif rec is None and self._waits('bid'): b['last_window'] = lw0_; self._wait_rec(b, w, qty * level, self._waits('bid'), w0_)      # V0.11 stage 2 (S2C, M8): it waits for a lookup: asked again in the next step
                elif self.safe('bid_window_retry', True): self._bid_retry(b, w, lw0_, rec, qty, level, now)
            return
        rec = self.st['orders'].get(b.get('cid') or '')
        if b['state'] == 'resting':
            if rec is None: b.update(state='idle'); return
            if not rec.get('final'):
                if now >= b['expire'] + 60 or (tb.get('placed') and tb.get('placed') != b.get('window')): self._cancel(rec); return
                # V0.11 S2B third fix round (live.safety.cap_core_first): V7's core took a higher target: the range buy that rests gives way in the same step
                if rec.get('cancel_req') or not (self.safe('cap_all_sleeves', True) and self.safe('cap_core_first', True)) or self._cap_why() is not None: return
                rm_ = self._cap_room(q['mid'], 'bid', skip={rec['cid']})
                if rm_ is None or self._rest_btc(rec) * b['level'] <= rm_[0] + lim.min_usd(q['mid']): return
                if not self._cap_take(rec, rm_[0], 'בתוך תקרת החשיפה היעד של הליבה קודם לקניית הטווח'): return
            if rec.get('shutdown_cancel') and rec.get('filled', 0.) <= 0 and b.get('lot', 0.) <= 0:
                b.update(state='idle', last_window=None); return            # 9.9.3: cancelled by an orderly exit: placed again in the same window after the start
            if rec.get('cap_to') is not None and not rec.get('replaced'):
                nr = self._cap_again(rec, 'bid', b['level'], b['expire'])          # V0.11 S2B third fix round: taken back for the owner's cap: the rest of it, smaller
                if nr == 'wait': return
                if nr: b['cid'] = nr['cid']; return
            if rec.get('exchange_cancel') and now < b['expire'] - 300 and rec.get('filled', 0.) <= 0 and not rec.get('replaced'):
                # V0.11 S2B third fix round: with what the owner's cap leaves now (the core may have taken the room in this same step); while its amount is not known it waits
                qx_ = lim.qty(rec['qty']); rm_ = self._cap_room(q['mid'], 'bid') if self.safe('cap_all_sleeves', True) and self._cap_why() is None else None
                if rm_ is not None and qx_ * b['level'] > rm_[0] + .01: qx_ = lim.qty(rm_[0] / b['level'])
                if rm_ is not None and not lim.ok(qx_, b['level']):
                    self._block('cap_room', f"קניית טווח: אין מקום לקנייה מתחת לתקרת החשיפה ({rm_[0]:.2f}$ אחרי {rm_[1]:.2f}$ של קניות אחרות והיעד של הליבה; המינימום {lim.min_usd(b['level']):.2f}$)", sleeve='bid', side='buy', want_usd=float(rec['qty']) * float(b['level']), got_usd=0.); rec['replaced'] = True; b.update(state='idle'); return
                nr = self._place('bid', 'buy', qx_, b['level'], tif='GTD', expire_ms=b['expire'] * 1000)
                if nr: rec['replaced'] = True; b['cid'] = nr['cid']; b.pop('wait', None); return
                if self._waits('bid'): self._wait_rec(b, b['window'], float(rec['qty']) * float(b['level']), self._waits('bid'), b.get('wait')); return          # V0.11 S2C fix round: it only waited: asked again in the next step, until five minutes before the window's end
                if not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True): return       # 9.9.6: placed again at the next step that reads the orders
                rec['replaced'] = True
            if b.get('wait'): self._wait_missed(b, 'bid') if rec.get('filled', 0.) <= 0 and now >= b['expire'] - 300 else b.pop('wait', None)
            if b.get('lot', 0.) > 0:
                w_ts = _ts(b['window']) or now; b.update(state='holding', entry=rec.get('avg') or b['level'], exit_at=w_ts + 86400 * int(b.get('hold_days') or 2)); self._event('bid', f'קניית טווח מולאה: {b["lot"]:.6f} BTC. יציאה ב-{time.strftime("%d.%m %H:%M", time.gmtime(b["exit_at"]))} UTC', push=True)
            else: b.update(state='idle')
            return
        if b['state'] == 'holding' and now >= b.get('exit_at', 0): b['state'] = 'exiting'; self._new_chase('bid', 'sell', b['lot'])
        if b['state'] == 'exiting' and not self._chase_of('bid'):
            if b.get('lot', 0.) <= lim.lot * 2 or not lim.ok(b['lot'], q['mid']):
                if not self._merge_small('bid'): b.update(state='idle', lot=0. if b.get('lot', 0.) <= lim.lot * 2 else b['lot'])
            else: self._new_chase('bid', 'sell', b['lot'])

    def _bid_retry(self, b, w, lw0, rec, qty, level, now):
        """V0.11 (S0-08, safety.bid_window_retry): the range buy's window was marked used before the placement, so one refusal (a post-only
        race, a minimum the exchange enforces above the published one, a send that did not go out) lost the whole daily window. A placement
        that went nowhere is tried again in the same window: at the next step after a post-only race, else 10 minutes later, up to 3 tries.
        A refusal for missing funds, or a size under a minimum learned from the refusal (dormant), uses the window as before."""
        wt = b.get('win_try') or {}; n = (int(wt.get('n') or 0) if wt.get('w') == w else 0) + 1; note = str((rec or {}).get('note') or ''); nl = note.lower()
        try: lim2 = self.venue.limits()
        except Exception: lim2 = None
        small = lim2 is not None and not lim2.ok(qty, level)
        if n >= 3 or 'insufficient' in nl or small:
            b.pop('win_try', None)                                       # the window stays used (last_window = w)
            if small: self._dormant('bid', qty * level, lim2.min_usd(level))
            return
        po = 'post-only' in nl or 'post only' in nl or 'postonly' in nl
        b['last_window'] = lw0; b['win_try'] = dict(w=w, n=n, next=now + (0. if po else 600.))
        if wt.get('w') != w:                                             # one message per window
            self._event('skip', f"קניית טווח: ההצבה לא יצאה ({note[:80] or 'לא נשלחה'}); תנוסה שוב באותו חלון, עד 3 ניסיונות", code='bid_retry', ctx=dict(sleeve='bid', side='buy', want_usd=qty * level))

    def _surprise_active(self):
        """9.9.3 (D1 hook): True within 24 hours of the plan's 'surprise' (a 4-hour move below R53's 5% level; the engine fills it, batch C3).
        Read defensively: a dict with a time ('t', 'at' or 'time': seconds, milliseconds or text) and optionally 'hours' or 'active'; anything
        else that is set counts from when this bot first saw it."""
        sp = (self.plan or {}).get('surprise')
        if not sp: return False
        hrs = 24.; t = None
        if isinstance(sp, dict):
            if sp.get('active') is False: return False
            try: hrs = float(sp.get('hours') or 24.)
            except Exception: hrs = 24.
            v = sp.get('t') or sp.get('at') or sp.get('time')
            if isinstance(v, (int, float)): t = float(v) / 1000. if float(v) > 1e11 else float(v)
            elif v: t = _ts(str(v))
        if t is None:
            key = json.dumps(sp, sort_keys=True, default=str)[:200]; seen = self.st.get('surprise_seen') or {}
            if seen.get('key') != key: seen = dict(key=key, t=self.clock()); self.st['surprise_seen'] = seen
            t = float(seen['t'])
        return 0 <= self.clock() - t < hrs * 3600

    def _swing_levels(self, sw, real):
        """9.9.24: the swing's target, stop and holding time as (target factor, stop factor, seconds, measured). The tested rule's fixed ones
        (5%, 5%, 7 days) unless the plan carries measured ones (measure.py through the engine: tp_meas, sl_meas, days_meas, as fractions and
        days). real=True (an order in real money or on the account's venue) takes them only when the engine marks them promoted (meas_real:
        a lesson the user promoted); the paper twin (real=False) takes them as soon as they exist."""
        fx = (1.05, .95, 7 * 86400., False)
        try:
            if not isinstance(sw, dict) or (real and sw.get('meas_real') is not True): return fx
            tp = float(sw['tp_meas']); sl = float(sw['sl_meas']); dy = float(sw['days_meas'])
            if not (0 < tp <= 1. and 0 < sl < .9 and 0 < dy <= 400.): return fx
            # V0.11 stage 1 (P58, move_policy): a measured target under the minimum move is raised to it when the policy decides ('on' /
            # 'measured'); stage 0 has no floor here (off and shadow: the measured target as it is; shadow records the one it would raise)
            mm_ = self._mm('swing_target', None)
            if mm_['mode'] in ('on', 'measured') and tp < float(mm_['use']): tp = float(mm_['use'])
            elif mm_['mode'] == 'shadow' and tp < float(mm_['policy']):
                self._mm_rec('swing_target', tp, mm_['policy'], key=f"{sw.get('at')}:{bool(real)}", ctx=dict(real=bool(real), tp_pct=round(tp * 100, 4), would_tp_pct=round(float(mm_['policy']) * 100, 4)))
            return (1 + tp, 1 - sl, dy * 86400., True)
        except Exception: return fx

    def _swing_paper(self, q, sw=None, p=None, key='swing_paper'):
        """9.9.3 (K1/K2): in a live account the swing sleeve trades on paper unless safety.swing_real is on (and its phrase was typed). The same
        entry (a limit 1% under the mid for 24 hours), target and stop (5%) and 7-day exit as the real one, on CEX.IO's live quotes; the trades
        are kept in st['swing_paper'] for the page. Fills are optimistic (a resting buy fills once the ask reaches it)."""
        P = self.st.setdefault(key, dict(state='idle', trades=[])); now = self.clock(); fee = self._hv_fee(); tag = 'נייר' if key == 'swing_paper' else 'נייר, יעד נמדד'
        if sw is not None and P.get('state') == 'idle':
            price = q['mid'] * (1 - float(self.cfg['swing_discount']))
            P.update(state='entry', price=round(price, 2), t=now, until=now + float(self.cfg['swing_entry_hours']) * 3600, p=p)
            if key != 'swing_paper': P['lv'] = list(self._swing_levels(sw, False))
            self._event('swing', f'תנודה קצרה ({tag}): אות {p*100:.0f}%, כניסה מדומה ב-{price:,.1f}$. בכסף אמיתי רק עם safety.swing_real והמשפט.'); return
        if P.get('state') == 'entry':
            lv_ = P.get('lv') or [1.05, .95, 7 * 86400, False]
            if q['ask'] <= P['price']: P.update(state='holding', entry=P['price'], tp=P['price'] * float(lv_[0]), sl=P['price'] * float(lv_[1]), until=now + float(lv_[2]), t_in=now)
            elif now >= P['until']: P.update(state='idle'); P['trades'] = (P['trades'] + [dict(t=round(now), p=P.get('p'), result='לא התמלאה')])[-100:]
            return
        if P.get('state') == 'holding':
            ex = P['tp'] if q['bid'] >= P['tp'] else (q['bid'] if (q['bid'] <= P['sl'] or now >= P['until']) else None)
            if ex is None: return
            pnl = ex * (1 - fee) / (P['entry'] * (1 + fee)) - 1
            P['trades'] = (P['trades'] + [dict(t=round(now), p=P.get('p'), entry=round(P['entry'], 2), exit=round(ex, 2), pnl_pct=round(pnl * 100, 3),
                                               result='יעד' if ex == P['tp'] else ('עצירה' if q['bid'] <= P['sl'] else 'זמן'))])[-100:]
            P.update(state='idle'); self._event('swing', f'תנודה קצרה ({tag}): יצאה ב-{ex:,.1f}$, {pnl*100:+.2f}% אחרי עמלות')

    def _swing_usd(self, q):
        """(the dollars of a swing entry: the free cash up to its share of the account, 9.9.2; the same without the share's cap)"""
        eu = self.eq_used(q) or 0.; u0 = min(self.free_usd() * .995, eu * self.dial()) if eu else self.free_usd() * .995; ms_ = float(self.safe('swing_max_share', 0) or 0)
        return (u0 if ms_ <= 0 else min(u0, ms_ * eu * self.dial()) if eu else 0.), u0

    def _swing(self, q):
        sw = (self.plan or {}).get('swing') or {}; s = self.st['swing']; now = self.clock(); lim = self.venue.limits()
        if (self.st.get('swing_paper') or {}).get('state') in ('entry', 'holding'): self._swing_paper(q)
        if (self.st.get('swing_paper_meas') or {}).get('state') in ('entry', 'holding'): self._swing_paper(q, key='swing_paper_meas')
        if s['state'] == 'idle':
            at = sw.get('at'); p = sw.get('p'); w0_ = s.get('wait') or {}
            if w0_ and ((at and at != w0_.get('k')) or now - (_ts(w0_.get('k')) or now) > 3 * 3600): s['last_at'] = w0_.get('k'); self._wait_missed(s, 'swing'); w0_ = {}      # V0.11 S2C fix round: the signal's own age limit ends the wait too
            if at and at != s.get('last_at') and p is not None:
                if not getattr(self, '_sync_ok', True) and self.safe('sync_gate', True) and self.st.get('mode') == 'live': return   # 9.9.6: looked at again next step
                l0_ = s.get('last_at'); s['last_at'] = at; age = now - (_ts(at) or now); s.pop('wait', None); say_ = w0_.get('k') != at
                if p < float(sw.get('theta', .65)): self._block('swing_below_theta', f"תנודה קצרה: סיכוי {p*100:.0f}% מתחת לסף {float(sw.get('theta', .65))*100:.0f}%", sleeve='swing', side='buy'); return
                if age > 3 * 3600: self._event('skip', 'תנודה קצרה: האות ישן מדי (הבוט עלה אחרי שהאות ניתן)', code='swing_stale', ctx=dict(sleeve='swing', side='buy')); return
                if say_ and self.safe('meas_paper', True) and self._swing_levels(sw, False)[3]: self._swing_paper(q, sw, p, key='swing_paper_meas')      # 9.9.24: the same signal with the measured target, stop and time, on paper
                real_ = self.st.get('mode') != 'live' or (self.safe('swing_real', False) and (not self.safe('swing_needs_confirm', True) or (self.st.get('swing_ok') or {}).get('on')))
                if real_ and self.safe('chance_kept', True) and self.blocked(entry=True, sleeve='swing') and self._entry_code('swing') in SHORT_HOLDS:
                    s['last_at'] = l0_; self._wait_rec(s, at, self._swing_usd(q)[0], 'pause', w0_)      # V0.11 S2C fix round: a short pause does not use the signal, as with the range buy's window (Z13)
                    if say_: self._event('skip', f"תנודה קצרה: ממתינה ({self._entry_why('swing')}); תיבדק שוב בכל צעד, עד 3 שעות מהאות", code=self._entry_code('swing'), ctx=dict(sleeve='swing', side='buy', want_usd=s['wait']['usd']))
                    return
                if self.blocked(entry=True, sleeve='swing'): self._event('skip', f"תנודה קצרה: לא נכנסה ({self._entry_why('swing')})", code=self._entry_code('swing'), ctx=dict(sleeve='swing', side='buy')); return
                if self.st['bid']['state'] in ('resting',): self._event('skip', 'תנודה קצרה: המזומן שמור לקניית הטווח', code='swing_cash_reserved', ctx=dict(sleeve='swing', side='buy')); return
                if self.st.get('mode') == 'live' and not self.safe('swing_real', False):
                    # 9.9.3 (K1/K2): no edge after the account's costs; in real money only with safety.swing_real on and the phrase. Paper here.
                    self._block('swing_paper_only', 'תנודה קצרה: אות בכסף אמיתי נרשם על הנייר בלבד (safety.swing_real כבוי)', sleeve='swing', side='buy')
                    self._swing_paper(q, sw, p); return
                if self.safe('swing_needs_confirm', True) and not (self.st.get('swing_ok') or {}).get('on'):
                    # 9.9.2: the swing model is not in the research registry and was tested at 0.12% a side; it trades real money only after its phrase
                    self._event('skip', f"תנודה קצרה: אות ({p*100:.0f}%) לא בוצע: התנודה הקצרה בכסף אמיתי כבויה עד שתקליד את המשפט שלה", code='swing_needs_confirm', ctx=dict(sleeve='swing', side='buy')); return
                price = lim.px_buy(q['mid'] * (1 - float(self.cfg['swing_discount'])))
                usd, u0_ = self._swing_usd(q); ms_ = float(self.safe('swing_max_share', 0) or 0)
                if ms_ > 0:
                    if usd < u0_ - .01: self._block('swing_share_cap', f'תנודה קצרה: עד {ms_*100:.0f}% מהחשבון', sleeve='swing', side='buy', want_usd=u0_, got_usd=usd)
                u1_, nt_ = self._entry_usd('swing', usd)
                if u1_ < usd - .01:
                    if say_: self._event('swing', f'תנודה קצרה: הסכום הוקטן ל-{u1_:.2f}$ (' + ' · '.join(nt_) + ')', code='size_cut', ctx=dict(sleeve='swing', side='buy', want_usd=usd, got_usd=u1_, parts=self._cut_parts))
                    usd = u1_
                qty = lim.qty(usd / (price * 1.0026))
                if 'risk_max_buy' in (self._cut_parts or ()) and not lim.ok(qty, price) and self.safe('cap_all_sleeves', True):
                    self._block('cap_room', f"תנודה קצרה: אין מקום לקנייה מתחת לתקרת החשיפה ({' · '.join(nt_)}; המינימום {lim.min_usd(price):.2f}$)", sleeve='swing', side='buy', want_usd=self._swing_usd(q)[0], got_usd=0.); return
                if not lim.ok(qty, price): self._dormant('swing', usd, lim.min_usd(price)); self._event('skip', f'תנודה קצרה: הסכום ({usd:.2f}$) מתחת למינימום של הבורסה', code='exch_min', ctx=dict(sleeve='swing', side='buy', want_usd=usd)); return
                rec = self._place('swing', 'buy', qty, price, tif='GTD', expire_ms=(now + float(self.cfg['swing_entry_hours']) * 3600) * 1000)
                if rec is None and self._waits('swing'): s['last_at'] = l0_; self._wait_rec(s, at, qty * price, self._waits('swing'), w0_)      # V0.11 S2C fix round: it only waited: the signal is not used, and is asked again in the next step
                if rec and rec['status'] != 'rejected': s.update(state='entry', cid=rec['cid'], p=p, lv=list(self._swing_levels(sw, True))); self._event('swing', f'תנודה קצרה: פקודת כניסה {qty:.6f} BTC ב-{price:,.1f}$ (סיכוי {p*100:.0f}%)', push=True)
            return
        rec = self.st['orders'].get(s.get('cid') or '')
        if s['state'] == 'entry':
            if rec is None: s['state'] = 'idle'; return
            if not rec.get('final'): return
            if rec.get('cap_to') is not None and not rec.get('replaced'):
                nr = self._cap_again(rec, 'swing', rec['price'], float(rec.get('expire_at') or 0.))          # V0.11 S2B third fix round: as for the range buy
                if nr == 'wait': return
                if nr: s['cid'] = nr['cid']; return
            if s.get('lot', 0.) > 0 and lim.ok(s['lot'], q['mid']):
                e = rec.get('avg') or rec['price']; lv_ = s.get('lv') or [1.05, .95, 7 * 86400, False]       # 9.9.24: the levels kept when the order was sent (the fixed 5% / 5% / 7 days unless a promoted lesson set measured ones)
                s.update(state='holding', entry=e, tp=lim.px_sell(e * float(lv_[0])), sl=e * float(lv_[1]), until=now + float(lv_[2]), tp_cid=None)
                self._event('swing', f'תנודה קצרה: נכנסה {s["lot"]:.6f} BTC ב-{e:,.1f}$; יעד {s["tp"]:,.1f}$, עצירה {s["sl"]:,.1f}$', push=True)
            else: s.update(state='idle' if s.get('lot', 0.) <= 0 else 'exiting'); (self._new_chase('swing', 'sell', s['lot']) if s['state'] == 'exiting' else None)
            return
        if s['state'] == 'holding':
            tp = self.st['orders'].get(s.get('tp_cid') or ''); slo = self.st['orders'].get(s.get('sl_cid') or '')
            if s.get('lot', 0.) <= lim.lot * 2: s.update(state='idle', lot=0.); self._event('swing', 'תנודה קצרה: ' + ('העצירה בבורסה בוצעה' if slo and slo.get('filled') else 'היעד הושג')); return
            stop = q['bid'] <= s['sl']; late = now >= s['until']; resting = slo is not None and not slo.get('final')
            # 7.8: with Stop Limit verified on this account, the stop rests on the exchange once the price is within stop_arm_pct of it,
            # so it works even if this computer is off; it is taken back (and the target order put back) when the price moves away
            arm = float(self.cfg.get('stop_arm_pct', 1.5)) / 100
            if self.cfg.get('use_exchange_stop', True) and (self.st.get('order_types') or {}).get('stop_limit') is True and not late:
                if not resting and not stop and q['bid'] <= s['sl'] * (1 + arm):
                    if tp and not tp.get('final'): self._cancel(tp); self._lk_for_exit(tp); return
                    nr = self._place('swing', 'sell', s['lot'], lim.px_sell(s['sl'] * .99), otype='Stop Limit', tif='GTC', extra={'stopPrice': s['sl']})
                    if nr and nr['status'] != 'rejected': s['sl_cid'] = nr['cid']; self._event('swing', f'תנודה קצרה: עצירה הוצבה בבורסה ב-{s["sl"]:,.1f}$')
                    return
                if resting and q['bid'] > s['sl'] * (1 + 2 * arm): self._cancel(slo); return
                if resting and not stop: return
            if stop or late:
                if tp and not tp.get('final'): self._cancel(tp); self._lk_for_exit(tp); return
                if resting: self._cancel(slo); self._lk_for_exit(slo); return
                s['state'] = 'exiting'; self._new_chase('swing', 'sell', s['lot'], urgent=stop); self._event('swing', 'תנודה קצרה: ' + ('עצירה' if stop else 'תם הזמן') + ', יוצאת', push=True); return
            if resting: return
            if tp is None or tp.get('final'):
                if tp and tp.get('status') == 'filled':
                    if not self.safe('tp_residual', True): return
                    # 9.9.2: a target order cut by max_order_usd filled; the rest of the lot gets its own target order (or joins the core if too small)
                    if not lim.ok(lim.qty(s['lot']), s['tp']):
                        if not self._merge_small('swing'): s.update(state='idle')
                        return
                nr = self._place('swing', 'sell', s['lot'], s['tp'], tif='GTC')
                if nr: s['tp_cid'] = nr['cid']
            return
        if s['state'] == 'exiting' and not self._chase_of('swing'):
            if s.get('lot', 0.) <= lim.lot * 2 or not lim.ok(s['lot'], q['mid']):
                if not self._merge_small('swing'): s.update(state='idle', lot=0. if s.get('lot', 0.) <= lim.lot * 2 else s['lot'])
            else: self._new_chase('swing', 'sell', s['lot'], urgent=q['bid'] <= s.get('sl', 0))

    def _lab(self, q):
        """7.8: rules approved in the live lab and enabled for this account trade a trial share of it (lab_trial_share, 10% by default):
        bitcoin wanted = sum of each rule's current exposure x share x equity. Rebalanced when the gap is over the exchange minimum
        and over a tenth of the share, so a rule moving by small steps does not trade every minute."""
        rules = (self.plan or {}).get('lab') or []; L = self.st['lab']; lim = self.venue.limits()
        if not rules and L.get('lot', 0.) <= 0: return
        eq = self.eq_used(q)
        if not eq: self._dormant_keep('lab'); return          # (B3 fix round: no equity yet says nothing of the lab's size)
        share = float(self.cfg.get('lab_trial_share', .1)); ids = set(self.cfg.get('lab_rules') or [])
        on = [r for r in rules if r.get('id') in ids and r.get('target') is not None]
        tgt = sum(min(1., max(0., float(r['target']))) for r in on) * share * self.dial(); L['targets'] = {r['id']: r['target'] for r in on}; L['share'] = share
        cap_ = float(self.safe('lab_share_cap', 0) or 0)
        if cap_ > 0 and tgt > cap_ * self.dial(): self._block('lab_share_cap', f'כללי מעבדה: כל הכללים יחד עד {cap_*100:.0f}% מהחשבון', sleeve='lab', side='buy', want_usd=tgt * eq, got_usd=cap_ * self.dial() * eq); tgt = cap_ * self.dial(); L['capped'] = True        # 9.9.2: all lab rules together, at most this share
        else: L['capped'] = False
        if self.mod_off('lab'): tgt = 0.          # V0.11 stage 2 (S2E): in shadow it holds nothing: it sells its lot in its own way
        want = tgt * eq / q['mid']; delta = want - L.get('lot', 0.)
        if self._chase_of('lab'): return
        if self.safe('fit_min', True):
            # V0.11 (S0-08): the lab's whole share under one order the exchange takes (10% of a 45$ account at 100%: 4.50$) never trades; V0.10 returned here in silence
            mn_ = lim.min_usd(q['mid'])
            if 0 < tgt * eq < mn_ * 1.02 and L.get('lot', 0.) * q['mid'] < mn_: self._dormant('lab', tgt * eq, mn_)
            elif tgt * eq >= mn_ * 1.02: self._dormant_clear('lab')
        mo_ = self._mod_min('lab', q) if delta < 0 and self.mod_off('lab') else None          # V0.11 stage 2 (S2E fix round): in shadow only the exchange's own minimum counts, not a tenth of its share
        if (not mo_[2]) if mo_ else abs(delta) * q['mid'] < max(lim.min_usd(q['mid']), eq * share * .1): return
        if delta > 0 and self.blocked(entry=True, sleeve='lab'): self._block(self._entry_code('lab'), 'כללי מעבדה: קנייה לא נשלחה (' + self._entry_why('lab') + ')', sleeve='lab', side='buy', want_usd=delta * q['mid']); return
        if delta > 0:
            u1_, nt_ = self._entry_usd('lab', delta * q['mid'])
            if u1_ < delta * q['mid'] - .01:
                if L.get('cut_note') != nt_: L['cut_note'] = nt_; self._event('lab', 'כללי מעבדה: הקנייה הוקטנה (' + ' · '.join(nt_) + ')', code='size_cut', ctx=dict(sleeve='lab', side='buy', want_usd=delta * q['mid'], got_usd=u1_, parts=self._cut_parts))
                delta = lim.qty(u1_ / q['mid'])
                if not lim.ok(delta, q['mid']): return
        self._new_chase('lab', 'buy' if delta > 0 else 'sell', abs(delta) if delta > 0 else min(-delta, L.get('lot', 0.)))
        self._event('lab', f"כללי מעבדה ({len(on)}): {'קנייה' if delta > 0 else 'מכירה'} {abs(delta):.6f} BTC (יעד {tgt*100:.1f}% מהחשבון)")

    def _short(self, q):
        sh = (self.plan or {}).get('short')
        if not sh: return                     # no plan yet (start-up): keep the last known window, do not alert
        s = self.st['short']; w = bool(sh.get('window'))
        if w == bool(s.get('window')): return
        s['window'] = w; s['since'] = self.clock(); eq = self.equity(q) or 0.; qty = .5 * eq / q['mid'] if q else 0.
        cb = float(self.cfg['short'].get('broker_rollover_day_pct', .06)); cm = float(self.cfg['short'].get('margin_rollover_day_pct', .12))
        routes = [r for r, c in (('broker', cb), ('margin', cm)) if c < BREAKEVEN[r]]; best = min(routes, key=lambda r: cb if r == 'broker' else cm) if routes else None
        if w:
            msg = f'חלון שורט נפתח (יעד הליבה {float(sh.get("core_target") or 0)*100:.0f}%). ' + (f'מסלול זול: {"CEX.IO Broker" if best == "broker" else "מרג׳ין"} — שורט {qty:.6f} BTC (50% מהחשבון).' if best else 'שני המסלולים יקרים מנקודת האיזון; הבוט לא ממליץ לפתוח.')
        else: msg = 'חלון השורט נסגר: לסגור את השורט אם נפתח.'
        s['advice'] = msg; self._event('short', msg, push=True, code='short_spot' if w else None, ctx=dict(sleeve='short', side='sell', want_usd=qty * q['mid'] if q else None))

    # ---------- real account: value history and statistics
    def _equity_log(self, q):
        if self.st['mode'] != 'live' or not self.last_bal or self.clock() - self.st.get('_eq_t', 0) < 300: return
        self.st['_eq_t'] = self.clock(); b = self.last_bal; eq = self.equity(q, b); p = f'{self.dir}/equity.csv'; new = not os.path.exists(p)
        with open(p, 'a', encoding='utf-8') as f:
            if new: f.write('t,equity,usd,btc,price,start_equity\n')
            f.write(f"{int(self.clock())},{eq:.4f},{b['USD']['total']:.4f},{b['BTC']['total']:.8f},{q['mid']:.2f},{self.st.get('start_equity') or 0:.4f}\n")

    def stats(self):
        """Real results only (journal fills in live mode and the exchange balances): per part of the account and overall."""
        out = dict(parts={}, total={}); p = f'{self.dir}/journal.csv'; t0 = self.st.get('started_at') or 0
        rows = []
        try:
            with open(p, encoding='utf-8') as f:
                for r in csv.DictReader(f):
                    if r.get('kind') in ('fill', 'fee') and r.get('mode') == 'live': rows.append(r)     # 9.9.3: 'fee' = a fee reported after its fill
        except Exception: pass
        q = self.last_quote or {}; mid = q.get('mid')
        for r in rows:
            k = r['sleeve'] if r['sleeve'] not in ('liq',) else 'manual'; o = out['parts'].setdefault(k, dict(buys=0, sells=0, bought_usd=0., sold_usd=0., fees=0., qty=0., cost=0., realized=0., closed=0, wins=0))
            qq, pp, fe = float(r['qty'] or 0), float(r['price'] or 0), float(r.get('fee') or 0)
            o['fees'] += fe
            if r.get('kind') == 'fee':
                if r['side'] == 'buy': o['cost'] += fe
                else: o['realized'] -= fe
                continue
            if r['side'] == 'buy': o['buys'] += 1; o['bought_usd'] += qq * pp; o['cost'] += qq * pp + fe; o['qty'] += qq
            else:
                o['sells'] += 1; o['sold_usd'] += qq * pp; avg = o['cost'] / o['qty'] if o['qty'] > 1e-12 else pp; pnl = qq * (pp - avg) - fe
                o['realized'] += pnl; o['cost'] -= avg * min(qq, o['qty']); o['qty'] = max(o['qty'] - qq, 0.); o['closed'] += 1; o['wins'] += pnl > 0
        for k, o in out['parts'].items():
            o['open_btc'] = o['qty']; o['unrealized'] = (o['qty'] * mid - o['cost']) if mid else None; o['win_pct'] = round(o['wins'] / o['closed'] * 100, 1) if o['closed'] else None
            for z in ('bought_usd', 'sold_usd', 'fees', 'cost', 'realized', 'unrealized'): o[z] = None if o[z] is None else round(o[z], 2)
        se = self.st.get('start_equity'); eq = self.equity(q, self.last_bal) if q else None; sp = self.st.get('start_price'); hist = []
        try:
            t1_ = self.perf_base()[0] or 0.      # V0.08: the drawdown since the last new starting point
            with open(f'{self.dir}/equity.csv', encoding='utf-8') as f: hist = [(int(r['t']), float(r['equity']), float(r['price'])) for r in csv.DictReader(f) if int(r['t']) >= t1_ - 1]
        except Exception: pass
        dd = None
        if hist:
            # 9.9.4: the drawdown without deposits and withdrawals: each point gets back the net flows recorded up to it (9.9.3: a withdrawal of a
            # quarter of the account read as a 25% drawdown)
            fl_ = sorted((float(f['t']), float(f['usd'])) for f in self.st.get('flows') or [] if f.get('t') is not None) if self.safe('dd_flow_adjusted', True) else []
            pk = -1e18; dd = 0.; j_ = 0; cum_ = 0.
            for t_, e_, _p in hist:
                while j_ < len(fl_) and fl_[j_][0] <= t_: cum_ += fl_[j_][1]; j_ += 1
                v_ = e_ - cum_
                if v_ <= 0: continue
                pk = max(pk, v_); dd = min(dd, v_ / pk - 1)
        nf = self.net_flows(); dep = sum(f['usd'] for f in self.st.get('flows') or [] if f['usd'] > 0)
        # 8.0: deposits and withdrawals are not profit: profit = value - start - net flows; percent of the money put in (start + deposits)
        out['total'] = dict(start_equity=se, equity=eq, net_flows=nf, deposits=round(dep, 2), pnl_usd=None if not (se and eq) else round(eq - se - nf, 2), pnl_pct=None if not (se and eq) else round((eq - se - nf) / (se + dep) * 100, 2),
                            hold_pct=None if not (sp and mid) else round((mid / sp - 1) * 100, 2), btc_equiv=None if not (eq and mid) else round(eq / mid, 8), hold_btc=None if not (se and sp) else round(se / sp, 8),
                            max_dd_pct=None if dd is None else round(dd * 100, 2), fees=round(sum(o['fees'] or 0 for o in out['parts'].values()), 2), fills=sum(1 for r in rows if r.get('kind') == 'fill'),
                            days=None if not t0 else round((self.clock() - t0) / 86400, 1), realized=round(sum(o['realized'] or 0 for o in out['parts'].values()), 2))
        step_ = max(1, len(hist) // 400); out['equity_hist'] = [dict(t=t_, v=round(v_, 2), px=round(p_, 1)) for t_, v_, p_ in hist[::step_]]
        return out

    # ---------- status for the page
    def _publish(self, q):
        b = self.last_bal; eq = self.equity(q, b) if q else None; se = self.st.get('start_equity'); pl = self.plan or {}
        ords = [dict(cid=c, **{k: r.get(k) for k in ('sleeve', 'side', 'type', 'qty', 'price', 'tif', 'status', 'filled', 'avg', 'final', 'note', 'external', 'fee', 'mid', 'stop')}, placed=time.strftime('%d.%m %H:%M', time.gmtime(r['placed']))) for c, r in self.st['orders'].items()]
        self.status = dict(mode=self.st['mode'], venue=getattr(self.venue, 'kind', None), limit_only=self.st.get('limit_only'), limit_only_cost=self.limit_only_cost(q), wait_h=self._wait_h(), exec_auto=self.st.get('exec_auto'), margin_find=self.st.get('margin_find'), halt_mode=self.halt_mode(), stops=self.stops(), warnings=list((self.st.get('warnings') or {}).values()), keys=self.key_info(), test=self.st.get('test'), quote=q, balances=b, equity=eq, start_equity=se,
                           pnl_pct=None if not (eq and se) else round((eq - se - self.net_flows()) / (se + sum(f['usd'] for f in self.st.get('flows') or [] if f['usd'] > 0)) * 100, 2),
                           flows=self.st.get('flows') or [], net_flows=self.net_flows(), resume_live=bool(self.st.get('resume_live')), capital=self.capital(), explain=self.explain(q), holds=self.st.get('holds'), not_trading=self.not_trading_reason(), fee_model=self.fee_model(),
                           core_gap=dict(usd=self.st['core'].get('gap_usd'), t=self.st['core'].get('gap_t'), why=self.st['core'].get('gap_why')), started=None if not self.st.get('started_at') else time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.st['started_at'])),
                           core=self.st['core'], bid=self.st['bid'], swing=self.st['swing'], short=self.st['short'], chases=list(self.st['chases'].values()), orders=sorted(ords, key=lambda r: r['cid'])[-40:],
                           halts=self.st['halts'], pauses=self.st['pauses'], guard=self.st.get('guard'), reconcile=self.st.get('reconcile'), divergence_pct=self.gap_view()[1], bases=self.bases(),
                           health=self.venue.health() if self.venue else None, events=self.st['events'][-60:][::-1], limits=getattr(self.venue.limits(), 'raw', None) if self.venue else self.st.get('limits'),
                           fees=self.st.get('fees'), twin=pl.get('twin'), plan_swing=pl.get('swing'), plan_short=pl.get('short'), decline=pl.get('decline'), plan_t=pl.get('t'),
                           curves=dict(halt=(self.curves or {}).get('halt', {}).get('meaning'), warn=(self.curves or {}).get('warn', {}).get('meaning')), confirm_text=CONFIRM, breakeven=BREAKEVEN, cfg_short=self.cfg['short'], margin_test=self.st.get('margin_test'), margin_api_test=self.st.get('margin_api_test'), order_types=self.st.get('order_types'), exec_verify=self.st.get('exec_verify'), fee_daily=(self.st.get('fee_daily') or [])[-7:],
                           manual=self.st['manual'], exchange_orders=self.st.get('exchange_orders'), stats=self._stats_cached(),
                           account=dict(name=self.name, label=self.label), risk=dict(dial=self.dial_own(), max_equity_usd=float(self.cfg.get('max_equity_usd') or 0), max_order_usd=float(self.cfg.get('max_order_usd') or 0), eq_used=self.eq_used(q) if q else None, **({'glide': self.glide_note()} if self._en('glide') != 'off' else {})),
                           router=dict(reprice_minutes=float(self.cfg.get('reprice_minutes') or self.cfg['chase_minutes']), chase_max_hours=float(self.cfg['chase_max_hours']), event_guard=self.cfg.get('event_guard'), event_now=self.event_window(),
                                       post_only=dict(self.st.get('post_only') or {}, on=bool(self.cfg.get('use_post_only', True) and (self.st.get('order_types') or {}).get('post_only') in ('accepted_unproven', 'proven'))),
                                       exchange_stop=bool(self.cfg.get('use_exchange_stop', True) and (self.st.get('order_types') or {}).get('stop_limit') is True), leftover=self.st.get('leftover')),
                           lab=dict(self.st['lab'], rules=self.cfg.get('lab_rules') or [], share=float(self.cfg.get('lab_trial_share', .1))), costs=self.cost_report(),
                           cfg_router=dict(use_post_only=bool(self.cfg.get('use_post_only', True)), use_exchange_stop=bool(self.cfg.get('use_exchange_stop', True)), exec_split=bool(self.cfg.get('exec_split')), split_n=int(self.st.get('split_n') or 0)),
                           harvest=self.hv_view(q), core_mode=self.st.get('core_mode', 'v7'), core_modes=self.CORE_MODES, core_scale=self.core_scale(), experiment=self.st.get('experiment'),
                           # 9.9.2: the safety layer as the page sees it
                           safety=dict(cfg=self.cfg.get('safety'), swing_ok=self.st.get('swing_ok'), swing_confirm=SWING_CONFIRM, lab_confirm=LAB_CONFIRM, resume_confirm=RESUME_CONFIRM, twin_confirm=TWIN_CONFIRM, twin_seen=(self.st.get('twin_seen') or [])[-5:],
                                       plan_age_s=None if self.plan_at is None else round(self.clock() - self.plan_at), cancel_all=self.st.get('cancel_all'),
                                       lost=[c for c, r in self.st['orders'].items() if r.get('lost')], cancel_failing=[c for c, r in self.st['orders'].items() if r.get('cancel_err')],
                                       # 9.9.3
                                       pending_mode=self.st.get('pending_mode') and {k_: self.st['pending_mode'].get(k_) for k_ in ('mode', 't', 'why')}, liq_pending=self.st.get('liq_pending'),
                                       swing_real=bool(self.safe('swing_real', False)), **({'swing_state': self.swing_state()} if self.safe('swing_truth', True) else {}), swing_paper=dict((self.st.get('swing_paper') or {}), trades=((self.st.get('swing_paper') or {}).get('trades') or [])[-10:]),
                                       rules=self.cfg.get('rules'), fees_known=self.st.get('fees_known'), cycle=self._cycle() or None, flows_prev=len(self.st.get('flows_prev') or []),
                                       dq_entry=self.st.get('dq_entry')))
        try: self.status.update({'expect_he': x_ for x_ in (self.expect_he(),) if x_})          # V0.11 S2F second fix round (S2F-N1): both floors after a new starting point
        except Exception: self.log('live expect text', traceback.format_exc()[-300:])
        if self.safe('fit_min', True): self.status['dormant'] = dict(self.st.get('dormant') or {})      # V0.11 (S0-08): the sleeves under the exchange minimum
        if self.safe('usd_owners', True) and self.st.get('usd_owners'): self.status['usd_owners'] = self.st['usd_owners']       # V0.11 F4 (FB-20)
        if str(self.safe('loss_stop', 'shadow')) != 'off' and self.st.get('loss_stop'): self.status['loss_stop'] = self.loss_stop_view()      # V0.11 F4 (FB-16)
        # V0.11 (S0-15, S0-16): the cost records that failed, the last plan applied, and whether the steps fail (status executor)
        if self.st.get('costs_err'): self.status['costs_err'] = dict(self.st['costs_err'])
        if self.st.get('applied'): self.status['applied'] = dict(self.st['applied'])
        xf_ = self.st.get('executor_failing')
        self.status.update(executor='failing' if xf_ else 'ok', step_ok=self.st.get('step_ok'), **({'executor_error': xf_.get('error'), 'executor_since': xf_.get('since'), 'executor_fails': xf_.get('n')} if isinstance(xf_, dict) else {}))

    def cost_report(self, days=30):
        """7.8: what trading really cost on this account (live fills, last `days` days): slippage against the mid price when each order
        was sent, the fee rate, the share filled as maker, and the total against the twin's assumption (fee plus 0.05%)."""
        if self.safe('exec_measure_v2', True): return self._cost_report_v2(days)      # V0.11 F4 (FB-19)
        md = self.st.get('mode') if self.st.get('mode') in ('live', 'shadow') else 'live'               # the current mode's fills (shadow: simulated)
        t0 = self.clock() - days * 86400; C = [c for c in self.st.get('costs') or [] if c.get('t', 0) >= t0 and c.get('mode') == md and c.get('mid')]
        fm, ft = (self.st.get('fees') or [.0025, .0025])[:2]
        G = [g for g in self.st.get('chase_log') or [] if g.get('t', 0) >= t0 and g.get('mode') == md]; miss = sum(float(g.get('missed_usd') or 0) for g in G)
        if not C: return dict(fills=0, days=days, mode=md, model_bp=round((ft + .0005) * 1e4, 1), unfilled=dict(chases=len(G), missed_usd=round(miss, 2), missed_bp=None))
        sl = [((c['px'] / c['mid'] - 1) if c['side'] == 'buy' else (1 - c['px'] / c['mid'])) * 1e4 for c in C]; w = [c['qty'] * c['px'] for c in C]; W = sum(w) or 1.
        fr = [(c.get('fee_rate') or 0) * 1e4 for c in C]
        # 9.9.3 (N10): the shortfall against the mid when the chase began (9.9.2 measured from each re-priced order's own mid, so a chase that
        # followed the price up looked free), plus what the unfilled part of ended chases would have cost
        ar = [((c['px'] / c['arr'] - 1) if c['side'] == 'buy' else (1 - c['px'] / c['arr'])) * 1e4 if c.get('arr') else a for c, a in zip(C, sl)]
        known_mk = [c for c in C if c.get('maker') is not None]; Wk = sum(c['qty'] * c['px'] for c in known_mk)
        return dict(fills=len(C), days=days, mode=md, usd=round(W, 2), slip_bp=round(sum(a * b for a, b in zip(sl, w)) / W, 2), fee_bp=round(sum(a * b for a, b in zip(fr, w)) / W, 2),
                    shortfall_bp=round(sum(a * b for a, b in zip(ar, w)) / W, 2), arrival_fills=sum(1 for c in C if c.get('arr')),
                    unfilled=dict(chases=len(G), missed_usd=round(miss, 2), missed_bp=round(miss / W * 1e4, 2)), total_shortfall_bp=round((sum((a + f) * b for a, f, b in zip(ar, fr, w)) + miss) / W, 2),
                    maker_known=bool(known_mk), fees_known=self.st.get('fees_known'),
                    maker_pct=(round(sum(c['qty'] * c['px'] for c in known_mk if c.get('maker')) / Wk * 100, 1) if Wk else None), cost_bp=round(sum((a + f) * b for a, f, b in zip(sl, fr, w)) / W, 2),
                    model_bp=round((ft + .0005) * 1e4, 1), by_sleeve={k: dict(fills=sum(1 for c in C if c['sleeve'] == k), slip_bp=round(sum(a * b for a, b, c in zip(sl, w, C) if c['sleeve'] == k) / max(sum(b for b, c in zip(w, C) if c['sleeve'] == k), 1e-9), 2)) for k in sorted({c['sleeve'] for c in C})})

    def _cost_report_v2(self, days=30):
        """V0.11 stage 1, batch F4 (FB-19, safety.exec_measure_v2): the cost report with a benchmark that fits each fill.
        The owner's PC showed -129 bp against a 30 bp model with a measured fee of 0% (6 fills). Stage 0 measured every fill against the mid when
        its order was sent. A level order (resting, not part of a chase: a harvest step, a range buy, its exit at the target) is sent far from
        the mid on purpose and fills only when the price comes to it, so its fill showed the level's distance (-1.3% for a 1.3% step, buys and
        sells alike) as an execution gain; and the model was the declared taker fee + 5 bp while only the maker fee was measured (0).
        Now: an execution order (a chase, a crossing or IOC order) is measured against its send mid, unless that mid was older than STALE_REF_S
        or came from Bitstamp (then it has no benchmark and is counted in stale_ref; the chase's arrival price still gives its shortfall); a
        level order against its own limit (the price the strategy chose: filling there costs nothing but the fee, a better price is a gain;
        an order the books no longer hold has no benchmark and is counted in level.no_ref). The level's distance from the send mid is shown apart
        (level.dist_bp: the strategy's level, not a cost), and the market when the fill was seen (level.mkt_bp, a markout-like record). The model is each fill's own measured fee
        (maker for a resting order, taker otherwise; fee_measured, the declared rate where fewer than fee_min_fills were checked) + 5 bp,
        weighted like the cost. Partial fills are each a row, weighted by their value. A report: nothing here changes an order."""
        md = self.st.get('mode') if self.st.get('mode') in ('live', 'shadow') else 'live'
        t0 = self.clock() - days * 86400; C = [c for c in self.st.get('costs') or [] if c.get('t', 0) >= t0 and c.get('mode') == md and (c.get('mid') or c.get('mid_fill'))]
        F = fee_measured(self.st, int(self.safe('fee_min_fills', 2) or 2)); G = [g for g in self.st.get('chase_log') or [] if g.get('t', 0) >= t0 and g.get('mode') == md]
        miss = sum(float(g.get('missed_usd') or 0) for g in G)
        def fee_of(c): return float(F['maker'] if c.get('rest') is True else F['taker'])
        msrc = f"maker: {F['src_maker']} · taker: {F['src_taker']}"
        def lvl(c): return c.get('rest') is True and not c.get('chase') and not c.get('arr')
        def lim_of(c):
            x = c.get('limit') or (self.st['orders'].get(c.get('cid') or '') or {}).get('price')
            try: return float(x) if x and float(x) > 0 else None
            except (TypeError, ValueError): return None
        def slip(c, ref): return ((c['px'] / ref - 1) if c['side'] == 'buy' else (1 - c['px'] / ref)) * 1e4
        def stale(c): return (c.get('mid_age') is not None and float(c['mid_age']) > STALE_REF_S) or str(c.get('mid_src') or '') == 'bitstamp'
        rows = []; st_ = 0; nr_ = 0
        for c in C:
            w_ = float(c['qty']) * float(c['px']); L_ = lvl(c)
            if L_: ref = lim_of(c)
            else: ref = None if (stale(c) or not c.get('mid')) else c.get('mid')
            if ref is None:
                if L_: nr_ += 1
                else: st_ += 1
            rows.append(dict(c=c, w=w_, level=L_, ref=ref, s=None if ref is None else slip(c, float(ref)), f=float(c.get('fee_rate') or 0.) * 1e4, m=(fee_of(c) + .0005) * 1e4,
                             a=slip(c, float(c['arr'])) if c.get('arr') else None))
        B = [r for r in rows if r['s'] is not None]; W = sum(r['w'] for r in B); Wa = sum(r['w'] for r in rows)
        def wav(R, k):
            w = sum(r['w'] for r in R); return round(sum(r[k] * r['w'] for r in R) / w, 2) if w > 0 else None
        LV = [r for r in rows if r['level']]; LVd = [r for r in LV if r['c'].get('mid')]; LVm = [r for r in LV if r['c'].get('mid_fill')]
        for r in LVd: r['d'] = slip(r['c'], float(r['c']['mid']))
        for r in LVm: r['k'] = slip(r['c'], float(r['c']['mid_fill']))
        level = dict(fills=len(LV), usd=round(sum(r['w'] for r in LV), 2), dist_bp=wav(LVd, 'd'), vs_limit_bp=wav([r for r in LV if r['s'] is not None], 's'), mkt_bp=wav(LVm, 'k'), no_ref=nr_,
                     why='הזמנות שממתינות ברמה שלהן (מדרגת קציר, קניית טווח): המרחק מהאמצע בשליחה הוא הרמה שנבחרה, לא עלות ביצוע')
        EX = [r for r in rows if not r['level']]
        out = dict(v2=True, fills=len(C), days=days, mode=md, usd=round(Wa, 2), measured=len(B), stale_ref=st_, model_src=msrc, level=level,
                   exec=dict(fills=len(EX), slip_bp=wav([r for r in EX if r['s'] is not None], 's')),
                   unfilled=dict(chases=len(G), missed_usd=round(miss, 2), missed_bp=round(miss / Wa * 1e4, 2) if Wa > 0 else None),
                   maker_known=any(r['c'].get('maker') is not None for r in rows), fees_known=self.st.get('fees_known'))
        if not C:
            out.update(model_bp=round((float(F['taker']) + .0005) * 1e4, 1)); return out
        km_ = [r for r in rows if r['c'].get('maker') is not None]; Wk = sum(r['w'] for r in km_)
        ar_ = [dict(r, x=(r['a'] if r['a'] is not None else r['s'])) for r in rows if (r['a'] if r['a'] is not None else r['s']) is not None]
        Wx_ = sum(r['w'] for r in ar_)          # F4 fix round (FB-19): rows of no value (qty 0) give no division by zero (None, as an empty table)
        out.update(slip_bp=wav(B, 's'), fee_bp=wav(B, 'f'), cost_bp=None if not B or W <= 0 else round(sum((r['s'] + r['f']) * r['w'] for r in B) / W, 2),
                   model_bp=wav(B, 'm') if B and W > 0 else round((float(F['taker']) + .0005) * 1e4, 1),
                   shortfall_bp=wav(ar_, 'x'), arrival_fills=sum(1 for r in rows if r['a'] is not None),
                   total_shortfall_bp=None if not ar_ or Wx_ <= 0 else round((sum((r['x'] + r['f']) * r['w'] for r in ar_) + miss) / Wx_, 2),
                   maker_pct=(round(sum(r['w'] for r in km_ if r['c'].get('maker')) / Wk * 100, 1) if Wk else None),
                   by_sleeve={k: dict(fills=sum(1 for r in rows if r['c']['sleeve'] == k), slip_bp=wav([r for r in B if r['c']['sleeve'] == k], 's')) for k in sorted({r['c']['sleeve'] for r in rows})})
        if out['model_bp'] is not None: out['model_bp'] = round(out['model_bp'], 1)
        return out

    def set_risk(self, confirm=None, by='owner', **k):
        """7.8: risk dial and caps from the page (kept in the account's settings by the engine)."""
        with self.lock:
            if k.get('lab_rules') is not None and self.safe('lab_needs_confirm', True):
                new_ = [str(x) for x in k['lab_rules'] if str(x) not in set(self.cfg.get('lab_rules') or [])]
                if new_ and not _consent('lab_rule', confirm):     # 9.9.2: removing a rule needs no phrase, adding one does
                    return dict(ok=False, error=f'הוספת כלל מעבדה לכסף אמיתי ({", ".join(new_[:3])}) דורשת אישור בלחיצה ({LAB_CONFIRM})', need_confirm=LAB_CONFIRM)
            reg_ = self._en('registry')
            if reg_ != 'off':
                # V0.11 stage 1 (MB1A fix round, M1, enforce.registry): the caps are declared limits (policy.LIMITS, the same bounds as the clamp
                # below). The clamp keeps a value in its declared range, so a dial of 3 is 1 and a dial of 0 is 0.05, as before; but a negative or
                # NaN capital or order cap became 0, which means "no cap": a mistyped value removed the cap. A value that fails its declaration
                # and that the clamp would turn into "off" (0 of a cap where 0 = none), looser than the limit now, is refused (code bad_value /
                # bad_type); every other clamp applies as before, so a save that lowers risk is never refused. shadow: recorded (would_refuse)
                # and applied as before; off: stage 0
                import policy as PL
                for n_, lo_, hi_ in RISK_BOUNDS:
                    if k.get(n_) is None: continue
                    r_ = PL.validate('live.' + n_, k[n_])
                    if r_['ok']: continue
                    try: c_ = min(hi_, max(lo_, float(k[n_])))
                    except Exception: continue                  # not a number: the error below, as before
                    if not ((PL.spec('live.' + n_) or {}).get('zero_off') and c_ == 0): continue      # kept in range by the clamp, as before
                    cur_ = self.dial_own() if n_ == 'risk_dial' else self.cfg.get(n_, (PL.spec('live.' + n_) or {}).get('default'))
                    if not PL.loosens('live.' + n_, cur_, c_): continue
                    self._audit('registry', dict(op='refused' if reg_ == 'on' else 'would_refuse', key=n_, value=str(k[n_])[:40], code=r_['code'], to=c_))
                    if reg_ == 'on': return dict(ok=False, code=r_['code'], error=r_['error'] + ' (הערך היה הופך לגבול רופף יותר מהנוכחי)')
            if k.get('risk_dial') is not None and self.safe('dial_checked', True) and _num(k['risk_dial']) is None:
                return dict(ok=False, error='ערך לא תקין: risk_dial')          # V0.11 S2F fix round: the clamp below made 0.05 of a NaN and 1 of an infinity
            low_ = None
            if k.get('max_order_usd') is not None and self.safe('cap_min_floor', True):
                # V0.11 (S0-04): a cap of one order under the exchange's minimum refused every order (exits too); refused here, before anything changes.
                # B3 fix round: only a cap that CHANGES is checked. The page sends the stored cap with every save, so a minimum that rose after the cap
                # was set (the price moves a minimum named in BTC; a minimum learned from a refusal) refused every save from the page, a lower dial or
                # capital cap (de-risking) too. An unchanged cap stays as it is (sells are not cut under the minimum; buys stay refused, as in V0.10)
                # and the save says so (the event and 'warn').
                try: mo_ = float(k['max_order_usd'])
                except Exception: return dict(ok=False, error='ערך לא תקין: max_order_usd')
                try: cur_ = min(1e9, max(0., float(self.cfg.get('max_order_usd') or 0.)))
                except Exception: cur_ = None
                same_ = cur_ is not None and abs(min(1e9, max(0., mo_)) - cur_) <= 1e-9
                mn_ = self._min_usd_now() if mo_ > 0 else None
                if mn_ and mo_ < mn_ * 1.02 - 1e-6:
                    need_ = math.ceil(mn_ * 1.02 * 100 - 1e-6) / 100
                    if not same_: return dict(ok=False, error=f'תקרת פקודה אחת של {mo_:g}$ קטנה מהמינימום של הבורסה: לפחות {need_:.2f}$, או 0 בלי תקרה')
                    low_ = f'תקרת הפקודה השמורה ({mo_:g}$) קטנה מהמינימום של הבורסה עכשיו: קניות לא יוצאות, מכירות לא נחתכות מתחת למינימום. לתיקון: לפחות {need_:.2f}$, או 0 בלי תקרה'
            was_ = (self.dial(), float(self.cfg.get('max_equity_usd') or 0)); lab0_ = self._mod_facts('lab')
            for n_, lo, hi in RISK_BOUNDS:
                if k.get(n_) is not None:
                    try: self.cfg[n_] = min(hi, max(lo, float(k[n_])))
                    except Exception: return dict(ok=False, error=f'ערך לא תקין: {n_}')
            cap0_, cap1_ = was_[1], float(self.cfg.get('max_equity_usd') or 0)
            if self.safe('risk_down_resize', True) and (self.dial() < was_[0] or (cap1_ > 0 and (cap0_ <= 0 or cap1_ < cap0_))):
                # V0.10: a lower exposure or capital cap applies now (the core is sized again at once, as for the harvest's budget in 9.9.11),
                # not at the next daily decision; the harvest's refusal "bigger than the free dollars" points here. A higher one waits as before.
                self.st['core']['pending'] = True
                if self.safe('cap_down_sells', True): self.st['core']['owner_down'] = True          # V0.11 S2B third fix round: it is an exit order, also without a target in the plan
            for n_ in ('use_post_only', 'use_exchange_stop', 'exec_split'):
                if k.get(n_) is not None: self.cfg[n_] = bool(k[n_])
            if k.get('event_guard') is not None:
                g = dict(self.cfg.get('event_guard') or {}); g.update({a: (bool(b) if a == 'on' else float(b)) for a, b in k['event_guard'].items() if a in ('on', 'before_min', 'after_min')}); self.cfg['event_guard'] = g
            lab1_ = [str(x) for x in k['lab_rules']][:20] if k.get('lab_rules') is not None else lab0_['rules']
            if lab1_ != lab0_['rules'] or self.cfg.get('lab_trial_share') != lab0_['share']: self._mod_line('lab', by=by, rules=lab1_)          # V0.11 stage 2 (S2E second fix round)
            if k.get('lab_rules') is not None: self.cfg['lab_rules'] = lab1_
            self._event('risk', f"הגדרות: חשיפה ×{self.dial_own():g}" + (f", תקרת הון {self.cfg['max_equity_usd']:.0f}$" if self.cfg.get('max_equity_usd') else '') + (f", תקרת פקודה {self.cfg['max_order_usd']:.0f}$" if self.cfg.get('max_order_usd') else '') + (f'. {low_}' if low_ else ''))
            self.save(); self._publish(self.last_quote)
            self._approve_page('risk', {x: self.cfg.get(x) for x in k if x in ('risk_dial', 'max_equity_usd', 'max_order_usd', 'lab_trial_share', 'reprice_minutes', 'use_post_only', 'use_exchange_stop', 'event_guard', 'lab_rules', 'exec_split') and k.get(x) is not None})      # V0.11 stage 1 (MB1A, T4)
            return dict(ok=True, cfg={x: self.cfg.get(x) for x in ('risk_dial', 'max_equity_usd', 'max_order_usd', 'lab_trial_share', 'reprice_minutes', 'use_post_only', 'use_exchange_stop', 'event_guard', 'lab_rules', 'exec_split')}, **(dict(warn=low_) if low_ else {}))

    def _stats_cached(self):
        if self.clock() - getattr(self, '_st_t', 0) > 60 or not getattr(self, '_st_c', None):
            try: self._st_c = self.stats(); self._st_t = self.clock()
            except Exception: self._st_c = None
        return self._st_c


def _ts(s):
    if not s: return None
    try:
        import pandas as pd
        return pd.Timestamp(s, tz='UTC').timestamp() if pd.Timestamp(s).tzinfo is None else pd.Timestamp(s).timestamp()
    except Exception: return None
