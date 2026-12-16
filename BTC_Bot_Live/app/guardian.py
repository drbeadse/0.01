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

Settings (config.json "guardian"): on (true), stall_min (20), dry (false: true only records what it would cancel), watch_executor (true).
One guardian per folder (state/guardian.lock); it ends when the folder was moved to a newer version (MOVED_TO.txt) or state/guardian.stop
exists. Its record: state/guardian.jsonl."""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); HOME = os.environ.get('BOT_HOME') or os.path.dirname(HERE)
sys.path.insert(0, HERE)
DEF = dict(on=True, stall_min=20, dry=False, every_s=60, watch_executor=True)


def _now(): return time.time()


def last_heartbeat(home):
    p = os.path.join(home, 'state', 'heartbeat.csv')
    try:
        with open(p, 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 256)); tail = f.read().decode('utf-8', 'replace').strip().splitlines()
        return float(tail[-1]) if tail else None
    except Exception: return None


def last_decision(home):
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


def risky(o):
    """an order of the bot that adds risk: a buy the bot sent (clientOrderId 'bl...'); sells, stops and website orders stay"""
    cid = str(o.get('clientOrderId') or o.get('cid') or ''); side = str(o.get('side') or '').upper()
    st = str(o.get('status') or '').upper()
    return cid.startswith('bl') and side == 'BUY' and st in ('NEW', 'PARTIALLY_FILLED', 'PENDING_NEW', 'OPEN', '')


class Guardian:
    def __init__(self, home=HOME, cfg=None, api_factory=None, notify=None, clock=_now):
        self.home = home; self.cfg = dict(DEF); self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF}); self.clock = clock
        self.api_factory = api_factory; self.notify = notify; self.episode = None; self.xep = {}      # V0.11: the executor episodes, per account

    def _conf(self):
        try: return json.load(open(os.path.join(self.home, 'config.json'), encoding='utf-8'))
        except Exception: return {}

    def _tg(self, text):
        if self.notify is not None: self.notify(text); return
        c = self._conf()
        if not (c.get('telegram_token') and c.get('telegram_chat_id')): return
        try:
            import urllib.request
            d = json.dumps({'chat_id': c['telegram_chat_id'], 'text': text}).encode()
            urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{c['telegram_token']}/sendMessage", d, {'Content-Type': 'application/json'}), timeout=15).read()
        except Exception: pass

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
        """None, or why the engine looks stalled"""
        now = self.clock(); lim = float(self.cfg['stall_min']) * 60
        hb = last_heartbeat(self.home); dc = last_decision(self.home)
        if hb is None: return None                               # never ran here: nothing to guard
        if now - hb > lim: return f'המנוע לא כתב דופק {int((now - hb) / 60)} דקות (נפל, או שהמחשב נרדם)'
        if dc is not None and now - dc > lim + 300: return f'המנוע חי אבל לא החליט על נר {int((now - dc) / 60)} דקות (לולאת ההחלטות תקועה)'
        return None

    def exec_stalled(self, folder):
        """V0.11 (S0-16): None, or why this live account's executor looks stalled: its step_ok stamp is older than stall_min, and it was
        written at least once since the engine last started (an older stamp right after a start says nothing: the executors begin later)"""
        t = step_ok_at(folder); st0 = engine_started(self.home)
        if t is None or st0 is None or t < st0: return None
        age = self.clock() - t
        if age > float(self.cfg['stall_min']) * 60: return f'המבצע של החשבון לא סיים צעד {int(age / 60)} דקות (שגיאה בכל צעד, או שהוא תקוע), והמנוע עצמו חי'
        return None

    def _exec_watch(self):
        """V0.11 (S0-16, watch_executor): the executor of each live account, while the engine is alive; once per episode per account"""
        out = []
        for name, d, kf in live_accounts(self.home):
            why = self.exec_stalled(d)
            if why is None:
                if self.xep.get(name) is not None: self._rec(ev='resumed', acct=name, since=self.xep.pop(name), what='executor')
                continue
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

    def step(self):
        if not self.cfg.get('on', True): return None
        why = self.stalled()
        if why is None:
            if self.episode is not None: self._rec(ev='resumed', since=self.episode); self.episode = None
            return self._exec_watch() if self.cfg.get('watch_executor', True) else None      # V0.11 (S0-16)
        if self.episode is not None: return None                  # once per episode
        self.episode = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())); done = []
        for name, d, kf in live_accounts(self.home):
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
        self._rec(ev='stall', why=why, cancelled=done, dry=bool(self.cfg.get('dry')))
        self._tg(f"🛡 השומר: {why}. " + (f"{'היו מבוטלות' if self.cfg.get('dry') else 'בוטלו'} {len(done)} פקודות קנייה של הבוט; מכירות ופקודות הגנה נשארו." if done else 'לא היו פקודות קנייה פתוחות של הבוט.')
                 + ' כשהמנוע יחזור הוא יציב מחדש את מה שהתוכנית שלו עדיין רוצה.')
        return dict(why=why, cancelled=done)


def _lock(home):
    p = os.path.join(home, 'state', 'guardian.lock')
    try:
        if os.path.exists(p) and _now() - os.path.getmtime(p) < 180:
            pid = int(open(p).read().strip() or 0)
            if pid and pid != os.getpid(): return False
    except Exception: pass
    try: open(p, 'w').write(str(os.getpid()))
    except Exception: pass
    return True


def main():
    os.makedirs(os.path.join(HOME, 'state'), exist_ok=True)
    if not _lock(HOME): return 0
    g = Guardian(HOME, cfg=(Guardian(HOME)._conf().get('guardian') or {}))
    if '--once' in sys.argv: print(json.dumps(g.step(), ensure_ascii=False)); return 0
    while True:
        if os.path.exists(os.path.join(HOME, 'MOVED_TO.txt')) or os.path.exists(os.path.join(HOME, 'state', 'guardian.stop')): return 0
        try: g.step()
        except Exception: pass
        hb = last_heartbeat(HOME)
        if g.episode is not None and hb is not None and _now() - hb > 6 * 3600: return 0          # the bot is off by choice: the guardian ends too (START_WINDOWS starts it again)
        try: os.utime(os.path.join(HOME, 'state', 'guardian.lock'), None)
        except Exception: pass
        time.sleep(float(g.cfg.get('every_s', 60)))


if __name__ == '__main__':
    sys.exit(main())
