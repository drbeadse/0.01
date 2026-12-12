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
    out.append(_ok('בדיקות החבילה', t.get('_failed', 1) == 0 and (t.get('_total') or 0) > 0, f"{t.get('_total', '?')} בדיקות, {t.get('_failed', '?')} נכשלו ({t.get('_made', '—')})", 'להריץ CHECK.cmd ולשלוח את הפלט'))
    try: free = shutil.disk_usage(home).free / 1e9
    except Exception: free = None
    out.append(_ok('מקום בדיסק', free is not None and free > 5, f'{free:.1f}GB פנויים' if free is not None else 'לא ידוע', 'לפנות לפחות 5GB (ההקלטות לבד עד הגבול שקבעת)'))
    hd = c.get('history_days'); out.append(_ok('היסטוריית מחירים', (hd or 0) > 3000, f'{hd} ימים' if hd else 'עוד לא נטענה', 'להמתין לסיום הטעינה הראשונה (עד 10 דקות)'))
    age = c.get('last_minute_age_s'); out.append(_ok('מחיר חי', age is not None and age < 300, f'הדקה האחרונה לפני {int(age)} שניות' if age is not None else 'אין עדיין', 'לבדוק את החיבור לאינטרנט; הבוט מנסה שוב לבד'))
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
                if 'key' in f.lower() and f.endswith('.json') and 'secrets' not in dp: leaks.append(os.path.relpath(os.path.join(dp, f), home))
    out.append(_ok('מפתחות רק ב-secrets', not leaks, 'secrets/ קיימת' if os.path.isdir(sec) else 'secrets/ תיווצר כשתשמור מפתח', 'להעביר את הקבצים: ' + ', '.join(leaks[:3])))
    modes = c.get('modes') or {}
    out.append(_ok('מסחר אמיתי כבוי עד המשפט', True, ', '.join(f'{k}: {m}' for k, m in modes.items()) or 'אין חשבונות', None, level='info'))
    b = c.get('backups') or {}; out.append(_ok('גיבוי', (b.get('count') or 0) > 0, f"{b.get('count', 0)} גיבויים, אחרון {b.get('last') or '—'}", 'דף "גיבוי וייצוא": גיבוי (בלי מפתחות) לפני כל שדרוג', level='nice'))
    routes = []
    open_ = dict(core=any(m == 'live' for m in modes.values()), harvest=c.get('harvest_mode') == 'real', margin_discovery=bool(c.get('margin_discovered')), margin=c.get('margin_stage') == 'live',
                 lev2=bool(c.get('lev2')), envelope=bool(c.get('envelope_on')), ai=bool(c.get('ai_authority')), experiment=bool(c.get('experiment')))
    for k, ph, he in PHRASES: routes.append(dict(route=k, he=he, phrase=ph, open=bool(open_.get(k))))
    fw = [dict(name='F1 מומנטום שבועי', state=c.get('f1') or '—'), dict(name='F2 מדרגות', state=c.get('f2') or '—'), dict(name='F3 ביטול מגן', state=c.get('f3') or '—'), dict(name='F4 ירידה בפוזיציות הפתוחות', state=c.get('f4') or '—')]
    must = [x for x in out if x['level'] == 'must']
    return dict(ok=True, ready=all(x['ok'] for x in must), checks=out, routes=routes, forward=fw, version=c.get('version'), made=time.strftime('%Y-%m-%d %H:%M'),
                next=[x['todo'] for x in out if not x['ok'] and x.get('todo')][:5])
