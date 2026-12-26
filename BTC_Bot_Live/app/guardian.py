#!/usr/bin/env python3
"""V0.06 (the research: one process does everything, so a hang in a study can leave an order of the bot on the exchange that nobody manages):
the guardian. A small process of its own, started by START_WINDOWS.cmd beside the engine, with almost nothing in memory.

Every minute it reads two things the engine writes: state/heartbeat.csv (a line a minute while the engine runs) and the decision record
(state/decisions/YYYY-MM.jsonl, a line per decided 5-minute bar). When the real account is live and either
  - the engine stopped writing its heartbeat for 20 minutes (it crashed, or the computer slept and woke), or
  - the heartbeat goes on but no bar was decided for 20 minutes (the decision loop hangs),
it cancels the bot's resting BUY orders on the exchange (the ones that add risk; sells, take-profits and stops stay: they only reduce it),
once per episode, and sends a Telegram message. When the engine decides bars again, the episode ends; the engine then places again what
its plan still wants. It never places an order and never sells.

V0.11 (S0-16, guardian.watch_executor, default on): each live account's executor stamps <its folder>/step_ok after every step that ran to
its end (at most every 30 s). When that stamp is older than stall_min while the engine itself is alive (its steps raise every time, or the
executor hangs), the guardian cancels that account's resting buys the same way, once per episode per account, with a message. A stamp is
judged only once it was written after the engine's last start (state/port.txt), since after a start the executors begin only when the
history is loaded. Off = V0.10 (the engine's heartbeat and decisions only).

V0.11 (S0-26, guardian.money_ok, default on): a bar counts as decided only when its plan for real money was made: the account is listed in
the line's plans (the accounts whose plan carries this bar's cycle id), or, in a line that lists none, money_ok is true. Until V0.10 a bar
whose real-money plan failed ('partial', money_ok false) counted, so the guardian never saw a money path that failed every bar; and a
'failed' bar whose plans were delivered did not count. Each live account is judged on its own bars (a live account that gets its plans is
not touched because another account's plan fails). The time of a line is when it was written on this computer ('written'; the bar's label
follows the exchange's clock). When the newest lines hold no decided bar the record is read on backwards (this month's file, then the one
before) until one is found or the lines reach stall_min + 6 minutes back: V0.10 read only the newest 16 KB of the newest file and took
"none there" as "no stall" (after about 20 failed bars, and on the 1st of a month). Each live account is handled once per its own episode,
which ends when it gets its plans again (a 'resumed' record with acct), also while another account's episode goes on; a stop of the whole
engine (its heartbeat) cancels in every live account once per such stop, whatever was cancelled before, and ends when the engine runs again
('resumed', what 'engine'); while some accounts get no plans, the executors of the others stay watched (watch_executor). Off = V0.10 (one
episode for everything, ended only when every bar is decided again).
V0.11 (S0-27, guardian.hb_needs_decision, default on): a heartbeat older than stall_min is no stall while every live account still gets a
fresh plan for real money written after the heartbeat stopped (within the last 11 minutes): the engine runs (its minute tasks shared the
heartbeat's thread until V0.11). Said once (a record and Telegram); nothing is cancelled. Off = V0.10 (a stale heartbeat alone cancels).

Settings (config.json "guardian"): on (true), stall_min (20), dry (false: true only records what it would cancel), watch_executor (true),
money_ok (true), hb_needs_decision (true).
One guardian per folder (state/guardian.lock); it ends when the folder was moved to a newer version (MOVED_TO.txt) or state/guardian.stop
exists. Its record: state/guardian.jsonl."""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.environ.get('BOT_HOME') or os.path.dirname(HERE)
sys.path.insert(0, HERE)
DEF = dict(on=True, stall_min=20, dry=False, every_s=60, watch_executor=True,
           money_ok=True,               # V0.11 (S0-26): a bar is decided only when the account's plan for real money was made; off: status ok/partial (V0.10)
           hb_needs_decision=True)      # V0.11 (S0-27): a stale heartbeat is no stall while fresh plans for real money are written; off: V0.10
HB_PROOF_S = 660                        # V0.11 (S0-27): a plan written this recently (two bars and a minute) proves the engine runs


def _now(): return time.time()
_mono = time.monotonic                 # V0.11 (release check): how long to wait is not measured with a clock that can be set back


def last_heartbeat(home):
    p = os.path.join(home, 'state', 'heartbeat.csv')
    try:
        with open(p, 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 256)); tail = f.read().decode('utf-8', 'replace').strip().splitlines()
        return float(tail[-1]) if tail else None
    except Exception: return None


def _ts(x):
    import calendar
    return float(calendar.timegm(time.strptime(x, '%Y-%m-%dT%H:%M:%SZ')))


def line_time(r):
    """V0.11 (S0-26): when a decision line was written, on this computer's clock ('written', set by DecisionLog.append); a line without it:
    its bar (the bar's label follows the exchange's clock, which may be off from this computer's by up to an hour)"""
    try: return _ts(r['written'])
    except Exception: return _ts(r['bar'])


def decided(r, money=True, acct=None):
    """V0.11 (S0-26, guardian.money_ok): was the plan for real money made in this bar (for the account acct)? The line's plans list the
    accounts whose plan carries this bar's cycle id: acct counts when it is there. A line that lists none: money_ok true (a writer before
    9.9.3, without money_ok: status 'ok'). So 'partial' with money_ok false (live_plan failed) is not decided, and 'failed' after the plans
    were delivered is. money=False: V0.10's rule (status ok or partial)."""
    if not money: return r.get('status') in ('ok', 'partial')
    p = r.get('plans')
    if acct is not None and isinstance(p, dict) and p: return acct in p
    m = r.get('money_ok')
    return m is True or (m is None and r.get('status') == 'ok')


def _lines_back(path, chunk=16384):
    """the lines of a file, newest first, read backwards in chunks (a month's file holds up to ~9000 lines)"""
    with open(path, 'rb') as f:
        f.seek(0, 2); pos = f.tell(); rest = b''
        while pos > 0:
            n = min(chunk, pos); pos -= n; f.seek(pos); buf = f.read(n) + rest; parts = buf.split(b'\n')
            rest = parts[0] if pos > 0 else b''
            for x in reversed(parts[1:] if pos > 0 else parts):
                if x.strip(): yield x.decode('utf-8', 'replace')


def decision_scan(home, accts=(None,), back_s=None, now=None):
    """V0.11 (S0-26): {acct: (t, found)}. found: t is when the newest line decided for acct (decided() above) was written. Not found: no such
    line within back_s seconds before now or in the newest two month files; t is then the oldest line read (no decision since at least then),
    None when there is no line at all. Read backwards; the common case reads one chunk of the newest file."""
    d = os.path.join(home, 'state', 'decisions'); now = time.time() if now is None else now
    out = {}; left = list(dict.fromkeys(accts)); oldest = None
    try: fs = sorted((x for x in os.listdir(d) if x.endswith('.jsonl')), reverse=True)[:2]
    except Exception: fs = []
    for fn in fs:
        if not left or (back_s is not None and oldest is not None and oldest < now - back_s): break
        try:
            for x in _lines_back(os.path.join(d, fn)):
                try: r = json.loads(x); t = line_time(r)
                except Exception: continue
                for a in [a for a in left if decided(r, True, a)]: out[a] = (t, True); left.remove(a)
                oldest = t if oldest is None else min(oldest, t)
                if not left or (back_s is not None and oldest < now - back_s): break
        except Exception: continue
    for a in left: out[a] = (oldest, False)
    return out


def last_decision(home, money=False, back_s=None, now=None, acct=None):
    """The time of the newest decided bar, or None when there is no decision record.
    money=False: V0.10 (status ok or partial, its bar, in the newest 16 KB of the newest month's file; None when none is there).
    money=True (V0.11, guardian.money_ok): decision_scan() (when it was written; or the bound: the oldest line read)."""
    if money: return decision_scan(home, (acct,), back_s=back_s, now=now)[acct][0]
    d = os.path.join(home, 'state', 'decisions')
    try:
        fs = sorted(x for x in os.listdir(d) if x.endswith('.jsonl'))
        if not fs: return None
        with open(os.path.join(d, fs[-1]), 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 16384)); lines = f.read().decode('utf-8', 'replace').strip().splitlines()
        for x in reversed(lines):
            try:
                r = json.loads(x)
                if r.get('status') in ('ok', 'partial'):
                    import calendar
                    return float(calendar.timegm(time.strptime(r['bar'], '%Y-%m-%dT%H:%M:%SZ')))
            except Exception: continue
    except Exception: pass
    return None


def live_accounts(home):
    """(name, folder, keys file) of every account whose mode is live"""
    out = []; sd = os.path.join(home, 'state')
    try:
        for fn in sorted(os.listdir(sd)):
            if not (fn == 'live' or fn.startswith('live_')) or not os.path.isdir(os.path.join(sd, fn)): continue
            try: st = json.load(open(os.path.join(sd, fn, 'state.json'), encoding='utf-8'))
            except Exception: continue
            if st.get('mode') != 'live': continue
            name = 'main' if fn == 'live' else fn[5:]
            out.append((name, os.path.join(sd, fn), os.path.join(home, 'secrets', 'cex_keys.json' if name == 'main' else f'cex_keys_{name}.json')))
    except Exception: pass
    return out


def step_ok_at(folder):
    """V0.11 (S0-16): when this account's executor last finished a step (the mtime of its step_ok stamp); None when it never wrote one"""
    try: return os.path.getmtime(os.path.join(folder, 'step_ok'))
    except OSError: return None


def engine_started(home):
    """V0.11 (S0-16): when the engine last started (state/port.txt is written once at each start, before the executors run); None = unknown"""
    try: return os.path.getmtime(os.path.join(home, 'state', 'port.txt'))
    except OSError: return None


def is_open(o):
    """does the exchange still work this order? (a list of open orders can hold one that was just cancelled or filled)"""
    return str(o.get('status') or '').upper() in ('NEW', 'PARTIALLY_FILLED', 'PENDING_NEW', 'OPEN', '')


def risky(o):
    """an order of the bot that adds risk: a buy the bot sent (clientOrderId 'bl...'); sells, stops and website orders stay"""
    cid = str(o.get('clientOrderId') or o.get('cid') or ''); side = str(o.get('side') or '').upper()
    return cid.startswith('bl') and side == 'BUY' and is_open(o)


FIXED_TEXT = '🛡 השומר של הבוט מצא תקלה במסחר בכסף אמיתי וטיפל בה. הפרטים לא נכללים כאן, כי מנקה הטקסט לא פעל. פתח את דף הבקרה, ובדוק את הפקודות באתר הבורסה.'


class Guardian:
    def __init__(self, home=HOME, cfg=None, api_factory=None, notify=None, clock=_now):
        self.home = home; self.cfg = dict(DEF); self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF}); self.clock = clock
        self.api_factory = api_factory; self.notify = notify; self.episode = None; self.xep = {}      # V0.11: the executor episodes, per account
        self.ep_accts = {}; self.ep_wide = None; self.stall_accts = None; self.hb_only = None; self.hb_noted = False      # V0.11 (S0-26, S0-27)
        self.bad = []
        try: self._registry()
        except Exception: pass

    def _registry(self):
        """V0.11 stage 1 (MB1A, M1, enforce.registry): the guardian's settings checked against their declaration (policy.py) once at the
        start: each invalid value is recorded (guardian.jsonl, ev bad_value) and left as it is, except an every_s that is not a positive
        number (0 or less made a loop with no pause), which takes the default. Off = V0.10/stage 0."""
        import policy as PL
        en = self._conf().get('enforce') or {}; m = PL.mode(en, 'registry')
        if m == 'off': return
        self.bad = PL.check_values('guardian.', self.cfg)
        for k, v, c, e in self.bad:
            self._rec(ev='bad_value', key=k, value=str(v)[:40], code=c, would=m == 'shadow')
            if k == 'every_s' and m == 'on' and not ((PL._num(v) or 0) > 0): self.cfg['every_s'] = DEF['every_s']

    def _demand(self, folder, cause, why):
        """V0.11 stage 1 (MB1A, M7, enforce.guard_persist): a stall the guardian sees is also a demand in the account's own file
        (demands_guardian.jsonl), re-appended every step while it holds (TTL: 3 of its own periods); the executor applies it before its next
        order (a record while the trading states, M3, are not built). It only adds a restriction; it never lifts one."""
        try:
            import policy as PL, tradestate as TS
            if PL.mode(self._conf().get('enforce'), 'guard_persist') != 'on': return None
            return TS.demand(folder, 'guardian', cause, ttl_s=3 * float(self.cfg.get('every_s', 60) or 60), kind='integrity', why=why, now=self.clock())
        except Exception: return None

    def _conf(self):
        """the settings as the engine reads them (V0.11 S2D fix round): config.json, over it the enforce keys changed on the page
        (state/enforce_set.json, for every key the guardian uses), and over it the credentials of secrets/ops.json, which are read whenever that
        file exists (where they are kept is not a check). A page's file that cannot be read: the configured values, and one record"""
        try:
            import confload as CFL          # V0.11 (release check): a config.json that cannot be read: the settings the engine runs on (its last good copy)
            c = CFL.load(os.path.join(self.home, 'config.json'), os.path.join(self.home, CFL.KEEP), write=False)[0]
        except Exception: c = {}
        if not isinstance(c, dict): c = {}
        p = os.path.join(self.home, 'state', 'enforce_set.json')
        try:
            import policy as PL
            if os.path.exists(p):
                try:
                    with open(p, encoding='utf-8') as f: s = {k: x['v'] for k, x in json.load(f).items() if k in PL.ENFORCE and isinstance(x, dict) and 'v' in x}
                    c['enforce'] = dict(c.get('enforce') if isinstance(c.get('enforce'), dict) else {}, **s); self._set_bad = False
                except Exception as e:
                    if not self.__dict__.get('_set_bad'): self._set_bad = True; self._rec(ev='enforce_set_unreadable', error=type(e).__name__, he='המתגים שנקבעו בדף לא נקראו: בתוקף הערכים של config.json')
        except Exception: pass
        try:          # V0.11 stage 2 (S2D, X7 S4): the credentials the owner moved to secrets/ops.json (the engine reads them the same way)
            import security as SEC
            SEC.ops_merge(self.home, c)
        except Exception: pass
        return c

    def _clean(self, text, c):
        """V0.11 S2D fix round (X6): what the guardian sends or hands to the engine's outbox goes through the scrubber (privacy.py), as the engine's
        messages do. A critical message always goes out: when the scrubber cannot be loaded or fails, a fixed sentence without details goes instead"""
        try:
            import policy as PL
            if PL.mode(c.get('enforce'), 'privacy') == 'off': return text
        except Exception: pass
        try:
            import privacy as PRV
            def known():
                out = [c.get('telegram_token'), c.get('telegram_chat_id'), (c.get('ops') or {}).get('heartbeat_url')]
                for x in os.scandir(os.path.join(self.home, 'secrets')):
                    if not x.name.endswith('.json'): continue
                    try:
                        with open(x.path, encoding='utf-8') as f: o = json.load(f)
                        out += [str(v) for v in (o.values() if isinstance(o, dict) else ()) if isinstance(v, (str, int)) and not isinstance(v, bool) and len(str(v)) > 5]
                    except Exception: continue
                return out
            def amounts():
                out = []
                for _, d, _ in live_accounts(self.home):
                    try:
                        with open(os.path.join(d, 'state.json'), encoding='utf-8') as f: s = json.load(f)
                        out += [s.get('start_equity'), (s.get('core') or {}).get('btc'), (s.get('headroom_pub') or {}).get('equity')]
                    except Exception: continue
                return out
            P = PRV.Privacy(self.home, known=known, amounts=amounts); t = P.report(text)
            return FIXED_TEXT if t == PRV.REFUSED else t
        except Exception: return FIXED_TEXT

    def _tg(self, text):
        c = self._conf(); text = self._clean(text, c); ok = False
        if self.notify is not None: self.notify(text); return
        if c.get('telegram_token') and c.get('telegram_chat_id'):
            try:
                import urllib.request
                d = json.dumps({'chat_id': c['telegram_chat_id'], 'text': text}).encode()
                urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{c['telegram_token']}/sendMessage", d, {'Content-Type': 'application/json'}), timeout=15).read(); ok = True
            except Exception: pass
        if not ok and self._outbox_on(c):
            # V0.11 stage 1, batch F4 (FB-15): the guardian runs in its own process, often while the engine is down; a message it could not send
            # (no Telegram, or no answer) is kept for the engine's outbox (state/outbox_in.jsonl), which delivers it and shows it on every page
            try:
                with open(os.path.join(self.home, 'state', 'outbox_in.jsonl'), 'a', encoding='utf-8') as f:
                    f.write(json.dumps(dict(t=round(self.clock(), 1), kind='engine', text=text), ensure_ascii=False) + '\n')
            except Exception: pass

    def tripwire(self):
        """V0.11 stage 2 (S2D, X7 S3; enforce.security): the guardian's own look at every sub-account the key can see (its own reader and its own
        list): money or orders outside BTC and USD. A record in state/guardian.jsonl; the phone is told, at most once an hour for each asset. What it
        sees within an hour of the engine's own message waits (V0.11 S2D second fix round), and is told afterwards unless the engine's own list of told movements holds it (fix round FIND, S2D-D1). It stops nothing: the HALTED of an attested account waits for the enforced states (C9a)."""
        import policy as PL, security as SEC
        conf = self._conf()
        if PL.mode(conf.get('enforce'), 'security') == 'off': return None
        now = self.clock()
        if now - float(self.__dict__.get('_trip_t') or 0) < 600: return None
        self._trip_t = now; T = self.__dict__.setdefault('_trip', None) or SEC.Trip(self.home, 'guardian'); self._trip = T; out = []
        for name, d, kf in live_accounts(self.home):
            try:
                k = json.load(open(kf, encoding='utf-8')); seen, orders = SEC.read_all(self._api(k['key'], k['secret']), k['account_id'], now, T.since(name, now))
            except Exception as e: self._rec(ev='trip_error', acct=name, error=type(e).__name__); continue
            try: eng = json.load(open(os.path.join(self.home, 'state', 'security_trip_engine.json'), encoding='utf-8')).get(name) or {}
            except Exception: eng = {}
            for r in T.look(name, seen, orders, now, fee_ccy=(conf.get('ops') or {}).get('fee_currencies') or [], eng=eng):
                out.append(dict(r, acct=name)); self._rec(ev='trip', acct=name, level=r['level'], asset=r['asset'], what=r['what'], would='halt' if r['level'] == 'halt' else None)
                if r.get('tell'): self._tg(SEC.trip_text(name, r))
        return out

    def _outbox_on(self, c):
        """engine_safety.alert_outbox as the engine reads it (V0.11 F4 fix round): config.json, and over it the value set on the safety page
        (state/engine_safety_set.json); until this round only config.json, so turning it off on the page left the guardian keeping messages"""
        v = (c.get('engine_safety') or {}).get('alert_outbox', True) is not False
        try:
            x = (json.load(open(os.path.join(self.home, 'state', 'engine_safety_set.json'), encoding='utf-8')) or {}).get('alert_outbox')
            if isinstance(x, dict) and x.get('v') is not None: v = bool(x['v'])
        except Exception: pass
        return v

    def _rec(self, **r):
        r = dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), **r)
        try:
            with open(os.path.join(self.home, 'state', 'guardian.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False, default=str) + '\n')
        except Exception: pass
        return r

    def _api(self, key, secret):
        if self.api_factory is not None: return self.api_factory(key, secret)
        import cexapi as CX
        return CX.CexSpot(key, secret)

    def stalled(self):
        """None, or why the engine looks stalled. self.stall_accts: the live accounts it concerns (None: every live account).
        V0.11: guardian.money_ok (S0-26) judges each live account on its own decided bars; guardian.hb_needs_decision (S0-27) excuses a
        stale heartbeat while every live account still gets fresh plans for real money (self.hb_only: its minutes)."""
        now = self.clock(); lim = float(self.cfg['stall_min']) * 60; money = bool(self.cfg.get('money_ok', True)); hbx = bool(self.cfg.get('hb_needs_decision', True))
        hb = last_heartbeat(self.home); self.stall_accts = None; self.hb_only = None
        if hb is None: return None                               # never ran here: nothing to guard
        names = [x[0] for x in live_accounts(self.home)] or [None]          # None: no live account (the line's money_ok)
        scan = decision_scan(self.home, names, back_s=lim + 360, now=now) if (money or hbx) else {}
        if now - hb > lim:
            # V0.11 (S0-27): the proof is a plan for real money written after the heartbeat stopped, and recently, for every live account; a
            # dead engine has none (its last plan is as old as its last heartbeat), so its timing is V0.10's
            if hbx and all(scan[n][1] and scan[n][0] > hb + 60 and now - scan[n][0] <= HB_PROOF_S for n in names): self.hb_only = int((now - hb) / 60)
            else: return f'המנוע לא כתב דופק {int((now - hb) / 60)} דקות (נפל, או שהמחשב נרדם)'
        if not money:
            dc = last_decision(self.home)
            if dc is not None and now - dc > lim + 300: return f'המנוע חי אבל לא החליט על נר {int((now - dc) / 60)} דקות (לולאת ההחלטות תקועה)'
            return None
        stale = [n for n in names if scan[n][0] is not None and now - scan[n][0] > lim + 300]
        if not stale: return None
        if names != [None]: self.stall_accts = set(stale)
        part = f' (בחשבון {", ".join(stale)})' if names != [None] and len(stale) < len(names) else ''
        return f'המנוע לא בנה תוכנית לכסף האמיתי {max(int((now - scan[n][0]) / 60) for n in stale)} דקות{part} (לולאת ההחלטות תקועה, או שנתיב הכסף נכשל בכל נר)'

    def exec_stalled(self, folder):
        """V0.11 (S0-16): None, or why this live account's executor looks stalled: its step_ok stamp is older than stall_min, and it was
        written at least once since the engine last started (an older stamp right after a start says nothing: the executors begin later)"""
        t = step_ok_at(folder); st0 = engine_started(self.home)
        if t is None or st0 is None or t < st0: return None
        age = self.clock() - t
        if age > float(self.cfg['stall_min']) * 60: return f'המבצע של החשבון לא סיים צעד {int(age / 60)} דקות (שגיאה בכל צעד, או שהוא תקוע), והמנוע עצמו חי'
        return None

    def _exec_watch(self, skip=()):
        """V0.11 (S0-16, watch_executor): the executor of each live account, while the engine is alive; once per episode per account.
        skip: the accounts whose plans for real money stopped (S0-26: step() handles them; the others are still watched)"""
        out = []
        for name, d, kf in live_accounts(self.home):
            if name in skip: continue
            why = self.exec_stalled(d)
            if why is None:
                if self.xep.get(name) is not None: self._rec(ev='resumed', acct=name, since=self.xep.pop(name), what='executor')
                continue
            self._demand(d, 'guardian_exec_stall', why)          # V0.11 stage 1 (MB1A, M7): every step while it holds
            if self.xep.get(name) is not None: continue
            self.xep[name] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())); done = []
            try: k = json.load(open(kf, encoding='utf-8'))
            except Exception: k = {}
            if not (k.get('key') and k.get('secret') and k.get('account_id')): self._rec(ev='no_keys', acct=name); continue
            try:
                api = self._api(k['key'], k['secret']); opn = [o for o in (api.orders(k['account_id']) or []) if risky(o)]
                for o in opn:
                    cid = o.get('clientOrderId') or o.get('cid')
                    if not self.cfg.get('dry'):
                        try: api.cancel(cid)
                        except Exception as e: self._rec(ev='cancel_failed', acct=name, cid=cid, error=str(e)[:160]); continue
                    done.append((name, cid))
            except Exception as e: self._rec(ev='error', acct=name, error=str(e)[:200])
            self._rec(ev='stall', what='executor', acct=name, why=why, cancelled=done, dry=bool(self.cfg.get('dry')))
            self._tg(f"🛡 השומר ({name}): {why}. " + (f"{'היו מבוטלות' if self.cfg.get('dry') else 'בוטלו'} {len(done)} פקודות קנייה של הבוט; מכירות ופקודות הגנה נשארו." if done else 'לא היו פקודות קנייה פתוחות של הבוט.'))
            out.append(dict(acct=name, why=why, cancelled=done))
        return dict(executor=out) if out else None

    def _cancel(self, name, kf):
        """the account's resting buys of the bot, cancelled (dry: only listed)"""
        done = []
        try: k = json.load(open(kf, encoding='utf-8'))
        except Exception: k = {}
        if not (k.get('key') and k.get('secret') and k.get('account_id')): self._rec(ev='no_keys', acct=name); return done
        try:
            api = self._api(k['key'], k['secret']); opn = [o for o in (api.orders(k['account_id']) or []) if risky(o)]
            for o in opn:
                cid = o.get('clientOrderId') or o.get('cid')
                if not self.cfg.get('dry'):
                    try: api.cancel(cid)
                    except Exception as e: self._rec(ev='cancel_failed', acct=name, cid=cid, error=str(e)[:160]); continue
                done.append((name, cid))
        except Exception as e: self._rec(ev='error', acct=name, error=str(e)[:200])
        return done

    def step(self):
        if not self.cfg.get('on', True): return None
        why = self.stalled()
        if self.hb_only is not None:                              # V0.11 (S0-27): said once per such episode; nothing is cancelled
            if not self.hb_noted:
                self.hb_noted = True; self._rec(ev='heartbeat_only', minutes=self.hb_only)
                self._tg(f'🛡 השומר: המנוע לא כתב דופק {self.hb_only} דקות, אבל תוכנית לכסף האמיתי עדיין נכתבת בכל נר (המנוע רץ). לא בוטל דבר.')
        else: self.hb_noted = False
        if why is None:
            if self.episode is not None: self._rec(ev='resumed', since=self.episode); self.episode = None; self.ep_accts = {}; self.ep_wide = None
            return self._exec_watch() if self.cfg.get('watch_executor', True) else None      # V0.11 (S0-16)
        for n_, d_, k_ in live_accounts(self.home):              # V0.11 stage 1 (MB1A, M7): the stall as a demand of every account it concerns
            if self.stall_accts is None or n_ in self.stall_accts: self._demand(d_, 'guardian_stall', why)
        if not self.cfg.get('money_ok', True):
            if self.episode is not None: return None              # V0.10: once per episode, every live account
            self.episode = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))
            return self._stall_cancel(why, live_accounts(self.home))
        # V0.11 (S0-26, guardian.money_ok): episodes per account, and one for the engine as a whole. An account is handled once per its own
        # episode, which ends when it gets its plans again (even while another account's episode goes on); a stop of the whole engine (its
        # heartbeat) cancels in every live account once per such stop, whatever was cancelled before, and ends when the engine runs again.
        # The executors of the accounts that still get their plans stay watched (S0-16) meanwhile.
        now_ = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())); live = live_accounts(self.home); acc = None
        if self.episode is None: self.episode = now_; self.ep_accts = {}; self.ep_wide = None
        if self.stall_accts is None:                              # the whole engine (or no live account)
            if self.ep_wide is None: self.ep_wide = now_; acc = live
        else:
            if self.ep_wide is not None: self._rec(ev='resumed', since=self.ep_wide, what='engine'); self.ep_wide = None
            for n in [n for n in self.ep_accts if n not in self.stall_accts]: self._rec(ev='resumed', acct=n, since=self.ep_accts.pop(n))
            acc = [x for x in live if x[0] in self.stall_accts and x[0] not in self.ep_accts] or None
        out = None
        if acc is not None:
            for x in acc: self.ep_accts.setdefault(x[0], now_)
            out = self._stall_cancel(why, acc)
        if self.stall_accts is not None and self.cfg.get('watch_executor', True):
            ex = self._exec_watch(skip=self.stall_accts)
            if ex: out = dict(out or {}, **ex)
        return out

    # ---------- V0.11 stage 2, batch S2B (M6 of the rule-enforcement design): the guardian's independent audit, 'shadow' by default
    def audit(self):
        """M6 (enforce.headroom; 'shadow' by default: the audit's records are always written, and nothing is cancelled or demanded; 'on' waits for
        the enforced trading states, C9a). Every live account, from the guardian's OWN exchange reader (its balances, its open orders, the
        ticker; never the executor's books for the exposure):
          headroom  exposure = BTC balance x mid + every open bot buy's remaining quantity at full size (stop-buys included); no sell is
                    subtracted. A finding when, for a cap the executor published as set below the physical limit (headroom_pub: the owner's
                    cap split per sleeve, a sleeve's budget), (i) exposure >= cap - the largest single order there and (ii) exposure > the plan's
                    explained exposure + 1 lot (the explained side, with the books' manual lot and the attested external BTC, is the
                    executor's; the exposure side stays the venue's)
          WAL       an open bot order ('bl...') on the venue that the executor's books (written before every send, S0-01) do not hold is the
                    executor's first (its start-up relink, its own leftovers, the other copy's orders): it counts only after the booted stamp
                    of the executor that runs now + the grace (5 minutes), and not while the executor names it as one of those
        Fix round: a record the executor has not renewed for 3 of the guardian's own periods (M7's rule for a stale raiser) says nothing about now:
        the audit is n/a for that account and says so (ev audit_stale, once an hour); a booted stamp from before the engine's last start
        (state/port.txt) is the previous process's: not booted yet.
        Records (state/guardian.jsonl): ev audit (a summary, at most every 10 minutes) and audit_would (each finding once an hour)."""
        import policy as PL
        conf = self._conf(); m = PL.mode(conf.get('enforce'), 'headroom')
        if m == 'off': return None
        now = self.clock(); grace = float(PL.param('headroom.grace_s', conf)); out = []; started = engine_started(self.home)
        stale_s = max(3 * float(self.cfg.get('every_s', 60) or 60), 180.)
        for name, d, kf in live_accounts(self.home):
            try: st = json.load(open(os.path.join(d, 'state.json'), encoding='utf-8'))
            except Exception: continue
            pub = st.get('headroom_pub') or {}
            try: k = json.load(open(kf, encoding='utf-8'))
            except Exception: k = {}
            quiet = self.__dict__.setdefault('_audit_quiet', {})          # no keys / a read error: one record an hour per account, not one a minute
            if not (k.get('key') and k.get('secret') and k.get('account_id')):
                if now - float(quiet.get(('keys', name)) or 0) >= 3600: quiet[('keys', name)] = now; self._rec(ev='audit_no_keys', acct=name)
                continue
            try:
                api = self._api(k['key'], k['secret']); bal = api.balances(k['account_id']) or {}; opn = api.orders(k['account_id']) or []; tk = api.ticker('BTC-USD') or {}
            except Exception as e:
                if now - float(quiet.get(('err', name)) or 0) >= 3600: quiet[('err', name)] = now; self._rec(ev='audit_error', acct=name, error=str(e)[:160])
                continue
            # the books are read after the venue: every order is in them before it is sent (S0-01), so an order the venue listed a moment ago is known
            try: st = json.load(open(os.path.join(d, 'state.json'), encoding='utf-8')); pub = st.get('headroom_pub') or {}
            except Exception: continue
            r = audit_one(bal, opn, tk, pub, set(st.get('orders') or {}) | set(st.get('stale_hold') or {}) | set(st.get('twin_ext') or []), now, grace, started=started, stale_s=stale_s)
            r['acct'] = name; out.append(r)
            if r.get('stale') is not None and now - float(quiet.get(('stale', name)) or 0) >= 3600:
                quiet[('stale', name)] = now; self._rec(ev='audit_stale', acct=name, age_s=r['stale'], exposure_usd=r.get('exposure_usd'), he='הרישום של המבצע ישן: הבדיקה מול התקרה לא רלוונטית עכשיו')
            last = self.__dict__.setdefault('_audit_last', {})
            if now - float(last.get(name) or 0) >= 600: last[name] = now; self._rec(ev='audit', acct=name, exposure_usd=r.get('exposure_usd'), caps=r.get('caps'), unknown=len(r.get('unknown') or []), mode=m)
            told = self.__dict__.setdefault('_audit_told', {})
            for f in r.get('findings') or []:
                key = (name, f.get('kind'), f.get('cap') or f.get('cid'))
                if now - float(told.get(key) or 0) >= 3600:
                    told[key] = now; self._rec(ev='audit_would', acct=name, would=('היה דורש הקטנה בלבד (money)' if f.get('kind') == 'headroom' else 'היה דורש הקטנה בלבד: פקודה שהמבצע לא מכיר'), mode=m, **f)
        return out

    def _stall_cancel(self, why, acc):
        """the resting buys of the bot in the accounts acc cancelled, recorded and told (one message)"""
        done = []
        for name, d, kf in acc: done += self._cancel(name, kf)
        self._rec(ev='stall', why=why, cancelled=done, dry=bool(self.cfg.get('dry')), **({'accts': sorted(self.stall_accts)} if self.stall_accts is not None else {}))
        self._tg(f"🛡 השומר: {why}. " + (f"{'היו מבוטלות' if self.cfg.get('dry') else 'בוטלו'} {len(done)} פקודות קנייה של הבוט; מכירות ופקודות הגנה נשארו." if done else 'לא היו פקודות קנייה פתוחות של הבוט.')
                 + ' כשהמנוע יחזור הוא יציב מחדש את מה שהתוכנית שלו עדיין רוצה.')
        return dict(why=why, cancelled=done)


def _num(x):
    try:
        v = float(x); return v if v == v and abs(v) != float('inf') else None
    except Exception: return None


def audit_one(bal, opn, tk, pub, orders, now, grace=300., started=None, stale_s=180.):
    """M6 for one account (pure: the guardian's own reads in, its findings out). bal: get_my_account_status' balances of the account ({CUR:
    {balance, balanceOnHold}}); opn: the open orders the venue lists; tk: the ticker (bestBid, bestAsk); pub: the executor's headroom_pub; orders:
    the ids the executor knows (its order records in state.json, the leftovers it holds back, the other copy's orders); started: when the
    engine last started; stale_s: a pub older than this is no statement about now. Returns dict(exposure_usd, caps, findings, unknown, stale:
    the age of a record too old to judge by, else None)"""
    b_ = _num(tk.get('bestBid')); a_ = _num(tk.get('bestAsk'))
    mid = (b_ + a_) / 2. if (b_ and a_) else _num(pub.get('mid'))
    btc = _num(((bal or {}).get('BTC') or {}).get('balance')) or 0.
    buys = []; unknown = []
    for o in opn or []:
        cid = str(o.get('clientOrderId') or o.get('cid') or ''); side = str(o.get('side') or '').upper()
        if not cid.startswith('bl') or not is_open(o): continue
        q = _num(o.get('requestedAmountCcy1') or o.get('amountCcy1') or o.get('qty')) or 0.; f_ = _num(o.get('executedAmountCcy1') or o.get('filled')) or 0.
        px = _num(o.get('price')) or mid or 0.
        stop = bool(o.get('stopPrice'))
        if side == 'BUY': buys.append((q if stop else max(q - f_, 0.)) * px)
        if cid not in (orders or {}): unknown.append(cid)
    out = dict(exposure_usd=None, caps={}, findings=[], unknown=unknown, stale=None)
    if not mid: out['findings'].append(dict(kind='no_price')); return out
    exp = btc * mid + sum(buys); out['exposure_usd'] = round(exp, 2)
    lot = float(pub.get('lot_usd') or 0.); pt = _num(pub.get('t')); m0 = _num(pub.get('mid')); k = mid / m0 if m0 else 1.          # the explained side is BTC: at this moment's price, like the exposure
    if pub and (pt is None or float(now) - pt > float(stale_s)):          # the executor is down or hangs: its caps, its explained side and its books are of another moment
        out['stale'] = -1 if pt is None else round(float(now) - pt); return out
    for nm, c in (pub.get('caps') or {}).items():
        if nm != 'acct': continue                     # the venue shows the account's exposure only: the account-wide cap is the one it can audit
        cap = _num(c.get('cap_usd')); mo = _num(c.get('mo_usd')) or 0.; ep = _num(c.get('expl_usd'))
        if cap is None: continue
        # V0.11 S2B third fix round: the explained amount is cut at the owner's cap here too, whatever the executor wrote; only what it says was explained before
        # and is still there (kept_usd: BTC bought inside the cap whose price rose since, and the owner's own lot) may stand above it
        ep_ = min((ep or 0.) * k, max(cap, (_num(c.get('kept_usd')) or 0.) * k)) + float(pub.get('ext_btc') or 0.) * mid
        out['caps'][nm] = dict(cap_usd=cap, mo_usd=mo, expl_usd=round(ep_, 2))
        if exp >= cap - mo - 1e-9 and exp > ep_ + lot + 1e-9: out['findings'].append(dict(kind='headroom', cap=nm, exposure_usd=round(exp, 2), cap_usd=cap, mo_usd=mo, expl_usd=round(ep_, 2)))
    bt = _num(pub.get('booted_t'))
    if bt is not None and started is not None and bt < float(started): bt = None          # the stamp of the process before the engine's last start
    if unknown and bt is not None and float(now) >= bt + float(grace):
        for cid in unknown: out['findings'].append(dict(kind='unknown_order', cid=cid))
    return out


LOCK_S = 180.                           # a lock file nobody refreshed for this long belongs to no running guardian
STOP_UP = 'upgrade'                     # the first word of state/guardian.stop when ROLLBACK.cmd (upgrade.stop_guardian) or a new guardian after an upgrade (_lock) wrote it
SWAP = 'guardian.swap'                  # state/guardian.swap: UPGRADE.cmd replaced the program here; the guardian that starts next takes the place of the one from before


def _waits():
    """V0.11 (release check): engine_safety.startup_lock (the switch of "one bot in a folder"); off: V0.10, one look at the lock file and no waiting"""
    try:
        import instlock as ILK; return ILK.on(HOME)
    except Exception: return True


def _asked(home):
    """what state/guardian.stop says, or None"""
    try:
        with open(os.path.join(home, 'state', 'guardian.stop'), encoding='utf-8') as f: return f.read(200)
    except Exception: return None


def _up_stop(home):
    """the stop file of an upgrade or a rollback, not the owner's own"""
    return (_asked(home) or '').startswith(STOP_UP)


def _ended(home):
    """the folder's state was moved away (MOVED_TO.txt, and no state here: one that came back is managed again), or the stop file"""
    return (os.path.exists(os.path.join(home, 'MOVED_TO.txt')) and not (_waits() and os.path.exists(os.path.join(home, 'state', 'run.json')))) or os.path.exists(os.path.join(home, 'state', 'guardian.stop'))


def _mt(p):
    try: return os.path.getmtime(p)
    except OSError: return None


def _lock(home, wait=None, sleep=time.sleep):
    """one guardian per folder. V0.11 (release check): a fresh lock file is no proof that a guardian runs. After a power cut or a restart of the
    computer it was seconds old, the new guardian ended at once, START_WINDOWS.cmd starts it only once, and the account had none until the next
    start. And after UPGRADE.cmd the guardian of the version before went on from memory and kept the new one out. Now a fresh lock is watched: refreshed
    = a guardian runs, this one ends; not refreshed for LOCK_S = nobody's, taken. After UPGRADE.cmd (SWAP, or a request that stayed from a guardian
    that was cut while it waited) this one asks the guardian from before to end, under its own number, and waits for it: until then that one goes on
    watching. When the request is no longer this one's (another guardian was started after it, or ROLLBACK.cmd asked), this one ends."""
    d = os.path.join(home, 'state'); p = os.path.join(d, 'guardian.lock'); wait = _waits() if wait is None else wait; mine = None
    try:
        if not wait:
            if os.path.exists(p) and _now() - os.path.getmtime(p) < LOCK_S:
                pid = int(open(p).read().strip() or 0)
                if pid and pid != os.getpid(): return False
        else:
            m0 = _mt(p); t0 = _mono()
            if os.path.exists(os.path.join(d, SWAP)) or _up_stop(home):
                mine = f'{STOP_UP}: guardian {os.getpid()}'
                with open(os.path.join(d, 'guardian.stop'), 'w', encoding='utf-8') as f: f.write(mine)
            s0 = mine or _asked(home)
            while True:
                m = _mt(p)
                if m is None or _now() - m >= LOCK_S or _mono() - t0 >= LOCK_S: break          # (the second: a clock that was set back)
                if m != m0:
                    if not mine: return False
                    m0 = m; t0 = _mono()
                sleep(5.)
                if _asked(home) != s0: return False
    except Exception: pass
    for f in (SWAP,) + (('guardian.stop',) if _up_stop(home) else ()):
        try: os.remove(os.path.join(d, f))
        except OSError: pass
    _hold(home)
    return True


def _hold(home):
    try:
        with open(os.path.join(home, 'state', 'guardian.lock'), 'w') as f: f.write(str(os.getpid()))
    except Exception: pass


def _free(home):
    """the end of this guardian: its lock goes with it, so the next one (and ROLLBACK.cmd) does not wait for it to get old"""
    p = os.path.join(home, 'state', 'guardian.lock')
    try:
        with open(p) as f: mine = f.read().strip() == str(os.getpid())
        if mine: os.remove(p)
    except Exception: pass


def _nap(home, s, sleep=time.sleep):
    """the wait between two rounds; the stop file is seen within seconds, so an upgrade or a rollback does not wait a round. True: it is time to end"""
    t1 = _mono() + s; t2 = _mono() + 30.
    while _mono() < t1:
        if _ended(home): return True
        sleep(max(.05, min(2., t1 - _mono())))
        if _mono() >= t2: _hold(home); t2 = _mono() + 30.
    return False


def main():
    os.makedirs(os.path.join(HOME, 'state'), exist_ok=True)
    if not _lock(HOME, wait=False if '--once' in sys.argv else None): return 0
    g = Guardian(HOME, cfg=(Guardian(HOME)._conf().get('guardian') or {}))
    if '--once' in sys.argv: print(json.dumps(g.step(), ensure_ascii=False)); _free(HOME); return 0
    while True:
        if _ended(HOME): _free(HOME); return 0
        try: g.step()
        except Exception: pass
        try: g.audit()                       # V0.11 stage 2 (S2B, M6): the independent audit (enforce.headroom; records only in 'shadow')
        except Exception: pass
        try: g.tripwire()                    # V0.11 stage 2 (S2D, X7 S3)
        except Exception: pass
        hb = last_heartbeat(HOME)
        if g.episode is not None and hb is not None and _now() - hb > 6 * 3600: _free(HOME); return 0          # the bot is off by choice: the guardian ends too (START_WINDOWS starts it again)
        _hold(HOME); _nap(HOME, float(g.cfg.get('every_s', 60)))


if __name__ == '__main__':
    sys.exit(main())
