#!/usr/bin/env python3
"""Self-check of the running bot. Every check says what passed or failed and how to fix it."""
import hashlib, importlib, os, platform, shutil, sys, time


def run(home, snap, started, sha_ok=None, extra=()):
    out = []
    def add(name, ok, detail, fix=''):
        out.append(dict(name=name, ok=ok, detail=detail, fix='' if ok else fix))
    v = sys.version_info; add('Python', v >= (3, 10), f'{platform.python_version()} · {platform.system()} {platform.release()}', 'צריך Python 3.10 ומעלה. הפעל מחדש את START_WINDOWS.cmd.')
    pk = []
    for m in ('numpy', 'pandas', 'sklearn', 'numba', 'websockets'):
        try: pk.append(f'{m} {importlib.import_module(m).__version__}')
        except Exception: pk.append(f'{m} חסר')
    add('רכיבים', not any('חסר' in x for x in pk), ', '.join(pk), 'מחק את התיקייה runtime והפעל מחדש כדי להתקין שוב.')
    try:
        bad = []
        for l in open(f'{home}/frozen/SHA256', encoding='utf-8').read().split('\n'):
            if not l.strip(): continue
            h, f = l.split(None, 1); p = f'{home}/{f.strip()}'
            if not os.path.exists(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != h: bad.append(os.path.basename(f))
        add('קוד קפוא', not bad, 'כל הקבצים תואמים לחתימה' if not bad else 'לא תואמים: ' + ', '.join(bad), 'חלץ שוב את ה-ZIP ואשר החלפת קבצים.')
    except Exception as e:
        add('קוד קפוא', False, f'{type(e).__name__}', 'חלץ שוב את ה-ZIP.')
    h = f'{home}/data/historical'; fs = [x for x in os.listdir(h)] if os.path.isdir(h) else []
    add('היסטוריית מחירים', any(x.endswith('.gz') for x in fs), f'{len(fs)} קבצים', 'בדוק חיבור לאינטרנט. הקובץ יורד בהפעלה הראשונה.')
    du = snap.get('data_until'); age = None
    try:
        import pandas as pd; age = (pd.Timestamp.now(tz='UTC') - pd.Timestamp(du, tz='UTC')).total_seconds() / 60
    except Exception: pass
    add('נר אחרון', age is not None and age <= 15, '—' if age is None else f'{du} UTC, לפני {age:.0f} דקות', 'החיבור לבורסה או ההשלמה דרך REST לא עובדים. בדוק אינטרנט וחומת אש.')
    lt = snap.get('last_trade_time'); ta = None if not lt else time.time() - lt
    add('עסקאות חיות', ta is not None and ta <= 120, '—' if ta is None else f'לפני {ta:.0f} שניות · {snap.get("ws")}', 'ה-WebSocket של Bitstamp לא מחובר. אם הרשת חוסמת, נסה רשת אחרת.')
    off = snap.get('clock_offset_s')
    if off is not None:
        # 9.9.3 (audit D6): measured against the server's HTTP Date (offset = server - this computer: positive = this clock is behind)
        add('שעון המחשב', abs(off) <= 10, f'סטייה {off:+.0f} שניות מול השרת' + ('' if abs(off) <= 10 else (' (השעון מאחר)' if off > 0 else ' (השעון מקדים)')), 'סנכרן את שעון Windows: הגדרות ← זמן ושפה ← סנכרן עכשיו.')
    else:
        # a trade stamped in the future (ta < 0) means this computer's clock is BEHIND (9.9.1/9.9.2 said 'ahead')
        add('שעון המחשב', ta is None or ta > -10, 'תקין' if ta is None or ta > -10 else f'השעון מאחר ב-{-ta:.0f} שניות', 'סנכרן את שעון Windows: הגדרות ← זמן ושפה ← סנכרן עכשיו.')
    src = (snap.get('collect') or {}).get('sources') or []; bad = [x['name'] for x in src if x.get('state') == 'כשל']; okn = sum(1 for x in src if x.get('state') == 'תקין')
    add('מקורות נתונים', bool(src) and not bad, f'{okn} תקינים מתוך {len(src)}' + (f' · נכשלו: {", ".join(bad)}' if bad else ''), 'מקור שנכשל עשוי להיות חסום במדינה או ברשת. הבוט ממשיך בלעדיו.')
    lab = snap.get('lab') or {}; dd = lab.get('data') or {}
    up = time.time() - started; vm = next((x for x in src if x.get('name') == 'vision_metrics'), None)
    okd = ('binance_metrics' in dd and dd['binance_metrics']['days'] >= 300) or bool(vm and vm.get('state') == 'תקין' and (vm.get('rows') or 0) >= 300)   # 7.0: the collector's own count, not only the weekly lab
    add('היסטוריית נגזרים', True if okd else (None if up < 3 * 3600 else False), ', '.join(f'{k} {v["days"]} ימים' for k, v in dd.items()) or 'עדיין אין', 'ההורדה רצה ברקע ויכולה לקחת עד שעה. אם נשאר 0 אחרי יום, data.binance.vision חסום ברשת שלך.')
    try:
        t = shutil.disk_usage(home).free / 1e9; add('מקום פנוי', t >= 2, f'{t:.1f} GB', 'פנה לפחות 2GB בכונן.')
    except Exception: pass
    try:
        p = f'{home}/state/.w'; open(p, 'w', encoding='utf-8').write('x'); os.remove(p); add('כתיבה לתיקייה', True, 'תקין')
    except Exception as e:
        add('כתיבה לתיקייה', False, type(e).__name__, 'העבר את התיקייה למקום שאינו מוגן, למשל C:\\BTC_Bot_Live.')
    add('טלגרם', None, 'מוגדר' if snap.get('telegram') else 'לא מוגדר (רשות)')
    rec = snap.get('learning_rec')
    if rec:          # V0.11 stage 1 (FB-7): the same record as the system block (engine.learning_record); stage 0 judged by the market state alone
        add('שכבה לומדת', rec.get('ok') if rec.get('ok') is not None else (None if up < 2 * 3600 else False), rec.get('text') or '—', 'רצה פעם ביום אחרי סגירת נר יומי. אם לא רצה יותר מיומיים, ראה "מה נכשל" בדף הלמידה ואת יומן המנוע.')
    else: lr = snap.get('learning_status'); add('שכבה לומדת', False if (lr or '').startswith('נכשלה') else (True if snap.get('market') is not None else (None if up < 2 * 3600 else False)), lr or ('רצה' if snap.get('market') else 'עדיין לא רצה, רצה בפעם הראשונה בשעות הקרובות'), 'רצה פעם ביום אחרי סגירת נר יומי. אם לא רצה אחרי יום, שלח את קובץ האבחון.')
    pn = snap.get('port_notes') or []
    if snap.get('port'):
        add('כתובת הדף', True if not pn else None, f"http://127.0.0.1:{snap['port']}" + ('' if not pn else ' · ' + '; '.join(f"פורט {n['port']} תפוס: {n.get('owner') or n['by']}" for n in pn)),
            'תוכנה אחרת תופסת את הפורט הרגיל, אז הבוט עבר לפורט פנוי. הקובץ OPEN_BOT.url בתיקיית הבוט פותח את הכתובת הנכונה. CHECK_PORT.cmd מראה איזו תוכנה תופסת את הפורט.' if pn else None)
    u = (snap.get('uptime') or {}).get('7')
    if u and u.get('pct') is not None:
        add('רציפות (7 ימים)', u['pct'] >= 95 if up > 6 * 3600 else None, f"{u['pct']}% מהדקות · {u.get('gaps') or 0} הפסקות של 10 דקות ומעלה · הארוכה {u.get('longest_min') or 0} דקות",
            'המחשב נכבה, נרדם או שהחלון נסגר. הפעל את INSTALL_AUTOSTART.cmd פעם אחת, וב-Windows: הגדרות ← מערכת ← צריכת חשמל ← שינה: אף פעם (כשמחובר לחשמל).')
    ka = snap.get('keep_awake'); add('מניעת שינה', None if ka is None else (True if ka else None), 'פעיל: Windows לא יירדם בזמן שהבוט רץ' if ka else 'לא פעיל במערכת הזאת (רק ב-Windows)')
    rc = snap.get('reconcile') or {}
    if rc: add('התאמה לקובץ הרשמי', True if rc.get('status') == 'תואם' else (False if rc.get('status') == 'לא תואם' else None), f"{rc.get('status')} · עד {rc.get('compared_until') or '—'} · {rc.get('actions', '—')} פעולות", 'הנתונים החיים שונים מהקובץ הרשמי, לרוב בגלל פער ב-WebSocket. הבוט ממשיך. אם חוזר כמה ימים, שלח קובץ אבחון.')
    for r in extra: add(*r)              # V0.11 S2D (X7): the security rows (security.rows)
    add('זמן ריצה', True, f'{up / 3600:.1f} שעות')
    return dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), ok=sum(1 for x in out if x['ok'] is True), fail=sum(1 for x in out if x['ok'] is False), checks=out)
