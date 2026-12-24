"""9.9: the readiness check before distribution ("מוכנות"). One page that says, for this install on this computer, what is ready, what
waits, and what to do next, in the order a new user meets them: the program (Python, packages, the version and its tests), the data
(history, the live feed, the recordings), safety (keys only in secrets/, Read+Trade, real trading off until the phrase), each route to money
and the phrase it needs, the forward tests and what they wait for, backups. A check never prints a key, a secret or a personal detail."""
import json, os, platform, shutil, sys, time

PHRASES = [
    ('core', 'אני מאשר מסחר בכסף אמיתי', 'הליבה בכסף אמיתי (V7)'),
    ('harvest', 'אני מאשר קציר טווח בכסף אמיתי', 'קציר הטווח בכסף אמיתי'),
    ('margin_discovery', "אני מאשר גילוי פעולות מרג'ין", "גילוי פעולות המרג'ין (בלי סכום, בלי פוזיציה)"),
    ('margin', "אני מאשר מסחר במרג'ין בכסף אמיתי", "שורט בחצי גודל במרג'ין"),
    ('lev2', 'אני מאשר מינוף 2', 'מינוף 2 (ברירת המחדל 1)'),
    ('envelope', 'אני מאשר מעטפת תקציב', 'מעטפת תקציב ללולאה'),
    ('ai', 'אני מאשר מוח AI בכסף אמיתי', 'מוח AI עם סמכות על הליבה (אחרי 56 ימים בצל)'),
    ('experiment', 'אני מאשר ניסוי בכסף קטן', 'ניסוי בכסף קטן לרעיון מהמפעל (חשבון נפרד)')]


def _ok(name, ok, detail, todo=None, level='must'):
    return dict(name=name, ok=bool(ok), detail=detail, todo=None if ok else todo, level=level)


import re
# V0.11 stage 1 (FB-8): the one *key*.json outside secrets/ that is not a key file: the collector's point-in-time registry, as collector.seen_scan
# writes it (data/collect/_seen/<file>.csv.keys.json, json.dump of {first CSV column: the row's 16-hex hash}). Anything else is flagged.
_PAIR = r'\s*"[^"\\]*"\s*:\s*"[0-9a-f]{16}"\s*'          # a name with an escape (\u006bey is "key") is not the registry's: flagged
_RUN = re.compile(r'(?:' + _PAIR + r',){1,1000}')                 # bounded: the match's own memory stays small on a registry of several MB
_LAST = re.compile(_PAIR + r'\}\s*\Z')
_CREDNAME = re.compile(r'key|secret|passphrase|passw|token|credential|private|signature|auth', re.I)
_GZ = re.compile(r'[g-zG-Z]')       # each credential word has a letter from g to z; a registry keyed by times or dates has none (its values are lowercase hex)
_KLC = {}
FRAME_MAX_S = 1800          # V0.11 stage 1 (FB-10): the decision frame's age above which /ready is not ready (six 5-minute bars)


def _registry(path):
    """the file is the collector's row-key registry: its place and name (a _seen folder, <file>.csv.keys.json) and its whole content: one JSON
    object whose every value is a 16-hex hash and no name looks like a credential. Read as text in one piece and checked by a regex in runs
    of 1000 rows (no JSON objects are built: a registry of an 8 MB series is about 9 MB, checked in about 0.2 s), and searched for a credential
    word only when it holds a letter from g to z at all."""
    if not (os.path.basename(path).endswith('.csv.keys.json') and os.path.basename(os.path.dirname(os.path.abspath(path))) == '_seen'): return False
    with open(path, encoding='utf-8', errors='replace') as f: t = f.read().strip()
    if not t.startswith('{'): return False
    if re.fullmatch(r'\{\s*\}', t): return True
    i = 1
    while True:
        m = _RUN.match(t, i)
        if m is None: break
        i = m.end()
    return bool(_LAST.match(t, i)) and (_GZ.search(t) is None or _CREDNAME.search(t) is None)


def key_like(path):
    """V0.11 stage 1 (FB-8, ctx keys_by_content): may a *key*.json outside secrets/ hold API credentials? Every such file counts (as in stage 0)
    except the collector's point-in-time registry in its exact form (_registry: place, name and content), so the check fails closed: a key file
    with any field names (camelCase, nested, a list), short values, escaped quotes, an empty or unreadable file are all flagged. The answer is
    kept per (path, size, modification time): a registry is read again only when the collector rewrote it."""
    try:
        st = os.stat(path); ck = (path, st.st_size, st.st_mtime_ns)
        if ck in _KLC: return _KLC[ck]
        r = not _registry(path)
    except OSError: return True
    if len(_KLC) > 512: _KLC.clear()
    _KLC[ck] = r
    return r


def check(home, ctx=None):
    """ctx (all optional): version, tests (app/test_results.json content), history_days, last_minute_age_s, rec_days, keys (per account: bool),
    modes (per account), margin_stage, harvest_mode, envelope_on, ai_authority, experiment, backups (count, last), f1, f2, f3, port, clock_offset_s."""
    c = ctx or {}; out = []
    v = sys.version_info; out.append(_ok('Python', v >= (3, 10), f'{v.major}.{v.minor}.{v.micro} ({platform.system()})', 'להתקין Python 3.10 ומעלה (START_WINDOWS.cmd מסביר)'))
    miss = []
    for mod in ('numpy', 'pandas', 'websockets'):
        try: __import__(mod)
        except Exception: miss.append(mod)
    out.append(_ok('ספריות', not miss, 'הכול מותקן' if not miss else 'חסר: ' + ', '.join(miss), 'להריץ START_WINDOWS.cmd שוב: הוא מתקין את מה שחסר'))
    try: nb = __import__('numba') is not None
    except Exception: nb = False
    out.append(_ok('numba (מחקר מהיר)', nb, 'מותקן' if nb else 'לא מותקן: המחקר על הדקות איטי יותר', 'אפשר להשאיר; חלק מהמחקרים ירוצו לאט', level='nice'))
    t = dict(c.get('tests') or {})
    if '_failed' not in t and any(not k.startswith('_') for k in t): t['_failed'] = sum(int((v or {}).get('fail') or 0) for k, v in t.items() if not k.startswith('_'))
    # V0.11 stage 1 (MB1B fix round, D9): a run the disk floor stopped part way (_stopped) is not a green run, whatever its counts say
    # (its files that did not run are not failures); the floor (tools/ci/rules.toml [harness] disk_floor) off never writes _stopped
    st_ = t.get('_stopped')
    out.append(_ok('בדיקות החבילה', t.get('_failed', 1) == 0 and (t.get('_total') or 0) > 0 and not st_,
                   f"{t.get('_total', '?')} בדיקות, {t.get('_failed', '?')} נכשלו ({t.get('_made', '—')})" + (f' · ההרצה נעצרה לפני הסוף: {st_}' if st_ else ''),
                   'לפנות מקום בדיסק ולהריץ שוב את CHECK.cmd' if st_ else 'להריץ CHECK.cmd ולשלוח את הפלט'))
    try: free = shutil.disk_usage(home).free / 1e9
    except Exception: free = None
    out.append(_ok('מקום בדיסק', free is not None and free > 5, f'{free:.1f}GB פנויים' if free is not None else 'לא ידוע', 'לפנות לפחות 5GB (ההקלטות לבד עד הגבול שקבעת)'))
    hd = c.get('history_days'); out.append(_ok('היסטוריית מחירים', (hd or 0) > 3000, f'{hd} ימים' if hd else 'עוד לא נטענה', 'להמתין לסיום הטעינה הראשונה (עד 10 דקות)'))
    if 'live_age_s' in c:
        # V0.11 stage 1 (FB-10): the live feed itself (the last trade received), and the decision frame's age as a separate fact
        la = c.get('live_age_s'); fa = c.get('frame_age_s')
        det = (f'העסקה האחרונה התקבלה לפני {int(la)} שניות' if la is not None else 'עוד לא התקבלה עסקה חיה') + (f" ({c.get('ws')})" if c.get('ws') else '')
        if fa is not None: det += f' · מסגרת ההחלטה (נרות של 5 דקות) עד לפני {int(fa)} שניות' + (': הצעד של הנר האחרון ארוך או שהוא עוד רץ (ראה "שורת השירות")' if fa > 900 else '')
        out.append(_ok('מחיר חי', la is not None and la < 120, det, 'לבדוק את החיבור לאינטרנט (ה-WebSocket של Bitstamp); הבוט מתחבר שוב לבד'))
        # the frame the decisions read is a check of its own (a "must"): trades that still arrive no longer hide a decision loop that stopped
        # (stage 0 failed it at 300 s, under the normal 5-minute bar plus the money step; FRAME_MAX_S is six bars)
        out.append(_ok('מסגרת ההחלטה', fa is not None and fa < FRAME_MAX_S, f'הנר האחרון שההחלטות קראו (נרות של 5 דקות) עד לפני {int(fa)} שניות' if fa is not None else 'עוד לא נבנתה (הטעינה הראשונה של ההיסטוריה)',
                       f'לולאת ההחלטות לא עדכנה את המסגרת יותר מ-{FRAME_MAX_S // 60} דקות: לבדוק את "שורת השירות" ואת היומן (שומר התקיעה מפעיל את המנוע מחדש אחרי 45 דקות בלי נר)'))
    else:
        age = c.get('last_minute_age_s'); out.append(_ok('מחיר חי', age is not None and age < 300, f'הדקה האחרונה לפני {int(age)} שניות' if age is not None else 'אין עדיין', 'לבדוק את החיבור לאינטרנט; הבוט מנסה שוב לבד'))
    if 'sources' in c:
        sl = c.get('sources') or []
        out.append(_ok('מקורות נתונים מאחרים', not sl, 'כל המקורות בזמן' if not sl else ' · '.join(f"{x.get('name')}: {x.get('state')}" + (f" ({' · '.join(w_ for w_ in (x.get('why'), x.get('err') if x.get('err') and x.get('err') not in str(x.get('why') or '') else None) if w_)})" if (x.get('why') or x.get('err')) else '') for x in sl[:8]),
                       'מקור שנכשל ברשת מנוסה שוב לבד; מקור שממתין מאחורי עבודה ארוכה של האוסף מתעדכן כשהיא נגמרת (דף "נתונים")', level='nice'))
    off = c.get('clock_offset_s'); out.append(_ok('שעון המחשב', off is None or abs(off) < 2, 'לא נמדד' if off is None else f'סטייה {off:+.1f} שניות', 'לסנכרן את השעון (הגדרות Windows > זמן > סנכרן)', level='nice'))
    rd = c.get('rec_days') or 0; out.append(_ok('הקלטות שניות', rd >= 7, f'{rd} ימים', 'להשאיר את הבוט רץ 7 ימים: אז נבדקים הסדר בתוך הדקה (R33/R38) וביטול המגן (F3)', level='wait'))
    keys = c.get('keys') or {}
    out.append(_ok('מפתחות', any(keys.values()), ', '.join(f"{k}: {'יש' if v_ else 'אין'}" for k, v_ in keys.items()) or 'אין חשבונות', 'דף "חשבון אמיתי": להדביק מפתח עם הרשאות Read ו-Trade בלבד, בלי משיכה', level='user'))
    sec = os.path.join(home, 'secrets'); leaks = []
    for root in ('state', 'data', 'logs'):
        p = os.path.join(home, root)
        if not os.path.isdir(p): continue
        for dp, dn, fn in os.walk(p):
            for f in fn:
                if 'key' in f.lower() and f.endswith('.json') and 'secrets' not in dp:
                    # V0.11 stage 1 (FB-8): by content (key_like); stage 0 flagged every *key*.json, so the collector's row-key registry
                    # (data/collect/_seen/*.keys.json) read as API keys outside secrets/
                    if c.get('keys_by_content') and not key_like(os.path.join(dp, f)): continue
                    leaks.append(os.path.relpath(os.path.join(dp, f), home))
    out.append(_ok('מפתחות רק ב-secrets', not leaks, 'secrets/ קיימת' if os.path.isdir(sec) else 'secrets/ תיווצר כשתשמור מפתח', 'להעביר את הקבצים: ' + ', '.join(leaks[:3])))
    modes = c.get('modes') or {}
    out.append(_ok('מסחר אמיתי כבוי עד המשפט', True, ', '.join(f'{k}: {m}' for k, m in modes.items()) or 'אין חשבונות', None, level='info'))
    b = c.get('backups') or {}; out.append(_ok('גיבוי', (b.get('count') or 0) > 0, f"{b.get('count', 0)} גיבויים, אחרון {b.get('last') or '—'}", 'דף "גיבוי וייצוא": גיבוי (בלי מפתחות) לפני כל שדרוג', level='nice'))
    if 'drill' in c:         # V0.11 stage 2 (S2D, X3 (d)): the backup was really restored, on a copy (drills.py)
        dr = c['drill']; out.append(_ok('תרגיל שחזור', dr[0], dr[1], 'התרגיל רץ לבד פעם בחודש; אם נכשל, שלח את הפרטים מדף הבקרה', level='nice'))
    if 'attested' in c:      # X7 S1: the owner's statement about each key
        bad = [f'{k}: {v}' for k, (ok, v) in c['attested'].items() if not ok]; out.append(_ok('הרשאות המפתח אושרו', not bad, 'אושרו' if not bad else ' · '.join(bad), 'לאשר בדף הבקרה, בחלק "אבטחה"', level='nice'))
    routes = []
    open_ = dict(core=any(m == 'live' for m in modes.values()), harvest=c.get('harvest_mode') == 'real', margin_discovery=bool(c.get('margin_discovered')), margin=c.get('margin_stage') == 'live',
                 lev2=bool(c.get('lev2')), envelope=bool(c.get('envelope_on')), ai=bool(c.get('ai_authority')), experiment=bool(c.get('experiment')))
    for k, ph, he in PHRASES: routes.append(dict(route=k, he=he, phrase=ph, open=bool(open_.get(k))))
    fw = [dict(name='F1 מומנטום שבועי', state=c.get('f1') or '—'), dict(name='F2 מדרגות', state=c.get('f2') or '—'), dict(name='F3 ביטול מגן', state=c.get('f3') or '—'), dict(name='F4 ירידה בפוזיציות הפתוחות', state=c.get('f4') or '—')]
    must = [x for x in out if x['level'] == 'must']
    return dict(ok=True, ready=all(x['ok'] for x in must), checks=out, routes=routes, forward=fw, version=c.get('version'), made=time.strftime('%Y-%m-%d %H:%M'),
                next=[x['todo'] for x in out if not x['ok'] and x.get('todo')][:5])
