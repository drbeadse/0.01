#!/usr/bin/env python3
"""V0.11 stage 2, batch S2A (M3 of the rule-enforcement design): commands from the owner's phone (Telegram), for an allowed chat-id list only.

  /status     the state of every account (real money or not, the trading state and its cause, halts and pauses, the gate's and the monitors'
              counts): read only, in every mode but 'off'
  /kill       today's stop button (STOPPED: a manual halt that cancels the bot's orders; only the emergency sale and cancels go out) until
              the owner decides C9(a); in 'shadow' (the default) it is recorded and answered "not enabled", and acts only once the owner set
              enforce.phone to 'on'
  /stopentry  REDUCING: waits for enforce.states 'on' (C9(a)); answered so
  /resume, /flatten   need a consent ticket from the page; answered so
No command raises risk, so a stolen Telegram token can at worst stop the bot. A message from a chat not on the list is ignored (counted).
With no chat on the list nothing is polled at all (nobody could be answered; the messages stay on Telegram's side, where the setup card
looks for the owner's chat). Telegram gives a bot's messages to one reader: when another program reads them (fetch raises Conflict: a second
install on the same bot) the phone waits CONFLICT_HOLD_S and tries again, it never fights for them. The chat of the last message from a
chat on the list is kept (st['seen']) for the setup card, because a message this loop read is confirmed and gone from Telegram's side; a
stranger's chat is never kept (S2A second fix round: the setup card took the last chat seen, whoever's it was).
Replies go to the engine's critical-event outbox with priority (kind 'reply'), so they are kept until delivered. Pure dispatch: the caller
gives fetch(offset) -> [update], reply(chat, text), and the account handlers; nothing here opens a socket. Switch: enforce.phone."""
import json, os, time

CMDS = ('/status', '/kill', '/stopentry', '/resume', '/flatten', '/help')
CONFLICT_HOLD_S = 300.


class Conflict(Exception):
    """another program is reading this bot's updates (Telegram's 409 to a second getUpdates on the same token)"""
HELP = ('פקודות מהטלפון: /status (מצב, קריאה בלבד) · /kill (עצירה ידנית וביטול קניות הבוט; פועל רק כשהפעלת אותו בדף) · '
        '/stopentry ממתין להחלטה על כפתורי העצירה (C9a) · /resume ו-/flatten רק מהדף עם אישור')


class Phone:
    def __init__(self, path, mode, allow, fetch, reply, status_fn, kill_fn, clock=time.time, log=None):
        """path: the state file (the last update id, counts); mode() -> 'off' | 'shadow' | 'on'; allow() -> [chat ids]; fetch(offset) -> list
        of Telegram updates; reply(chat, text); status_fn() -> text; kill_fn(reason) -> dict(ok, text)"""
        self.path = path; self.mode = mode; self.allow = allow; self.fetch = fetch; self.reply = reply; self.status_fn = status_fn; self.kill_fn = kill_fn
        self.clock = clock; self.log = log or (lambda *a: None)
        self.st = dict(offset=0, n=0, ignored=0, kills=[], would_kills=[], last=None)
        try:
            o = json.load(open(path, encoding='utf-8'))
            if isinstance(o, dict): self.st.update(o)
        except Exception: pass

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True); tmp = self.path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception as e: self.log('phone save', type(e).__name__)

    def poll_once(self):
        """one poll: every new update handled once (its id is remembered before it is answered). Returns the commands handled."""
        m = self.mode()
        if m == 'off': return []
        allow = {str(x) for x in (self.allow() or []) if str(x).strip()}
        if not allow: return []                                    # nobody could be answered: nothing is read (and nothing confirmed away)
        now = float(self.clock())
        if now < float(getattr(self, 'hold_until', 0.) or 0.): return []
        try: ups = self.fetch(int(self.st.get('offset') or 0)) or []
        except Conflict:
            self.hold_until = now + CONFLICT_HOLD_S; c = self.st.setdefault('conflict', {}); c.update(n=int(c.get('n') or 0) + 1, t=round(now)); self._save()
            self.log('phone', 'another program reads this Telegram bot (409): the phone waits 5 minutes'); return []
        except Exception as e: self.log('phone fetch', type(e).__name__); return []
        done = []
        for u in sorted(ups, key=lambda x: int((x or {}).get('update_id') or 0)):
            uid = int((u or {}).get('update_id') or 0)
            if uid < int(self.st.get('offset') or 0): continue
            self.st['offset'] = uid + 1; self._save()
            msg = (u or {}).get('message') or {}; chat = str(((msg.get('chat') or {}).get('id')) or '')
            text = str(msg.get('text') or '').strip()
            if not chat or chat not in allow: self.st['ignored'] = int(self.st.get('ignored') or 0) + 1; continue
            self.st['seen'] = dict(chat=chat, t=round(float(self.clock())))
            cmd = text.split()[0].split('@')[0].lower() if text else ''
            if cmd not in CMDS: continue
            done.append(cmd); self.st['n'] = int(self.st.get('n') or 0) + 1; self.st['last'] = dict(t=round(float(self.clock())), cmd=cmd)
            try: self.reply(chat, self.handle(cmd, m, chat))
            except Exception as e: self.log('phone reply', type(e).__name__)
        self._save()
        return done

    def handle(self, cmd, mode, chat):
        if cmd == '/status':
            try: return self.status_fn()
            except Exception as e: return f'המצב לא נקרא ({type(e).__name__})'
        if cmd == '/kill':
            if mode != 'on':
                self.st.setdefault('would_kills', []).append(dict(t=round(float(self.clock())), chat=chat)); del self.st['would_kills'][:-20]
                return '/kill נרשם ולא הופעל: פקודות מהטלפון במצב צל (enforce.phone). כדי שיפעל, הפעל אותו בדף הכללים. כדי לעצור עכשיו: כפתור העצירה בדף.'
            r = self.kill_fn('עצירה מהטלפון (/kill)') or {}
            self.st.setdefault('kills', []).append(dict(t=round(float(self.clock())), chat=chat, ok=bool(r.get('ok')))); del self.st['kills'][:-20]
            return str(r.get('text') or ('העצירה הופעלה: קניות הבוט מבוטלות' if r.get('ok') else 'העצירה לא הופעלה'))
        if cmd == '/stopentry': return '/stopentry ממתין להחלטה שלך על משמעות כפתורי העצירה (C9a) ולמצבי מסחר פעילים; בינתיים /kill או כפתור העצירה בדף'
        if cmd in ('/resume', '/flatten'): return f'{cmd} רק מהדף, עם אישור בלחיצה (שום פקודה מהטלפון לא מגדילה סיכון)'
        return HELP

    def view(self):
        return dict(mode=self.mode(), n=self.st.get('n') or 0, ignored=self.st.get('ignored') or 0, last=self.st.get('last'), kills=list(self.st.get('kills') or [])[-5:],
                    would_kills=list(self.st.get('would_kills') or [])[-5:], allowed=len([x for x in (self.allow() or []) if str(x).strip()]),
                    conflict=self.st.get('conflict') if float(getattr(self, 'hold_until', 0.) or 0.) > float(self.clock()) else None)
