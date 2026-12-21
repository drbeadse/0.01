"""V0.11 stage 1, batch MB1B: what the development-rule bots share (recommendations Part A.2, "common to all nine").

Every bot in tools/ci/ is a standard-library script. It never edits code, never uploads anything, never reaches the network, and never
opens state/, secrets/ or an export (a path rule may look at a file's NAME under those folders, never at its content). The only thing a
bot deletes is a temporary root its own harness created (D9, tmproot.py / tmpleak.py).

Mode of each bot: tools/ci/rules.toml ('report' = print the findings, never fail: today's CI, where only checkrun blocks; 'block' = a
finding fails the job; tmpleak also has 'clean' for local runs). Git is used read-only (ls-files, diff --name-only, log, rev-parse,
status, merge-base --is-ancestor); without git (a ZIP install) every bot still runs on the folder itself."""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(os.path.dirname(HERE))                 # the bot's folder (BTC_Bot_Live)
RULES = os.path.join(HERE, 'rules.toml')
MODES = ('report', 'block', 'clean')
GIT_READ = ('ls-files', 'diff', 'log', 'rev-parse', 'status', 'merge-base', 'cat-file')     # the only git commands a bot runs


def _strip_comment(ln):
    q = None
    for i, ch in enumerate(ln):
        if q:
            if ch == q: q = None
        elif ch in '"\'': q = ch
        elif ch == '#': return ln[:i]
    return ln


def _toml_value(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in '"\'': return v[1:-1]
    if v in ('true', 'false'): return v == 'true'
    if v.startswith('[') and v.endswith(']'):
        return [_toml_value(x) for x in re.findall(r'"[^"]*"|\'[^\']*\'|[^,\s\[\]]+', v[1:-1])]
    for t in (int, float):
        try: return t(v)
        except ValueError: pass
    return v


def parse_toml(text):
    """tomllib when the Python has it (3.11+); else the small subset rules.toml uses (sections, key = string | number | bool | list)"""
    try:
        import tomllib
        return tomllib.loads(text)
    except ImportError: pass
    out = {}; cur = out
    for ln in text.splitlines():
        s = _strip_comment(ln).strip()
        if not s: continue
        m = re.match(r'^\[([A-Za-z0-9_.-]+)\]$', s)
        if m: cur = out.setdefault(m.group(1), {}); continue
        if '=' in s:
            k, v = s.split('=', 1); cur[k.strip()] = _toml_value(v)
    return out


def load_rules(path=None):
    try: return parse_toml(open(path or RULES, encoding='utf-8').read())
    except OSError: return {}


def mode(bot, key='mode', default='block', rules=None):
    """a bot's mode from rules.toml; an unknown or missing value is the default (fail-closed for a block bot). The environment variable
    BOT_CI_<BOT>_<KEY> overrides it (the self-tests and a local run use it; CI sets none)"""
    e = os.environ.get(f'BOT_CI_{bot}_{key}'.upper())
    v = e if e else ((rules if rules is not None else load_rules()).get(bot) or {}).get(key, default)
    return v if v in MODES else default


def setting(bot, key, default=None, rules=None):
    return ((rules if rules is not None else load_rules()).get(bot) or {}).get(key, default)


def git(args, cwd, timeout=60):
    """a read-only git command; None when git or the repository is not there (or the command fails)"""
    if not args or args[0] not in GIT_READ: raise ValueError('a bot runs only read-only git commands: ' + str(args[:1]))
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off'] + list(args), cwd=cwd, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired): return None
    if r.returncode != 0: return None
    return r.stdout.decode('utf-8', 'replace')


def repo_root(start=None):
    """the git top level above start (default: the bot's folder); without git, the nearest folder above it that holds a .git, else start"""
    s = os.path.abspath(start or PKG)
    t = git(['rev-parse', '--show-toplevel'], s)
    if t and t.strip(): return os.path.abspath(t.strip())
    d = s
    while True:
        if os.path.isdir(os.path.join(d, '.git')): return d
        p = os.path.dirname(d)
        if p == d: return s
        d = p


def report(bot, findings, mode_, out=None, limit=60):
    """print the findings (blocking ones first) and return the exit code: 1 when the mode is block and a blocking finding exists"""
    out = out or sys.stdout
    blk = [f for f in findings if f.get('block')]; rep = [f for f in findings if not f.get('block')]
    print(f'[{bot}] mode {mode_}: {len(blk)} blocking, {len(rep)} report-only finding(s)', file=out)
    for f in (blk + rep)[:limit]:
        print(('  BLOCK ' if f.get('block') else '  note  ') + f"{f.get('rule')}: {f.get('where', '')} {f.get('text', '')}"[:300], file=out)
    if len(blk) + len(rep) > limit: print(f'  ... and {len(blk) + len(rep) - limit} more', file=out)
    code = 1 if (mode_ == 'block' and blk) else 0
    print(f'[{bot}] ' + ('FAILED (block)' if code else ('passed' if not blk else 'findings reported (report mode: not failing)')), file=out, flush=True)
    return code
