#!/usr/bin/env python3
"""7.8: a CEX.IO margin account, in three stages.
  read   the account's open positions through the margin API (getPositions), every minute. Nothing is sent.
  paper  a short on paper that follows the plan (V7's short window: core target 25% or less, or an approved short rule from the live lab),
         on CEX.IO's price, with the taker fee and the daily rollover cost; its own value, trades and events.
  live   real positions, only when every lock below is open (the page lists each one and its state):
           1. a margin API key (Read + Trade, no withdrawal) and a successful read;
           2. the action names and parameters for opening and closing a position, filled in from CEX.IO's margin documentation
              (they are not built in: only getPositions is known for sure), and verified by a test position: the smallest
              position opened and closed at once, after typing the margin confirmation;
           3. a short rule approved in the live lab (the promotion test and your approval);
           4. leverage 1 (2 only after its own approval and confirmation);
           5. the estimated liquidation price at least 50% away;
           6. losses within the daily (3%) and total (15%) caps, else everything is closed and the account halts;
           7. the typed confirmation: "אני מאשר מסחר במרג'ין בכסף אמיתי".
Every action sends a Telegram message. Keys stay in secrets/ on this computer."""
import json, os, re, threading, time, traceback
import cexapi as CX


def _consent(kind, given):
    """V0.03: approvals without typing (consent.py): a click, or a one-time ticket for a critical action; the old phrase still works"""
    try:
        import consent as CNSN; return CNSN.ok(kind, given)
    except Exception: return False


def _consent_err(kind):
    try:
        import consent as CNSN; return CNSN.err(kind)
    except Exception: return 'צריך אישור'

# 8.2: discovering the margin action names on the user's own account. Each candidate name is sent once with NO parameters (no pair,
# no amount, no side, no id): an action that exists answers that a parameter is missing; one that does not exist answers 'unknown'.
# Without an amount nothing can be opened, without an id nothing can be closed, and names that could act on everything or move money
# are never sent. It runs only with no open position, after the typed phrase, and checks the positions again at the end.
DISCOVER_CONFIRM = "אני מאשר גילוי פעולות מרג'ין"
CANDIDATES = ['getPositions', 'getPosition', 'getOpenPositions', 'getClosedPositions', 'getPositionsHistory', 'getPositionHistory', 'openPosition',
              'closePosition', 'createPosition', 'newPosition', 'placePosition', 'doOpenPosition', 'doClosePosition', 'open_position', 'close_position',
              'getMarginInfo', 'getAccountInfo', 'getAccountStatus', 'getBalance', 'getBalances', 'getLeverage', 'setLeverage', 'getFees', 'getMarginFees',
              'getPairsInfo', 'getPairs', 'getTicker', 'getOrderBook', 'getOrders', 'getMyOrders', 'placeOrder', 'newOrder', 'doNewOrder', 'addMargin',
              'getRollover', 'getRolloverHistory', 'getTransactionHistory', 'getLimits', 'getSettings', 'getCollateral', 'getMarginLevel']
BANNED = re.compile(r'all|withdraw|transfer|deposit|cancel|liquidat|close_?all|reduce', re.I)
UNKNOWN_W = ('unknown', 'not found', 'invalid action', 'no such', 'not exist', 'unsupported', 'not supported', 'method not', 'action not')
EXISTS_W = ('missing', 'required', 'mandatory', 'parameter', 'param ', 'params', 'must be', 'should be', 'invalid pair', 'invalid amount', 'empty', 'not specified')


def classify(err, http=None):
    t = (err or '').lower()
    if http == 404 or any(w in t for w in UNKNOWN_W): return 'לא קיימת'
    if any(w in t for w in EXISTS_W):
        ps = sorted(set(re.findall(r"[\'\"]?([a-zA-Z_][a-zA-Z0-9_]{1,30})[\'\"]?\s+(?:is|are)\s+(?:missing|required|mandatory)", err or '')) |
                    set(re.findall(r"(?:parameter|param|field)s?[\s:]+[\'\"]?([a-zA-Z_][a-zA-Z0-9_]{1,30})", err or '', re.I)))
        return 'קיימת: חסרים פרמטרים' + (f" ({', '.join(ps)})" if ps else '')
    return 'לא ברור'

CONFIRM_MARGIN = "אני מאשר מסחר במרג'ין בכסף אמיתי"
CONFIRM_2X = 'אני מאשר מינוף 2'
DEF = dict(stage='read', leverage=1, allow_2x=False, paper_usd=100., short_share=.5, rollover_day_pct=.12, fee=.0025, max_loss_day_pct=3., max_loss_total_pct=15.,
           min_liq_distance_pct=50., maintenance_pct=10., deposit_usd=0., actions=dict(open='', close='', positions='getPositions'), action_params=dict(open={}, close={}), pair='BTC-USD', poll_sec=30,
           # 9.9.3 (audit Z3-Z8): safety of the live margin path, all on by default; each one can be turned off here (False / 0 = the 9.9.2 behaviour)
           safety=dict(strict_parse=True,       # a getPositions answer in a shape the bot does not know is a failed read, never 'no positions'
                       gone_reads=3,            # a booked short is given up only after this many fresh reads in a row show no position (9.9.2: one)
                       open_confirm=True,       # no second open while an earlier one is unconfirmed, until a read made open_timeout_s after it shows none
                       open_timeout_s=600,
                       close_wait_read=True,    # a close that failed (or whose answer was lost) is sent again only after a fresh read still shows the short
                       leave_retry=True,        # leaving live with a failed close keeps closing every step and leaves once the close is confirmed
                       halted_reconcile=True,   # a halted bot still compares with the exchange, so a short closed on the website is noticed
                       fresh_checks=True,       # plan age and price age: no new short and no loss-cap verdict on a stale plan or price
                       plan_max_age_s=900, px_max_age_s=120,
                       risk_gate=True,          # 9.9.3 batch C5: plan['risk'] (the Risk Authority, risk.py) blocks opening a short; closing always goes
                       # 9.9.3 batch C7 (review): the loss caps on a fresh price even when the plan is stale or its data quality is blocked
                       # (plan and dq only stop a NEW short); after a restart nothing is decided from the plan until one arrives; and a failed
                       # getPositions read closes the short only after read_fail_close_n failed reads in a row over read_fail_close_s seconds
                       caps_on_fresh_px=True, plan_wait=True, read_fail_close_s=600, read_fail_close_n=3,
                       # V0.11 (stage 0, RISK-2): the ladder's automatic path (auto_live) never raises the real exposure by itself: it does
                       # not move a paper account to real money, nor a half-size one to full size; it says the step is ready and the step is
                       # your click on the margin page (the margin consent). It still lowers nothing less. False = V0.10 (only FROZEN_LIVE stops it)
                       auto_down_only=True,
                       # V0.11 (B9 fix round): pre_approve with a confirm that is not text (true, a number) is refused with the consent's sentence;
                       # False = V0.10 (it raised AttributeError, so the route answered with a bare error name)
                       confirm_text=True))
STAGE_HE = {'read': 'קריאה בלבד', 'paper': 'נייר', 'live': 'כסף אמיתי'}


FROZEN_LIVE = False        # V0.06: set by the engine from config.json freeze.margin_live (default frozen); the ladder cannot go live either

class MarginBot:
    def __init__(self, home, name='margin', cfg=None, notify=None, log=None, clock=time.time, api_factory=None, keys_file=None, label=None):
        self.home = home; self.name = name; self.label = label or name; self.dir = f'{home}/state/margin_{name}'; os.makedirs(self.dir, exist_ok=True)
        self.keys_file = keys_file or f'{home}/secrets/cex_keys_{name}.json'
        self.cfg = json.loads(json.dumps(DEF))
        try: self.cfg['safety'].update(json.load(open(f'{home}/config.json', encoding='utf-8')).get('margin_safety') or {})     # 9.9.3: config.json "margin_safety"
        except Exception: pass
        for k, v in (cfg or {}).items():
            if isinstance(v, dict) and isinstance(self.cfg.get(k), dict): self.cfg[k].update(v)
            else: self.cfg[k] = v
        self.notify = notify or (lambda t: None); self.log = log or (lambda *a: None); self.clock = clock; self.api_factory = api_factory or (lambda k, s: CX.CexMargin(k, s))
        self.lock = threading.RLock(); self.plan = {}; self.stop = False; self.status = {}
        try: self.st = json.load(open(f'{self.dir}/state.json', encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('stage', 'read'); self.st.setdefault('events', []); self.st.setdefault('paper', None); self.st.setdefault('live', dict(pos=None, start_equity=None, day=None, day_start=None, halted=None))
        self.st.setdefault('actions_verified', False); self.st.setdefault('positions', None); self.st.setdefault('confirmed', False); self._read_t = 0
        self.plan_at = None; self._px_step = None

    def safe(self, k, default=None):
        """9.9.3: one switch of cfg['safety'] (DEF holds the defaults)."""
        return (self.cfg.get('safety') or {}).get(k, DEF['safety'].get(k, default))

    CLOSED_W = ('closed', 'cancelled', 'canceled', 'liquidated', 'finished', 'done')

    def rows(self, d):
        """9.9.3 (audit Z3): a getPositions answer -> the list of open positions, or None when the shape is not understood.
        The real shape is not documented in this code (only the action name is known), so several forms are accepted: a list, a dict
        holding a list under positions / data / items / list / openPositions, one position as a dict, or a dict of positions by id.
        null, {} and [] are 'no positions'. A row whose status says it is closed or liquidated is not counted as open.
        9.9.2 counted any other shape as 0 positions, and with one such read forgot a real short."""
        if not self.safe('strict_parse', True):
            return d if isinstance(d, list) else ((d or {}).get('positions') or [])
        if d is None: li = []
        elif isinstance(d, list): li = d
        elif isinstance(d, dict):
            li = next((d[k] for k in ('positions', 'data', 'items', 'list', 'openPositions') if isinstance(d.get(k), list)), None)
            if li is None:
                if not d: li = []
                elif any(k in d for k in ('positionId', 'id')) and any(k in d for k in ('amount', 'symbol', 'pair', 'side')): li = [d]
                elif all(isinstance(v, dict) for v in d.values()): li = list(d.values())
                else: return None
        else: return None
        out = []
        for r in li:
            if isinstance(r, dict) and str(r.get('status') or '').lower() in self.CLOSED_W: continue
            out.append(r)
        return out

    # ---- keys and persistence
    def keys(self):
        try: return json.load(open(self.keys_file, encoding='utf-8'))
        except Exception: return {}

    def save_keys(self, key, secret):
        k = self.keys()
        if key: k['margin_key'] = key.strip()
        if secret: k['margin_secret'] = secret.strip()
        json.dump(k, open(self.keys_file + '.tmp', 'w', encoding='utf-8')); os.replace(self.keys_file + '.tmp', self.keys_file)
        try: os.chmod(self.keys_file, 0o600)
        except Exception: pass
        self.st['actions_verified'] = False; self._ev('keys', 'מפתח מרג\'ין נשמר'); self.save(); return dict(ok=True)

    def api(self):
        k = self.keys(); return self.api_factory(k.get('margin_key', ''), k.get('margin_secret', '')) if k.get('margin_key') and k.get('margin_secret') else None

    def save(self):
        with self.lock:
            self.st['events'] = self.st['events'][-300:]; p = f'{self.dir}/state.json'; json.dump(self.st, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(p + '.tmp', p)

    def _ev(self, kind, text, push=False):
        self.st['events'].append(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), kind=kind, text=text)); self.log('margin', self.name, kind, text)
        if push: self.notify(f"מרג'ין ({self.label}): {text}")

    def set_plan(self, plan): self.plan = plan or {}; self.plan_at = self.clock()      # 9.9.3: when it arrived, for the plan-age check

    def risk_block(self):
        """9.9.3 batch C5: (blocked, size_factor) from the plan's Risk Authority field, read defensively (missing or broken = (False, 1))."""
        r = (self.plan or {}).get('risk') if self.safe('risk_gate', True) else None
        if not isinstance(r, dict): return False, 1.
        try: f = float(r.get('size_factor', 1.)); f = min(1., max(0., f)) if f == f else 1.
        except Exception: f = 1.
        return r.get('block_entries') is True, f

    def _plan_age(self):
        """9.9.3 (audit Z7): the plan's age in seconds: the older of its arrival time and the data time it carries ('t', the engine's last minute).
        None when nothing tells (a plan set directly, without set_plan and without 't')."""
        ages = []
        if self.plan_at is not None: ages.append(self.clock() - self.plan_at)
        t = (self.plan or {}).get('t')
        if t:
            try:
                import datetime as _dt
                x = _dt.datetime.fromisoformat(str(t).replace('Z', '+00:00'))
                if x.tzinfo is None: x = x.replace(tzinfo=_dt.timezone.utc)
                ages.append(self.clock() - x.timestamp())
            except Exception: pass
        return max(ages) if ages else None

    def _px_fresh(self):
        """(price, fresh, why): fresh = a fresh price AND a fresh, unblocked plan (see _freshness)."""
        px, px_ok, plan_ok, why = self._freshness(); return px, bool(px_ok and plan_ok), why

    def _freshness(self):
        """9.9.3 (audit Z7): (price, px_ok, plan_ok, why) for the live stage. The live Bitstamp price (px_live = (price, time of the last trade), the same
        stamp the spot accounts get from the engine) when it is younger than px_max_age_s; without px_live, the plan's price while the plan is
        younger than plan_max_age_s. A stale live price, or a stale plan, is not fresh.
        9.9.3 batch C7: px_ok (the price may be used for the loss caps) and plan_ok (the plan may open a short) are given apart: a
        plan whose data quality is blocked (e.g. the PC clock 31 s off), or no plan yet after a restart, is not fit to open on, but the
        live price is still fresh. The plan's own price counts only while the plan is young and its candles are not marked stale."""
        p = self.plan or {}; now = self.clock(); pma = float(self.safe('plan_max_age_s', 0) or 0); pxa = float(self.safe('px_max_age_s', 0) or 0)
        age = self._plan_age(); why = ''
        plan_ok = not (pma > 0 and age is not None and age > pma)
        young = plan_ok
        if not plan_ok: why = f'התוכנית מהמנוע ישנה ({age/60:.0f} דקות)'
        if not self.plan and self.safe('plan_wait', True): plan_ok = young = False; why = 'התוכנית מהמנוע עוד לא הגיעה (אחרי הפעלה)'      # 9.9.3 batch C7
        dq = p.get('dq') if isinstance(p.get('dq'), dict) else None                   # 9.9.3 (engine batch C3): the plan's data-quality record
        dqb = (dq or {}).get('blocked'); dqb = list(dqb) if isinstance(dqb, (list, tuple)) else ([dqb] if dqb else [])     # a malformed truthy value still blocks
        if dqb and self.safe('dq_pause', True):
            plan_ok = False; why = (why + ' · ' if why else '') + 'איכות הנתונים: ' + ' · '.join(str((x.get('k') if isinstance(x, dict) else None) or x) for x in dqb)
            if any(not isinstance(x, dict) or x.get('k') != 'clock' for x in dqb): young = False      # stale candles: the plan's price is old too
        pxl = getattr(self, 'px_live', None); lp = lt = None
        try:
            if pxl: lp, lt = float(pxl[0]), float(pxl[1] or 0)
        except Exception: lp = lt = None
        if lp and lp > 0:
            if pxa <= 0 or now - (lt or 0) <= pxa: return lp, True, plan_ok, why
            return lp, False, False, (why + ' · ' if why else '') + f'אין מחיר חי מ-Bitstamp כבר {(now - (lt or 0))/60:.0f} דקות'
        px = p.get('px')
        try: px = float(px) if px else None
        except Exception: px = None
        if not px: return None, False, False, (why + ' · ' if why else '') + 'אין מחיר בתוכנית'
        return px, young, plan_ok, why

    # ---- the plan: how much of the account should be short now
    def wanted(self):
        """Fraction of equity short: short_share while V7's short window is open, or the largest approved short rule's exposure."""
        p = self.plan or {}; w = 0.; why = 'אין חלון שורט'
        if p.get('window'): w = float(self.cfg['short_share']) * (float((self.st.get('auto') or {}).get('scale') or 1.) if self.st.get('stage') == 'live' else 1.); why = f"חלון השורט של V7 פתוח (יעד ליבה {round(float(p.get('core_target') or 0) * 100)}%)"
        for r in p.get('lab') or []:
            t = -float(r.get('target') or 0)                          # short rules have negative targets
            if t > w: w = min(t, 1.); why = f"כלל מעבדה מאושר: {r.get('name')}"
        return w, why

    # ---- 9.9.19: paper first, then real money by itself (the user's decision), learning from the paper record
    AUTO = dict(written='2026-12-03', paper_days=14, paper_shorts=3, first_scale=.5, step_days=14)

    def paper_record(self):
        """What the paper short did so far: days, closed shorts, result after the fee and the daily rollover, the worst fall."""
        P = self.st.get('paper') or {}; E = P.get('equity') or []; T = P.get('trades') or []
        if not E: return dict(days=0, shorts=0, closed=0, pnl_pct=0., dd_pct=0., fees=0., rollover=0.)
        v = [e[1] for e in E]; top = v[0]; dd = 0.
        for x in v: top = max(top, x); dd = min(dd, x / top - 1 if top > 0 else 0.)
        return dict(days=round((E[-1][0] - E[0][0]) / 86400, 1), shorts=sum(1 for t in T if t.get('side') == 'שורט'), closed=sum(1 for t in T if t.get('side') == 'כיסוי'),
                    pnl_pct=round((v[-1] / float(P.get('start') or v[0]) - 1) * 100, 2), dd_pct=round(dd * 100, 2), fees=round(float(P.get('fees') or 0), 4), rollover=round(float(P.get('rollover') or 0), 4))

    def pre_approve(self, confirm):
        """The user's one-time consent that this account may go to real money BY ITSELF once every lock is open and the paper record
        is good enough. It opens nothing now. Taking it back: pre_approve('') ."""
        with self.lock:
            if self.safe('confirm_text', True) and confirm is not None and confirm is not False and not isinstance(confirm, str):
                return dict(ok=False, error=_consent_err('margin_pre'))          # V0.11 (B9 fix round): true or a number is not an approval (nor a take-back)
            if not (confirm or '').strip():
                self.st['auto'] = dict(self.st.get('auto') or {}, approved=None); self._ev('stage', 'האישור מראש למעבר אוטומטי לכסף אמיתי בוטל', push=True); self.save(); return dict(ok=True, approved=None)
            if not _consent('margin_pre', confirm): return dict(ok=False, error=_consent_err('margin_pre'))
            ts = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())); self.st['auto'] = dict(self.st.get('auto') or {}, approved=ts)
            self._ev('stage', 'אישרת מראש: החשבון יעבור לכסף אמיתי לבד כשכל המנעולים פתוחים והרשומה על נייר טובה מספיק. שום דבר לא נפתח עכשיו.', push=True); self.save(); return dict(ok=True, approved=ts)

    def auto_status(self):
        """Everything between this account and real money by itself, each with its state."""
        A = self.AUTO; rec = self.paper_record(); st = self.st.get('auto') or {}; out = []
        add = lambda n, ok, d: out.append(dict(name=n, ok=bool(ok), detail=d))
        add('אישור מראש שלך (המשפט של המרג\'ין, פעם אחת)', st.get('approved'), st.get('approved') or 'עוד לא ניתן')
        for c in self.checks(): add(c['name'], c['ok'], c['detail'])
        add(f"נייר: {A['paper_days']} ימים לפחות", rec['days'] >= A['paper_days'], f"{rec['days']} ימים")
        add(f"נייר: {A['paper_shorts']} שורטים שנסגרו לפחות", rec['closed'] >= A['paper_shorts'], f"{rec['closed']} נסגרו")
        add('נייר: לא מפסיד אחרי עמלה וריבית יומית', rec['pnl_pct'] >= 0 and rec['closed'] > 0, f"{rec['pnl_pct']:+.2f}%, ירידה מרבית {rec['dd_pct']:.2f}%")
        miss = [o['name'] for o in out if not o['ok']]
        return dict(ready=not miss, missing=miss, steps=out, record=rec, stage=self.st['stage'], scale=st.get('scale'), rules=A, down_only=bool(self.safe('auto_down_only', True)),
                    yours=[o['name'] for o in out if not o['ok'] and any(w in o['name'] for w in ('אישור מראש', 'שמות הפעולות', 'פוזיציית בדיקה', 'הסכום בחשבון', 'מפתח'))])

    def auto_live(self):
        """Called by the loop's ladder (level 2, the envelope with margin allowed). Paper -> real at half size when everything is ready;
        half -> full after 14 days in real money with the account not under what was put in. Returns what it did.
        V0.11 (stage 0, RISK-2; margin_safety.auto_down_only, default on; off = V0.10): the ladder is an automatic path, and real margin
        exposure is the riskiest the bot has (a loss can exceed the money in the margin account), so it never raises it by itself: the
        approval given in advance (pre_approve) is not an approval of the step. When a step is ready it is said once (event and
        Telegram) and waits for your click on the margin page (set_stage with the margin consent); a half-size short the V0.10 ladder
        opened stays at half size."""
        with self.lock:
            A = self.AUTO; s = self.auto_status(); au = self.st.setdefault('auto', {}); now = self.clock()
            if self.safe('auto_down_only', True): return self._auto_hold(A, s, au, now)
            if self.st['stage'] == 'paper' and s['ready']:
                au.update(scale=A['first_scale'], since=now); r = self.set_stage('live', CONFIRM_MARGIN)
                if r.get('ok'): self._ev('stage', f"הסולם העביר את חשבון המרג\'ין לכסף אמיתי, בחצי מהגודל (הרשומה על נייר: {s['record']['pnl_pct']:+.2f}% ב-{s['record']['days']} ימים, {s['record']['closed']} שורטים)", push=True); return dict(action='live', scale=A['first_scale'])
                au.pop('scale', None); return dict(action='failed', why=r.get('error'))
            if self.st['stage'] == 'live' and au.get('scale') and float(au['scale']) < 1. and now - float(au.get('since') or now) >= A['step_days'] * 86400:
                eq = self.live_equity((self.plan or {}).get('px')) if (self.plan or {}).get('px') else None; dep = float(self.cfg.get('deposit_usd') or 0)
                if eq is not None and dep > 0 and eq >= dep:
                    au.update(scale=1., since=now); self._ev('stage', 'הסולם העלה את השורט במרג\'ין לגודל המלא: 14 ימים בכסף אמיתי בלי הפסד', push=True); self.save(); return dict(action='full')
                return dict(action='hold', why='החשבון מתחת לסכום שהוכנס' if eq is not None else 'אין מחיר')
            return dict(action='none', missing=s['missing'])

    def _auto_hold(self, A, s, au, now):
        """V0.11 (RISK-2): auto_live with margin_safety.auto_down_only on: the same readiness as V0.10, but the stage and the size do not
        change. A step that became ready is told once (event and Telegram).
        V0.11 (B9 fix round): 'told' belongs to the step, not to one reading: it ends when the stage or the size changes (the step was taken
        or undone; set_stage too), not when a reading is not ready (after a restart the plan is not there yet; a lock that flickers), so the
        same step is not told again after each restart. The full-size step is told only when it is ready as V0.10's ladder had it (14 days
        in real money at half size and the account not under what was put in), and the step is your click on "real money" (set_stage)."""
        st_ = self.st['stage']; sc_ = au.get('scale')
        if (au.get('told') == 'live' and st_ != 'paper') or (au.get('told') == 'full' and not (st_ == 'live' and sc_ and float(sc_) < 1.)):
            au.pop('told', None); self.save()
        if st_ == 'paper' and s['ready']:
            if au.get('told') != 'live':
                au['told'] = 'live'; self._ev('stage', "החשבון מוכן לכסף אמיתי לפי הסולם (הרשומה על נייר: " + f"{s['record']['pnl_pct']:+.2f}% ב-{s['record']['days']} ימים, {s['record']['closed']} שורטים). "
                                          "הוא לא עובר לבד: המעבר הוא הלחיצה שלך בדף המרג'ין (אישור מרג'ין בכסף אמיתי), ואז בחצי מהגודל כמו בסולם", push=True); self.save()
            return dict(action='ready', why='מוכן; המעבר לכסף אמיתי רק בלחיצה שלך (margin_safety.auto_down_only)')
        if st_ == 'live' and sc_ and float(sc_) < 1. and now - float(au.get('since') or now) >= A['step_days'] * 86400:
            if not self._full_ready(now):
                return dict(action='hold', why='החשבון מתחת לסכום שהוכנס או שאין מחיר: חצי הגודל נשאר')
            if au.get('told') != 'full':
                au['told'] = 'full'; self._ev('stage', "השורט במרג'ין בחצי מהגודל כבר 14 ימים בלי הפסד. הסולם לא מגדיל אותו לבד (margin_safety.auto_down_only): חצי הגודל נשאר. "
                                          "לגודל המלא: הלחיצה שלך על \"כסף אמיתי\" בדף המרג'ין", push=True); self.save()
            return dict(action='hold', why='הסולם לא מגדיל לגודל המלא לבד (margin_safety.auto_down_only): חצי הגודל נשאר עד הלחיצה שלך')
        return dict(action='none', missing=s['missing'])

    def _full_ready(self, now=None):
        """V0.11 (B9 fix round): V0.10's ladder rule for half size -> full size: in real money at a size under full for step_days, and the account
        not under what was put in (at the plan's price)"""
        au = self.st.get('auto') or {}; now = self.clock() if now is None else now
        if not (self.st['stage'] == 'live' and au.get('scale') and float(au['scale']) < 1. and now - float(au.get('since') or now) >= self.AUTO['step_days'] * 86400): return False
        px = (self.plan or {}).get('px'); eq = self.live_equity(px) if px else None; dep = float(self.cfg.get('deposit_usd') or 0)
        return eq is not None and dep > 0 and eq >= dep

    # ---- locks for real money
    def checks(self, for_stage='live'):
        k = self.keys(); a = self.cfg['actions']; L = self.st['live']; out = []
        add = lambda n, ok, d, i=None: out.append(dict(name=n, ok=ok, detail=d, id=i))
        add('מפתח מרג\'ין', bool(k.get('margin_key') and k.get('margin_secret')), 'שמור במחשב הזה' if k.get('margin_key') else 'חסר')
        pos = self.st.get('positions'); add('קריאת החשבון (getPositions)', bool(pos and pos.get('ok')), (pos or {}).get('detail') or 'עוד לא נקרא', 'read')
        add('שמות הפעולות לפתיחה וסגירה', bool(a.get('open') and a.get('close')), f"פתיחה: {a.get('open') or '—'}, סגירה: {a.get('close') or '—'} (מתוך התיעוד של CEX.IO; לא מובנים בבוט)")
        add('פוזיציית בדיקה', bool(self.st.get('actions_verified')), 'עברה' if self.st.get('actions_verified') else 'עוד לא: פוזיציה מינימלית שנפתחת ונסגרת מיד')
        ap = bool((self.plan or {}).get('lab_approved_short')); add('כלל שורט שאושר במעבדה', ap, 'יש' if ap else ('התוכנית מהמנוע עוד לא הגיעה' if not self.plan else 'אין: כלל חייב לעבור את מבחן הקידום ואת אישורך'), 'lab')
        lev = int(self.cfg.get('leverage') or 1); add('מינוף', lev == 1 or (lev == 2 and bool(self.cfg.get('allow_2x'))), f'{lev}x' + ('' if lev == 1 else (' (אושר)' if self.cfg.get('allow_2x') else ' (לא אושר)')))
        dist = self.liq_distance(); add('מרחק מחיסול', dist is not None and dist >= float(self.cfg['min_liq_distance_pct']), f"{dist:.0f}% (נדרש {self.cfg['min_liq_distance_pct']:.0f}%)" if dist is not None else '—')
        add('הסכום בחשבון המרג\'ין (לתקרות ההפסד)', float(self.cfg.get('deposit_usd') or 0) > 0, f"{float(self.cfg.get('deposit_usd') or 0):.2f}$" if self.cfg.get('deposit_usd') else 'לא הוזן')
        add('תקרות הפסד', not L.get('halted'), L.get('halted') or f"יומי {self.cfg['max_loss_day_pct']}%, כולל {self.cfg['max_loss_total_pct']}%")
        return out

    def liq_distance(self):
        """Rough distance to liquidation of a short at this leverage: the price can rise by 1/leverage minus the maintenance margin."""
        lev = max(1., float(self.cfg.get('leverage') or 1)); return (1. / lev - float(self.cfg['maintenance_pct']) / 100) * 100

    def set_stage(self, stage, confirm=None):
        with self.lock:
            if stage not in STAGE_HE: return dict(ok=False, error='שלב לא מוכר')
            if stage == 'live' and FROZEN_LIVE: return dict(ok=False, error="שלב הכסף האמיתי של המרג'ין מוקפא (V0.06, freeze.margin_live)")
            if stage == 'live':
                bad = [c for c in self.checks() if not c['ok']]
                if bad: return dict(ok=False, error='נעול: ' + '; '.join(f"{c['name']} ({c['detail']})" for c in bad))
                if not _consent('margin_live', confirm): return dict(ok=False, error=_consent_err('margin_live'))
            if stage == 'paper' and not self.st.get('paper'):
                self.st['paper'] = dict(usd=float(self.cfg['paper_usd']), start=float(self.cfg['paper_usd']), short_btc=0., entry=None, opened=None, fees=0., rollover=0., trades=[], equity=[])
            if stage == 'live': self.st['live']['leaving'] = None
            sz = None
            if stage == 'live' and self.safe('auto_down_only', True):
                # V0.11 (B9 fix round; margin_safety.auto_down_only): the ladder no longer moves by itself, so its steps are your clicks at the
                # ladder's sizes: from paper with the ladder's advance approval on record, real money starts at half size (first_scale; the
                # click the ladder asks for opened at full size, twice what the ladder took); already live at half size, the click raises it
                # to full only when V0.10's ladder would have (_full_ready). Without the advance approval: as V0.10's own click.
                au = self.st.setdefault('auto', {})
                if self.st['stage'] != 'live' and au.get('approved'): sz = dict(scale=self.AUTO['first_scale'], since=self.clock())
                elif self.st['stage'] == 'live' and self._full_ready(): sz = dict(scale=1., since=self.clock())
            if self.st['stage'] == 'live' and stage != 'live':
                self._close_live('יציאה ממצב כסף אמיתי')
                L = self.st['live']
                if L.get('pos') or (L.get('open_attempt') and self.safe('open_confirm', True)):
                    if self.safe('leave_retry', True):
                        # 9.9.3 (audit Z5): 9.9.2 said 'the bot keeps trying to close' but never tried again while the short window was open
                        L['leaving'] = dict(to=stage, t=self.clock()); self._ev('stage', f'יציאה מכסף אמיתי ל{STAGE_HE[stage]} ממתינה לסגירת השורט', push=True); self.save()
                        return dict(ok=False, pending=True, error=f'סגירת השורט לא אושרה עדיין, לכן נשארים בכסף אמיתי. הבוט לא יפתח שורט חדש, ינסה לסגור שוב בכל צעד (אחרי קריאת חשבון שמראה שהשורט עוד פתוח), ויעבור ל{STAGE_HE[stage]} כשהסגירה תאושר. אפשר גם לסגור באתר.')
                    self.save(); return dict(ok=False, error='סגירת השורט נכשלה, לכן נשארים בכסף אמיתי (הבוט ממשיך לנסות לסגור). אפשר לסגור באתר ואז לנסות שוב.')
            if self.st['stage'] != stage or sz: (self.st.get('auto') or {}).pop('told', None)       # V0.11 (B9 fix round): a step taken or undone ends its message
            if sz:
                self.st['auto'].update(sz); self.st['stage'] = stage
                self._ev('stage', f'שלב: {STAGE_HE[stage]}, ' + ('בחצי מהגודל כמו בסולם (לגודל המלא: אחרי 14 ימים בלי הפסד, בלחיצה שלך)' if sz['scale'] < 1. else 'בגודל המלא (14 ימים בחצי מהגודל בלי הפסד)'), push=True)
                self.save(); return dict(ok=True, stage=stage, scale=sz['scale'])
            self.st['stage'] = stage; self._ev('stage', f'שלב: {STAGE_HE[stage]}', push=True); self.save(); return dict(ok=True, stage=stage)

    def set_actions(self, open_=None, close=None, params=None, leverage=None, allow_2x=None, confirm2=None, deposit_usd=None):
        with self.lock:
            if deposit_usd is not None:
                try: self.cfg['deposit_usd'] = max(0., float(deposit_usd))
                except Exception: return dict(ok=False, error='סכום לא תקין')
            if open_ is not None: self.cfg['actions']['open'] = str(open_).strip()[:40]
            if close is not None: self.cfg['actions']['close'] = str(close).strip()[:40]
            if isinstance(params, dict): self.cfg['action_params'] = {k: dict(v) for k, v in params.items() if k in ('open', 'close') and isinstance(v, dict)}
            if leverage is not None:
                lv = int(leverage)
                if lv not in (1, 2): return dict(ok=False, error='מינוף 1 או 2 בלבד')
                if lv == 2 and not (allow_2x and (confirm2 or '').strip() == CONFIRM_2X): return dict(ok=False, error=f'למינוף 2 הקלד: {CONFIRM_2X}')
                self.cfg['leverage'] = lv; self.cfg['allow_2x'] = lv == 2
            self.st['actions_verified'] = False; self._ev('config', f"פעולות: {self.cfg['actions']}, מינוף {self.cfg['leverage']}x"); self.save()
            return dict(ok=True, cfg={k: self.cfg[k] for k in ('actions', 'action_params', 'leverage', 'allow_2x', 'deposit_usd')})

    def _params(self, kind, side, amount, px, cid=''):
        """The configured parameter template with {pair}, {side}, {amount}, {leverage}, {price} and {cid} filled in.
        9.9.3 (audit Z4): {cid} is a unique id of this attempt. Whether CEX.IO's margin actions accept a client id (and under which name) is not
        known to the bot; if the documentation names one, put it in the template (e.g. "clientOrderId": "{cid}") and a resent open cannot open twice.
        Without it, the guard is the bot's own: no second open until a read shows the first one did not happen."""
        t = (self.cfg.get('action_params') or {}).get(kind) or {}; v = dict(pair=self.cfg['pair'], side=side, amount=f'{amount:.8f}', leverage=str(int(self.cfg['leverage'])), price=f'{px:.1f}', cid=cid)
        return {k: (x.format(**v) if isinstance(x, str) else x) for k, x in t.items()}

    def test_position(self, confirm, amount=.0002, px=None):
        """Opens the smallest short and closes it at once, through the configured actions. Needs the margin confirmation."""
        with self.lock:
            if not _consent('margin_test', confirm): return dict(ok=False, error=_consent_err('margin_test'))
            a = self.cfg['actions']; api = self.api()
            if not api: return dict(ok=False, error='אין מפתח מרג\'ין')
            if not (a.get('open') and a.get('close')): return dict(ok=False, error='חסרים שמות הפעולות לפתיחה וסגירה')
            px = px or (self.plan or {}).get('px') or 0.; steps = []
            try:
                o = api.prv(a['open'], self._params('open', 'sell', amount, px)); steps.append(dict(step='פתיחה', ok=True, detail=str(o)[:300]))
                self._ev('test', f'פוזיציית בדיקה נפתחה ({amount} BTC)', push=True)
            except Exception as e:
                # 9.9.4: the reason in 'error' too (the page and the log showed nothing: 'test_position None' 14 times on a real install)
                steps.append(dict(step='פתיחה', ok=False, detail=str(e)[:300])); self.save()
                return dict(ok=False, steps=steps, error=f"הפתיחה נכשלה בפעולה {a['open']}: {str(e)[:200]}" + (' (הפעולה לא קיימת בשרת: ראה "גילוי פעולות")' if '404' in str(e) else ''))
            try:
                c = api.prv(a['close'], self._params('close', 'buy', amount, px)); steps.append(dict(step='סגירה', ok=True, detail=str(c)[:300]))
            except Exception as e:
                steps.append(dict(step='סגירה', ok=False, detail=str(e)[:300])); self._ev('error', 'סגירת פוזיציית הבדיקה נכשלה: סגור אותה באתר', push=True); self.save(); return dict(ok=False, error=f"הסגירה נכשלה בפעולה {a['close']}: {str(e)[:200]}. סגור את הפוזיציה באתר", steps=steps)
            try: li = self.rows(api.positions()); left = None if li is None else len(li)
            except Exception: left = None
            # 9.9.3 (audit Z3): the test passes only on a read that shows no position; 9.9.2 also passed a failed or unparsed read
            ok = left == 0 if self.safe('strict_parse', True) else left in (0, None)
            self.st['actions_verified'] = bool(ok); steps.append(dict(step='אחרי הסגירה: פוזיציות פתוחות', ok=ok, detail=str(left) if left is not None else 'לא ניתן לקרוא את הפוזיציות (או תשובה בצורה לא מוכרת)'))
            self._ev('test', 'פוזיציית בדיקה ' + ('עברה' if ok else 'נכשלה'), push=True); self.save()
            return dict(ok=ok, steps=steps, **({} if ok else dict(error='אחרי הסגירה הקריאה לא הראתה 0 פוזיציות: ' + str(steps[-1].get('detail'))[:120])))

    def discover(self, confirm, names=None, sleep=1.2):
        """8.2: which margin actions exist on this account, without opening, changing or closing anything (see DISCOVER_CONFIRM above)."""
        with self.lock:
            if not _consent('margin_discover', confirm): return dict(ok=False, error=_consent_err('margin_discover'), need_confirm=DISCOVER_CONFIRM)
            api = self.api()
            if not api: return dict(ok=False, error="אין מפתח מרג'ין")
            try: li0 = self.rows(api.positions())
            except Exception as e: return dict(ok=False, error=f'קריאת הפוזיציות נכשלה, לכן הגילוי לא רץ: {str(e)[:160]}')
            if li0 is None: return dict(ok=False, error='תשובת הפוזיציות בצורה לא מוכרת, לכן הגילוי לא רץ')
            n0 = len(li0)
            if n0: return dict(ok=False, error=f'יש {n0} פוזיציות פתוחות. הגילוי רץ רק כשאין אף פוזיציה פתוחה')
            rows = []; sent = 0
            for nm in (names or CANDIDATES):
                if BANNED.search(nm): rows.append(dict(name=nm, result='לא נשלח (שם שעלול לפעול על הכול או להזיז כסף)', sent=False)); continue
                try:
                    r = api.prv(nm, {}); sent += 1
                    rows.append(dict(name=nm, result='קיימת (ענתה בלי פרמטרים)', sent=True, detail=str(r)[:200]))
                except CX.CexError as e:
                    sent += 1; rows.append(dict(name=nm, result=classify(str(e), getattr(e, 'http', None)), sent=True, detail=str(e)[:200], http=getattr(e, 'http', None)))
                except Exception as e:
                    sent += 1; rows.append(dict(name=nm, result='לא ברור', sent=True, detail=f'{type(e).__name__}: {str(e)[:160]}'))
                if sleep: time.sleep(sleep)
            try: li1 = self.rows(api.positions()); n1 = None if li1 is None else len(li1)
            except Exception: n1 = None
            found = [r['name'] for r in rows if r['result'].startswith('קיימת')]
            # 9.9.4: only actions that can act (not get*/read ones): on a real account the old rule suggested getOpenPositions as the open action
            act = [x for x in found if not x.lower().startswith('get')]
            guess = dict(open=next((x for x in act if 'open' in x.lower() or x in ('placeOrder', 'newOrder', 'doNewOrder', 'createPosition', 'newPosition', 'placePosition')), ''),
                         close=next((x for x in act if 'close' in x.lower()), ''))
            hint = [r['name'] for r in rows if r.get('http') == 422]          # 422 = the action exists but the call had no parameters
            self.st['discovery'] = dict(t=self.clock(), when=time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())), rows=rows, found=found, sent=sent,
                                        positions_after=n1, suggestion=guess, needs_params=hint)
            self._ev('discover', f"גילוי פעולות: {sent} שמות נשלחו בלי פרמטרים, {len(found)} קיימות" + (f'. אזהרה: אחרי הגילוי יש {n1} פוזיציות פתוחות' if n1 else ''), push=True)
            self.save()
            return dict(ok=True, rows=rows, found=found, positions_after=n1, suggestion=guess, needs_params=hint)

    # ---- the loop
    def run(self):
        while not self.stop:
            try: self.step()
            except Exception: self.log('margin step', traceback.format_exc()[-500:])
            time.sleep(float(self.cfg['poll_sec']))

    def read(self):
        api = self.api()
        if not api: self.st['positions'] = dict(ok=False, detail='אין מפתח', t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))); return
        try:
            d = api.positions(); li = self.rows(d)
            if li is None:                     # 9.9.3 (audit Z3): an answer the bot cannot read is a failed read, not 'no positions'
                self.st['positions'] = dict(ok=False, ts=self.clock(), n=None, detail=f'תשובה בצורה לא מוכרת: {str(d)[:120]}', t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), **self._fails()); return
            self.st['positions'] = dict(ok=True, ts=self.clock(), n=len(li), rows=li[:20], detail=f'{len(li)} פוזיציות פתוחות', t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())))
        except Exception as e: self.st['positions'] = dict(ok=False, detail=str(e)[:200], t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), **self._fails())

    def _fails(self):
        """9.9.3 batch C7: failed reads in a row and since when (kept on the positions record), for the read lock's grace."""
        prev = self.st.get('positions') or {}
        if prev.get('ok') or not prev: return dict(fails=1, fail_since=self.clock())
        return dict(fails=int(prev.get('fails') or 1) + 1, fail_since=float(prev.get('fail_since') or self.clock()))

    def _read_waits(self):
        """9.9.3 batch C7 (review): True while a failed getPositions read is not yet a reason to close and leave live. One failed read (a
        timeout, an answer in an unknown shape) closed the real short at once in 9.9.2 and 9.9.3 before C7, although a booked short is given
        up only after gone_reads fresh reads show nothing. Now the read lock closes only after read_fail_close_n failed reads in a row that
        span read_fail_close_s seconds; until then nothing new is opened (a new short needs a good read) and the reads go on.
        read_fail_close_s 0 = the 9.9.2 behaviour."""
        s_ = float(self.safe('read_fail_close_s', 0) or 0); P_ = self.st.get('positions') or {}
        if s_ <= 0 or P_.get('ok') or 'fails' not in P_: return False          # no key, or never read: not a read failure to wait out
        n_ = max(1, int(self.safe('read_fail_close_n', 3) or 1))
        return not (int(P_.get('fails') or 1) >= n_ and self.clock() - float(P_.get('fail_since') or self.clock()) >= s_)

    def step(self):
        with self.lock:
            if self.clock() - self._read_t >= 60: self._read_t = self.clock(); self.read()
            if self.st['stage'] == 'live': self._reconcile()
            px = (self.plan or {}).get('px')
            if self.st['stage'] in ('paper', 'live') and px and self.st.get('paper'): self._paper(float(px))      # 9.9.19: the paper short keeps running beside the real one, so the two can be compared
            if self.st['stage'] == 'live':
                if self.safe('fresh_checks', True):
                    # 9.9.3 (audit Z7, Z5): live runs every step, also without a fresh price, so a pending close is retried; a stale plan or
                    # price opens nothing and gives no loss-cap verdict
                    lp, px_ok, plan_ok, why = self._freshness(); self._live(lp, bool(px_ok and plan_ok), why, px_ok=px_ok)
                elif px: self._live(float(px))
            self._publish(); self.save()

    def _paper(self, px):
        P = self.st['paper']; w, why = self.wanted(); fee = float(self.cfg['fee']); now = self.clock(); day = time.strftime('%Y-%m-%d', time.gmtime(now))
        if P.get('day') and P['day'] != day and P['short_btc'] > 0:          # daily rollover on the borrowed bitcoin's value
            cost = P['short_btc'] * px * float(self.cfg['rollover_day_pct']) / 100; P['usd'] -= cost; P['rollover'] += cost
        P['day'] = day
        eq = P['usd'] - P['short_btc'] * px if P['short_btc'] > 0 else P['usd']
        want_btc = w * eq / px if eq > 0 else 0.; d = want_btc - P['short_btc']
        rb_, rf_ = self.risk_block()
        if d > 0 and (rb_ or rf_ < 1.):                                    # 9.9.3 batch C5: the Risk Authority blocks or shrinks a new short (never a cover)
            d = 0. if rb_ else d * rf_
            if rb_ and P.get('_risk_note') != P.get('day'): P['_risk_note'] = P.get('day'); self._ev('skip', 'נייר: שורט חדש לא נפתח (רשות הסיכון)')
        if abs(d) * px >= 10 and (P['short_btc'] == 0 or want_btc == 0 or abs(d) / max(P['short_btc'], 1e-12) > .25):
            if d > 0: P['usd'] += d * px * (1 - fee); P['short_btc'] += d; P['fees'] += d * px * fee; P['entry'] = px if not P.get('entry') else P['entry']; P['opened'] = P.get('opened') or now
            else: P['usd'] -= -d * px * (1 + fee); P['short_btc'] -= -d; P['fees'] += -d * px * fee
            if P['short_btc'] <= 1e-10: P['short_btc'] = 0.; P['entry'] = None; P['opened'] = None
            P['trades'] = (P['trades'] + [dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now)), side='שורט' if d > 0 else 'כיסוי', btc=round(abs(d), 8), px=round(px, 1), why=why)])[-200:]
            self._ev('paper', f"נייר: {'פתיחת שורט' if d > 0 else 'כיסוי'} {abs(d):.6f} BTC ב-{px:,.1f}$ ({why})")
        eq = P['usd'] - P['short_btc'] * px
        if not P['equity'] or now - P['equity'][-1][0] >= 3600: P['equity'] = (P['equity'] + [[int(now), round(eq, 4), round(px, 1)]])[-2000:]
        P['now'] = dict(equity=round(eq, 4), pnl_pct=round((eq / P['start'] - 1) * 100, 2), wanted=w, why=why)

    def _live(self, px, fresh=True, stale_why='', px_ok=None):
        L = self.st['live']; S = self.safe; self._px_step = None if px is None else float(px)
        has_plan = bool(self.plan) or not S('plan_wait', True)
        bad = [c for c in self.checks() if not c['ok']]
        if bad and not has_plan:
            # 9.9.3 batch C7 (review): after a restart the margin thread steps before the first bar's plan; the lock 'approved short rule'
            # comes from the plan, so it is not judged (and nothing is closed for it) until a plan arrives
            bad = [c for c in bad if c.get('id') != 'lab']
        if bad and self._read_waits():
            bad = [c for c in bad if c.get('id') != 'read']
            if L.get('_read_note') != (self.st.get('positions') or {}).get('fail_since'):
                L['_read_note'] = (self.st.get('positions') or {}).get('fail_since')
                self._ev('warn', f"קריאת החשבון נכשלה ({str((self.st.get('positions') or {}).get('detail') or '')[:80]}). השורט (אם יש) נשאר פתוח ומנוהל ולא נפתח שורט חדש; "
                                 f"הנעילה תיסגר רק אחרי {int(S('read_fail_close_n', 3) or 1)} קריאות כושלות ברצף במשך {float(S('read_fail_close_s', 0) or 0)/60:.0f} דקות", push=True)
        if bad:
            self._close_live('נעילה נסגרה: ' + bad[0]['name'])
            if L.get('pos'): return               # 9.9.2: the short is still open (the close failed): stay live and try again next step
            if L.get('open_attempt') and S('open_confirm', True): return      # 9.9.3: an open not yet confirmed either way: stay until a read settles it
            if S('leave_retry', True): L['leaving'] = None
            self.st['stage'] = 'paper' if self.st.get('paper') else 'read'; self._ev('stage', 'חזרה מכסף אמיתי: ' + bad[0]['name'], push=True); return
        if L.get('leaving') and S('leave_retry', True):
            # 9.9.3 (audit Z5): leaving live was asked while the close failed: close again every step (after a fresh read), open nothing, leave once closed
            if L.get('pos'): self._close_live('יציאה ממצב כסף אמיתי (ניסיון חוזר)')
            if not L.get('pos') and not L.get('open_attempt'):
                to = L['leaving'].get('to') or ('paper' if self.st.get('paper') else 'read'); L['leaving'] = None; self.st['stage'] = to
                self._ev('stage', f'השורט נסגר; עבר לשלב: {STAGE_HE.get(to, to)}', push=True)
            return
        w, why = self.wanted(); api = self.api(); a = self.cfg['actions']
        if L.get('halted'):                                  # 9.9.2: a halt with an open short keeps trying to close it (9.9.1 left it open and unmanaged)
            if L.get('pos'): self._close_live('עצירה: ניסיון חוזר לסגור')
            if not L.get('pos') and not (L.get('open_attempt') and S('open_confirm', True)):
                self.st['stage'] = 'paper' if self.st.get('paper') else 'read'; self._ev('stage', 'אין שורט פתוח; יצא מכסף אמיתי אחרי העצירה', push=True)
            return
        cap_ok = fresh if (px_ok is None or not S('caps_on_fresh_px', True)) else bool(px_ok)
        if px is None or not cap_ok:
            # 9.9.3 (audit Z7): no fresh price: nothing new is opened and the loss caps are not judged on an old price; a close the plan
            # already asked for still goes (it only lowers risk)
            nk = re.sub(r'\d+', '#', stale_why or '-')                         # one message per kind of staleness, not per minute of age
            if L.get('_stale_note') != nk: L['_stale_note'] = nk; self._ev('pause', f"מרג'ין בכסף אמיתי מושהה: {stale_why or 'אין מחיר טרי'}. לא נפתח שורט, ותקרות ההפסד לא נבדקות עד שיחזור מחיר טרי", push=True)
            if w == 0 and L.get('pos') and has_plan: self._close_live('התוכנית יצאה משורט')
            return
        px = float(px)
        pos = L.get('pos'); eq = self.live_equity(px)
        day = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        if L.get('start_equity') is None and eq: L['start_equity'] = eq
        if L.get('day') != day: L['day'] = day; L['day_start'] = eq
        if eq and L.get('day_start') and (eq / L['day_start'] - 1) * 100 <= -float(self.cfg['max_loss_day_pct']): self._halt(f"הפסד יומי מעל {self.cfg['max_loss_day_pct']}%"); return
        if eq and L.get('start_equity') and (eq / L['start_equity'] - 1) * 100 <= -float(self.cfg['max_loss_total_pct']): self._halt(f"הפסד כולל מעל {self.cfg['max_loss_total_pct']}%"); return
        if not fresh:
            # 9.9.3 batch C7 (review): the price is fresh (the caps above were judged on it) but the plan is stale, its data quality is
            # blocked, or no plan came yet: no new short; a close the plan asked for still goes
            nk = 'c7:' + re.sub(r'\d+', '#', stale_why or '-')
            if L.get('_stale_note') != nk: L['_stale_note'] = nk; self._ev('pause', f"מרג'ין בכסף אמיתי: לא נפתח שורט חדש ({stale_why or 'התוכנית לא טרייה'}). תקרות ההפסד נבדקות על המחיר החי", push=True)
            if w == 0 and pos and has_plan: self._close_live('התוכנית יצאה משורט')
            return
        if L.get('_stale_note'): L['_stale_note'] = None; self._ev('resume', "מרג'ין: מחיר ותוכנית טריים שוב")
        if w > 0 and not pos and eq and getattr(self, '_halt_now', None): return      # 9.9.3: the general stop was pressed; halt() follows
        if w > 0 and not pos and eq:
            # 9.9.2: open only when a fresh read of the exchange shows no position, and never again while an earlier open is unconfirmed
            P_ = self.st.get('positions') or {}
            if L.get('open_attempt'):
                if S('open_confirm', True): return               # 9.9.3 (audit Z4): cleared only by a read open_timeout_s after it (see _reconcile)
                if self.clock() - float(L['open_attempt'].get('t') or 0) < 600: return
            if float(P_.get('ts') or 0) <= float(L.get('last_act_t') or 0) + 2: self._read_t = 0; return      # wait for a read made after the last action
            if not P_.get('ok') or P_.get('n'):
                if L.get('_skip_note') != P_.get('t'): L['_skip_note'] = P_.get('t'); self._ev('skip', 'שורט לא נפתח: אין קריאה תקינה של החשבון, או שיש בו כבר פוזיציה')
                return
            rb_, rf_ = self.risk_block()
            if rb_:                                                             # 9.9.3 batch C5: no new short while the Risk Authority blocks entries
                if L.get('_risk_note') != day: L['_risk_note'] = day; self._ev('skip', 'שורט לא נפתח: רשות הסיכון חוסמת כניסות חדשות', push=True)
                return
            amt = round(w * eq / px * rf_, 6)                                   # notional = w x equity; leverage only sets how much margin is held
            cid = f"mg{re.sub(r'[^A-Za-z0-9]', '', self.name)[:8]}o{int(self.clock() * 1000)}"
            L['open_attempt'] = dict(btc=amt, entry=px, t=self.clock(), cid=cid); L['last_act_t'] = self.clock(); L['zero_reads'] = 0
            try: o = api.prv(a['open'], self._params('open', 'sell', amt, px, cid))
            except Exception as e:
                self._read_t = 0
                if isinstance(e, CX.CexError) and getattr(e, 'not_sent', False):      # 9.9.3: never sent (local rate budget): nothing to confirm
                    L['open_attempt'] = None; self._ev('skip', 'פתיחת השורט לא נשלחה (תקציב הקריאות לבורסה נגמר); תנוסה שוב'); return
                self._ev('error', f'פתיחת השורט לא אושרה ({str(e)[:120]}); לא תישלח פתיחה נוספת עד שקריאת החשבון תראה אם היא קרתה'
                         + (f" (לפחות {int(float(S('open_timeout_s', 600) or 0) / 60)} דקות)" if S('open_confirm', True) else ''), push=True); return
            L['pos'] = dict(btc=amt, entry=px, t=self.clock(), raw=str(o)[:200], cid=cid); L['open_attempt'] = None; self._ev('live', f'שורט נפתח: {amt} BTC ב-{px:,.1f}$ ({why})', push=True)
        elif w == 0 and pos: self._close_live('התוכנית יצאה משורט')

    def live_equity(self, px):
        """Deposit you entered, plus the realized results of closed shorts, plus the open short's result at this price."""
        L = self.st['live']; pos = L.get('pos'); dep = float(self.cfg.get('deposit_usd') or 0)
        if dep <= 0 or px is None: return None
        return dep + float(L.get('realized') or 0) + ((pos['entry'] - px) * pos['btc'] if pos else 0.)

    def _close_live(self, why):
        L = self.st['live']; pos = L.get('pos')
        if not pos: return
        if L.get('close_attempt') and self.safe('close_wait_read', True):
            # 9.9.3 (audit Z8): the last close failed or its answer was lost; it may have reached the exchange. It is sent again only once a read
            # made after it still shows the short (_reconcile then clears close_attempt); otherwise a resend could buy a second time
            self._read_t = 0; return
        try:
            px = self._px_step or (self.plan or {}).get('px') or pos['entry']
            cid = f"mg{re.sub(r'[^A-Za-z0-9]', '', self.name)[:8]}c{int(self.clock() * 1000)}"
            L['last_act_t'] = self.clock(); L['zero_reads'] = 0
            if self.safe('close_wait_read', True): L['close_attempt'] = dict(t=self.clock(), px=float(px), why=why, cid=cid)
            self.api().prv(self.cfg['actions']['close'], self._params('close', 'buy', pos['btc'], px, cid)); L['realized'] = float(L.get('realized') or 0) + (pos['entry'] - px) * pos['btc']; L['pos'] = None
            L['close_attempt'] = None; self._ev('live', f'שורט נסגר: {why}', push=True)
        except Exception as e:
            L['close_fails'] = int(L.get('close_fails') or 0) + 1         # 9.9.2: tried again every step; the message goes out at 1, 5, 20, 100 failures
            if self.safe('close_wait_read', True): self._read_t = 0          # 9.9.3: read the account at the next step to decide about a resend
            if isinstance(e, CX.CexError) and getattr(e, 'not_sent', False): L['close_attempt'] = None      # 9.9.3: never sent: may go again at once
            elif L.get('close_attempt'): L['close_attempt'].update(err=str(e)[:120], definite=bool(isinstance(e, CX.CexError) and e.definite()))
            if L['close_fails'] in (1, 5, 20, 100):
                nxt = 'הבוט ינסה שוב אחרי קריאת חשבון שמראה שהשורט עוד פתוח' if self.safe('close_wait_read', True) else 'הבוט ממשיך לנסות'
                self._ev('error', f"סגירת השורט נכשלה ({L['close_fails']} פעמים: {e}); {nxt}. אפשר לסגור באתר", push=True)
            return
        L['close_fails'] = 0

    def _halt(self, why):
        self._close_live(why); self.st['live']['halted'] = why
        # 9.9.2: the stage drops out of live only once the short is closed; with a short still open it stays live (halted) and step() keeps closing
        if not self.st['live'].get('pos') and not (self.st['live'].get('open_attempt') and self.safe('open_confirm', True)): self.st['stage'] = 'paper' if self.st.get('paper') else 'read'
        self._ev('halt', f'עצירה: {why}' + ('' if self.st['stage'] != 'live' else ' (השורט עוד פתוח או לא מאומת: הבוט ממשיך לנסות לסגור)'), push=True)

    def flag_halt(self, why=''):
        """9.9.3 (audit Z11, engine batch C3): the general stop marks this account first, without waiting for its lock; until halt() runs,
        _live opens no new short."""
        self._halt_now = why or 'עצירה'

    def halt(self, why):
        """9.9.2: the stop from the page (and the general stop): closes the live short and stops new ones."""
        with self.lock:
            if self.st['stage'] == 'live': self._halt(why)
            self._halt_now = None
            self.save(); return dict(ok=True)

    def _reconcile(self):
        """9.9.2: the bot's books of the live short against the exchange's positions (9.9.1 never compared them).
        9.9.3 (audit Z3-Z6, Z8): each read counts once; a booked short is given up only after gone_reads fresh reads in a row show nothing
        (and kept and managed until then); an unconfirmed open is cleared only by such reads made open_timeout_s after it; a failed close
        may be sent again only after a fresh read still shows the short; and a halted bot keeps comparing, so a short closed on the website
        lets it leave live."""
        L = self.st['live']; P_ = self.st.get('positions') or {}; S = self.safe
        if not S('gone_reads', 0) and not S('halted_reconcile', True):
            return self._reconcile_992()
        ts = float(P_.get('ts') or 0)
        if not P_.get('ok') or ts <= float(L.get('last_act_t') or 0) + 2: return      # only a read made after the bot's last action counts
        if L.get('halted') and not S('halted_reconcile', True): return
        if L.get('seen_ts') == ts: return                                            # the same read, seen at an earlier step
        L['seen_ts'] = ts
        n = int(P_.get('n') or 0); att = L.get('open_attempt'); pos = L.get('pos'); need = max(1, int(S('gone_reads', 1) or 1))
        L['zero_reads'] = 0 if n else int(L.get('zero_reads') or 0) + 1
        if n:
            if L.get('close_attempt'): L['close_attempt'] = None; self._ev('live', 'קריאת החשבון מראה שהשורט עוד פתוח אחרי סגירה שלא אושרה; הבוט ינסה לסגור שוב')
            if not pos and att:
                L['pos'] = dict(btc=att['btc'], entry=att['entry'], t=att['t'], raw='אומת מקריאת החשבון', cid=att.get('cid')); L['open_attempt'] = None; self._ev('live', 'השורט שפתיחתו לא אושרה נמצא בחשבון ונרשם', push=True)
            elif not pos and not L.get('halted'): self._halt('בחשבון המרג\'ין יש פוזיציה שהבוט לא פתח')
            return
        if pos and L['zero_reads'] >= need:
            ca = L.get('close_attempt')
            if ca and not ca.get('definite'):          # our own close, whose answer was lost, most likely happened: booked at the price it was sent at
                L['realized'] = float(L.get('realized') or 0) + (pos['entry'] - float(ca['px'])) * pos['btc']; L['pos'] = None; L['close_attempt'] = None; L['close_fails'] = 0
                self._ev('live', f"שורט נסגר: {ca.get('why')}. הסגירה לא אושרה ({ca.get('err') or 'אין תשובה'}), אבל {need} קריאות חשבון רצופות אחריה לא מראות פוזיציה; "
                                 f"נרשם כסגור במחיר הניסיון {float(ca['px']):,.1f}$ (משוער)", push=True)
            elif ca:        # the exchange refused our close, and the short is gone anyway: closed outside the bot
                L['pos'] = None; L['close_attempt'] = None; L['close_fails'] = 0
                txt = f"השורט נסגר מחוץ לבוט (באתר או בחיסול): הבורסה דחתה את הסגירה ({ca.get('err')}) ו-{need} קריאות רצופות לא מראות פוזיציה. התוצאה לא נרשמה (המחיר לא ידוע)"
                if L.get('halted'): self._ev('live', txt, push=True)
                else: self._halt(txt)
            else:
                L['pos'] = None
                if L.get('halted'): self._ev('live', f"השורט שברשומות לא נמצא בחשבון ב-{need} קריאות רצופות (נסגר באתר או חוסל?); הוסר מהרשומות", push=True)
                else: self._halt(f'השורט של הבוט לא נמצא בחשבון ב-{need} קריאות רצופות (נסגר באתר או חוסל?)')
        elif pos and L['zero_reads'] < need:
            if L['zero_reads'] == 1 and not L.get('close_attempt'): self._ev('warn', f'קריאת החשבון לא מראה את השורט שברשומות; הוא נשאר ברשומות ומנוהל עד {need} קריאות רצופות כאלה')
            self._read_t = 0                                                           # read again at the next step, not a minute later
        elif att and L['zero_reads'] >= need and ts >= float(att.get('t') or 0) + float(S('open_timeout_s', 600) or 0):
            L['open_attempt'] = None; self._ev('live', 'הפתיחה שלא אושרה לא קרתה (קריאות החשבון אחרי זמן ההמתנה לא מראות פוזיציה); אפשר לנסות שוב')
        elif att and not S('open_confirm', True): L['open_attempt'] = None

    def _reconcile_992(self):
        L = self.st['live']; P_ = self.st.get('positions') or {}
        if not P_.get('ok') or L.get('halted') or float(P_.get('ts') or 0) <= float(L.get('last_act_t') or 0) + 2: return
        n = int(P_.get('n') or 0); att = L.get('open_attempt')
        if n and not L.get('pos') and att:
            L['pos'] = dict(btc=att['btc'], entry=att['entry'], t=att['t'], raw='אומת מקריאת החשבון'); L['open_attempt'] = None; self._ev('live', 'השורט שפתיחתו לא אושרה נמצא בחשבון ונרשם', push=True)
        elif n and not L.get('pos'): self._halt('בחשבון המרג\'ין יש פוזיציה שהבוט לא פתח')
        elif not n and L.get('pos'):
            L['pos'] = None; self._halt('השורט של הבוט לא נמצא בחשבון (נסגר באתר או חוסל?)')
        elif not n and att: L['open_attempt'] = None

    def resume(self):
        with self.lock: self.st['live']['halted'] = None; self._ev('resume', 'תקרות ההפסד אופסו ידנית', push=True); self.save(); return dict(ok=True)

    def _publish(self):
        k = self.keys(); m = lambda s: (s[:4] + '…' + s[-2:]) if s and len(s) > 8 else ('מוגדר' if s else '')
        w, why = self.wanted()
        self.status = dict(name=self.name, label=self.label, kind='margin', stage=self.st['stage'], stage_he=STAGE_HE[self.st['stage']], key=m(k.get('margin_key', '')), positions=self.st.get('positions'),
                           paper=self.st.get('paper'), live=self.st.get('live'), auto=self.auto_status(), checks=self.checks(), wanted=w, why=why, cfg={x: self.cfg[x] for x in ('leverage', 'allow_2x', 'actions', 'action_params', 'short_share', 'rollover_day_pct', 'max_loss_day_pct', 'max_loss_total_pct', 'deposit_usd')}, live_equity=self.live_equity(float((self.plan or {}).get('px') or 0) or 1.),
                           liq_distance=self.liq_distance(), events=self.st['events'][-40:][::-1], confirm_text=CONFIRM_MARGIN, confirm_2x=CONFIRM_2X, plan_t=(self.plan or {}).get('t'),
                           discovery=self.st.get('discovery'), discover_confirm=DISCOVER_CONFIRM, candidates=len(CANDIDATES))
