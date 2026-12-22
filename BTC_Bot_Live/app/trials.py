"""V0.06 (the research, package 4): one register of every trial, so that the number of things tried is known and every result is judged
against it, and the forward vault.

Why: the vault of 2025-12 to 2026-12 was opened three times without being counted (9.9.24, V0.03, V0.05), the loop judges 30 families
every day, the factory, the arena and the lessons each tried many things, and no part knew how many tries stood behind a result. A
result's t means little without that number.

The register (state/trials.jsonl, one line per trial; appended, never rewritten):
  t, kind (family | variant | test | research | vault_open | lesson | idea | proposal), family (the test family it counts in),
  name, by (loop | factory | arena | lessons | magnitude | research | aisuper | user | backfill), status (registered | proposed | ran |
  passed | failed | archived), sr (the result's Sharpe or t when known), n (its observations), note.
What it gives back:
  count(family)  N, the number of trials in a test family (a proposal counts once it runs)
  dsr(sr, n, N)  the deflated Sharpe ratio (Bailey and Lopez de Prado): the chance the true Sharpe is above zero once the best of N
                 tries is expected by luck alone (skew and kurtosis assumed normal)
  haircut(t, N)  Harvey and Liu's Bonferroni haircut: the t a result keeps after N tries (and the share of its Sharpe that survives)

The forward vault (state/vaults.json): a period that no study may open before its fixed date. The first runs from 2026-12-13; its
specification is hashed when it is made (what is tested, how it is judged, the evaluation dates), and each opening of any vault is a
trial in the register. The old vault (2025-12 to 2026-12) may still be opened, but every opening counts.

V0.11 stage 1, batch MB1B (X2 of the rule-enforcement design, enforce.hygiene, default on; research only, never money):
  PREREG first   a research run that is to count as a study (confirmatory) needs a PREREG id: <prereg file>#<block>@<sha256 prefix>, e.g.
                 research_V0.11/PREREG.md#B7.6@1a2b3c4d5e6f. The block is a section of the file (a heading and everything under it, or the
                 whole file: '#*'), named by the first word of its heading or by a hypothesis id in it; its SHA-256 must start with the
                 prefix (at least 12 hex), and the file must be committed (git: tracked, no uncommitted change; without git, the file's hash
                 must equal the <folder>/out/prereg.sha256 written when it was committed); the file is a pre-registration file of a
                 research folder, research_<folder>/PREREG*.md (fix round: any committed text file counted before). Otherwise begin_run
                 refuses with a code: no_prereg, bad_id, not_prereg, no_file, no_block, changed, uncommitted. tools/ci/prereg_order.py
                 checks in CI that the PREREG commit precedes the first commit of every result file.
  counted        every run registers itself in this register (begin_run) under the SHA-256 of its config + data window + the code files
                 it names, before it runs; a rerun with the same key is registered again (kind 'variant', note 'rerun'), so reruns, the
                 AI's rule tests and the factory's daily test are counted too (MET-R7). A run without a PREREG id is labelled
                 'exploratory' (never confirmatory) and must say so: begin_run(..., label='exploratory').
  switch         HYGIENE['mode'] (the engine sets it from enforce.hygiene): 'on' refuses and counts; 'shadow' counts and records the
                 refusal it would have made (note would_refuse) without refusing; 'off' = V0.11 stage 0 (nothing checked, nothing
                 counted). The rest of X2 (vault labels, DSR from measured moments, power, the graveyard, the linter) is batch B6."""
import hashlib, json, math, os, re, subprocess, time

KINDS = ('family', 'variant', 'test', 'research', 'vault_open', 'lesson', 'idea', 'proposal')
STATUS = ('registered', 'proposed', 'ran', 'passed', 'failed', 'archived')
# what was tried before this register, written once (the research of V0.06 counted it from the repository's own records)
BACKFILL = (
    dict(kind='vault_open', family='vault_2025', name='vault opened: 9.9.24 (28 frames, measured percent)', by='backfill', status='ran', note='research_9.9.24'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.03 (re-measure at the measured fee, R3, grid, routes)', by='backfill', status='ran', note='research_V0.03'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.05 (magnitude, crowd, interest bias)', by='backfill', status='ran', note='research_V0.05'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.06 (tests 4-7 of research_V0.06)', by='backfill', status='ran', note='research_V0.06'),
    dict(kind='research', family='range_buy', name='spot V7: range buy at a quarter / none (V0.06 test 4)', by='backfill', status='passed', note='lower MDD and CVaR, same CAGR, both periods'),
    dict(kind='research', family='vol_cap', name='spot V7 with a cap from mag_1d (V0.06 test 5, approximate)', by='backfill', status='failed', note='IR -0.84 before the vault'),
    dict(kind='research', family='magnitude', name='HAR + 7 candidates (V0.06 test 6)', by='backfill', status='ran', n=7, note='weekend and Monday passed; 5 failed'),
    dict(kind='research', family='tail', name='funding and premium as a tail signal (V0.06 test 7)', by='backfill', status='failed', n=2, note='no top-decile days in the vault'),
    dict(kind='research', family='direction', name='direction from 10 positioning measures x 3 horizons (V0.05)', by='backfill', status='failed', n=30, note='best t=-1.83, bar 3.14'),
    dict(kind='research', family='direction', name='direction from volatility and returns (V0.05)', by='backfill', status='failed', note='t=0.59'),
    dict(kind='research', family='execution', name='smart entry of V7 on the forecast range (V0.05)', by='backfill', status='failed', note='6-66 bp dearer'),
    dict(kind='research', family='carry', name='cash and carry (V0.05)', by='backfill', status='failed', note='3-5% in 2025-26, as the interest'),
    dict(kind='research', family='magnitude', name='HAR magnitude mag_1d (V0.05)', by='backfill', status='passed', sr=5.59, note='vault t=5.59'),
    dict(kind='research', family='magnitude', name='HAR magnitude mag_7d (V0.05)', by='backfill', status='ran'),
    dict(kind='research', family='frames28', name='28 frames x sizes x grids: no realizable percent (9.9.24)', by='backfill', status='failed', n=28),
)


def _now(): return time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())


class Trials:
    def __init__(self, home):
        self.home = home; self.path = os.path.join(home, 'state', 'trials.jsonl'); self.vpath = os.path.join(home, 'state', 'vaults.json')
        self._rows = None

    # ---- the register
    def rows(self):
        # V0.11 (MB1B, X2): a register written by another Trials object on the same file (the factory's and the engine's) is read again when
        # the file grew, so a count never misses a run; rows set by hand (_rows without a size) are kept as they are
        if self._rows is not None and getattr(self, '_sz', None) is not None and HYGIENE.get('mode') != 'off':
            try:
                if os.path.getsize(self.path) != self._sz: self._rows = None
            except OSError: pass
        if self._rows is None:
            out = []
            try:
                with open(self.path, encoding='utf-8') as f:
                    for x in f:
                        x = x.strip()
                        if x:
                            try: out.append(json.loads(x))
                            except Exception: pass
            except Exception: pass
            self._rows = out
            try: self._sz = os.path.getsize(self.path)
            except FileNotFoundError: self._sz = 0                    # no register yet: read it once it appears
            except OSError: self._sz = None
        return self._rows

    def add(self, kind, family, name, by, status='registered', sr=None, n=None, note=None, key=None, **extra):
        """one trial; with `key`, a trial already in the register under that key is not added again (returns it)"""
        if kind not in KINDS: raise ValueError(kind)
        if status not in STATUS: raise ValueError(status)
        k = key or f'{kind}|{family}|{name}'
        old = next((r for r in self.rows() if r.get('key') == k and r.get('status') == status), None)
        if old is not None and key is not None: return old
        r = dict(t=_now(), key=k, kind=kind, family=str(family), name=str(name)[:200], by=str(by), status=status)
        if sr is not None: r['sr'] = round(float(sr), 4)
        if n is not None: r['n'] = int(n)
        if note: r['note'] = str(note)[:300]
        r.update({a: b for a, b in extra.items() if b is not None})
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        rows = self.rows(); sz0 = getattr(self, '_sz', None)
        with open(self.path, 'a', encoding='utf-8') as f:
            a0 = f.tell(); f.write(json.dumps(r, ensure_ascii=False) + '\n'); f.flush(); a1 = f.tell()
        rows.append(r)
        if sz0 is not None and HYGIENE.get('mode') != 'off':          # V0.11 (MB1B): the size this object has read up to (another writer: read again)
            if a0 == sz0: self._sz = a1
            else: self._sz = None; self._rows = None
        return r

    def backfill(self):
        """the trials made before the register, once (a line with by=backfill marks it done)"""
        if any(r.get('by') == 'backfill' for r in self.rows()): return 0
        for b in BACKFILL: self.add(**{**b, 'key': 'backfill|' + b['name']})
        return len(BACKFILL)

    def count(self, family=None, kinds=None):
        """N: the trials of a test family that ran (a proposal that never ran does not count); without family, all"""
        seen = set(); n = 0
        for r in self.rows():
            if family is not None and r.get('family') != family: continue
            if kinds and r.get('kind') not in kinds: continue
            if r.get('status') == 'proposed': continue
            k = r.get('key')
            if k in seen: continue
            seen.add(k); n += 1
        return n

    def families(self):
        out = {}
        for r in self.rows(): out.setdefault(r.get('family'), set()).add(r.get('key'))
        return {f: len(v) for f, v in out.items()}

    def view(self):
        R = self.rows()
        return dict(ok=True, n=len({r.get('key') for r in R}), families=self.families(), vault_opens=self.count('vault_2025', ('vault_open',)),
                    last=R[-20:][::-1], vaults=self.vaults().get('vaults'))

    # ---- deflation
    @staticmethod
    def expected_max_sr(N, var_sr=1.):
        """the Sharpe the best of N independent tries reaches by luck (Bailey and Lopez de Prado's approximation, Euler-Mascheroni gamma)"""
        if N <= 1: return 0.
        g = .5772156649; from statistics import NormalDist as ND
        z = ND().inv_cdf
        return math.sqrt(var_sr) * ((1 - g) * z(1 - 1. / N) + g * z(1 - 1. / (N * math.e)))

    @classmethod
    def dsr(cls, sr, n, N, skew=0., kurt=3., var_sr=None):
        """the deflated Sharpe ratio: P(true Sharpe > the best-of-N luck level). sr per observation (not annual), n observations"""
        if sr is None or not n or n < 3: return None
        from statistics import NormalDist as ND
        v = var_sr if var_sr is not None else 1. / n
        sr0 = cls.expected_max_sr(max(int(N), 1), v)
        den = math.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4. * sr * sr))
        return round(ND().cdf((sr - sr0) * math.sqrt(n - 1) / den), 4)

    @staticmethod
    def haircut(t, N):
        """Harvey and Liu (Bonferroni): the t a result keeps after N tries, and the share of its Sharpe that is left"""
        if t is None or N is None: return None
        from statistics import NormalDist as ND
        nd = ND(); p = 2 * (1 - nd.cdf(abs(float(t))))
        pa = min(1., p * max(int(N), 1)); ta = nd.inv_cdf(1 - pa / 2) if pa < 1 else 0.
        return dict(t=round(float(t), 3), N=int(N), p=round(p, 6), p_adj=round(pa, 6), t_adj=round(ta * (1 if t >= 0 else -1), 3), kept=round(ta / abs(float(t)), 3) if t else 0.)

    # ---- the vaults
    def vaults(self):
        try: return json.load(open(self.vpath, encoding='utf-8'))
        except Exception: return dict(vaults=[])

    def make_vault(self, name, start, spec, eval_every_days=28, first_eval=None):
        """a forward vault from `start`: its spec hashed now; the evaluation dates fixed. Made once per name."""
        V = self.vaults(); L = V.setdefault('vaults', [])
        if any(v.get('name') == name for v in L): return next(v for v in L if v.get('name') == name)
        blob = json.dumps(dict(name=name, start=start, spec=spec, every=eval_every_days), ensure_ascii=False, sort_keys=True)
        v = dict(name=name, start=start, made=_now(), spec=spec, every=int(eval_every_days), first_eval=first_eval, sha=hashlib.sha256(blob.encode('utf-8')).hexdigest(), opened=[])
        L.append(v); self._save_vaults(V); return v

    def _save_vaults(self, V):
        os.makedirs(os.path.dirname(self.vpath), exist_ok=True)
        tmp = self.vpath + '.tmp'; json.dump(V, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, self.vpath)

    def eval_dates(self, name, until):
        v = next((v for v in self.vaults().get('vaults', []) if v.get('name') == name), None)
        if not v: return []
        import datetime as dt
        d0 = dt.date.fromisoformat(v.get('first_eval') or v['start']); end = dt.date.fromisoformat(until); out = []
        while d0 <= end: out.append(d0.isoformat()); d0 += dt.timedelta(days=int(v['every']))
        return out

    def can_open(self, name, day, by, why):
        """may a study open this vault today? A forward vault: only on or after one of its evaluation dates (each opening is recorded and
        counted). The old vault: yes, and the opening is counted."""
        v = next((v for v in self.vaults().get('vaults', []) if v.get('name') == name), None)
        if v is None:
            self.add('vault_open', 'vault_2025', f'vault opened: {why}', by, status='ran'); return dict(ok=True, counted=True, opens=self.count('vault_2025', ('vault_open',)))
        due = [d for d in self.eval_dates(name, day) if d <= day and d > v['start']]
        if not due: return dict(ok=False, why=f'הכספת {name} נפתחת רק בתאריך ההערכה הראשון', next=next(iter(self.eval_dates(name, '2100-01-01')[1:2]), None))
        V = self.vaults(); vv = next(x for x in V['vaults'] if x.get('name') == name); vv.setdefault('opened', []).append(dict(t=_now(), by=by, why=str(why)[:200], eval=due[-1])); self._save_vaults(V)
        self.add('vault_open', f'vault_{name}', f'vault {name} opened at {due[-1]}: {why}', by, status='ran')
        return dict(ok=True, counted=True, eval=due[-1])


FORWARD = dict(name='fwd_2026_12', start='2026-12-13', first_eval='2027-01-10', every=28,
               spec=dict(what='every family of the loop and every source of the board, forward from 2026-12-13',
                         judged='loop rules L4: the live record alone, an anytime-valid test (seqtest.py) at alpha 0.05 with a futility stop; '
                                'promotion only on the evaluation dates, a capital ramp of 0/10/25/50%',
                         bench='v7ns (spot V7: no interest, no short)', note='the old vault (2025-12..2026-12) stays openable; every opening counts'))


# ---------------------------------------------------------------- V0.11 stage 1, batch MB1B (X2): PREREG first, every run counted
HYGIENE = dict(mode='on')          # enforce.hygiene: on | shadow | off (the engine sets it at its start and when the page changes it)
PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # the bot folder: PREREG ids are relative to it (research_V0.11/PREREG.md#...)
LABELS = ('confirmatory', 'exploratory')
CODES = {'no_prereg': 'אין מזהה רישום מוקדם (PREREG): מחקר שנספר כמבחן לא רץ בלעדיו', 'bad_id': 'מזהה הרישום המוקדם לא בצורה <קובץ>#<קטע>@<גיבוב>',
         'no_file': 'קובץ הרישום המוקדם לא נמצא', 'no_block': 'הקטע לא נמצא בקובץ הרישום המוקדם',
         'changed': 'הקטע השתנה מאז שנלקח המזהה (הגיבוב שונה)', 'uncommitted': 'קובץ הרישום המוקדם לא נשמר ב-git (או שיש בו שינוי שלא נשמר)',
         'no_label': 'ריצה בלי רישום מוקדם חייבת לומר שהיא גישושית (label=exploratory)',
         'not_prereg': 'הקובץ במזהה אינו קובץ רישום מוקדם (research_<תיקייה>/PREREG*.md)'}
_ID = re.compile(r'^(?P<file>[^#@]+)#(?P<block>[^@]+)@(?P<sha>[0-9a-fA-F]{12,64})$')
# MB1B fix round: the file of a PREREG id is a pre-registration file of a research folder, as tools/ci/prereg_order.py reads them
# (research_<folder>/PREREG*.md); until this round any committed text file inside the bot folder counted, and a Python comment line
# read as a markdown heading (PREREG_FILE_ONLY = False gives that back)
PREREG_FILE = re.compile(r'^research_[^/]+/PREREG[^/]*\.md$')
PREREG_FILE_ONLY = True


class PreregRefused(RuntimeError):
    def __init__(self, code, why=None):
        self.code = code; self.why = why or CODES.get(code, code); super().__init__(f'{code}: {self.why}')


def set_hygiene(mode):
    HYGIENE['mode'] = mode if mode in ('off', 'shadow', 'on') else 'on'; return HYGIENE['mode']


def hygiene(): return HYGIENE.get('mode', 'on')


def _norm(text): return text.replace('\r\n', '\n').replace('\r', '\n')


def prereg_blocks(text):
    """the blocks of a PREREG text: [dict(id, names, title, level, sha, start, end)]. A block is a heading and everything under it up to the
    next heading of the same or a higher level; '*' is the whole file. names: the heading's first word without its trailing '.' or ':' and
    every hypothesis id in the heading (word-H12V)."""
    t = _norm(text); lines = t.split('\n'); heads = []
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith('```'): fence = not fence
        m = None if fence else re.match(r'^(#{1,6})\s+(.+?)\s*$', ln)
        if m: heads.append((i, len(m.group(1)), m.group(2)))
    out = [dict(id='*', names={'*'}, title='(the whole file)', level=0, sha=hashlib.sha256(t.encode('utf-8')).hexdigest(), start=0, end=len(lines))]
    for k, (i, lv, title) in enumerate(heads):
        j = next((h[0] for h in heads[k + 1:] if h[1] <= lv), len(lines))
        body = '\n'.join(lines[i:j]); first = re.sub(r'[.:]+$', '', title.split()[0]) if title.split() else ''
        names = {first} | set(re.findall(r'\b[a-z][a-z_]*-H\d+V?\b', title))
        if first.lower() == 'batch' and len(title.split()) > 1: names.add(re.sub(r'[.:]+$', '', title.split()[1]))
        out.append(dict(id=first, names={n for n in names if n}, title=title[:120], level=lv, sha=hashlib.sha256(body.encode('utf-8')).hexdigest(), start=i, end=j))
    return out


def prereg_id(path, block, root=None):
    """the PREREG id of a block of a file (to quote in a research script): <path relative to root>#<block>@<first 16 hex of its hash>"""
    root = root or os.path.dirname(path)
    b = next((x for x in prereg_blocks(open(path, encoding='utf-8').read()) if block in x['names']), None)
    if b is None: raise KeyError(block)
    return f"{os.path.relpath(path, root).replace(os.sep, '/')}#{block}@{b['sha'][:16]}"


def _git_committed(path):
    """True: tracked with no uncommitted change; False: untracked or changed; None: no git here"""
    d = os.path.dirname(os.path.abspath(path))
    try:
        r = subprocess.run(['git', 'ls-files', '--error-unmatch', os.path.basename(path)], cwd=d, capture_output=True, timeout=30)
        if r.returncode != 0:
            top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], cwd=d, capture_output=True, timeout=30)
            return None if top.returncode != 0 else False
        st = subprocess.run(['git', 'status', '--porcelain', '--', os.path.basename(path)], cwd=d, capture_output=True, timeout=30)
        return st.returncode == 0 and not st.stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return None


def _pinned_ok(path):
    """without git: the file's hash equals <its folder>/out/prereg.sha256 (written by the batch that ran after its commit)"""
    p = os.path.join(os.path.dirname(os.path.abspath(path)), 'out', 'prereg.sha256')
    try: want = open(p, encoding='utf-8').read().split()[0].lower()
    except (OSError, IndexError): return False
    return hashlib.sha256(open(path, 'rb').read()).hexdigest() == want


def check_prereg(pid, root, committed=None):
    """dict(ok, code, why, file, block, sha, committed). root: the folder the id's file path is relative to. committed: a function
    path -> True/False/None (default: git, then the pinned hash)"""
    if not pid: return dict(ok=False, code='no_prereg', why=CODES['no_prereg'])
    m = _ID.match(str(pid).strip())
    if not m: return dict(ok=False, code='bad_id', why=CODES['bad_id'])
    rel = m.group('file').strip(); p = os.path.normpath(os.path.join(root, rel))
    try: inside = os.path.commonpath([os.path.abspath(p), os.path.abspath(root)]) == os.path.abspath(root)
    except ValueError: inside = False
    if os.path.isabs(rel) or not inside: return dict(ok=False, code='bad_id', why=CODES['bad_id'])
    if PREREG_FILE_ONLY and not PREREG_FILE.match(os.path.relpath(p, root).replace(os.sep, '/')): return dict(ok=False, code='not_prereg', why=CODES['not_prereg'], file=rel)
    try: text = open(p, encoding='utf-8').read()
    except OSError: return dict(ok=False, code='no_file', why=CODES['no_file'], file=rel)
    blk = m.group('block').strip(); B = [x for x in prereg_blocks(text) if blk in x['names']]
    if not B: return dict(ok=False, code='no_block', why=CODES['no_block'], file=rel, block=blk)
    want = m.group('sha').lower(); hit = next((x for x in B if x['sha'].startswith(want)), None)
    if hit is None: return dict(ok=False, code='changed', why=CODES['changed'], file=rel, block=blk)
    c = (committed or _git_committed)(p)
    if c is None: c = _pinned_ok(p) or None
    if not c: return dict(ok=False, code='uncommitted', why=CODES['uncommitted'], file=rel, block=blk, sha=hit['sha'], committed=c)
    return dict(ok=True, code='ok', why='', file=rel, block=blk, sha=hit['sha'], committed=c)


def _sha_file(p):
    h = hashlib.sha256()
    try:
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    except OSError: return 'missing'
    return h.hexdigest()


def run_key(config, window=None, code_files=()):
    """the SHA-256 of a run: its config (JSON, sorted), its data window and the SHA-256 of every code file it names"""
    h = hashlib.sha256(); h.update(json.dumps(config, sort_keys=True, default=str).encode('utf-8')); h.update(json.dumps([str(w) for w in (window or ())]).encode('utf-8'))
    for p in sorted(set(code_files or ())): h.update(os.path.basename(p).encode('utf-8')); h.update(_sha_file(p).encode())
    return h.hexdigest()


class Run:
    """one registered research run: key, label (confirmatory | exploratory), prereg; done() records its outcome under the same key"""

    def __init__(self, T, key, kind, family, name, by, label, prereg, counted=True):
        self.T = T; self.key = key; self.kind = kind; self.family = family; self.name = name; self.by = by; self.label = label; self.prereg = prereg
        self.counted = counted; self.status = 'registered'

    def info(self): return dict(key=self.key, label=self.label, prereg=self.prereg, counted=self.counted)

    def done(self, status, sr=None, n=None, note=None):
        """the outcome line (ran, passed, failed) under the run's key: the trial is counted once"""
        if not self.counted or self.T is None: self.status = status; return None
        self.status = status
        return self.T.add(self.kind, self.family, self.name, self.by, status=status, sr=sr, n=n, note=note, key=self.key, label=self.label, prereg=self.prereg)

    def __enter__(self): return self

    def __exit__(self, et, ev, tb):
        if et is not None and self.status == 'registered': self.done('ran', note=f'error: {et.__name__}')
        return False


def begin_run(T, family, name, by, config, window=None, code_files=(), prereg=None, label=None, kind='research', root=None, mode=None, committed=None):
    """X2: register a research run before it runs, after its PREREG check. T: the register (Trials) or None (nothing counted).
    prereg None and label 'exploratory': counted as exploratory; prereg None and no label: refused (no_prereg); prereg given: checked,
    confirmatory when valid. Raises PreregRefused in mode 'on'. Returns a Run."""
    mode = mode or hygiene()
    if mode == 'off': return Run(None, None, kind, family, name, by, label or ('confirmatory' if prereg else 'exploratory'), prereg, counted=False)
    note = None; lab = 'confirmatory' if prereg else label
    if prereg:
        c = check_prereg(prereg, root or PKG, committed)
        if not c['ok']:
            if mode == 'on': raise PreregRefused(c['code'], c['why'])
            note = f"would_refuse {c['code']}"; lab = 'exploratory'
    elif label != 'exploratory':
        if mode == 'on': raise PreregRefused('no_prereg' if label in (None, 'confirmatory') else 'no_label')
        note = 'would_refuse no_prereg'; lab = 'exploratory'
    k = run_key(dict(config or {}, family=family, name=name), window, code_files)
    if T is None: return Run(None, k, kind, family, name, by, lab, prereg, counted=False)
    old = [r for r in T.rows() if str(r.get('key', '')).split('|rerun')[0] == k and r.get('status') == 'registered']
    if old:
        key = f'{k}|rerun{len(old)}'; T.add('variant', family, name, by, status='registered', key=key, note=('rerun' + (f'; {note}' if note else '')), label=lab, prereg=prereg)
        return Run(T, key, 'variant', family, name, by, lab, prereg)
    T.add(kind, family, name, by, status='registered', key=k, note=note, label=lab, prereg=prereg)
    return Run(T, k, kind, family, name, by, lab, prereg)
