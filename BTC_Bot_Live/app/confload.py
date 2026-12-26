#!/usr/bin/env python3
"""V0.11 (release check): config.json as the owner left it, and the bot does not stay down because of one character in it.

Why: the file is edited by hand (Notepad). A Windows path typed as usual, "D:\\Backup" with one backslash, is not JSON: the engine ended with
an error, START_WINDOWS.cmd started it again every 20 seconds for ever, and nobody managed the real account's lots and exits meanwhile (the same
in V0.10). A path such as "D:\\backup" was read without an error as another one (\\b is an escape).

load(path, keep): 1. reads the file. 2. What does not parse is read once more: without Notepad's byte-order mark, backup.offsite_dir exactly as it
was typed, and every other backslash that starts no JSON escape doubled. What was read so is written back as valid JSON (only those characters
change; the file as it was typed stays in upgrades/config_as_typed.json), because other parts, a backup and V0.10 read the file by themselves.
3. What still does not parse, or cannot be opened: the last settings that were read (keep: upgrades/config_last_good.json, on this computer only,
never in a backup or an export), and the engine says so as a critical event; the owner's file is not touched, so his edit is not lost.
4. With no such copy the error is raised, as before. A good read writes the copy. back(): a config.json that is gone comes back from the copy.
Switch: continuity.atomic_state (off: V0.10, json.load and nothing else), read from the copy when the file itself cannot be read. The engine and
the guardian (write=False) use this; a page that changes config.json (page) and the backup too, and none of them ever writes the copy over his file."""
import json, os, re, time

KEEP = os.path.join('upgrades', 'config_last_good.json')
TYPED = os.path.join('upgrades', 'config_as_typed.json')
_ESC = re.compile(r'\\(\\|["/bfnrt]|u[0-9a-fA-F]{4})|\\')
_OFF = re.compile(r'("offsite_dir"[ \t]*:[ \t]*")([^"\r\n]*)(?=")')


def fix_text(s):
    """a backslash that starts no JSON escape is doubled; the pairs and the real escapes stay"""
    return _ESC.sub(lambda m: m.group(0) if m.group(1) else '\\\\', s)


def as_typed(s):
    """backup.offsite_dir typed as a Windows path (a single backslash somewhere in it: D:\\Backup, D:\\, \\\\nas\\Backup): what stands between the
    quotation marks is the path itself. One that is written as JSON (every backslash doubled) stays as it is."""
    def one(m):
        r = m.group(2)
        odd = any(len(x.group(0)) % 2 and not re.match(r'u[0-9a-fA-F]{4}|/', r[x.end():]) for x in re.finditer(r'\\+', r))
        return m.group(1) + (json.dumps(r, ensure_ascii=False)[1:-1] if odd else r)
    return _OFF.sub(one, s)


def _parse(s):
    c = json.loads(s)
    if not isinstance(c, dict): raise ValueError('config.json אינו אוסף של הגדרות')
    return c


def _text(path):
    with open(path, encoding='utf-8', newline='') as f: return f.read()


def _on(c): return ((c.get('continuity') if isinstance(c, dict) and isinstance(c.get('continuity'), dict) else {}) or {}).get('atomic_state', True) is not False


def _good(keep):
    try: return _parse(_text(keep)) if keep else None
    except Exception: return None


def _put(path, s):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True); tmp = f'{path}.tmp{os.getpid()}'
    try:
        with open(tmp, 'w', encoding='utf-8', newline='') as f: f.write(s); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try: os.remove(tmp)
        except OSError: pass
        raise


def _own(p):
    try: os.chmod(p, 0o600)
    except OSError: pass


def _rm(p):
    try: os.remove(p)
    except OSError: pass


def _day(p):
    try: return time.strftime('%d.%m.%Y', time.localtime(os.path.getmtime(p)))
    except OSError: return None


def where(e):
    """the place of the mistake in words the owner can use (a missing comma is found only at the next line)"""
    n = getattr(e, 'lineno', None)
    return f'שורה {n} או סוף השורה שלפניה' if n else 'קידוד הקובץ' if isinstance(e, UnicodeError) else 'הקובץ תפוס' if isinstance(e, OSError) else type(e).__name__


def load(path, keep=None, write=True, tries=1, sleep=time.sleep):
    """(settings, note). note: None (read as it is), dict(how='repaired', where), or dict(how='last_good', where, day of the copy).
    tries: a file another program holds for a moment (an antivirus, a sync) is tried again every second"""
    note = raw = None
    try:
        raw = _text(path); c = _parse(raw)
        if _on(c) and as_typed(raw) != raw: c = _parse(as_typed(raw)); note = dict(how='repaired', where='backup.offsite_dir')
    except Exception as e:
        good = _good(keep)
        if not os.path.exists(path) or (good is not None and not _on(good)): raise
        if isinstance(e, OSError) and tries > 1: sleep(1.); return load(path, keep, write, tries - 1, sleep)
        c = None; e_ = e
        if raw is not None:
            try: c = _parse(fix_text(as_typed(raw.lstrip('\ufeff')))); note = dict(how='repaired', where=where(e))
            except Exception as e2: c = None; e_ = e2          # the mistake that is left once the backslashes are put right
            if c is not None and not _on(c): raise
        if c is None:
            if good is None: raise
            return good, dict(how='last_good', where=where(e_), day=_day(keep), **({'busy': True} if isinstance(e_, OSError) else {}))
    if keep and write:
        try:
            if not _on(c): _rm(keep)          # (switched off: no copy that gets old is left)
            else:
                b = json.dumps(c, ensure_ascii=False, indent=1)
                try: same = _text(keep) == b
                except Exception: same = False
                if not same: _put(keep, b); _own(keep)
                if note: t = os.path.join(os.path.dirname(keep), os.path.basename(TYPED)); _put(t, raw); _own(t); _put(path, fix_text(as_typed(raw.lstrip('\ufeff'))))
        except Exception: pass
    return c, note


def back(path, keep):
    """config.json is not there (renamed by an editor, deleted by mistake): the last settings that were read come back, not the package's defaults.
    Returns the note, or None (no copy, or switched off: the defaults, as before)"""
    c = _good(keep)
    if c is None or not _on(c): return None
    try: _put(path, json.dumps(c, ensure_ascii=False, indent=1))
    except Exception: return None
    return dict(how='missing', day=_day(keep))


def page(path):
    """for a page that writes config.json: its settings when the file can be read (also with a path typed as usual), else None"""
    try: return load(path, None, write=False)[0]
    except Exception: return None


def fresh(path, keep):
    """a page has just written config.json (Telegram set up, the credentials moved to secrets/): the copy follows at once, so what was taken out of
    the file does not stay in the copy until the next start"""
    _rm(os.path.join(os.path.dirname(keep), os.path.basename(TYPED)))
    if not os.path.exists(keep): return
    try:
        c, note = load(path, keep)
        if note is None and _on(c): return
    except Exception: pass
    _rm(keep)


def say(note):
    """what the owner is told when the bot runs on the settings from before (None: nothing to say)"""
    how = (note or {}).get('how'); d = f" מ-{note['day']}" if (note or {}).get('day') else ''
    if how == 'missing': return f'הקובץ config.json לא היה בתיקייה. הבוט החזיר אותו מההגדרות האחרונות שנקראו{d}.'
    if how != 'last_good': return None
    if note.get('busy'): return f'הקובץ config.json תפוס על ידי תוכנה אחרת, והבוט פועל עם ההגדרות האחרונות שנקראו{d}. הפעל את הבוט מחדש כדי שהקובץ ייקרא.'
    return (f"הקובץ config.json לא נקרא ({note.get('where')}), והבוט פועל עם ההגדרות האחרונות שנקראו{d}. מה ששינית בקובץ עוד לא חל. "
            'תקן אותו והפעל את הבוט מחדש.')
