"""V0.11 stage 2, batch S2D (B5, X6): the runtime privacy scrubber (enforce.privacy, default on).

A log line, an export, a report, a Telegram message and what is sent to the cloud AI never carry a key, a token, an account or order id, a
balance or a personal path. What each caller asks for:
  line(text)      a log line, at EVERY level (there is no level that passes unmasked): secrets, tokens, the heartbeat address, chat and account
                  ids, the bot's order ids (kept apart as #xxxxxx, so two lines about one order still match), personal folders, and the numbers
                  that are a balance of a real-money account now (known_amounts);
  out(text)       a text on its way out of the computer: the same, and every amount inside an account's part of a JSON or CSV text (acct=True:
                  the whole text belongs to an account);
  file(rel, text) one file of an export or of the weekly copy to another disk: every file under state/ and data/ is an ACCOUNT's file, unless PUBLIC
                  names it (market data, models, paper accounts), so a file nobody has seen yet is an account's from its first day;
  forward(text)   a text that came from the internet and goes to Telegram: NFKC, no zero-width, bidirectional or control characters, no
                  links, and the sentence that says it is a machine text and not an instruction.
In an account's file a number stays only when the name of its field says that it is a price, a percent, a ratio, a time or a count (kind()), or when it
is a time stamp or a small whole number; any other number is masked, also in a field with a name nobody has seen yet, and an id is masked where it is a
dictionary's key too. In free text the amounts with a unit, the ones after a word such as "equity" and the bare decimals are masked: a sentence that
spells an amount in words, or a whole number without a unit, is not recognized (KNOWN_LIMITS).
What stays: prices, percents, shares, times, counts and the paper accounts: a unitless picture (O15), enough to find a bug.
The values it masks come from the engine's memory (known(): the configuration, the accounts' states, the values the keys files hold): this
module opens no secret for a check. A text it fails to scrub is not sent (out() raises nothing: it answers with a refusal line).
The bot never asks for a key, a password or a code in a message. Stdlib only."""
import csv, functools, gzip, hashlib, io, json, os, re, secrets, unicodedata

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
# the words in the name of a field (kind() reads them; a name is cut at '_' and at a capital letter). UNIT and MONEY say an amount of an account; RATIO, PRICE,
# TIME and COUNT say that it is not one
UNIT = set('usd btc usdt usdc eur ils gbp dollars sats'.split())
MONEY = set('eq equity bal balance balances total hold holds held free qty amount amt filled quote cost costs fee fees cash value val notional pnl profit loss spent deposit deposits withdraw withdrawal withdrawals flow flows lot lots size '
            'sized want got cap budget room reserve reserved net peak hwm dust manual principal capital gain realized unrealized owed gap have need avail available worth sum paid pay dep wd turnover interest tax income money'.split())
RATIO = set('pct pcts percent bp bps ratio share frac rate rates prob corr sharpe lev leverage dd hit lift mult scale factor gamma theta alpha beta score points pts pit pctile quantile irr brier skill chance trust stake vol kb mb gb'.split())
PRICE = set('price prices px'.split())
LEVEL = set('bid ask mid avg open high low close stop entry level limit tp sl hi lo vwap top bottom anchor arr mid0 mid1 bo bh bl bc ao ah al ac e1 e2 e3 t1 t2 t3 q5 q10 q25 q50 q75 q90 q95'.split())          # a price, or a sleeve's name ('bid'): only a number near the price is a price
FRAC = set('target targets exposure dial weight weights maker taker fm ft slip'.split())                                  # a part of the account: stays while it is not above 1, or a whole percent
STAGES = set('stages timings cpu'.split())                                                                             # a box of durations: its names are the names of the steps
TIME = set('t ts time day days date hour hours minutes mins sec secs seconds ms s h age at since until month year week boot expires due dur wait'.split())
LONG = set('days hours h s ms mins minutes sec secs seconds age at ts t since until n count cnt'.split())            # at the end of a name with a money word: how long, when or how many ('hold_h', 'loss_n')
COUNT = set('n count cnt seq version rank bars bar port pid code http status orders fills trades rejects rejected errors tries streak files rows checks boots runs sent placed line lines step steps done signals sells buys closed pass windows analogs paths jobs tests chases pages late caught'.split())
IDS = re.compile(r'(?i)^(account|account_?id|sub_?account|user_?id|oid|order_?id|exchange_?id|chat_?id|telegram_chat_id|telegram_token|heartbeat_url|api_?key|key|secret|token|passphrase|nonce|signature|ip|email|e_?mail|address|wallet)$')
# the files under state/, data/ and learn/ that are NOT an account's: market data, what was learned from it, and the paper accounts, which start from their own
# 1,000$. A name stands here only after its writer was read; every other file is an account's, also one that a later version adds
PUBLIC = re.compile(r'''^(?:
    data/(?:hist|historical|updates|official|collect|pit|raw|record|record_agg|quarantine|coins|eth|ranges|bandpid|horizons|tfsim|steps|targets|factory|forward)/.+
  | data/live_1min\.csv
  | learn/(?:oos\.pkl|latest\.json|forecasts\.csv)
  | state/(?:ledger|history)(?:_(?:v\d[a-z]*|s1|controls|controls_ledger))?\.csv
  | state/(?:history_all_[\w.-]+|baseline(?:_v\d[a-z]*)?|ledger_prep|ledger_stamps|onchain_check|onchain_used|funding_gate|walk_cache|v7lab|futuremap|gbm28|hist28|analog2|allhz|arena|multi|magnitude|obmodel|r13|path9|pf|regime
        |lab|eth|execlearn|fill_audit|replay|superaudit|ideas|vaults|predictions_history|market_state|venuewatch|brain_shadow)\.json
  | state/(?:arena_plans|magnitude|market_state_log|news|regime|replay_check|replay_hash|research_log|trials|venue_health|venue_meta)\.jsonl
  | state/(?:predictions|mtf_log|magnitude_rv|pinned_funding|pinned_funding_rt|pinned_rate|gaps|heartbeat|engine_starts)\.csv
  | state/(?:lab|swings|forecasts|surprise|analog|candlex|learn28|measure|replay_arena|minmove)/.+
)$''', re.X)
PACKED = re.compile(r'(?:\.(?:gz|tmp|bak|old|incompatible|[12]))+$')
# a real-money or margin account's own folders and what stands for them: they never go to the weekly copy, not even cleaned
ACCT_DIR = re.compile(r'^state/(?:live|live_[^/]+|margin[^/]*|forensic|twins)(?:[/.]|$)')
# the views that show the market, the research and the paper accounts; every other view is read as an account's, except the paper accounts inside it
VIEW_PUBLIC = re.compile(r'^(?:api_)?(?:aggregates|research|registry|factory|lab|swings|forecasts|allhz|ranges|horizons|steps|tfsim|timeframes|analog|magnitude|measure|hist28|tm_info|modules|verdicts|frozen|rules|switches|history_[\w.-]+|account_[\w]+)$')
PAPER = re.compile(r'^(?:v\d[a-z]{0,2}|s1|d|paper|controls?|ctl\w*)$')
ACCT_KEY = re.compile(r'^(live|real|account|accounts_live|spot_accounts|margin_accounts|live_state|forensic|holds|bal|balances|core|books|main|status)$')
ACCT_LINE = re.compile(r'(?:^|[\s\d])live(?:[\s_]|$)|כסף אמיתי|הצללה|margin|יתרה|שווי החשבון')
USD_T = re.compile(r'(?<![\w.,])([+-]?\d[\d,]*(?:\.\d+)?)(\s?)(\$|USD\b|דולר)|(\$\s?)([+-]?\d[\d,]*(?:\.\d+)?)')
BTC_T = re.compile(r'(?<![\w.,])([+-]?\d[\d,]*\.\d+)(\s?)(BTC\b|₿|ביטקוין)')
NUM_T = re.compile(r'(?<![\w.,:/-])[+-]?\d[\d,]*(?:\.\d+)?(?![\w%:/-]|\.\d)')
# an account's free text: name=number, a word that says an amount before a number, a unit before it; and what says that a number is a price
KV_T = re.compile(r'(["\']?)([A-Za-z_][\w.]*)(["\']?\s*[=:]\s*["\']?\$?)([+-]?\d[\d,]*(?:\.\d+)?)(?![\w%])')
WORD_T = re.compile(r'(?i)((?:\b(?:equity|balance|total|cash|budget|deposit|withdrawal|profit|loss|worth|value|amount|spent|fees?)\b|שווי|יתר[הת]|הון|סכום|תקציב|רווח|הפסד|הפקד|משיכ|עמל[הת]|כסף|מזומן)[^\d\n%*]{0,14})([+-]?\d[\d,]*(?:\.\d+)?)(?!\s?%|[\w:/-]|\.\d)')
PRE_T = re.compile(r'(?i)(\b(?:BTC|USDT?|EUR)\b\s*[=:]?\s*)([+-]?\d[\d,]*(?:\.\d+)?)(?![\w%:/-]|\.\d)')
PRICE_W = re.compile(r'(?i)(?:@|\b(?:at|now|price|px|limit|stop|target|level|above|below|bid|ask|mid|close|open)\b|מחיר|שער|לימיט|סטופ|יעד|רמה|מעל|מתחת|עכשיו|(?:^|[\s(])[בלמ]-?)["\']?[\s:=$~]*$')
BTC_I = re.compile(r'(?<![\w.,])[+-]?\d[\d,]*(\s?)(BTC\b|₿|ביטקוין)')                                                # a whole number of coins
MEASURE = re.compile(r'\s?(?:ms|s|sec|m|min|h|KB|MB|GB|x|שני|דק|שע|ימים|נקודות|אחוז)\b|\s(?:שניות|דקות|שעות|אחוזים)')      # after a number: a time, a size, points
NAME_T = re.compile(r'([A-Za-z_][\w.]*)["\']?\s*[=:]\s*["\']?$')
ID_T = re.compile(r'(?<![\w.#/-])[A-Za-z0-9][A-Za-z0-9_-]{6,}(?![\w/]|\.\w)')
DATE_T = re.compile(r'(?:19|20)\d{2}-?(?:0\d|1[0-2])(?:-?[0-3]\d)?(?:[T_ -]?\d{4,6}(?!\d))?')
SUB_ID = re.compile(r'\bup\d{6,}\b')                                                                                   # how the exchange names an account
JSON_T = re.compile(r'"((?:[^"\\]|\\.)*)"(\s*:)?|(?<![\w.])-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?')
LINK = re.compile(r'(?i)\b(?:https?://|www\.|t\.me/|tg://)\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|io|me|co|ru|xyz|app|info|link|site|top|gg|ly)(?:/\S*)?\b')


def _num(s):
    try: return float(str(s).replace(',', ''))
    except Exception: return None


def _int(s):
    """the number a text spells: a whole one as int, so that 12 and 12.0 stay apart"""
    return int(s) if re.fullmatch(r'\s*[+-]?\d{1,18}\s*', str(s)) else _num(s)


def _digits(s): return len(re.sub(r'\D', '', str(s)).lstrip('0'))


@functools.lru_cache(maxsize=20000)
def kind(name):
    """what the name of a field says about its number: amount / ratio / price / level / frac / time / count, or '' when it says nothing"""
    p = [x for x in re.split(r'[^a-z0-9]+', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(name)).lower()) if x]; s = set(p)
    if not p: return ''
    if re.search(r'(?:^|[^A-Za-z])[A-Z]{3,6}$', str(name)): return 'amount'         # the code of a coin: how much of it there is
    if s & RATIO: return 'amount' if p[-1] in UNIT else 'ratio'                  # share_usd is an amount, usd_share is not
    if s & PRICE: return 'price'
    if s & UNIT: return 'count' if p[-1] in ('n', 'count') else 'amount'
    if s & LEVEL and not s & MONEY: return 'time' if len(p) > 1 and p[-1] in LONG else 'level'
    if s & MONEY: return 'time' if len(p) > 1 and p[-1] in LONG else 'amount'
    if s & FRAC: return 'frac'
    if s & TIME: return 'time'
    return 'count' if s & COUNT else ''


def is_account(rel):
    """does the file belong to a real account? Every file under state/, data/ and learn/ does, unless PUBLIC names it"""
    r = re.sub(r'^(?:\./)+', '', str(rel).replace('\\', '/')); r = PACKED.sub('', r)
    return r.split('/')[0] in ('state', 'data', 'learn') and not PUBLIC.match(r)


def forward(text, prefix=PREFIX):
    """a headline or any other text from outside, on its way to Telegram: look-alike forms folded (NFKC), invisible, bidirectional and
    control characters gone, links gone, and marked as a machine text"""
    t = unicodedata.normalize('NFKC', str(text or ''))
    t = ''.join(c for c in t if unicodedata.category(c) not in ('Cf', 'Cc', 'Co', 'Cs', 'Cn') or c in '\n\t')
    t = LINK.sub('[קישור הוסר]', t); t = re.sub(r'[ \t]+', ' ', t).strip()
    return (prefix or '') + t


def way(rel):
    """what the weekly copy does with a file: 'leave' (keys, settings, an account's own folder, an account's file that is not a text), 'copy' (the market's
    recordings, and what is not a text and no account's), 'clean' (every other text)"""
    r = str(rel).replace('\\', '/'); b = PACKED.sub('', r.rsplit('/', 1)[-1])
    if r.split('/')[0] not in ('state', 'data', 'learn') or ACCT_DIR.match(r) or b in ('privacy_salt.txt', 'token.txt'): return 'leave'
    if re.match(r'data/(?:hist|historical|updates|official|record|record_agg|raw)/', r): return 'copy'
    if b.endswith(('.json', '.jsonl', '.csv', '.txt', '.log', '.flag', '.md')): return 'clean'
    return 'leave' if is_account(r) else 'copy'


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
        t = SUB_ID.sub(lambda m: self.ref(m.group(0)), CID.sub(lambda m: self.ref(m.group(0)), t))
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
            if v is None or v == 0 or _digits(tok) < (5 if self._is_price(v) else 2 if near else 4): return False          # a number near the price is a balance only when five digits of it agree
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
            o = {}
            for k, v in x.items():
                o[self._free(o, self.secrets_(k)) if isinstance(k, str) else k] = (MASK if isinstance(k, str) and IDS.match(k) and v not in (None, '', False, True) and not isinstance(v, (dict, list)) and not self._named(k, v)
                    else self.walk(v, a or (isinstance(k, str) and bool(ACCT_KEY.match(k)) and k in ('live', 'real', 'live_state', 'spot_accounts', 'margin_accounts', 'forensic')), str(k), amts))
            return o
        if isinstance(x, (list, tuple)): return [self.walk(v, acct, key, amts) for v in x]
        if isinstance(x, bool) or x is None: return x
        if isinstance(x, (int, float)):
            if acct and self.money_key(key): return MASK if x else x
            if amts and x and any(abs(abs(float(x)) - a) <= 1e-6 * a for a in amts) and _digits(repr(x)) >= (5 if self._is_price(x) else 4): return MASK
            return x
        t = self.secrets_(str(x))
        if acct and self.money_key(key) and _num(t) is not None: return MASK if _num(t) else t
        t = self.balances(t, amts)
        return self.money_text(t) if acct else t

    @staticmethod
    def _free(o, k):
        """a masked key that is already in the dictionary (two ids that are both ***) gets a number, so that no line of the file is lost"""
        n = 2; q = k
        while q in o: q = f'{k}~{n}'; n += 1
        return q

    @staticmethod
    def _named(k, v):
        """a field called key or token that holds a name of the program and not a credential ('gate.cash', 'v7ns')"""
        return str(k).lower() in ('key', 'account') and isinstance(v, str) and len(v) < 40 and not re.search(r'[0-9a-fA-F]{12,}|[A-Za-z0-9+/=_-]{24,}', v)

    @staticmethod
    def money_key(k): return kind(k) == 'amount'

    # ---------------------------------------------------------------- an account's file
    def _keep(self, key, x, money=False):
        """may this number of an account leave? (money: it stands inside a field that holds amounts)"""
        a = abs(x); k = kind(key)
        if not a or a != a or a == float('inf') or 1.2e9 <= a <= 2.2e9 or 1.2e12 <= a <= 2.2e12: return True                    # nothing, or a time stamp
        if k in ('ratio', 'price', 'time'): return True
        if k == 'amount': return False
        if k == 'count': return isinstance(x, int)
        if k == 'frac': return a <= 1. or a <= 100 and float(a).is_integer()
        return k == 'level' and self._near(a) or not money and isinstance(x, int) and a < 100

    def _near(self, a):
        try: p = float(self.price() or 0)
        except Exception: p = 0.
        return .1 * p <= a <= 10. * p if p > 0 else a >= 1000.

    def _ids(self, t):
        """the names that look like an id of an account or of an order (five digits or more in one word, dates and times aside) -> their short name"""
        def one(m):
            w = m.group(0); r = DATE_T.sub('', w); n = sum(c.isdigit() for c in r)
            if n < 5 or w.isdigit() and (1.2e9 <= int(w) <= 2.2e9 or 1.2e12 <= int(w) <= 2.2e12 or len(w) < 8): return w
            return self.ref(w)
        return ID_T.sub(one, t)

    def acct_text(self, t, amts=None):
        """free text of an account's file: ids, and every number that is an amount or may be one; a price stays when a word says that it is a price"""
        t = self._ids(self.secrets_(str(t)))
        t = KV_T.sub(lambda m: m.group(0) if self._keep(m.group(2), _int(m.group(4)) or 0) or kind(m.group(2)) == '' else m.group(1) + m.group(2) + m.group(3) + MASK, t)
        t = WORD_T.sub(lambda m: m.group(1) + MASK if _num(m.group(2)) and not re.search(r'(?i)מחיר|price|@', m.group(1)) else m.group(0), t)
        priced = lambda m, v: self._is_price(v) and bool(PRICE_W.search(m.string[max(0, m.start() - 16):m.start()]))
        def usd(m):
            v = _num(m.group(1) or m.group(5))
            if not v or priced(m, v): return m.group(0)
            return MASK + m.group(2) + m.group(3) if m.group(1) else m.group(4) + MASK
        t = BTC_I.sub(lambda m: MASK + m.group(1) + m.group(2), BTC_T.sub(lambda m: MASK + m.group(2) + m.group(3), USD_T.sub(usd, t)))
        t = PRE_T.sub(lambda m: m.group(0) if not _num(m.group(2)) or m.group(1).lower().startswith('btc') and self._is_price(_num(m.group(2))) else m.group(1) + MASK, t)
        def bare(m):
            w = m.group(0); v = _num(w); d = len(w.split('.')[1]) if '.' in w else 0
            n = NAME_T.search(m.string[max(0, m.start() - 40):m.start()])
            if n and kind(n.group(1)): return w                                  # name=number: decided above by the name
            if not v or not d and ',' not in w or 1.2e9 <= abs(v) <= 2.2e9 or priced(m, v) or d < 5 and MEASURE.match(m.string, m.end()): return w
            return MASK if d >= 5 or abs(v) >= 100 else w
        return self.balances(NUM_T.sub(bare, t), amts)

    def acct_walk(self, x, key='', money=False, amts=None, paper=False):
        """a JSON value of an account's file. paper: a view, where a paper account inside it keeps its numbers"""
        if isinstance(x, dict):
            if paper and any(isinstance(x.get(k), str) and PAPER.match(x[k]) for k in ('key', 'k', 'name', 'acct_key')) and not any('real' in str(k) or 'live' in str(k) for k in x): return self.walk(x, False, key, amts)
            o = {}
            for k, v in x.items():
                n = str(k); box = isinstance(v, (dict, list, tuple))
                if paper and box and PAPER.match(n): o[n] = self.walk(v, False, n, amts); continue
                if IDS.match(n) and v not in (None, '', False, True) and not box and not self._named(n, v): o[n] = MASK; continue
                if box and n in STAGES: o[n] = self.walk(v, False, n, amts); continue
                o[self._free(o, self._ids(self.secrets_(n)))] = self.acct_walk(v, n, money or box and kind(n) == 'amount', amts, paper)
            return o
        if isinstance(x, (list, tuple)): return [self.acct_walk(v, key, money, amts, paper) for v in x]
        if isinstance(x, bool) or x is None: return x
        if isinstance(x, (int, float)): return x if self._keep(key, x, money) else MASK
        t = str(x)
        if re.fullmatch(r'\s*[+-]?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?\s*', t) and _num(t) is not None: return t if self._keep(key, _int(t), money) else MASK
        return self.acct_text(t, amts)

    def _acct_csv(self, t, amts):
        rd = list(csv.reader(io.StringIO(t)))
        if not rd: return t
        head = not any(_num(c) is not None for c in rd[0]); h = [c.strip() for c in rd[0]] if head else []; o = io.StringIO(); w = csv.writer(o, lineterminator='\n')
        for i, r in enumerate(rd):
            if head and not i: w.writerow([self._ids(self.secrets_(c)) for c in r]); continue
            w.writerow([MASK if v and IDS.match(n) and not self._named(n, v) else self.acct_walk(v, n, False, amts) for v, n in zip(r, h + [''] * (len(r) - len(h)))])
        return o.getvalue()

    def _cut(self, t, amts):
        """an account's JSON that does not parse (its last part only, or a line that was cut): number by number, each under the last name before it"""
        last = ['']
        def one(m):
            if m.group(1) is not None:
                if m.group(2): last[0] = m.group(1); return '"' + self._ids(self.secrets_(m.group(1))) + '"' + m.group(2)
                v = self.acct_walk({last[0]: m.group(1)}, '', False, amts); return json.dumps(next(iter(v.values())), ensure_ascii=False)
            v = _int(m.group(0)); return m.group(0) if v is None or self._keep(last[0], v, True) else '"' + MASK + '"'
        return JSON_T.sub(one, t)

    def account(self, t, kind_='json', paper=False):
        """the whole text of an account's file (kind_: json / jsonl / csv / text)"""
        t = str(t); amts = self._amts()
        try:
            self.n['out'] += 1
            if kind_ == 'json':
                try: return json.dumps(self.acct_walk(json.loads(t), '', False, amts, paper), ensure_ascii=False, indent=1 if '\n ' in t[:400] else None)
                except ValueError: return self._cut(t, amts)
            if kind_ == 'csv': return self._acct_csv(t, amts)
            L = []
            for x in t.split('\n'):
                if x.lstrip()[:1] in ('{', '[') and x.strip():
                    try: L.append(json.dumps(self.acct_walk(json.loads(x), '', False, amts, paper), ensure_ascii=False)); continue
                    except ValueError:
                        if kind_ == 'jsonl': L.append(self._cut(x, amts)); continue
                L.append(self.acct_text(x, amts))
            return '\n'.join(L)
        except Exception: self.n['refused'] += 1; return REFUSED

    def settings(self, t, example=None):
        """config.json: the settings that are the package's own stay as they are; an amount or an id that the owner set himself is masked"""
        try: ex = json.load(open(example or os.path.join(self.home, 'config.example.json'), encoding='utf-8'))
        except Exception: ex = {}
        amts = self._amts()
        def go(a, b, k):
            if isinstance(a, dict): return {(n if isinstance(b, dict) and n in b else self._ids(self.secrets_(str(n)))): go(v, b.get(n) if isinstance(b, dict) else None, str(n)) for n, v in a.items()}
            if a == b: return a
            if isinstance(a, str): return MASK if a and IDS.match(k) and not self._named(k, a) else self.walk(a, False, k, amts) if kind(k) != 'amount' or _num(a) is None else MASK
            if isinstance(a, list): return [go(v, None, k) for v in a]
            return MASK if a and not isinstance(a, bool) and isinstance(a, (int, float)) and kind(k) == 'amount' else self.walk(a, False, k, amts)
        try: return json.dumps(go(json.loads(t), ex, ''), ensure_ascii=False, indent=1)
        except Exception: self.n['refused'] += 1; return REFUSED

    # ---------------------------------------------------------------- any other text
    def _csv(self, t, acct, amts=None):
        rd = list(csv.reader(io.StringIO(t)))
        if not rd: return t
        h = rd[0]; drop = [i for i, c in enumerate(h) if acct and self.money_key(c.strip())]; ids = [i for i, c in enumerate(h) if IDS.match(c.strip())]
        if not drop and not ids: return self.balances(self.secrets_(t), amts)
        o = io.StringIO(); w = csv.writer(o, lineterminator='\n'); w.writerow(h)
        for r in rd[1:]: w.writerow([MASK if (i in drop and (_num(v) or _num(v) is None and v)) or (i in ids and v and not self._named(h[i], v)) else v for i, v in enumerate(r)])
        return self.money_text(self.balances(self.secrets_(o.getvalue()), amts)) if acct else self.balances(self.secrets_(o.getvalue()), amts)

    def out(self, t, acct=False, kind=None, least=0):
        """a text that leaves the computer. A text it cannot scrub does not leave (a refusal line goes instead)"""
        t = str(t)
        try:
            self.n['out'] += 1; amts = [a for a in self._amts() if not least or len(f'{a:.8f}'.replace('.', '').strip('0')) >= least]; s = t.lstrip()          # least: only a balance with so many digits is looked for
            if kind in (None, 'json') and s[:1] in '{[':
                try: return json.dumps(self.walk(json.loads(t), acct, '', amts), ensure_ascii=False, indent=1 if '\n ' in t[:400] else None)
                except ValueError: pass
            if kind == 'jsonl' or kind is None and s[:1] == '{':
                L = []
                for x in t.splitlines():
                    try: L.append(json.dumps(self.walk(json.loads(x), acct, '', amts), ensure_ascii=False))
                    except ValueError: L.append(self._text(x, acct, amts))
                return '\n'.join(L) + ('\n' if t.endswith('\n') else '')
            if kind == 'csv': return self._csv(t, acct, amts)
            return '\n'.join(self._text(x, acct, amts) for x in t.split('\n'))
        except Exception: self.n['refused'] += 1; return REFUSED

    def _text(self, x, acct, amts):
        x = self.balances(self.secrets_(x), amts); return self.money_text(x) if acct or ACCT_LINE.search(x) else x

    def file(self, rel, t):
        """one file or view of an export, or of the weekly copy: its path says whether it belongs to an account (everything does that no list names)"""
        r = str(rel).replace('\\', '/'); b = PACKED.sub('', r.rsplit('/', 1)[-1])
        if b == os.path.basename(self.salt_file or 'privacy_salt.txt') or b == 'token.txt': return MASK
        k = 'jsonl' if b.endswith('.jsonl') else 'csv' if b.endswith('.csv') else 'json' if b.endswith('.json') else 'text'
        if r == 'config.json': return self.settings(t)
        view = r.startswith('views/'); mixed = view or r.startswith('state/snapshots/')          # the time machine's lines hold the paper accounts beside the real one
        if view and VIEW_PUBLIC.match(b.rsplit('.', 1)[0]): return self.out(t, kind=k)
        if not view and not is_account(r): return self.out(t, kind=k, least=6 if r.split('/')[0] in ('state', 'data', 'learn') else 0)      # a paper account's 1,000$ is not the owner's
        return self.account(t, k, paper=mixed)

    def pack(self, rel, b):
        """the bytes of one file on their way to the weekly copy (way(rel) == 'clean'): cleaned like in an export; a packed text is opened, cleaned and packed
        again. None = it could not be cleaned, and stays on this computer"""
        r = str(rel).replace('\\', '/'); z = r.endswith('.gz')
        try: t = self.file(r, (gzip.decompress(b) if z else b).decode('utf-8'))
        except Exception: return None
        return None if t in (REFUSED, MASK) else gzip.compress(t.encode(), 6) if z else t.encode()

    def report(self, t):
        """a report or an alert sent by Telegram: no secret, no id, no personal folder, no balance"""
        return self.line(t)
