#!/usr/bin/env python3
"""V0.11 (release check): config.json as the owner left it, and the bot does not stay down because of one character in it.

Why: the file is edited by hand (Notepad). A Windows path typed as usual, "D:\\Backup" with one backslash, is not JSON: the engine ended with
an error, START_WINDOWS.cmd started it again every 20 seconds for ever, and nobody managed the real account's lots and exits meanwhile (the same
in V0.10). A path such as "D:\\backup" was read without an error as another one (\\b is an escape).

load(path, keep): 1. reads the file (also with Notepad's byte-order mark). 2. What does not parse is read once more with every backslash that starts
no JSON escape doubled. 3. What still does not parse: the last settings that were read (keep: upgrades/config_last_good.json, on this computer only,
never in a backup or an export), and the engine says so as a critical event; the owner's file is not touched, so his edit is not lost.
4. With no such copy the error is raised, as before. A good read writes the copy. backup.offsite_dir: the escapes a path cannot hold go back to
the letters that were typed. Switch: continuity.atomic_state (off: V0.10, json.load and nothing else), read from the copy when the file itself
cannot be read. The engine and the guardian use this; what changes config.json on a page still refuses a file it cannot read."""
import json, os, re

KEEP = os.path.join('upgrades', 'config_last_good.json')
_ESC = re.compile(r'\\(\\|["/bfnrt]|u[0-9a-fA-F]{4})|\\')
_CTL = {8: '\\b', 9: '\\t', 10: '\\n', 12: '\\f', 13: '\\r'}


def fix_text(s):
    """a backslash that starts no JSON escape is doubled; the pairs and the real escapes stay"""
    return _ESC.sub(lambda m: m.group(0) if m.group(1) else '\\\\', s)


def _parse(s):
    c = json.loads(s)
    if not isinstance(c, dict): raise ValueError('config.json אינו אוסף של הגדרות')
    return c


def _paths(c):
    b = c.get('backup')
    if isinstance(b, dict) and isinstance(b.get('offsite_dir'), str) and any(ord(x) in _CTL for x in b['offsite_dir']):
        b['offsite_dir'] = b['offsite_dir'].translate(_CTL); return True
    return False


def _on(c): return ((c.get('continuity') if isinstance(c, dict) and isinstance(c.get('continuity'), dict) else {}) or {}).get('atomic_state', True) is not False


def where(e, s=None):
    """the place of the error in words the owner can use"""
    n = getattr(e, 'lineno', None)
    return f'שורה {n}' if n else 'קידוד הקובץ' if isinstance(e, UnicodeError) else type(e).__name__


def load(path, keep=None, write=True):
    """(settings, note). note: None (read as it is), or dict(how='repaired' | 'last_good', where)"""
    note = None
    try:
        with open(path, encoding='utf-8') as f: raw = f.read()
        c = _parse(raw)
    except Exception as e:
        good = None
        if keep:
            try:
                with open(keep, encoding='utf-8') as f: good = _parse(f.read())
            except Exception: good = None
        if not os.path.exists(path) or (good is not None and not _on(good)): raise
        c = None
        if not isinstance(e, UnicodeError):
            try: c = _parse(fix_text(raw[1:] if raw[:1] == '\ufeff' else raw)); note = dict(how='repaired', where=where(e))
            except Exception: c = None
            if c is not None and not _on(c): raise
        if c is None:
            if good is None: raise
            return good, dict(how='last_good', where=where(e))
    if _on(c) and _paths(c) and note is None: note = dict(how='repaired', where='backup.offsite_dir')
    if keep and write and _on(c):
        try:
            b = json.dumps(c, ensure_ascii=False, indent=1)
            try:
                with open(keep, encoding='utf-8') as f: same = f.read() == b
            except Exception: same = False
            if not same:
                os.makedirs(os.path.dirname(keep), exist_ok=True); tmp = f'{keep}.tmp{os.getpid()}'
                with open(tmp, 'w', encoding='utf-8') as f: f.write(b); f.flush(); os.fsync(f.fileno())
                os.replace(tmp, keep)
                try: os.chmod(keep, 0o600)
                except OSError: pass
        except Exception: pass
    return c, note


def fresh(path, keep):
    """a page has just written config.json (Telegram set up, the credentials moved to secrets/): the copy follows at once, so what was taken out of
    the file does not stay in the copy until the next start"""
    if not os.path.exists(keep): return
    try:
        c, note = load(path, keep)
        if note is None and _on(c): return
    except Exception: pass
    try: os.remove(keep)
    except OSError: pass


def say(note):
    """what the owner is told when the bot runs on the settings from before (None: nothing to say)"""
    if not note or note.get('how') != 'last_good': return None
    return (f"הקובץ config.json לא נקרא ({note.get('where')}), והבוט פועל עם ההגדרות האחרונות שנקראו. מה ששינית בקובץ עוד לא חל. "
            'תקן אותו (נתיב כותבים עם /, למשל D:/Backup) והפעל את הבוט מחדש.')
