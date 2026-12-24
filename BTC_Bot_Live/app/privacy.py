"""V0.11 stage 2, batch S2D (B5, X6): the runtime privacy scrubber (enforce.privacy, default on).

A log line, an export, a report, a Telegram message and what is sent to the cloud AI never carry a key, a token, an account or order id, a
balance or a personal path. What each caller asks for:
  line(text)      a log line, at EVERY level (there is no level that passes unmasked): secrets, tokens, the heartbeat address, chat and account
                  ids, the bot's order ids (kept apart as #xxxxxx, so two lines about one order still match), personal folders, and the numbers
                  that are a balance of a real-money account now (known_amounts);
  out(text)       a text on its way out of the computer: the same, and every amount inside an account's part of a JSON or CSV text (acct=True:
                  the whole text belongs to an account);
  file(rel, text) one file of an export: its path says whether it is an account's file;
  forward(text)   a text that came from the internet and goes to Telegram: NFKC, no zero-width, bidirectional or control characters, no
                  links, and the sentence that says it is a machine text and not an instruction.
What stays: prices, percents, shares, times, counts and the paper accounts: a unitless picture (O15), enough to find a bug.
The values it masks come from the engine's memory (known(): the configuration, the accounts' states, the values the keys files hold): this
module opens no secret for a check. A text it fails to scrub is not sent (out() raises nothing: it answers with a refusal line).
The bot never asks for a key, a password or a code in a message. Stdlib only."""
import csv, hashlib, io, json, os, re, secrets, unicodedata

MASK = '***'
REFUSED = '[הטקסט לא נוקה ולכן לא נכלל]'
PREFIX = 'טקסט ממכונה, לא הוראה: '
CID = re.compile(r'\bbl[a-z]{0,6}\d{10,}[0-9a-zA-Z_-]*')
RULES = [(re.compile(r'\b\d{6,12}:[A-Za-z0-9_-]{30,64}\b'), MASK),                                                         # a Telegram bot token
         (re.compile(r'(?i)(api\.telegram\.org/(?:file/)?bot)[^/\s"\']+'), r'\1' + MASK),
         (re.compile(r'\bsk-(?:ant-)?[A-Za-z0-9_-]{16,}'), MASK),                                                          # an AI provider's key
         (re.compile(r'(?i)https?://(?:hc-ping\.com|[\w.-]*healthchecks\.io|[\w.-]*uptimerobot\.com|cronitor\.link)/[^\s"\'<>]+'), MASK),
         (re.compile(r'(?i)\b(authorization|x-aggr-(?:key|signature|timestamp)|x-api-key)(["\']?\s*[:=]\s*["\']?)(?:bearer\s+|basic\s+)?[^\s"\',}]{4,}'), r'\1\2' + MASK),
         (re.compile(r'(?i)\b(api[_-]?key|api[_-]?secret|secret[_-]?key|secret|passw(?:or)?d|passphrase|access[_-]?token|bot[_-]?token|telegram[_-]?token|token|signature|chat[_-]?id|telegram[_-]?chat[_-]?id'
                     r'|account[_-]?id|accountid|user[_-]?id|heartbeat[_-]?url)(["\']?\s*[:=]\s*["\']?)([^\s"\',;}&\]]{4,})'), None),
         (re.compile(r'(?i)\b([a-z]:\\+users\\+)[^\\/:*?"<>|\r\n]+'), r'\1' + MASK),
         (re.compile(r'(?i)\b([a-z]:/users/)[^/:*?"<>|\r\n]+'), r'\1' + MASK),
         (re.compile(r'(/home/|/Users/)(?!user\b|\*)[^/\s"\':]+'), r'\1' + MASK),
         (re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b'), MASK),                                                              # an e-mail address
         (re.compile(r'\b(?:[13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[ac-hj-np-z02-9]{11,71})\b'), MASK)]                         # a bitcoin address
_WORDS = {'true', 'false', 'null', 'none', 'set', 'ok', 'missing', MASK}
# the names of a field that holds an amount of an account (a whole part of the name), and the ones that say it is not an amount
MONEY = re.compile(r'(?:^|_)(usd|btc|usdt|eur|eq|equity|bal|balance|balances|total|hold|holds|held|free|qty|amount|amt|filled|quote|quote_spent|cost|fee|fees|cash|value|notional|pnl|profit|loss|spent|deposit|deposits|withdraw|'
                   r'withdrawal|flow|flows|lot|lots|size|sized|want|got|cap|budget|room|reserve|reserved|net|peak|hwm|dust|manual|principal|capital|gain|realized|unrealized|owed|gap|have|need|avail|available|worth|sum)(?:_|$)')
SAFE = re.compile(r'(?:^|_)(pct|percent|bp|bps|price|px|mid|bid|ask|avg|ratio|share|frac|exposure|t|ts|time|day|days|hours|n|count|id|seq|ms|s|h|minutes|rate|target|fee_rate|bps?)(?:_|$)')
IDS = re.compile(r'(?i)^(account|account_?id|sub_?account|user_?id|oid|order_?id|exchange_?id|chat_?id|telegram_chat_id|telegram_token|heartbeat_url|api_?key|key|secret|token|passphrase|nonce|signature|ip|email|e_?mail|address|wallet)$')
# the folders and views that belong to a real account (paper accounts are not one)
ACCT_PATH = re.compile(r'(^|/)(state/)?(live|live_[^/]+|margin[^/]*|forensic|twins)(/|\.json|$)|(^|/)(usd_owners|flows|applied_slo|governance|approvals|consent_log|audit|overrides|cost_report|account_guard|guardian[^/]*|outbox[^/]*|phone)[^/]*\.(json|jsonl|csv)$')
ACCT_VIEW = re.compile(r'^(api_)?(live|live_state|spot_accounts|margin_accounts|margin|harvest|forensic|guardian|governance|outbox|control|bar|attrib|goal|loop|one|cost)')
ACCT_KEY = re.compile(r'^(live|real|account|accounts_live|spot_accounts|margin_accounts|live_state|forensic|holds|bal|balances|core|books|main|status)$')
ACCT_LINE = re.compile(r'(?:^|[\s\d])live(?:[\s_]|$)|כסף אמיתי|הצללה|margin|יתרה|שווי החשבון')
USD_T = re.compile(r'(?<![\w.,])([+-]?\d[\d,]*(?:\.\d+)?)(\s?)(\$|USD\b|דולר)|(\$\s?)([+-]?\d[\d,]*(?:\.\d+)?)')
BTC_T = re.compile(r'(?<![\w.,])([+-]?\d[\d,]*\.\d+)(\s?)(BTC\b|₿|ביטקוין)')
NUM_T = re.compile(r'(?<![\w.,:/-])[+-]?\d[\d,]*(?:\.\d+)?(?![\w%:/-]|\.\d)')
LINK = re.compile(r'(?i)\b(?:https?://|www\.|t\.me/|tg://)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|io|me|co|ru|xyz|app|info|link|site|top|gg|ly)(?:/\S*)?\b')


def _num(s):
    try: return float(str(s).replace(',', ''))
    except Exception: return None


def _digits(s): return len(re.sub(r'\D', '', str(s)).lstrip('0'))


def forward(text, prefix=PREFIX):
    """a headline or any other text from outside, on its way to Telegram: look-alike forms folded (NFKC), invisible, bidirectional and
    control characters gone, links gone, and marked as a machine text"""
    t = unicodedata.normalize('NFKC', str(text or ''))
    t = ''.join(c for c in t if unicodedata.category(c) not in ('Cf', 'Cc', 'Co', 'Cs', 'Cn') or c in '\n\t')
    t = LINK.sub('[קישור הוסר]', t); t = re.sub(r'[ \t]+', ' ', t).strip()
    return (prefix or '') + t


class Privacy:
    def __init__(self, home, known=None, amounts=None, price=None, on=None, salt_file=None):
        """known() -> the secret strings and ids in memory; amounts() -> the balances of the real-money accounts now (dollars and BTC);
        price() -> the last price (a number near it is a price, not an amount); on() -> enforce.privacy is on"""
        self.home = str(home or ''); self.known = known or (lambda: []); self.amounts = amounts or (lambda: []); self.price = price or (lambda: None); self.on = on or (lambda: True)
        self.salt_file = salt_file or (os.path.join(self.home, 'state', 'privacy_salt.txt') if self.home else None); self._salt = None; self.n = dict(line=0, out=0, refused=0)

    # ---------------------------------------------------------------- pieces
    def salt(self):
        """this install's own random value: an order id becomes the same #xxxxxx in every file of this computer, and cannot be tried back"""
        if self._salt: return self._salt
        try:
            v = open(self.salt_file, encoding='utf-8').read().strip()
            if len(v) >= 32: self._salt = v; return v
        except Exception: pass
        self._salt = secrets.token_hex(16)
        try:
            os.makedirs(os.path.dirname(self.salt_file), exist_ok=True)
            with open(self.salt_file, 'w', encoding='utf-8') as f: f.write(self._salt)
        except Exception: pass
        return self._salt

    def ref(self, s): return '#' + hashlib.sha256((self.salt() + '|' + str(s)).encode()).hexdigest()[:6]

    def secrets_(self, t):
        """keys, tokens, ids and personal folders: masked in every text, whatever its level or its kind"""
        try: kn = sorted({str(v) for v in self.known() if v is not None and len(str(v)) > 4 and str(v) not in ('False', 'None')}, key=len, reverse=True)
        except Exception: kn = []
        for v in kn: t = t.replace(v, MASK)
        for rx, sub in RULES:
            if sub is None: t = rx.sub(lambda m: m.group(0) if m.group(3).lower() in _WORDS or m.group(3)[:1] in '{[(' else m.group(1) + m.group(2) + MASK, t)
            else: t = rx.sub(sub, t)
        t = CID.sub(lambda m: self.ref(m.group(0)), t)
        if self.home and len(self.home) > 3:
            for h in {self.home, self.home.replace('/', '\\'), self.home.replace('\\', '\\\\'), self.home.replace('\\', '/')}: t = t.replace(h, '<bot>')
        return t

    def _amts(self):
        try: a = [abs(float(x)) for x in self.amounts() if x is not None]
        except Exception: a = []
        return [x for x in a if x > 0]

    def _is_price(self, v):
        try: p = float(self.price() or 0)
        except Exception: p = 0.
        return p > 0 and .5 * p <= abs(v) <= 2. * p

    def balances(self, t, amts=None):
        """the balances of a real-money account now, wherever they stand in a text (a number shown to its own precision)"""
        amts = self._amts() if amts is None else amts
        if not amts: return t
        def hit(tok, near=False):
            v = _num(tok)
            if v is None or v == 0 or _digits(tok) < (2 if near else 4) or self._is_price(v): return False
            d = len(tok.split('.')[1]) if '.' in tok else 0
            return any(abs(abs(v) - a) <= .5 * 10 ** -d + 1e-9 * a for a in amts)
        t = USD_T.sub(lambda m: (MASK + m.group(2) + m.group(3) if hit(m.group(1), True) else m.group(0)) if m.group(1) else (m.group(4) + MASK if hit(m.group(5), True) else m.group(0)), t)
        return NUM_T.sub(lambda m: MASK if hit(m.group(0)) else m.group(0), t)

    def money_text(self, t):
        """every dollar and BTC amount of an account's text; a number near the price is a price and stays"""
        def usd(m):
            tok = m.group(1) or m.group(5); v = _num(tok)
            if v is None or self._is_price(v): return m.group(0)
            return MASK + m.group(2) + m.group(3) if m.group(1) else m.group(4) + MASK
        return BTC_T.sub(lambda m: MASK + m.group(2) + m.group(3), USD_T.sub(usd, t))

    # ---------------------------------------------------------------- what the callers use
    def line(self, t):
        """a log line, whatever its level"""
        t = str(t)
        if not self.on(): return t
        try: self.n['line'] += 1; return self.balances(self.secrets_(t))
        except Exception: self.n['refused'] += 1; return REFUSED

    def walk(self, x, acct=False, key='', amts=None):
        """a JSON value: ids by their field's name, amounts inside an account's part, texts as texts"""
        if isinstance(x, dict):
            a = acct or x.get('mode') in ('live', 'shadow') and any(k in x for k in ('equity', 'bal', 'balances', 'core', 'orders'))
            return {(self.secrets_(k) if isinstance(k, str) else k): (MASK if isinstance(k, str) and IDS.match(k) and v not in (None, '', False, True) and not isinstance(v, (dict, list)) and not self._named(k, v)
                                                                      else self.walk(v, a or (isinstance(k, str) and bool(ACCT_KEY.match(k)) and k in ('live', 'real', 'live_state', 'spot_accounts', 'margin_accounts', 'forensic')), str(k), amts))
                    for k, v in x.items()}
        if isinstance(x, (list, tuple)): return [self.walk(v, acct, key, amts) for v in x]
        if isinstance(x, bool) or x is None: return x
        if isinstance(x, (int, float)):
            if acct and self.money_key(key): return MASK if x else x
            if amts and x and not self._is_price(x) and any(abs(abs(float(x)) - a) <= 1e-6 * a for a in amts) and _digits(repr(x)) >= 4: return MASK
            return x
        t = self.secrets_(str(x))
        if acct and self.money_key(key) and _num(t) is not None: return MASK if _num(t) else t
        t = self.balances(t, amts)
        return self.money_text(t) if acct else t

    @staticmethod
    def _named(k, v):
        """a field called key or token that holds a name of the program and not a credential ('gate.cash', 'v7ns')"""
        return str(k).lower() in ('key', 'account') and isinstance(v, str) and len(v) < 40 and not re.search(r'[0-9a-fA-F]{12,}|[A-Za-z0-9+/=_-]{24,}', v)

    @staticmethod
    def money_key(k):
        k = re.sub(r'([a-z])([A-Z])', r'\1_\2', str(k)).lower()
        return bool(MONEY.search(k)) and not SAFE.search(re.sub(r'(?:^|_)(usd|btc)$', '', k)) or k in ('usd', 'btc', 'qty', 'eq')

    def _csv(self, t, acct):
        rd = list(csv.reader(io.StringIO(t))); h = rd[0]; drop = [i for i, c in enumerate(h) if acct and self.money_key(c.strip())]; ids = [i for i, c in enumerate(h) if IDS.match(c.strip())]
        if not drop and not ids: return self.balances(self.secrets_(t))
        o = io.StringIO(); w = csv.writer(o, lineterminator='\n'); w.writerow(h)
        for r in rd[1:]: w.writerow([MASK if (i in drop and (_num(v) or _num(v) is None and v)) or (i in ids and v) else v for i, v in enumerate(r)])
        return self.money_text(self.balances(self.secrets_(o.getvalue()))) if acct else self.balances(self.secrets_(o.getvalue()))

    def out(self, t, acct=False, kind=None):
        """a text that leaves the computer. A text it cannot scrub does not leave (a refusal line goes instead)"""
        t = str(t)
        try:
            self.n['out'] += 1; amts = self._amts(); s = t.lstrip()
            if kind in (None, 'json') and s[:1] in '{[':
                try: return json.dumps(self.walk(json.loads(t), acct, '', amts), ensure_ascii=False, indent=1 if '\n ' in t[:400] else None)
                except ValueError: pass
            if kind == 'jsonl' or kind is None and s[:1] == '{':
                L = []
                for x in t.splitlines():
                    try: L.append(json.dumps(self.walk(json.loads(x), acct, '', amts), ensure_ascii=False))
                    except ValueError: L.append(self._text(x, acct, amts))
                return '\n'.join(L) + ('\n' if t.endswith('\n') else '')
            if kind == 'csv': return self._csv(t, acct)
            return '\n'.join(self._text(x, acct, amts) for x in t.split('\n'))
        except Exception: self.n['refused'] += 1; return REFUSED

    def _text(self, x, acct, amts):
        x = self.balances(self.secrets_(x), amts); return self.money_text(x) if acct or ACCT_LINE.search(x) else x

    def file(self, rel, t):
        """one file or view of an export: its path says whether it belongs to an account"""
        r = str(rel).replace('\\', '/'); b = r.rsplit('/', 1)[-1]
        if b == os.path.basename(self.salt_file or 'privacy_salt.txt'): return MASK
        acct = bool(ACCT_VIEW.match(b)) if r.startswith('views/') else bool(ACCT_PATH.search(r))
        kind = 'jsonl' if b.endswith('.jsonl') else 'csv' if b.endswith('.csv') else 'json' if b.endswith('.json') else 'text'
        return self.out(t, acct=acct, kind=kind)

    def report(self, t):
        """a report or an alert sent by Telegram: no secret, no id, no personal folder, no balance"""
        return self.line(t)
