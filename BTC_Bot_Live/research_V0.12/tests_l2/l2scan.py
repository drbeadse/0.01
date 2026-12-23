"""AST and token scans of research_V0.12/lib*.py for the L2 tests (the time-unit lint of PREREG-2 section 3 and the L2-19 meta-check).
Pure reading: nothing here imports or runs a lib module."""
import ast, glob, io, os, re, tokenize

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def lib_files(root=HERE):
    return sorted(glob.glob(os.path.join(root, 'lib*.py')))

def blank_strings_comments(src):
    """the source with every comment and string literal replaced by spaces (line and column positions kept)"""
    lines = src.splitlines(keepends=True); out = [list(l) for l in lines]
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type in (tokenize.COMMENT, tokenize.STRING) or getattr(tokenize, 'FSTRING_MIDDLE', -1) == t.type:
            (r0, c0), (r1, c1) = t.start, t.end
            for r in range(r0, r1 + 1):
                row = out[r - 1]; a = c0 if r == r0 else 0; b = c1 if r == r1 else len(row)
                for c in range(a, min(b, len(row))):
                    if row[c] != '\n': row[c] = ' '
    return ''.join(''.join(r) for r in out)

def functions(path):
    """[(qualified name 'module.func' or 'module.Class.method', ast node, source segment)] of the top-level functions and class methods"""
    src = open(path, encoding='utf-8').read(); tree = ast.parse(src); mod = os.path.basename(path)[:-3]; res = []
    def visit(nodes, prefix):
        for n in nodes:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): res.append((f'{mod}.{prefix}{n.name}', n, ast.get_source_segment(src, n)))
            elif isinstance(n, ast.ClassDef): visit(n.body, prefix + n.name + '.')
    visit(tree.body, '')
    return res

# ---- the time-unit lint (PREREG-2 section 3): raw conversions of a time index or stamp to integers, anywhere in lib*.py except the
# body of the one helper, lib.epoch_s. The five patterns PREREG-2 names, the same numbers written with other digit grouping, and (L2 fix
# round of R1, verifier finding) the other spellings of a raw conversion: 'asi8' read by name (getattr), an integer view of the
# datetime64 data (.view('i8') and the like), a Timestamp's nanosecond .value divided by a number, and the nanosecond constants of a
# second, a minute, an hour and a day in any spelling (1e9, 1_000_000_000, 10**9, 6e10, 3.6e12, 8.64e13). Last fix round (finding A-7 of
# the re-check): the most common raw conversion of pandas code was missed, an integer cast of a time index (idx.astype('int64'),
# np.asarray(idx, np.int64), idx.to_numpy('i8'), pd.to_numeric(idx)). It is looked for on expressions whose name says that they hold time
# stamps (_TIMEY); the libs cast epoch numbers (em, bar numbers, epoch_s(...) + 60) in many places, which is no conversion of a stamp.
_TIMEY = (r"(?:\b(?:\w+\s*\.\s*)*(?:index|idx|ix|dti?|stamps?|times?|dates?|days|ts|time_index|dt_index)\b|"
          r"\b(?:to_datetime|DatetimeIndex|date_range|Timestamp)\([^()]*\))")
_INT = r"(?:dtype\s*=\s*)?(?:np\s*\.\s*|numpy\s*\.\s*)?['\"]?<?(?:int64|int|i8)['\"]?\s*[,)]"
LINT_PATTERNS = (
    ('.asi8', re.compile(r'\.asi8\b')),
    ('// 10 **', re.compile(r'//\s*10\s*\*\*')),
    ('60_000_000_000', re.compile(r'(?<![\w.])60_?000_?000_?000(?![\w.])')),
    ('86400e9', re.compile(r'(?<![\w.])86_?400e9(?![\w])', re.I)),
    ('86_400_000_000_000', re.compile(r'(?<![\w.])86_?400_?000_?000_?000(?![\w.])')),
    ('60e9 (same number)', re.compile(r'(?<![\w.])60e9(?![\w])', re.I)),
    ('86400_000_000_000 (same number)', re.compile(r'(?<![\w.])86400_000_000_000(?![\w.])')),
    ('asi8 by name', re.compile(r'(?<![\w.])asi8(?!\w)|[\'"]asi8[\'"]')),
    ('integer view', re.compile(r'\.view\(\s*(?:[\'"](?:<?i8|int64|M8|m8|<M8|<m8)[^\'"]*[\'"]|np\.int64|numpy\.int64|np\.dtype\(\s*[\'"]i8)')),
    ('.value / number', re.compile(r'\.value\s*//?\s*[\d(]')),
    ('1e9 (ns per second)', re.compile(r'(?<![\w.])1(?:\.0*)?e\+?9(?![\w])', re.I)),
    ('1_000_000_000 (ns per second)', re.compile(r'(?<![\w.])1_?000_?000_?000(?![\w.])')),
    ('10 ** 9 (ns per second)', re.compile(r'(?<![\w.])10\s*\*\*\s*9(?![\w])')),
    ('6e10 (ns per minute)', re.compile(r'(?<![\w.])6(?:\.0*)?e\+?10(?![\w])', re.I)),
    ('3.6e12 (ns per hour)', re.compile(r'(?<![\w.])(?:3\.6e\+?12|3600e9|3_?600_?000_?000_?000)(?![\w.])', re.I)),
    ('8.64e13 (ns per day)', re.compile(r'(?<![\w.])8\.64e\+?13(?![\w])', re.I)),
    ('integer cast of a time index', re.compile(_TIMEY + r"(?:\s*\.\s*(?:values|array|to_numpy\(\s*\)))?\s*\.\s*(?:astype|to_numpy)\(\s*" + _INT)),
    ('integer array of a time index', re.compile(r"\b\w*array\(\s*" + _TIMEY + r"\s*,\s*" + _INT)),
    ('to_numeric of a time index', re.compile(r"\bto_numeric\(\s*" + _TIMEY + r"\s*[,)]")),
)
LINT_HELPERS = {'lib.epoch_s'}          # the one time-unit helper (PREREG-2 section 3); epoch_ms is built on it (L2 fix round of R1)

def lint(paths=None, helpers=LINT_HELPERS, code_only=False):
    """[(file, line, pattern, text)] of every lint hit outside the helpers' bodies; comments and strings are scanned too unless
    code_only (the lint fails on the patterns 'anywhere else in lib')"""
    hits = []
    for p in (paths or lib_files()):
        src = open(p, encoding='utf-8').read(); scan = blank_strings_comments(src) if code_only else src
        skip = set()
        for name, node, _ in functions(p):
            if name in helpers: skip |= set(range(node.lineno, node.end_lineno + 1))
        for i, line in enumerate(scan.splitlines(), 1):
            if i in skip: continue
            for label, rx in LINT_PATTERNS:
                if rx.search(line): hits.append((os.path.basename(p), i, label, src.splitlines()[i - 1].strip()[:120]))
    return hits

# ---- what counts as touching time (L2-19 meta-check): a function whose code (comments and strings blanked) uses any of these
TIME_TOKENS = re.compile(r"\b(Timestamp|DatetimeIndex|to_datetime|Timedelta|date_range|period_range|tz_localize|tz_convert|as_unit|"
                         r"epoch_s|epoch_ms|epoch_min|epoch_day|_as_dtindex|datetime64|asof|normalize|resample|to_period|tzinfo|"
                         r"closed_pairs|check_origins|_closed|searchsorted|reindex|intersection|difference|asfreq|LAST_FULL|WINDOWS|S0|S1|S2|S3|S3Q|FV0)\b"
                         r"|\bT\s*\(|\b_day\s*\(|\.\s*dt\s*\.|\bfreq\s*=|\.\s*floor\s*\(|\.\s*index\b|\.\s*days\b")

def param_names(node):
    """every parameter name of a function node (positional-only, positional, keyword-only, *args, **kwargs)"""
    a = node.args; names = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
    if a.vararg: names.append(a.vararg.arg)
    if a.kwarg: names.append(a.kwarg.arg)
    return names

def time_touching(paths=None, params=None):
    """{qualified name: sorted hits} of every lib function that touches time: its code (comments and strings blanked) uses a time token,
    or it has a parameter whose name says it carries a time input (`params`, default time_registry.TIME_PARAMS; a hit 'param:<name>').
    L2 fix round of R1 (verifier finding on L2-19): the token scan alone missed functions that only pass a date argument on by name
    (lib_engine._run, _run_short, _rangebid_pair, bench, bench_path, MinuteData.__init__); params=() gives the token scan alone."""
    if params is None:
        import time_registry; params = time_registry.TIME_PARAMS
    params = set(params); out = {}
    for p in (paths or lib_files()):
        for name, node, seg in functions(p):
            hits = set(m.group(0).replace(' ', '') for m in TIME_TOKENS.finditer(blank_strings_comments(seg)))
            hits |= {f'param:{n}' for n in param_names(node) if n in params}
            if hits: out[name] = sorted(hits)
    return out

def all_functions(paths=None):
    return [name for p in (paths or lib_files()) for name, _, _ in functions(p)]
