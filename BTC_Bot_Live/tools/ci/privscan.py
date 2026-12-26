"""V0.11 stage 1, batch MB1B, D1: the privacy and secret scanner (recommendations A.2 D1; charter section 6 and 9).

Whoever can see the repository, charter section 6 forbids in it: account data, real amounts, order ids, folder names and personal details; keys
are never committed. This bot reads every file of the repository (git ls-files: the tracked and the untracked-not-ignored files; without
git, a walk of the folder) and checks five groups, each 'block' or 'report' in tools/ci/rules.toml [privacy]:

  keys          (block)  Telegram bot tokens (digits, a colon, 35 URL-safe characters; also inside a Bot API URL, .../bot<token>/...);
                         Anthropic keys (sk-ant-); high-entropy values assigned to a name with key, secret, token or password in it
                         (quoted anywhere; unquoted in the files where an unquoted value is a literal: .cmd 'set X=...', shell and .env
                         lines, YAML, notes, and a Python comment); private-key blocks; AWS and GitHub token shapes
  paths         (block)  a committed path under the bot's state/, secrets/, data/, backups/, restore/ or runtime/, or a config.json (a
                         forced add bypasses .gitignore); a Windows user-profile path (C:\\Users\\<name>); a home folder with a personal
                         name (/home/<name> and /Users/<name>, with or without a trailing slash; the build machines' generic accounts
                         are not names)
  ids           (block)  the bot's client-order-id shape (bl + 2-4 letters + 13 or more digits: the ms clock and the draw; in a research
                         folder's out/ it is a simulated order and only reported: group research_ids); a literal
                         value assigned to account_id / accountId; a Telegram chat id assigned to chat_id (7 or more digits; a test's
                         made-up one is not flagged); e-mail addresses (example domains excepted; data files too); public IPv4 addresses
                         (also in .jsonl records; never in .csv/.tsv data: research_V0.11/out holds market-data CSVs whose digits can look
                         like an address; a version-like a.b.c.d with a, b under 10 and c under 100 is a version)
  numbers       (report) a balance-like amount next to an account word, in research_notes/, reports/, the comments and docstrings of
                         app/*.py and tests/*.py, and the package's .txt files
  jurisdiction  (report) a country-specific tax or legal statement, flagged for review (charter section 9). The flag never names or
                         guesses the owner's jurisdiction.
MB1B fix round: the token in a Bot API URL, unquoted secrets, a home path without a trailing slash, chat ids, e-mails in data files, IPs
in .jsonl, an address with small first parts and a third part of 100 or more, and an address after a word ending in 'r' ("server ...",
read as a version) were missed before; each is a regex or scope widening of the same groups.

Never opened: anything under the bot's state/, secrets/, data/, learn/, backups/, restore/ or runtime/, and any config.json (only their
names are checked), binary files, files over 32 MB.
A finding prints a redacted excerpt (never the whole secret). A reviewed false positive is accepted by its fingerprint in
tools/ci/privacy_baseline.json (rule + file + the matched text, hashed: the file holds no secret and survives line moves).

Run: python tools/ci/privscan.py [--root DIR] [--files F ...] [--update-baseline-file PATH]. Exit 1 when a group in 'block' mode has a
finding that is not in the baseline."""
import argparse, ast, hashlib, io, json, math, os, re, sys, tokenize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

GROUPS = {'keys': 'block', 'paths': 'block', 'ids': 'block', 'research_ids': 'report', 'numbers': 'report', 'jurisdiction': 'report'}
BASELINE = os.path.join(C.HERE, 'privacy_baseline.json')
BINARY = ('.gz', '.zip', '.pkl', '.pickle', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.webp', '.pdf', '.parquet', '.feather', '.npy', '.npz', '.woff',
          '.woff2', '.ttf', '.otf', '.eot', '.pyc', '.db', '.sqlite', '.xlsx', '.7z', '.exe', '.dll', '.so')
DATA = ('.csv', '.tsv', '.jsonl')                             # data files: only the key rules read them (and never the IP, e-mail or number rules)
MAX_BYTES = 32 * 1024 * 1024
FORBIDDEN_TOP = ('state', 'secrets', 'data', 'backups', 'restore', 'runtime')
NEVER_OPEN = FORBIDDEN_TOP + ('learn',)                       # the bot's private folders and its config.json: names checked, content never read
GENERIC_HOME = {'user', 'users', 'claude', 'runner', 'ubuntu', 'root', 'docker', 'vscode', 'codespace', 'codespaces', 'runneradmin', 'name', 'username',
                'you', 'me', 'someone', 'shared', 'public', 'default', 'administrator', 'admin', 'guest', 'all users', 'all', 'appdata', 'he', 'en',
                'linuxbrew'}
EMAIL_OK = ('example.com', 'example.org', 'example.net', 'example.invalid', 'users.noreply.github.com', 'noreply.github.com', 'anthropic.com', 'localhost',
            'test.invalid', 'domain.com', 'email.com', 'host.com')
NOT_TLD = {'py', 'js', 'json', 'jsonl', 'csv', 'md', 'txt', 'html', 'css', 'png', 'gz', 'zip', 'pkl', 'yml', 'yaml', 'toml', 'cmd', 'bat', 'sh', 'log', 'tmp',
           'svg', 'ts', 'npm', 'git'}

# ---------------------------------------------------------------- the rules: (id, group, compiled regex, validator or None, applies to data files)
TG = re.compile(r'(?:(?<=[Bb][Oo][Tt])|(?<![A-Za-z0-9:]))\d{8,10}:[A-Za-z0-9_-]{35}(?![\w-])')
ANT = re.compile(r'sk-ant-(?:api\d\d-|admin\d\d-)?[A-Za-z0-9_-]{20,}')
PRIV = re.compile(r'-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----')
AWS = re.compile(r'(?<![A-Z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Z0-9])')
GHT = re.compile(r'(?<![\w])(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})')
ASSIGN = re.compile(r'''(?i)(?<![\w])([\w.-]*(?:secret|token|passw(?:or)?d|passphrase|api[_-]?key|apikey|access[_-]?key|private[_-]?key|[_-]key|key)[\w-]*)['"]?\s*(?::=|=>|[:=])\s*[bru]?(['"])([^'"\s]{20,200})\2''')
# MB1B fix round: an unquoted value (a .cmd 'set X=...', a shell or .env line, YAML 'name: value', a note) in the files where an unquoted
# value is a literal; code files need quotes for a literal, so there it would be an expression (the quoted rule above covers their literals)
ASSIGN_BARE = re.compile(r'''(?i)(?<![\w])([\w.-]*(?:secret|token|passw(?:or)?d|passphrase|api[_-]?key|apikey|access[_-]?key|private[_-]?key|[_-]key|key)[\w-]*)['"]?[ \t]*(?::=|=>|[:=])[ \t]*([A-Za-z0-9_+=~-]{20,200})(?=$|[\s;,&|)'"<])''')
CODE_EXT = ('.py', '.pyw', '.js', '.mjs', '.ts', '.html', '.htm', '.css', '.json', '.ipynb')
CHAT = re.compile(r'''(?i)(?<![A-Za-z0-9])((?:telegram_?)?chat_?id)['"]?\s*(?::=|=>|[:=])\s*['"]?(-?\d{5,16})(?!\d)''')
CID = re.compile(r'(?<![\w])bl[a-z]{2,4}\d{13,}(?!\d)')
ACCT = re.compile(r'''(?i)['"]?(account_?id|accountIds?|sub_?account)['"]?\s*[:=]\s*\[?\s*['"]([A-Za-z0-9_.-]{3,64})['"]''')
WINUSER = re.compile(r'(?i)(?<![\w])[a-z]:(?:\\\\|\\|/)+(?:users|documents and settings)(?:\\\\|\\|/)+([^\\/\s\'"<>%$,;:]+)')
HOMEP = re.compile(r'(?<![\w.~])/(home|Users)/([A-Za-z][A-Za-z0-9._-]{1,40})(?![A-Za-z0-9_-])')
EMAIL = re.compile(r'(?<![\w.+-])([A-Za-z0-9][A-Za-z0-9._%+-]{0,63})@([A-Za-z0-9](?:[A-Za-z0-9-]{0,62}\.)+([A-Za-z]{2,24}))(?![\w-])')
IPV4 = re.compile(r'(?<![\d.\w])((?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?:\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3})(?![\d.]*\d)(?!\.\d)')
MONEY = re.compile(r'(?:\$\s?\d[\d,]{2,}(?:\.\d+)?|\d[\d,]{2,}(?:\.\d+)?\s?(?:USD|USDT|\$|דולר)|\d+\.\d{4,8}\s?BTC)')
ACCOUNT_WORD = re.compile(r'(?i)balance|equity|deposit|withdraw|my account|the account|owner\'?s account|portfolio|held|holding|locked|reserve|budget|cash|'
                          r'יתרה|יתרת|הון|הפקד|משיכ|החשבון|בחשבון|מוחזק|התיק|תקציב|מזומן')
TAXLAW = re.compile(r'(?i)\btax(?:es|ed|ation)?\b|capital gains|wash[ -]sale|\blaw\b|legal|statute|regulat|\bמס\b|מיסוי|רווחי הון|חוק|פקודת|רגולצי')
JURIS = re.compile(r'(?i)\b(?:IRS|HMRC|CRA|ATO|BaFin|SEC|FCA|ESMA|MiCA|ISA)\b|united states|\bU\.?S\.?A?\b|united kingdom|\bUK\b|israel|germany|france|canada|australia|'
                   r'japan|singapore|switzerland|\bEU\b|european union|ישראל|ארה"ב|ארצות הברית|בריטניה|גרמניה|רשות המסים|מס הכנסה|ביטוח לאומי|האיחוד האירופי')
PLACEHOLDER = re.compile(r'(?i)x{4,}|\*{3,}|\.{3}|<[^>]*>|\{\{|\$\{|%\(|example|placeholder|your[_-]|dummy|redacted|changeme|sample|fake|mock|test|lorem|abcdef|0123456789|'
                         r'_here\b|\bnone\b|\bnull\b')


def entropy(s):
    if not s: return 0.
    n = len(s); c = {}
    for ch in s: c[ch] = c.get(ch, 0) + 1
    return -sum(v / n * math.log2(v / n) for v in c.values())


def redact(s):
    s = str(s)
    return s if len(s) <= 8 else f'{s[:4]}...({len(s)} chars)'


def _assign_ok(name, val):
    """a value assigned to a credential-like name that looks like a real secret: long, high entropy, letters and digits mixed, no spaces,
    not a placeholder, not a digest (pure hex of 32 or more: the trial keys, file hashes) and not a path or a compound key"""
    nm = name.lower()
    if not re.search(r'secret|token|passw|passphrase|api[_-]?key|apikey|access[_-]?key|private[_-]?key', nm) and not re.search(r'(^|[_.-])key$', nm): return False
    if PLACEHOLDER.search(val) or any(ch in val for ch in '/\\|:,;()[]{}#@ '): return False
    if re.fullmatch(r'[0-9a-fA-F]{32,}', val) or re.fullmatch(r'[0-9.eE+-]+', val): return False
    if not (re.search(r'[A-Za-z]', val) and re.search(r'\d', val)): return False
    if re.fullmatch(r'[a-z_.-]+\d*', val) or re.fullmatch(r'[A-Z_.-]+\d*', val): return False      # an identifier, not a key
    return len(val) >= 20 and entropy(val) >= 3.7


def _ip_public(ip):
    a = [int(x) for x in ip.split('.')]
    if a[0] in (0, 10, 127) or a[0] >= 224: return False
    if a[0] == 169 and a[1] == 254: return False
    if a[0] == 172 and 16 <= a[1] <= 31: return False
    if a[0] == 192 and a[1] == 168: return False
    if a[0] == 100 and 64 <= a[1] <= 127: return False
    if (a[0], a[1], a[2]) in ((192, 0, 2), (198, 51, 100), (203, 0, 113)) or (a[0] == 198 and a[1] in (18, 19)): return False   # documentation and benchmark ranges
    if a[0] == 255 or ip in ('1.1.1.1', '8.8.8.8', '8.8.4.4', '9.9.9.9', '1.0.0.1'): return False                                 # well-known public resolvers are not personal
    if a[1:] == [0, 0, 0] or a.count(0) >= 2: return False                                                                       # version-like (2.0.0.0, 1.0.0.5)
    # a version or section number (9.9.24.1, 8.2.1.3, a library's 1.9.78.123): the first two parts under 10 and the third under 100
    # (MB1B fix round: until then any third part, so an address with small first parts was taken for a version)
    if a[0] <= 9 and a[1] <= 9 and a[2] <= 99: return False
    return True


def _version_ctx(line, start):
    """an IP-like token that is a version number or a section number (v1.2.3.4, 'version 1.2.3.4', '§ 2.1.3.4')"""
    pre = line[max(0, start - 12):start].lower()
    return bool(re.search(r'(?:^|[^a-z])(?:v|version|ver\.?|§|section|r|build)\s*$', pre))


MOCK_ACCT = re.compile(r'(?i)(?:sub|acc|acct|account|test|mock|paper|demo|main|live|x)[-_]?\d{0,3}')


def _cid_mock(cid):
    """a test's made-up order id: its clock part (13 digits after the letters) is round (4 or more trailing zeros) or mostly zeros. The
    bot's real ids carry the millisecond clock and two random digits, so a real one is round 1 time in 10,000."""
    m = re.match(r'^bl[a-z]{2,4}(\d{13})', cid)
    if not m: return False
    t = m.group(1)
    return t.endswith('0000') or t.count('0') >= 8


def _py_comment(line):
    """the comment part of a line of Python (from a '#' outside quotes), or ''"""
    if '#' not in line: return ''
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q: q = None
        elif ch in '"\'': q = ch
        elif ch == '#': return line[i:]
    return ''


def _chat_mock(v):
    """a test's made-up chat id: short (under 7 digits), three or fewer distinct digits, a run of consecutive digits, or round"""
    d = v.lstrip('-')
    if len(d) < 7 or len(set(d)) <= 3 or d.endswith('0000'): return True
    return d in '1234567890123456789' or d in '9876543210987654321'


def fp(rule, rel, text):
    return hashlib.sha256(f'{rule}|{rel}|{text}'.encode('utf-8', 'replace')).hexdigest()[:24]


# ---------------------------------------------------------------- the files
def _rel_parts(rel):
    return [p for p in rel.replace('\\', '/').split('/') if p]


_PK = {}


def pkg_prefix(root):
    """where the bot's folder is in the scanned tree: '' when root is the bot's folder itself (it holds app/ and tests/), else the name of
    the first-level folder that does (BTC_Bot_Live in the repository and in a fixture laid out like it); None when there is none"""
    root = os.path.abspath(root)
    if root not in _PK:
        isbot = lambda d: os.path.isdir(os.path.join(d, 'app')) and os.path.isdir(os.path.join(d, 'tests'))
        if isbot(root): _PK[root] = ''
        else:
            try: subs = sorted(x for x in os.listdir(root) if isbot(os.path.join(root, x)))
            except OSError: subs = []
            _PK[root] = subs[0] if subs else None
    return _PK[root]


def pkg_rel(root, rel):
    """the path relative to the bot's folder when the file is inside it (BTC_Bot_Live/...), else None"""
    pk = pkg_prefix(root); r = rel.replace('\\', '/').strip('/')
    if pk is None: return None
    if pk == '': return r
    return r[len(pk) + 1:] if r.startswith(pk + '/') else (('' if r == pk else None))


def list_files(root):
    """(relative path, tracked) of every file to check: git ls-files (tracked + untracked not ignored); without git, a walk that skips the
    private folders' content (their names are still listed for the path rule)"""
    out = []
    t = C.git(['ls-files', '-z'], root)
    if t is not None:
        out += [(x, True) for x in t.split('\0') if x]
        u = C.git(['ls-files', '-z', '-o', '--exclude-standard'], root)
        if u: out += [(x, False) for x in u.split('\0') if x]
        return out
    for d, dirs, files in os.walk(root):
        rd = os.path.relpath(d, root).replace(os.sep, '/'); keep = []
        for x in dirs:
            if x in ('.git', '__pycache__', 'node_modules') or (x == 'cache' and 'research' in rd): continue
            rx = x if rd == '.' else rd + '/' + x; pr = pkg_rel(root, rx); parts = _rel_parts(pr if pr is not None else rx)
            if len(parts) == 1 and parts[0] in NEVER_OPEN: out.append((rx + '/', None)); continue      # a private folder: its name only, never listed inside
            keep.append(x)
        dirs[:] = keep
        for f in files: out.append(((f if rd == '.' else rd + '/' + f), None))
    return out


def _never_open(root, rel):
    pr = pkg_rel(root, rel)
    parts = _rel_parts(pr) if pr is not None else _rel_parts(rel)
    return bool(parts) and (parts[0] in NEVER_OPEN or parts[-1] == 'config.json')


def _comments_and_docs(text):
    """(line number, text) of the comments and docstrings of a Python file (the number rule reads only these in code)"""
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT: out.append((tok.start[0], tok.string))
    except (tokenize.TokenError, IndentationError, SyntaxError): pass
    try:
        for n in ast.walk(ast.parse(text)):
            if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                    and isinstance(getattr(n.body[0], 'value', None), ast.Constant) and isinstance(n.body[0].value.value, str):
                ln0 = n.body[0].lineno
                for i, s in enumerate(n.body[0].value.value.split('\n')): out.append((ln0 + i, s))
    except (SyntaxError, ValueError): pass
    return out


def _number_scope(rel, pr):
    """the files whose prose the report-only number and jurisdiction rules read"""
    parts = _rel_parts(rel); ext = os.path.splitext(rel)[1].lower()
    if parts and parts[0] in ('research_notes', 'reports'): return 'all'
    if pr is not None:
        pp = _rel_parts(pr)
        if len(pp) == 1 and ext == '.txt': return 'all'
        if len(pp) == 2 and pp[0] in ('app', 'tests') and ext == '.py': return 'py'
    return None


# ---------------------------------------------------------------- the scan
def scan_text(rel, text, pr, findings, groups):
    ext = os.path.splitext(rel)[1].lower(); data = ext in DATA or rel.endswith('.csv.gz')
    # a research folder's outputs come from public data and simulations (the charter: research never opens state/, secrets/ or an export);
    # an order-id shape there is a simulated order of the bot's own code (with the clock of the run), so it is reported, not blocked
    research_out = pr is not None and re.match(r'^research_[^/]+/out/', pr) is not None

    def add(rule, group, line_no, token, shown=None):
        findings.append(dict(rule=rule, group=group, where=f'{rel}:{line_no}', file=rel, text=shown if shown is not None else redact(token), fp=fp(rule, rel, token)))

    lines = text.split('\n')
    for i, line in enumerate(lines, 1):
        if len(line) > 20000: line = line[:20000]
        for m in TG.finditer(line): add('telegram_token', 'keys', i, m.group(0))
        for m in ANT.finditer(line):
            if not PLACEHOLDER.search(m.group(0)[7:]): add('anthropic_key', 'keys', i, m.group(0))
        for m in PRIV.finditer(line): add('private_key', 'keys', i, m.group(0), shown=m.group(0))
        for m in AWS.finditer(line):
            if not PLACEHOLDER.search(m.group(0)): add('aws_key', 'keys', i, m.group(0))
        for m in GHT.finditer(line): add('github_token', 'keys', i, m.group(0))
        for m in ASSIGN.finditer(line):
            if _assign_ok(m.group(1), m.group(3)): add('secret_assignment', 'keys', i, m.group(3), shown=f'{m.group(1)} = {redact(m.group(3))}')
        bare = '' if data else (line if ext not in CODE_EXT else (_py_comment(line) if ext in ('.py', '.pyw') else ''))
        if bare:                    # in a Python file, only a comment's unquoted value (a literal in the code itself needs quotes)
            for m in ASSIGN_BARE.finditer(bare):
                if _assign_ok(m.group(1), m.group(2)): add('secret_assignment', 'keys', i, m.group(2), shown=f'{m.group(1)} = {redact(m.group(2))}')
        for m in (CHAT.finditer(line) if ('chat' in line or 'CHAT' in line or 'Chat' in line) else ()):
            if not _chat_mock(m.group(2)): add('telegram_chat_id', 'ids', i, m.group(2), shown=f'{m.group(1)} = {redact(m.group(2))}')
        for m in CID.finditer(line):
            if not _cid_mock(m.group(0)): add('client_order_id', 'research_ids' if research_out else 'ids', i, m.group(0))
        for m in ACCT.finditer(line):
            v = m.group(2)
            if not PLACEHOLDER.search(v) and re.search(r'\d', v) and not MOCK_ACCT.fullmatch(v): add('account_id', 'ids', i, v, shown=f'{m.group(1)} = {redact(v)}')
        for m in WINUSER.finditer(line):
            if m.group(1).lower().strip() not in GENERIC_HOME and not m.group(1).startswith(('%', '$', '<', '{')): add('windows_profile_path', 'paths', i, m.group(0), shown=m.group(0)[:3] + '...\\' + redact(m.group(1)))
        for m in HOMEP.finditer(line):
            if m.group(2).rstrip('.').lower() not in GENERIC_HOME: add('home_path', 'paths', i, m.group(0), shown=f'/{m.group(1)}/{redact(m.group(2))}/')
        for m in EMAIL.finditer(line):
            dom = m.group(2).lower(); tld = m.group(3).lower()
            if tld in NOT_TLD or any(dom == d or dom.endswith('.' + d) for d in EMAIL_OK) or PLACEHOLDER.search(m.group(1)): continue
            if m.group(1).lower() in ('git', 'noreply', 'no-reply'): continue
            add('email', 'ids', i, m.group(0), shown=redact(m.group(1)) + '@' + dom)
        if data and ext != '.jsonl': continue
        for m in IPV4.finditer(line):
            if _ip_public(m.group(1)) and not _version_ctx(line, m.start()): add('public_ipv4', 'ids', i, m.group(1), shown=m.group(1).rsplit('.', 2)[0] + '.x.x')
    scope = _number_scope(rel, pr)
    if scope is None or data: return
    prose = sorted(_comments_and_docs(text)) if scope == 'py' else list(enumerate(lines, 1))
    for j, (i, s) in enumerate(prose):
        if 'numbers' in groups:
            near = ' '.join(x[1] for x in prose[max(0, j - 1):j + 2] if abs(x[0] - i) <= 1)      # the sentence may go on to the next line
            for m in MONEY.finditer(s):
                win = s[max(0, m.start() - 60):m.end() + 60] + ' ' + near
                if ACCOUNT_WORD.search(win): add('amount_near_account_word', 'numbers', i, m.group(0), shown=m.group(0).strip())
        if 'jurisdiction' in groups and TAXLAW.search(s) and JURIS.search(s):
            add('jurisdiction_statement', 'jurisdiction', i, s.strip()[:120], shown='a country-specific tax or legal statement: review (charter section 9)')


def scan(root, files=None, groups=None, rules=None, baseline=None):
    """[finding]; each: rule, group, where, file, text (redacted), fp, block (its group is in block mode and it is not baselined)"""
    rules = C.load_rules() if rules is None else rules
    gm = {g: C.mode('privacy', g, default=d, rules=rules) for g, d in GROUPS.items()}
    groups = groups or tuple(GROUPS)
    base = set(x.get('fp') for x in (load_baseline(baseline) or []))
    L = [(f, None) for f in files] if files is not None else list_files(root)
    findings = []
    for rel, tracked in L:
        rel = rel.replace('\\', '/'); pr = pkg_rel(root, rel); parts = _rel_parts(pr if pr is not None else rel)
        if 'paths' in groups:
            if parts and parts[0] in FORBIDDEN_TOP and (len(parts) > 1 or rel.endswith('/')):
                findings.append(dict(rule='private_folder_path', group='paths', where=rel, file=rel, text=f'a file under {parts[0]}/ is in the repository', fp=fp('private_folder_path', rel, rel)))
            if parts and parts[-1] == 'config.json':
                findings.append(dict(rule='config_json', group='paths', where=rel, file=rel, text='a config.json (the settings with keys) is in the repository', fp=fp('config_json', rel, rel)))
        if rel.endswith('/') or _never_open(root, rel): continue
        ext = os.path.splitext(rel)[1].lower()
        if ext in BINARY: continue
        p = os.path.join(root, rel)
        try:
            if not os.path.isfile(p) or os.path.getsize(p) > MAX_BYTES: continue
            raw = open(p, 'rb').read()
        except OSError: continue
        if b'\0' in raw[:8192]: continue
        scan_text(rel, raw.decode('utf-8', 'replace'), pr, findings, groups)
    for f in findings: f['block'] = gm.get(f['group']) == 'block' and f['fp'] not in base; f['baselined'] = f['fp'] in base
    return findings


def load_baseline(path=None):
    try: return json.load(open(path or BASELINE, encoding='utf-8')).get('accepted') or []
    except (OSError, ValueError): return []


def main(argv=None):
    ap = argparse.ArgumentParser(description='D1: the privacy and secret scanner')
    ap.add_argument('--root', default=None); ap.add_argument('--files', nargs='*'); ap.add_argument('--baseline', default=None)
    ap.add_argument('--write-candidates', default=None, help='write the fingerprints of the current findings to this file (for review; never the baseline itself)')
    ap.add_argument('--limit', type=int, default=80)
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root) if a.root else C.repo_root()
    rules = C.load_rules(); F = scan(root, a.files, rules=rules, baseline=a.baseline)
    if a.write_candidates:
        json.dump(dict(accepted=[dict(fp=f['fp'], rule=f['rule'], file=f['file'], reason='') for f in F if not f['baselined'] and f['group'] in ('keys', 'paths', 'ids')]),
                  open(a.write_candidates, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    by = {}
    for f in F: by[f['group']] = by.get(f['group'], 0) + 1
    print('[privacy] findings by group: ' + (', '.join(f'{g} {n}' for g, n in sorted(by.items())) or 'none') + f"; baselined {sum(1 for f in F if f['baselined'])}")
    blk = any(f['block'] for f in F)
    return C.report('privacy', [f for f in F if not f['baselined']], 'block' if blk else 'report', limit=a.limit)


if __name__ == '__main__': sys.exit(main())
