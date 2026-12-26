"""V0.11 stage 2, batch S2D (B5, X7): the bot's own security checks S1-S11 (enforce.security: warnings, default on; enforce.security_act: what a
check would refuse or stop, default shadow: written down, nothing changes).

  S1  each key: the owner's dated statement (Read + Trade only, an IP allow-list, no Funds right), asked again every 90 days and after any change
      of the key's file. Without it a new real-money activation WOULD be refused, and after 7 days a live account WOULD be reducing-only.
  S3  the tripwire: money or orders outside BTC and USD in ANY sub-account the key can see. On an account the owner attested as "BTC and USD
      only" it WOULD stop the account; on another it asks "was this you?" and says how to revoke the key. What stood there when it was switched
      on is its list (told, never taken in silence). Every new movement goes to the phone, at most one message an hour about each asset or pair,
      until the owner answered "this was me" for it: only then it is a line of the daily summary. No answer and "not me" are never silence.
      A stolen Trade key can empty an account through a thin pair.
  S4  credentials only in secrets/ (Telegram's token and chat, the heartbeat address)      S5  who may read secrets/      S6  not run as administrator
  S7  the install list has hashes    S8  what is installed is what the list names    S9  the installed files are the ones that were installed
  S10 a spending cap at the AI provider, stated by the owner; without it the supervisor and the brain WOULD stay off
  S11 the AI brain gets a news item's kind, severity, source and time, never its title (engine.ai_ctx)
  and a refusal of the key by the exchange (401) is told.
S2 (asking the exchange what the key may do) is not built: no harmless question is known (SEC-H2). It opens no secret for a check (file times and
rights only), never tries a Funds call, and never holds an exit. Stdlib only."""
import base64, hashlib, json, os, re, subprocess, sys, time

FILE = os.path.join('state', 'security.json')
MSG_S = 3600.                # S3: at most one phone message an hour about one asset or pair (what came in between is in the next one)
BACK_S = 7 * 86400.          # S3: finished orders are read from the last look on, at most this far back (what the exchange's list is asked for)
GONE_S = 1800.               # S3: an engine whose memory is older than this has stopped looking (it looks every 10 minutes)
OVERLAP_S = 600.             # and a little before it (an order that was created while the last look was being read)
OWN = ('BTC', 'USD')
STATEMENT = 'למפתח יש רק הרשאות קריאה ומסחר (Read, Trade), מוגדרת לו רשימת כתובות IP, ואין לו הרשאת כספים (Funds)'
REVOKE = 'אם זה לא אתה: היכנס לבורסה ← הגדרות ← API, ומחק את המפתח של הבוט עכשיו; אחר כך החלף סיסמה ובדוק את רשימת המשיכות.'
OPS = ('telegram_token', 'telegram_chat_id', 'heartbeat_url')


def load(home):
    try:
        with open(os.path.join(home, FILE), encoding='utf-8') as f: o = json.load(f)
        if not isinstance(o, dict): o = {}
    except Exception: o = {}
    for k in ('attest', 'btc_only', 'answers', 'missing_since'): o.setdefault(k, {})
    o.setdefault('ai_cap', None); return o


def save(home, o):
    p = os.path.join(home, FILE); os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)


# ---------------------------------------------------------------- S1, S10: the owner's statements
def key_stamp(home, acct):
    """the key file's time and size (never its content): another one = the key was changed"""
    p = os.path.join(home, 'secrets', 'cex_keys.json' if acct == 'main' else f'cex_keys_{acct}.json')
    try: s = os.stat(p); return f'{int(s.st_mtime)}:{s.st_size}'
    except OSError: return None


def attest(home, acct, now=None, btc_only=None, kind='key'):
    """the owner's click: the key's statement (kind key), "this account holds BTC and USD only" (btc_only True/False), or the AI spending cap (ai_cap)"""
    now = time.time() if now is None else now; o = load(home)
    if kind == 'ai_cap': o['ai_cap'] = dict(t=round(now))
    elif btc_only is not None: o['btc_only'].pop(acct, None) if not btc_only else o['btc_only'].update({acct: dict(t=round(now))})
    else: o['attest'][acct] = dict(t=round(now), key=key_stamp(home, acct), text=STATEMENT); o['missing_since'].pop(acct, None)
    save(home, o); return o


def attested(home, acct, now=None, days=90., o=None):
    """(ok, why): the key's statement is there, not older than `days`, and the key file is the one it was made about"""
    now = time.time() if now is None else now; o = o or load(home); a = o['attest'].get(acct)
    if not a: return False, 'עוד לא אישרת את הרשאות המפתח'
    if a.get('key') != key_stamp(home, acct): return False, 'המפתח הוחלף מאז האישור'
    if now - float(a['t']) > days * 86400.: return False, f"האישור בן {(now - float(a['t'])) / 86400.:.0f} ימים; צריך לאשר שוב כל {days:.0f} ימים"
    return True, f"אושר ב-{time.strftime('%Y-%m-%d', time.gmtime(a['t']))}"


def s1(home, live, now=None, days=90., grace=7.):
    """[(account, ok, why, would)] for the accounts with real money on: would = what enforce.security_act would do ('warn' in the first days, then
    'reducing')"""
    now = time.time() if now is None else now; o = load(home); out = []; ch = False
    for a in live:
        ok, why = attested(home, a, now, days, o)
        if ok: ch = o['missing_since'].pop(a, None) is not None or ch; out.append((a, True, why, None)); continue
        if a not in o['missing_since']: o['missing_since'][a] = round(now); ch = True
        out.append((a, False, why, 'reducing' if now - float(o['missing_since'][a]) > grace * 86400. else 'warn'))
    if ch: save(home, o)
    return out


# ---------------------------------------------------------------- S3: the tripwire
def _f(x):
    try: return float(x or 0)
    except (TypeError, ValueError): return 0.


def _near(a, b, dust=1e-6): return abs(_f(a) - _f(b)) <= max(dust, 1e-9 * abs(_f(b)))


def held(G, D, dust=1e-6, known=(), ends=False):
    """{place in G: place in D}: the movements of one reader (G) that stand in the other reader's list (D). An order is known by its id. A movement of a balance: one of D's, or
    some of them one after the other without a gap, leads from the balance before it to the one after it (or before and after a few of G's that go the same way: the two
    readers do not look at the same second). V0.11 second fix round FIND (S2D-D1): each one of D proves at most one, the last one first; and the two looks must be able to have
    seen the same thing: none of the two readers saw the old balance after, or the balance move on before, the other one's look that saw the new one. So a coin that comes and
    goes twice with the same amounts is two. known: what else D's reader saw (it proves nothing, but says when the balance moved on).
    ends: the same coin moving the same way to the same balance is enough, one by one"""
    out = {}; ids = {d.get('id'): j for j, d in enumerate(D) if d.get('id')}; T = lambda m: _f(m.get('t')); up = lambda m: _f(m.get('v')) > _f(m.get('w')); bal = lambda x: [(i, m) for i, m in enumerate(x) if not m.get('id')]
    out.update({i: ids[m['id']] for i, m in enumerate(G) if m.get('id') in ids})
    for k in dict.fromkeys(m.get('k') for _, m in bal(G)):
        A = sorted(((i, m) for i, m in bal(G) if m.get('k') == k), key=lambda x: T(x[1])); L = sorted([x for x in bal(D) if x[1].get('k') == k] + [(None, d) for _, d in bal(known) if d.get('k') == k], key=lambda x: T(x[1])); free = len(L); e = len(A) - 1
        def lead(s, e):
            """the place in L where a chain begins that says the same as A[s..e], or None"""
            x, y = A[s][1], A[e][1]; w, v, p = x.get('w'), y.get('v'), lambda m: _f(m.get('p')); on = T(A[e + 1][1]) if e + 1 < len(A) else float('inf')          # on: when this reader saw the balance move on
            for b in range(free - 1, -1, -1):
                if T(L[b][1]) < p(y): break
                if not _near(L[b][1].get('v'), v, dust) or T(L[b][1]) >= on or p(L[b][1]) > T(y) or b + 1 < len(L) and T(L[b + 1][1]) <= T(y): continue
                for a in range(b, -1, -1):
                    if L[a][0] is None or T(L[a][1]) < p(x) or a < b and not _near(L[a + 1][1].get('w'), L[a][1].get('v'), dust): break
                    if (up(L[a][1]) == up(y) if ends else _near(L[a][1].get('w'), w, dust)) and p(L[a][1]) <= T(x): return a
                    if ends: break
        while e >= 0:
            s = e
            while s and not ends and up(A[s - 1][1]) == up(A[e][1]) and _near(A[s][1].get('w'), A[s - 1][1].get('v'), dust): s -= 1          # the ones before it that go the same way without a gap
            n = next(((i, a) for i in range(s, e + 1) for a in [lead(i, e)] if a is not None), None)
            if n: out.update({A[i][0]: L[n[1]][0] for i in range(n[0], e + 1)}); e, free = n
            e -= 1
    return out


def untold(mv, done, dust=1e-6, wait=()):
    """the movements of mv that the other reader's list of told movements does not hold (held()). wait: what that reader saw and did not tell yet"""
    H = held(mv, [d for d in done if isinstance(d, dict)] if isinstance(done, list) else [], dust, [d for d in wait or [] if isinstance(d, dict)]); return [m for i, m in enumerate(mv) if i not in H]


def words(asset, mv, told, allow, dust=1e-6):
    """what is said about a coin's balance, one sentence for each sub-account ([]: nothing with an amount is known, the first time a coin is told). Direction and size come from
    the balance when the last message about it was said and the balance now, so the text never says "fell" while the balance is up. A coin that came and left (or left and came back)
    in between is said with its amount. told: every movement that a message told, of this reader and of the other one; allow: the balances now"""
    out = []; up = lambda m: _f(m.get('v')) > _f(m.get('w')); one = lambda P, u: all(up(m) == u for m in P)
    for k in dict.fromkeys(m.get('k') for m in mv if not m.get('id') and m.get('v') is not None):
        L = [m for m in mv if m.get('k') == k and not m.get('id')]; w = _f(L[0].get('w')); end = _f(L[-1].get('v')); now = _f(allow.get(k)); d = max((d for d in told if d.get('k') == k and not d.get('id')), key=lambda d: (_f(d.get('told')), _f(d.get('t'))), default=None); a = _f((d or {}).get('bal', (d or {}).get('v')))
        far = max((_f(m.get('v')) for m in L), key=lambda x: abs(x - w)); u = far > w; at = max(i for i, m in enumerate(L) if _f(m.get('v')) == far)
        if at < len(L) - 1 and one(L[:at + 1], u) and one(L[at + 1:], not u) and _near(end, now, dust) and (not d or _near(a, now, dust)):          # it turned around once, and stands where the last message left it
            back = '' if _near(end, w, dust) else f' ב-{abs(end - far):,.8g}'; out.append(f"{asset}: היתרה {'עלתה' if u else 'ירדה'} ב-{abs(far - w):,.8g} {'וירדה' if u else 'ועלתה'} שוב{back}"); continue
        if not d: return []
        way = f"ובדרך {'גם ' if not _near(a, now, dust) else ''}{'עלתה' if one(L, True) else 'ירדה' if one(L, False) else 'עלתה וירדה'}, בתנועות של עד {max(abs(_f(m.get('v')) - _f(m.get('w'))) for m in L):,.8g}"
        out.append(f"{asset}: היתרה עכשיו כמו בהודעה הקודמת, {way}" if _near(a, now, dust) else f"{asset}: היתרה {'עלתה' if now > a else 'ירדה'} ב-{abs(now - a):,.8g} מאז ההודעה הקודמת" + ('' if one(L, now > a) else ', ' + way))
    return out


class Trip:
    """one reader's memory (the engine's and the guardian's are apart: neither trusts the other's): what stood in each sub-account when it first
    looked, what it already told and when, and what waits for the hour's next message. The file has the copy before it beside it (.bak): an
    unreadable file is told and the copy is used; when neither can be read, the new list is told as one"""
    def __init__(self, home, who='engine'):
        self.home = home; self.path = os.path.join(home, 'state', f'security_trip_{who}.json'); self.st = {}; self.bad = None
        a = self._read(self.path); b = self._read(self.path + '.bak') if a is None or a is False else None
        if a: self.st = a
        elif b: self.st = b; self.bad = 'bak'
        elif a is False or b is False: self.bad = 'lost'

    @staticmethod
    def _read(p):
        """the memory in a file; None: there is none; False: it is there and cannot be read"""
        if not os.path.exists(p): return None
        try:
            with open(p, encoding='utf-8') as f: o = json.load(f)
            return o if isinstance(o, dict) and all(isinstance(x, dict) and isinstance(x.get('allow'), dict) for x in o.values()) and o else False
        except Exception: return False

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True); tmp = self.path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False); f.flush(); os.fsync(f.fileno())
            if self._read(self.path): os.replace(self.path, self.path + '.bak')          # only a file that can be read becomes the copy
            os.replace(tmp, self.path)
        except Exception: pass

    def since(self, acct, now):
        """how many seconds back the finished orders are read: from the last look on, at most seven days"""
        t = _f((self.st.get(acct) or {}).get('t')); return BACK_S if not t else min(BACK_S, max(0., now - t) + OVERLAP_S)

    def look(self, acct, seen, orders, now, fee_ccy=(), dust=1e-6, o=None, eng=None):
        """seen: {sub-account: {CUR: {balance}}} of EVERY sub-account the key sees; orders: [(sub-account, order)] open and lately finished.
        Returns [dict(key, asset, what, level, tell, say)]. level: 'halt' (attested as BTC and USD only: the account would stop), 'ask' (was this
        you?), 'digest' (the owner answered "me" for this asset or pair), 'memory' (this reader's own file). tell: a message to the phone, at
        most one an hour for each asset or pair until the answer is "me"; say: its text, with what waited since the last one. The first look of
        an account takes its list, and says so.
        eng (the guardian only): the engine's memory of this account. While the engine's own message about an asset is younger than an hour, what is new
        here waits (two hours at most), and is told at the next allowed moment with what came after it. V0.11 fix round FIND (S2D-D1): a movement leaves the
        list without a message only when the engine's own list of told movements (done) holds it: the same coin, the same direction, from the same balance
        to the same balance, at a time when both can have seen it, and each told one stands for one (held()); that the balance is the same now proves
        nothing. What still waited in the engine's memory when the engine stopped is told from here"""
        o = o or load(self.home); A = self.st.setdefault(acct, {}); A.update({k: v for k, v in dict(allow=None, told={}, orders=[], t=None, msg={}, wait={}).items() if k not in A})
        first = A['allow'] is None; out = []; at = _f(A['t']); own = set(OWN) | {str(c).upper() for c in fee_ccy}; new = {}; mvs = {}
        E = eng if isinstance(eng, dict) else {}; box = lambda k: E.get(k) if isinstance(E.get(k), (dict, list)) else {}
        allow = A['allow'] = A['allow'] or {}; ans = o['answers'].get(acct) or {}; only = acct in o['btc_only']
        def level(asset): return 'digest' if ans.get(asset) == 'me' else 'halt' if only else 'ask'
        def hit(k, asset, what, **m):
            """one new thing about an asset or a pair. m: from which balance (w) to which (v), or the order (id); p, t: this reader's look before it and now"""
            mvs.setdefault(asset, []).append(dict(m, k=k, p=round(at), t=round(now), what=what))
            A['told'].setdefault(asset, round(now)); r = dict(key=k, asset=asset, what=what, level=level(asset), tell=False, say=None, answer=ans.get(asset)); out.append(r); new.setdefault(asset, []).append(r)
        for sub, B in sorted((seen or {}).items()):
            if B and not first:              # a coin that stood in the list and is gone from the answer: its balance is zero
                B = dict({k.split('|', 1)[1]: 0. for k, v in allow.items() if k.startswith(f'{sub}|') and _f(v) and k.split('|', 1)[1] not in {str(c).upper() for c in B}}, **B)
            for cur, x in sorted((B or {}).items()):
                c = str(cur).upper(); v = _f(x.get('balance') if isinstance(x, dict) else x); k = f'{sub}|{c}'
                if c in own: continue
                if first: allow[k] = v; continue
                w = _f(allow.get(k))
                if abs(v - w) <= max(dust, 1e-9 * abs(w)): continue
                allow[k] = v; hit(k, c, f"{c}: היתרה {'עלתה' if v > w else 'ירדה'}" if w else f'{c}: מטבע שלא היה בחשבון', w=w, v=v)
        ids = set(A['orders']); pairs = set()
        for sub, r in orders or []:
            p = r.get('pair') or (f"{r.get('currency1')}-{r.get('currency2')}" if r.get('currency1') else None); i = str(r.get('orderId') or r.get('clientOrderId') or '')
            if not p or p == 'BTC-USD' or not i or i in ids: continue
            ids.add(i); A['orders'] = (A['orders'] + [i])[-400:]; pairs.add(p)
            if not first: hit(f'{sub}|{p}', p, f"פקודת {'קנייה' if str(r.get('side')).lower() == 'buy' else 'מכירה'} בצמד {p}", id=i)
        if eng is not None and E and now - _f(E.get('t')) > GONE_S:          # the engine has not looked for a while: what it saw and had not told yet waits here now, once
            for asset, x in box('wait').items():
                took = A.setdefault('took', {}); t0 = _f(took.get(asset)); got = {}; mv = ((A['wait'].get(asset) or {}).get('mv') or []) + (mvs.get(asset) or []); mine = (A.get('done') or []) + mv
                Q = [m for m in (x.get('mv') if isinstance(x, dict) else None) or [] if _f(m.get('t')) > t0]; L = untold(mv, E.get('done'), dust, Q); mv = [m for m in mv if not any(m is y for y in L)]
                L = (A.get('done') or []) + L; H = held(Q, L, dust, mv, ends=True)          # which of them this reader saw itself, and told or will tell: one of its own (never one that the engine told) stands for one of the engine's
                for i, m in enumerate(Q):
                    took[asset] = max(_f(took.get(asset)), _f(m.get('t')))
                    if i not in H: got.setdefault(m.get('k'), []).append(m)
                for k, L in got.items():
                    e, v = _f(L[-1].get('v')), _f(allow.get(k))          # and where the balance is now, when no look of its own saw it go there
                    if not L[-1].get('id') and not _near(e, v, dust) and not any(y.get('k') == k and _f(y.get('t')) > _f(L[-1].get('t')) and (_f(y.get('v')) > _f(y.get('w'))) == (v > e) for y in mine):
                        L.append(dict(k=k, w=e, v=v, p=L[-1].get('t'), t=round(now), what=f"{asset}: היתרה {'עלתה' if v > e else 'ירדה'}"))
                    W = A['wait'].setdefault(asset, dict(n=0, what=[])); W.update(n=W['n'] + len(L), what=list(dict.fromkeys(W['what'] + [m.get('what') or asset for m in L]))[-4:], mv=sorted((W.get('mv') or []) + L, key=lambda m: _f(m.get('t'))), t=W.get('t') or round(now))
        for asset in sorted(set(new) | set(A['wait'])):
            W = A['wait'].get(asset) or dict(n=0, what=[]); R = new.get(asset) or []; W = dict(W, n=W['n'] + len(R), what=list(dict.fromkeys(W['what'] + [r['what'] for r in R]))[-4:]); lv = level(asset)
            W['mv'] = ((W.get('mv') or []) + (mvs.get(asset) or []))[-60:]; W.setdefault('t', round(now))
            if lv != 'digest' and 0 <= now - _f(A['msg'].get(asset)) < MSG_S: A['wait'][asset] = W; continue          # within the hour: it waits for the next message
            if lv != 'digest' and 0 <= now - _f(box('msg').get(asset)) < MSG_S and now - _f(W['t']) < 2 * MSG_S: A['wait'][asset] = W; continue          # V0.11 S2D second fix round: the engine told about this asset within the hour. Kept, not dropped: the engine may be down since, or never have seen this
            A['wait'].pop(asset, None); part = False
            if eng is not None and lv != 'digest':
                L = untold(W['mv'], E.get('done'), dust, (box('wait').get(asset) or {}).get('mv')); n = W['n'] - len(W['mv']) + len(L); part = len(L) < len(W['mv'])          # one without a record of its own (an older version's memory) is not proven
                if n <= 0: continue          # the engine told every one of them
                if part: W.update(n=n, mv=L, what=list(dict.fromkeys(m['what'] for m in L))[-4:] or W['what'])
            q = words(asset, W['mv'], [d for D in (A.get('done'), E.get('done')) if isinstance(D, list) for d in D if isinstance(d, dict)], allow, dust); W['what'] = q + [x for x in W['what'] if not q or 'היתרה' not in x and 'מטבע שלא היה' not in x]
            say = '; '.join(W['what']) + (f" ({W['n']} תנועות {'שעוד לא נאמרו' if part else 'מאז ההודעה הקודמת'})" if W['n'] > 1 else '')
            if not R: R = [dict(key=f'wait|{asset}', asset=asset, what=say, level=lv, answer=ans.get(asset), late=True)]; out += R
            R[0].update(tell=lv != 'digest', say=say)
            if lv != 'digest': A['msg'][asset] = int(now); A['done'] = ((A.get('done') or []) + [dict(m, told=int(now), **({} if m.get('id') else dict(bal=allow.get(m.get('k'))))) for m in W['mv']])[-300:]          # never a time to come; done: the movements that this message told, for the other reader, and the balance when it was said (bal)
        L = sorted({k.split('|', 1)[1] for k, v in allow.items() if _f(v)}) + sorted(pairs)
        if self.bad == 'bak' or self.bad and first:
            out.insert(0, dict(key='memory', asset='', level='memory', tell=True, what='קובץ הזיכרון של הבדיקה לפעילות זרה לא נקרא. ' + ('הבדיקה ממשיכה מהעותק הטוב האחרון' if self.bad == 'bak' else
                               'גם העותק שלו לא נקרא, ולכן הרשימה נלקחה מחדש ממה שיש בחשבון עכשיו: ' + (', '.join(L) or 'רק ביטקוין ודולר') + '. אם משהו מזה לא שלך, בדוק את החשבון')))
        elif first: out.insert(0, dict(key='list', asset='', level='digest', tell=False, what='נלקחה הרשימה של מה שכבר יש בחשבון, חוץ מביטקוין ודולר: ' + (', '.join(L) or 'אין')))
        if not first or self.bad == 'bak': self.bad = None          # 'lost': every account's new list is told, each at its first look
        A['t'] = round(now); self.save(); return out


def read_all(api, acct_id, now, since_s=BACK_S):
    """the exchange's answer for S3 with this key: every sub-account it can see (their balances and their orders, every pair). Reading only"""
    seen = api.all_balances() or {}
    if acct_id not in seen: seen[acct_id] = api.balances(acct_id) or {}
    orders = []
    for sub in sorted(seen):
        for ar in (False, True): orders += [(sub, x) for x in (api.orders(sub, archived=ar, **(dict(since_ms=int((now - since_s) * 1000)) if ar else {})) or []) if isinstance(x, dict)]
    return seen, orders


def answer(home, acct, asset, who, now=None):
    """the owner's answer to "was this you?": 'me' = later activity in it goes to the digest; 'not_me' = the revoke steps, kept, and every later
    movement goes on to the phone (it can be changed to 'me')"""
    if who not in ('me', 'not_me'): return False
    o = load(home); o['answers'].setdefault(acct, {})[str(asset)[:20]] = who; o.setdefault('log', []).append(dict(t=round(time.time() if now is None else now), acct=acct, asset=str(asset)[:20], answer=who)); o['log'] = o['log'][-200:]; save(home, o); return True


def trip_text(acct, r):
    base = f"🔐 חשבון {acct}: {r.get('say') or r['what']}"
    if r['level'] == 'halt': return f"{base}. אישרת שהחשבון הזה מחזיק רק ביטקוין ודולר. {REVOKE}"
    if r['level'] == 'ask' and r.get('answer') == 'not_me': return f"{base}. ענית שזה לא אתה, והפעילות נמשכת. {REVOKE}"
    return f"{base}. זה אתה? ענה בדף הבקרה. {REVOKE}" if r['level'] == 'ask' else base


# ---------------------------------------------------------------- S4: where the credentials are
def ops_file(home): return os.path.join(home, 'secrets', 'ops.json')


def ops_load(home):
    """the operating credentials kept in secrets/ops.json (Telegram's token and chat, the heartbeat address): read to use them, not for a check"""
    try:
        with open(ops_file(home), encoding='utf-8') as f: o = json.load(f)
        return {k: o[k] for k in OPS if o.get(k)} if isinstance(o, dict) else {}
    except Exception: return {}


def ops_save(home, new):
    """keeps them there (the owner's setup or move button); an empty value removes one"""
    o = ops_load(home); o.update({k: v for k, v in new.items() if k in OPS}); o = {k: v for k, v in o.items() if v}; p = ops_file(home); os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)
    try: os.chmod(p, 0o600)
    except OSError: pass
    return o


def ops_merge(home, conf):
    """the configuration in memory with the credentials of secrets/ (which win); conf itself is changed, the file is not"""
    o = ops_load(home)
    for k in ('telegram_token', 'telegram_chat_id'):
        if o.get(k): conf[k] = o[k]
    if o.get('heartbeat_url'): conf['ops'] = dict(conf.get('ops') or {}, heartbeat_url=o['heartbeat_url'])
    return conf


def s4(conf_file):
    """the credentials that still stand in config.json (their names only); None: the file cannot be read"""
    import confload as CFL
    c = CFL.page(conf_file)
    if c is None: return [] if not os.path.exists(conf_file) else None
    return [k for k in ('telegram_token', 'telegram_chat_id') if c.get(k)] + (['heartbeat_url'] if (c.get('ops') or {}).get('heartbeat_url') else [])


# ---------------------------------------------------------------- S5, S6: who may read, with what rights it runs
WIDE = re.compile(r'(?i)(everyone|builtin\\users|authenticated users|\\users|guests|כולם|משתמשים)')


def acl_wide(text):
    """the wide groups an icacls answer gives a right to (S-1-1-0 Everyone, S-1-5-32-545 Users, S-1-5-11 Authenticated Users too)"""
    out = []
    for ln in str(text).splitlines():
        m = re.search(r'(?:^|\s)([^\s:][^:]*?):((?:\([^)]*\))+)\s*$', ln.strip())
        if not m or '(DENY)' in m.group(2).upper(): continue
        w = re.sub(r'^[A-Za-z]:\\\S*\s+', '', m.group(1)).strip()
        if WIDE.search(w) or re.search(r'S-1-1-0|S-1-5-32-545|S-1-5-11\b', w): out.append(w)
    return sorted(set(out))


def s5(folder, run=None, nt=None):
    """(ok or None, text): only this user, the system and the administrators may read secrets/"""
    nt = os.name == 'nt' if nt is None else nt
    if not os.path.isdir(folder): return None, 'אין תיקיית secrets'
    if not nt:
        m = os.stat(folder).st_mode & 0o077; bad = [f for f in os.listdir(folder) if os.stat(os.path.join(folder, f)).st_mode & 0o077]
        return (not m or not bad), 'רק המשתמש הזה' if not m or not bad else f'{len(bad)} קבצים פתוחים למשתמשים אחרים במחשב'
    try: t = (run or (lambda a: subprocess.run(a, capture_output=True, timeout=20, creationflags=0x08000000).stdout.decode('utf-8', 'replace')))(['icacls', folder])
    except Exception as e: return None, f'לא נבדק ({type(e).__name__})'
    w = acl_wide(t); return (None, 'לא נבדק') if not t.strip() else (not w, 'רק המשתמש הזה, המערכת והמנהלים' if not w else 'פתוחה גם ל: ' + ', '.join(w))


def elevated():
    try:
        if os.name == 'nt':
            import ctypes; return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except Exception: return None


# ---------------------------------------------------------------- S7, S8, S9: the installed packages
def lock_rows(path):
    """{package: (version, has a hash)} of the install list"""
    out = {}
    try:
        with open(path, encoding='utf-8') as f: t = f.read().replace('\\\n', ' ')
    except OSError: return out
    for ln in t.splitlines():
        m = re.match(r'^\s*([A-Za-z0-9_.-]+)(?:\[[^\]]*\])?==([^\s;#]+)', ln)
        if m: out[re.sub(r'[-_.]+', '-', m.group(1)).lower()] = (m.group(2), '--hash=sha256:' in ln)
    return out


def _dist(name):
    import importlib.metadata as IM
    try: return IM.distribution(name)
    except IM.PackageNotFoundError: return None


def s8(lock, dist=_dist):
    """the packages whose installed version is not the list's: [(name, listed, installed)]"""
    out = []
    for n, (v, _) in sorted(lock.items()):
        d = dist(n); i = None if d is None else d.version
        if i != v: out.append((n, v, i))
    return out


def s9(names, dist=_dist, limit_mb=600.):
    """the installed files that are not the ones their package's RECORD lists: (files checked, [paths that differ])"""
    n = 0; bad = []; mb = 0.
    for nm in names:
        d = dist(nm)
        for f in (d.files if d is not None else None) or []:
            h = getattr(f, 'hash', None)
            if h is None or h.mode != 'sha256' or str(f).endswith('.pyc') or str(f).startswith('..'): continue      # '..': launch scripts, which every installer rewrites
            p = str(d.locate_file(f))
            try:
                mb += os.path.getsize(p) / 1e6; g = hashlib.sha256()
                with open(p, 'rb') as fh:
                    for b in iter(lambda: fh.read(1 << 20), b''): g.update(b)
            except OSError: bad.append(f'{nm}: {f} (חסר)'); continue
            n += 1
            if base64.urlsafe_b64encode(g.digest()).rstrip(b'=').decode() != h.value: bad.append(f'{nm}: {f}')
            if mb > limit_mb: return n, bad
    return n, bad


# ---------------------------------------------------------------- the rows of the self-check page
NOT_COVERED = 'לא מכוסה'


def rows(home, live=(), now=None, ai_on=False, packages=None, days=90., grace=7., uncovered=()):
    """[(name, ok True / False / None, detail, fix)]; ok None = not checked or informative. packages: s9's last answer (it runs once a day);
    uncovered: the margin accounts in their live stage, which S1 and S3 do not look at (that stage is frozen since V0.06)"""
    now = time.time() if now is None else now; out = []; o = load(home)
    for a, ok, why, w in s1(home, live, now, days, grace): out.append((f'S1 הרשאות המפתח ({a})', ok, why, f'אשר בדף הבקרה: "{STATEMENT}"' + ('. עברו יותר משבוע: כשהאכיפה תופעל החשבון יעבור להקטנה בלבד' if w == 'reducing' else '')))
    for a in uncovered: out.append((f"S1, S3 חשבון מרג'ין ({a})", None, f"{NOT_COVERED}: הבדיקות של הרשאות המפתח ושל פעילות זרה, והדופק החיצוני, מכסים רק חשבונות ספוט", "בדוק באתר הבורסה את הרשאות המפתח ואת הפעילות בחשבון המרג'ין"))
    c = s4(os.path.join(home, 'config.json')); out.append(('S4 פרטי גישה', None if c is None else not c, 'config.json לא נקרא, יש בו טעות: לא נבדק' if c is None else 'רק בתיקיית secrets' if not c else 'עדיין ב-config.json: ' + ', '.join(c), 'תקן את config.json והפעל את הבוט מחדש' if c is None else 'לחץ "העבר פרטי גישה ל-secrets" בדף הבקרה'))
    ok, why = s5(os.path.join(home, 'secrets')); out.append(('S5 מי רשאי לקרוא את secrets', ok, why, 'בחלון פקודה בתיקיית הבוט: icacls secrets /inheritance:r /grant:r "%USERNAME%:(OI)(CI)F" "SYSTEM:(OI)(CI)F"'))
    e = elevated(); out.append(('S6 הרשאות ההפעלה', None if e is None else not e, 'לא נבדק' if e is None else 'משתמש רגיל' if not e else 'הבוט רץ כמנהל מערכת', 'הפעל את START_WINDOWS.cmd בלחיצה כפולה רגילה, לא "הפעל כמנהל"'))
    L = lock_rows(os.path.join(home, 'requirements.txt')); nh = [n for n, (_, h) in L.items() if not h]
    out.append(('S7 רשימת ההתקנה עם גיבובים', None if not L else not nh, 'אין קובץ requirements.txt' if not L else 'לכל חבילה יש גיבוב' if not nh else f'{len(nh)} מתוך {len(L)} חבילות בלי גיבוב', 'יתווסף בגרסה: רשימת התקנה נעולה עם גיבובים'))
    d = s8(L) if L else []; out.append(('S8 החבילות המותקנות', None if not L else not d, 'כמו ברשימה' if not d else '; '.join(f"{n} {i or 'חסר'} במקום {v}" for n, v, i in d[:4]), 'מחק את התיקייה runtime והפעל מחדש'))
    if packages: out.append(('S9 קבצי החבילות', not packages['bad'], f"{packages['n']} קבצים כמו שהותקנו" if not packages['bad'] else f"{len(packages['bad'])} קבצים השתנו: " + ', '.join(packages['bad'][:3]), 'מחק את התיקייה runtime והפעל מחדש; אם זה חוזר, בדוק את המחשב בסורק וירוסים'))
    if ai_on: out.append(('S10 תקרת הוצאה אצל ספק ה-AI', bool(o['ai_cap']), 'אושר' if o['ai_cap'] else 'עוד לא אישרת שקבעת תקרת הוצאה חודשית באתר הספק', 'קבע תקרה באתר הספק ואשר בדף הבקרה'))
    return out


if __name__ == '__main__':
    for r in rows(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))): print(r)
