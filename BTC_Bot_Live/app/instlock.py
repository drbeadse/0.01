"""V0.11 (stage 0, S0-22 and S0-23): one engine per bot folder, taken before anything reads or writes state.

Why: until V0.10 the only guard was engine.one_instance() (the local socket 127.0.0.1:58765), and it ran in __main__ after about 6,500
lines of start-up code. Before it the start-up restored a staged backup, gave a state back, continued an earlier folder, applied a
migration, merged history and built the real-money executors (which save their state). A second copy of the same folder (the autostart
next to a double click, while the first copy was too busy to answer its 1.5 s ping) moved the running copy's state aside, or saved an
older state.json over the first copy's newer order.

What it does (engine_safety.startup_lock, default on; off = V0.10):
  acquire(home)   an OS lock on HOME/engine.lock (fcntl.flock on Linux and macOS, msvcrt.locking on Windows), held for the process's
                  whole life and freed by the OS when the process ends, even after a crash. The file is at the folder's root, never in
                  state/, data/, learn/ or secrets/ (a continue renames those, and an open file would stop that on Windows).
  held(folder)    True: an engine of V0.11 or later runs in that folder now. False: its lock file is there and free. None: no lock file
                  (a version before V0.11, or never started) or it cannot be read: the caller falls back to the port and the heartbeat.
                  Never call it on this process's own folder: the OS lock conflicts between two handles of one process too.
  hold(folder)    (fix round) another folder's lock, held while this process moves that folder's parts (continue, move back); free(fh).
  guard()         the computer-wide guard of one_instance(), taken early ('ok' or 'held'); the socket is kept in GUARD.
Stdlib only: engine.py imports it before numpy and pandas, and upgrade.py (UPGRADE.cmd runs it with python -I) imports it lazily."""
import os, json, socket, time

LOCK_NAME = 'engine.lock'
GUARD_PORT = 58765
HELD = [None]; GUARD = [None]
UNAVAILABLE = 'unavailable'        # acquire(): the lock file could not be opened or locked for another reason (a read-only folder)


def _lock(fh):
    if os.name == 'nt':
        import msvcrt; fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl; fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(fh):
    try:
        if os.name == 'nt':
            import msvcrt; fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl; fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    except OSError: pass


def _busy(e, nt=None):
    """the lock is held by another process (not another kind of failure). nt: Windows rules (default: this system's).
    V0.11 fix round (S0-22): on Windows msvcrt.locking raises EACCES (a locking violation) or EDEADLOCK when the byte is locked; any other
    error there (EINVAL: a network share or a file system without byte-range locks) is not 'held': acquire() answers UNAVAILABLE (the start
    goes on as V0.10, as on Linux) and held() None (the port and the heartbeat decide). Until this round every error on Windows was 'held':
    the engine ended with 3 ('already runs') at every start in such a folder, and held() kept every such source pending."""
    import errno
    if (os.name == 'nt') if nt is None else nt:
        return getattr(e, 'errno', None) in (errno.EACCES, getattr(errno, 'EDEADLOCK', errno.EDEADLK), errno.EDEADLK)
    return isinstance(e, BlockingIOError) or getattr(e, 'errno', None) in (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK)


def _es(home, key, default=True):
    """engine_safety.<key> of that folder: config.json, else config.example.json; a value set on the safety page wins (as the engine)"""
    v = default
    for f in ('config.json', 'config.example.json'):
        try:
            x = (json.load(open(os.path.join(home, f), encoding='utf-8')).get('engine_safety') or {}).get(key, default)
            v = default if x is None else bool(x); break
        except Exception: continue
    try:
        x = (json.load(open(os.path.join(home, 'state', 'engine_safety_set.json'), encoding='utf-8')) or {}).get(key)
        if isinstance(x, dict) and x.get('v') is not None: v = bool(x['v'])
    except Exception: pass
    return v


def on(home):
    """engine_safety.startup_lock (default on)"""
    return _es(home, 'startup_lock', True)


def acquire(home, wait_s=10.):
    """This folder's lock for this process's whole life: the open file, None when another process holds it (tried again for wait_s:
    Windows frees a killed process's lock a little later), or UNAVAILABLE when the file cannot be opened or locked for another reason
    (the caller logs it and goes on without the lock, as V0.10)."""
    if HELD[0] is not None: return HELD[0]
    try: fh = open(os.path.join(home, LOCK_NAME), 'a+')
    except OSError: return UNAVAILABLE
    t0 = time.time()
    while True:
        try:
            _lock(fh); break
        except OSError as e:
            if not _busy(e):
                fh.close(); return UNAVAILABLE
            if time.time() - t0 >= float(wait_s or 0):
                fh.close(); return None
            time.sleep(.5)
    try:
        fh.seek(0, 2)
        if fh.tell() < 4096: fh.write(f'{os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'); fh.flush()
    except OSError: pass
    HELD[0] = fh; return fh


def release():
    fh = HELD[0]; HELD[0] = None
    if fh is not None:
        _unlock(fh)
        try: fh.close()
        except OSError: pass


def held(folder):
    """True: an engine of V0.11 or later runs in that folder now. False: its lock file exists and is free. None: no lock file, or it
    cannot be opened (no answer: the caller uses the port and the heartbeat). Not for this process's own folder (see the module's text)."""
    p = os.path.join(folder, LOCK_NAME)
    if not os.path.isfile(p): return None
    try: fh = open(p, 'a+')
    except OSError: return None
    try:
        _lock(fh); _unlock(fh); return False
    except OSError as e: return True if _busy(e) else None
    finally: fh.close()


def hold(folder):
    """V0.11 fix round (S0-23, continuity.safe_move): ANOTHER folder's engine.lock, held by this process while it moves that folder's parts,
    so its engine (V0.11 and later) cannot start in the middle of the move and read or write a state that is being renamed (until this
    round the lock was only looked at once, before the renames). Returns the open file (give it back with free()), None when an engine
    holds it now, or UNAVAILABLE when there is no lock file (a version before V0.11, which never takes it: none is made for it) or it
    cannot be opened or locked for another reason. Not for this process's own folder (see the module's text)."""
    p = os.path.join(folder, LOCK_NAME)
    if not os.path.isfile(p): return UNAVAILABLE
    try: fh = open(p, 'a+')
    except OSError: return UNAVAILABLE
    try:
        _lock(fh); return fh
    except OSError as e:
        fh.close(); return None if _busy(e) else UNAVAILABLE


def free(fh):
    """gives back a lock hold() took (None and UNAVAILABLE: nothing to give back)"""
    if fh is None or fh is UNAVAILABLE or isinstance(fh, str): return
    _unlock(fh)
    try: fh.close()
    except OSError: pass


def wait_free(folder, wait_s=30.):
    t0 = time.time()
    while time.time() - t0 < wait_s:
        if held(folder) is not True: return True
        time.sleep(.5)
    return held(folder) is not True


def guard_applies(home):
    """the computer-wide guard as one_instance(): engine_safety.one_instance, never under the tests' mock servers or BOT_MULTI=1"""
    if os.environ.get('BOT_TEST_BASE') or os.environ.get('BOT_MULTI') == '1': return False
    return _es(home, 'one_instance', True)


def guard():
    """'ok' (this process holds 127.0.0.1:GUARD_PORT now) or 'held' (another bot on this computer holds it)"""
    if GUARD[0] is not None: return 'ok'
    g = None
    try:
        g = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name == 'nt': g.setsockopt(socket.SOL_SOCKET, getattr(socket, 'SO_EXCLUSIVEADDRUSE', -5), 1)
        g.bind(('127.0.0.1', GUARD_PORT)); g.listen(1); GUARD[0] = g; return 'ok'
    except OSError:
        try:
            if g is not None: g.close()
        except Exception: pass
        return 'held'


def guard_wait(wait_s=60.):
    t0 = time.time()
    while time.time() - t0 < wait_s:
        if guard() == 'ok': return True
        time.sleep(1.)
    return guard() == 'ok'


def tcp_state(port, timeout=5.):
    """'open' (something accepts connections there: a running bot, even a busy one), 'refused' (nothing listens), 'unknown'"""
    try:
        s = socket.create_connection(('127.0.0.1', int(port)), timeout=timeout); s.close(); return 'open'
    except ConnectionRefusedError: return 'refused'
    except Exception: return 'unknown'


def port_of(folder):
    try: return int(open(os.path.join(folder, 'state', 'port.txt')).read().strip())
    except Exception: return None


def open_page(home):
    """before an early exit 3 (START_WINDOWS.cmd says the page was opened): the page of the copy that runs in this folder"""
    if os.environ.get('BOT_OPEN') != '1': return False
    p = port_of(home)
    if not p: return False
    try:
        import webbrowser; webbrowser.open(f'http://127.0.0.1:{p}/'); return True
    except Exception: return False
