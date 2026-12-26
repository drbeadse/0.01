"""V0.11 stage 1, batch MB1B, D9 (harness fix): one temporary root per test or mutation run (recommendations A.2 D9).

Why: on 2026-12-16 the test runs had left 27,323 /tmp/tmp* folders (about 46 GB) and filled the development disk to 97%. Most test files
call tempfile.mkdtemp() and never remove what they made; tests/mutate.py ran the suite once per mutant and removed only its copy;
tests/run_all.py and app/checkrun.py never looked at what a file left behind.

The fix, for app/checkrun.py, tests/run_all.py and tests/mutate.py (tests only; nothing in the money path):
  - each run makes one root, <system temp>/btcbot-tests-<pid>-<start time>/, and gives it to every child through TMPDIR (and TEMP and
    TMP, for Windows). Python's tempfile reads TMPDIR first on every platform, so every mkdtemp() of a test lands inside the root
    without editing the test files;
  - the root is removed at the end in a try/finally, with an atexit hook as a second line; each mutant gets a sub-root that is removed
    with its copy, also when its run times out;
  - at the start, a root left by an earlier run whose process no longer exists is removed. Nothing outside the roots this harness made
    is ever deleted (a root carries a marker file; a folder without it is never touched);
  - a disk floor: a run refuses to start, and stops between files, when the free disk is below both 10% of the disk and 5 GB (so a big
    disk is held at 5 GB and a small one at 10%).
Switches: tools/ci/rules.toml [harness] tmp_root and disk_floor ("on" | "off"); the environment variables BOT_TEST_TMPROOT=off and
BOT_TEST_DISK_FLOOR=off override them for one run. Off = the V0.11 stage-0 behaviour exactly (no root, no floor)."""
import atexit, json, os, re, shutil, sys, tempfile, time

PREFIX = 'btcbot-tests-'
MARKER = '.btcbot-test-root'
_NAME = re.compile(r'^' + re.escape(PREFIX) + r'(\d+)-(\d+)(?:-[A-Za-z0-9_]+)?$')
HERE = os.path.dirname(os.path.abspath(__file__))


def _rules():
    try:
        sys.path.insert(0, HERE); import common as C
        return C.load_rules().get('harness') or {}
    except Exception: return {}


def settings():
    """the harness switches: tmp_root, disk_floor ('on'/'off'), disk_floor_pct, disk_floor_gb"""
    h = _rules()
    s = dict(tmp_root=str(h.get('tmp_root', 'on')), disk_floor=str(h.get('disk_floor', 'on')), disk_floor_pct=float(h.get('disk_floor_pct', 10)), disk_floor_gb=float(h.get('disk_floor_gb', 5)))
    if os.environ.get('BOT_TEST_TMPROOT', '').lower() in ('off', '0', 'false'): s['tmp_root'] = 'off'
    if os.environ.get('BOT_TEST_DISK_FLOOR', '').lower() in ('off', '0', 'false'): s['disk_floor'] = 'off'
    for k in ('tmp_root', 'disk_floor'):
        if s[k] not in ('on', 'off'): s[k] = 'on'
    return s


def pid_alive(pid):
    """is a process with this id running? (never sends a signal on Windows, where os.kill(pid, 0) would end the process)"""
    try: pid = int(pid)
    except (TypeError, ValueError): return False
    if pid <= 0: return False
    if pid == os.getpid(): return True
    if sys.platform == 'win32':
        try:
            import ctypes
            k = ctypes.windll.kernel32; h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
            if not h: return False
            code = ctypes.c_ulong(); ok = k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
            return bool(ok) and code.value == 259                                         # STILL_ACTIVE
        except Exception: return True                                                     # unknown: keep the root (never delete a live run's)
    try: os.kill(pid, 0)
    except ProcessLookupError: return False
    except PermissionError: return True
    except OSError: return True
    return True


def disk(path):
    """(free bytes, total bytes) of the disk that holds path"""
    u = shutil.disk_usage(path); return u.free, u.total


def disk_ok(path, pct=10., gb=5.):
    """(ok, free, floor): ok while the free space is at least the smaller of pct% of the disk and gb GiB"""
    free, total = disk(path); floor = min(total * float(pct) / 100., float(gb) * 2 ** 30)
    return free >= floor, free, floor


def is_root(path):
    """a folder this harness made: its name has the prefix and it holds the marker"""
    return bool(_NAME.match(os.path.basename(os.path.normpath(path)))) and os.path.isfile(os.path.join(path, MARKER))


def clean_stale(base=None, log=None):
    """remove the roots left by earlier runs whose process is gone; returns the names removed. Only folders with the prefix AND the
    marker are considered; anything else in the system temporary folder is never touched."""
    base = base or tempfile.gettempdir(); out = []
    try: names = os.listdir(base)
    except OSError: return out
    for n in names:
        m = _NAME.match(n); p = os.path.join(base, n)
        if not m or not os.path.isdir(p) or not is_root(p): continue
        if pid_alive(int(m.group(1))): continue
        shutil.rmtree(p, ignore_errors=True); out.append(n)
        if log: log(f'נמחקה התיקייה הזמנית של הרצת בדיקות קודמת שכבר לא רצה: {n}')
    return out


def dir_size(path, stop_at=None):
    """bytes under path (files only; links not followed); stops counting past stop_at"""
    tot = 0; stack = [path]
    while stack:
        d = stack.pop()
        try: it = os.scandir(d)
        except OSError: continue
        with it:
            for e in it:
                try:
                    if e.is_dir(follow_symlinks=False): stack.append(e.path)
                    elif e.is_file(follow_symlinks=False): tot += e.stat(follow_symlinks=False).st_size
                except OSError: pass
                if stop_at is not None and tot > stop_at: return tot
    return tot


def _term_exits():
    """a SIGTERM (a stopped CI job, a killed run) ends the harness through SystemExit, so its finally and atexit remove the root; only in the
    main thread and only when nothing else handles SIGTERM (a root that a SIGKILL leaves is removed by the next run's clean_stale)"""
    try:
        import signal, threading
        if threading.current_thread() is threading.main_thread() and hasattr(signal, 'SIGTERM') and signal.getsignal(signal.SIGTERM) == signal.SIG_DFL:
            signal.signal(signal.SIGTERM, lambda *a: sys.exit(143))
    except Exception: pass


class Root:
    """one run's temporary root. with Root('checkrun') as R: subprocess.run(..., env=R.env()). R.path is None when tmp_root is off."""

    def __init__(self, label='run', base=None, log=None, cfg=None):
        self.cfg = cfg or settings(); self.label = re.sub(r'[^A-Za-z0-9_]', '', str(label))[:20] or 'run'; self.log = log or (lambda s: None)
        self.base = base or tempfile.gettempdir(); self.path = None; self._closed = False; self.outside0 = None

    def start(self):
        if self.cfg['tmp_root'] != 'on': return self
        clean_stale(self.base, self.log)
        p = os.path.join(self.base, f'{PREFIX}{os.getpid()}-{int(time.time())}-{self.label}')
        os.makedirs(p, exist_ok=True)
        with open(os.path.join(p, MARKER), 'w', encoding='utf-8') as f: json.dump(dict(pid=os.getpid(), start=time.time(), label=self.label), f)
        self.path = p; atexit.register(self.close); _term_exits(); return self

    def __enter__(self): return self.start()

    def __exit__(self, *exc): self.close(); return False

    def env(self, base_env=None, path=None):
        """the environment of a child: TMPDIR, TEMP and TMP point into the root (unchanged when the root is off)"""
        e = dict(os.environ if base_env is None else base_env); p = path or self.path
        if p:
            for k in ('TMPDIR', 'TEMP', 'TMP'): e[k] = p
        return e

    def sub(self, name):
        """a sub-root for one mutant: its copy and its temporary files; removed with remove_sub (None when the root is off)"""
        if not self.path: return None
        p = os.path.join(self.path, re.sub(r'[^A-Za-z0-9_]', '', str(name)) or 'sub'); os.makedirs(os.path.join(p, 'tmp'), exist_ok=True); return p

    @staticmethod
    def remove_sub(p):
        if p: shutil.rmtree(p, ignore_errors=True)

    def size(self, stop_at=None): return dir_size(self.path, stop_at) if self.path else 0

    def floor_ok(self):
        """(ok, message): the disk floor (always ok when disk_floor is off)"""
        if self.cfg['disk_floor'] != 'on': return True, ''
        ok, free, floor = disk_ok(self.path or self.base, self.cfg['disk_floor_pct'], self.cfg['disk_floor_gb'])
        return ok, ('' if ok else f'נשאר מעט מקום בדיסק: {free / 2 ** 30:.1f} GB פנויים, פחות מהרצפה של {floor / 2 ** 30:.1f} GB (הקטן מבין '
                                  f"{self.cfg['disk_floor_pct']:g}% מהדיסק ו-{self.cfg['disk_floor_gb']:g} GB), אז הבדיקות נעצרות כדי שהדיסק לא יתמלא")

    def outside(self):
        """the names in the system temporary folder now (for a per-file report of what a test left outside the root)"""
        try: return set(os.listdir(self.base))
        except OSError: return set()

    def close(self):
        """remove this run's root (the folder this object made, and nothing else)"""
        if self._closed: return
        self._closed = True
        if not self.path: return
        shutil.rmtree(self.path, ignore_errors=True)
        if os.path.isdir(self.path):                                    # a file still open on Windows, or a child still writing: one more try
            time.sleep(.5); shutil.rmtree(self.path, ignore_errors=True)
