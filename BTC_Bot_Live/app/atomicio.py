"""9.9.3 (audit I4, stage 2.3): atomic file writes. The content goes to a temporary file in the same folder, is flushed and fsync'ed to
the disk, and only then replaces the old file (os.replace is atomic on Windows and POSIX); on POSIX the folder entry is synced too.
A crash or a power cut during the write leaves either the old file or the new one, never half of one (9.9.1 wrote run.json, the
baselines and harvest_params.json in place, so a cut left an empty or broken file that the next start could not read)."""
import json, os, pickle, time


def write_bytes(path, data, fsync=True):
    tmp = f'{path}.tmp{os.getpid()}'
    try:
        with open(tmp, 'wb') as f:
            f.write(data); f.flush()
            if fsync: os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try: os.remove(tmp)          # 9.9.5: a failed write leaves no temporary copy behind (config.json holds the Telegram token)
        except OSError: pass
        raise
    if fsync and os.name != 'nt':
        try:
            fd = os.open(os.path.dirname(os.path.abspath(path)) or '.', os.O_RDONLY)
            try: os.fsync(fd)
            finally: os.close(fd)
        except OSError: pass


def write_json(path, obj, fsync=True, **kw):
    kw.setdefault('ensure_ascii', False)
    write_bytes(path, json.dumps(obj, **kw).encode('utf-8'), fsync=fsync)


# 9.9.4: on Windows os.replace fails with PermissionError (WinError 5 'Access is denied', or 32) when another program holds the target for a
# moment: an antivirus scan, Excel or the Explorer preview pane. Seen on a real install (state/ledger_v7n.csv, one paper account's step lost).
# install_replace_retry() wraps os.replace once, for every module, so that this one error is retried a few times (about 2 seconds in all);
# any other error, and the last failure, are raised as before.
_REPLACE0 = os.replace


def replace_retry(src, dst, *a, tries=6, sleep=None, **k):
    import time as _t
    sl = sleep or _t.sleep; w = .05
    for i in range(tries):
        try: return _REPLACE0(src, dst, *a, **k)
        except PermissionError:
            if i == tries - 1: raise
            sl(w); w = min(w * 2, .8)


def install_replace_retry(on=True):
    """Replaces os.replace by replace_retry (on) or restores it (off). Returns whether the wrapper is in place."""
    os.replace = replace_retry if on else _REPLACE0
    return os.replace is replace_retry


def load_pickle_safe(path, default=None, log=None):
    """V0.08: a cache pickle of the bot's own folder, or `default()` when it cannot be read. 13.12: learn/oos.pkl came from an install of another
    series built with another scikit-learn ('No module named _loss'), and the combined forecast and the learner failed at every start. An
    unreadable file is renamed to <name>.incompatible (kept, not deleted) so the next run rebuilds it instead of failing again."""
    mk = default if callable(default) else (lambda: default)
    if not os.path.exists(path): return mk()
    try:
        with open(path, 'rb') as f: return pickle.load(f)
    except (ModuleNotFoundError, ImportError, AttributeError, EOFError, pickle.UnpicklingError, ValueError, TypeError, IndexError, KeyError, MemoryError) as e:
        try: os.replace(path, path + '.incompatible')
        except Exception: pass
        if log:
            try: log('cache not readable, rebuilt', os.path.basename(path), f'{type(e).__name__}: {e}'[:160])
            except Exception: pass
        return mk()


# V0.11 stage 1 (FB-4): a folder read while another thread writes into it. Every atomic write in the bot puts its content in a temporary
# file beside the target (<name>.tmp, <name>.tmp<pid> here, <name>.lin.tmp in lineage, <name>.gz.tmp in snapshots) and renames it over the
# target. A view that lists the folder and then asks each name for its size or time can see that temporary file in the listing and find it
# gone a moment later: FileNotFoundError, and the whole view failed (field report A3: state/aware.json.tmp in the engine's /api/system,
# which the diagnostics, the scorecard and the export also read). A retention job that deletes old files (the recorder, the time machine)
# does the same to a listing. SAFE_LIST (the engine sets it from engine_safety.view_tmp_safe, default on) lets the listings skip the
# temporary names and step over a name that vanished; off = stage 0 (the error is raised).
import re as _re
SAFE_LIST = [True]                                  # a bool, or a function the engine puts here (its live switch)
_TRANSIENT = _re.compile(r'\.tmp\d*$|\.part$')


def safe_on():
    v = SAFE_LIST[0]
    try: return bool(v() if callable(v) else v)
    except Exception: return True


def transient(name):
    """True for the temporary file of an atomic write (or a download in progress): it is renamed or deleted at any moment"""
    return bool(_TRANSIENT.search(str(name)))


def stat_or_none(path):
    """(size in bytes, mtime) of a file that may vanish between a listing and this call; None when it is gone"""
    try: st = os.stat(path)
    except OSError: return None
    return st.st_size, st.st_mtime


def list_files(folder, pattern=None):
    """[(name, size, mtime)] of the files in a folder as they are now: temporary names skipped, a file that vanished skipped"""
    out = []
    try: names = sorted(os.listdir(folder))
    except OSError: return out
    for f in names:
        if transient(f) or (pattern is not None and pattern not in f): continue
        p = os.path.join(folder, f)
        if not os.path.isfile(p): continue
        s = stat_or_none(p)
        if s is not None: out.append((f, s[0], s[1]))
    return out
