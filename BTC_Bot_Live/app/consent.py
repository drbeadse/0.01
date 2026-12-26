"""V0.03: approvals without typing (the user's request: no typed phrases; the critical actions by another method, a click; all of them on
one page that turns them on and off).

Two kinds of action:
  ordinary   the page asks in a confirm window and sends CLICK. Turning something off never needs anything.
  critical   (selling everything, real money on, margin with real money, keys in a file, going on after a halt or a second copy,
             deleting an account) two steps on the server: POST /api/consent/ticket gives a preview of exactly what will happen and a
             one-time ticket for that one action; the page shows the preview, its confirm button opens after 3 seconds, and the action
             call carries the ticket. A ticket is good once, for one action, from 2 to 60 seconds after it was made.
The old phrases are still accepted (scripts, the tests, internal calls). The switch consent.click (config.json, default on) off = the
typed phrases exactly as before. Every approval is written to state/consent_log.jsonl (when, what, how)."""
import os, time, json, secrets, threading

CLICK = 'אישור בלחיצה'
CFG = dict(click=True, ticket_s=60, min_wait_s=2.)
LOG_PATH = None                                  # set by the engine: <home>/state/consent_log.jsonl
GROUPS = (('real', 'מסחר בכסף אמיתי'), ('decisions', 'החלטות'), ('margin', "מרג'ין"), ('safety', 'בטיחות'), ('data', 'נתונים'), ('emergency', 'חירום'))
# kind: (Hebrew name, group, critical, the phrase it replaces (None: had none), what it does)
KINDS = {
    'live_on': ('המסחר בכסף אמיתי', 'real', True, 'אני מאשר מסחר בכסף אמיתי', 'הבוט שולח פקודות אמיתיות לבורסה, בתוך התקציבים של כל מסלול'),
    'harvest_real': ('קציר טווח בכסף אמיתי', 'real', False, 'אני מאשר קציר טווח בכסף אמיתי', 'קניות במדרגות ומכירה ביעד, בתקציב שקבעת'),
    'verify_exec': ('אימות ביצוע: post-only ועמלת taker', 'real', True, None, 'שתי פקודות אמיתיות בגודל המינימום (כ-3 עד 10 סנט): בודק שהבורסה דוחה post-only שחוצה את המחיר, ומודד את עמלת ה-taker בפועל'),
    'swing': ('תנודה קצרה בכסף אמיתי', 'real', False, 'אני מאשר תנודה קצרה בכסף אמיתי', 'כניסה ויציאה לפי אות התנודה, בנתח קטן'),
    'lab_rule': ('כללי מעבדה בכסף אמיתי', 'real', False, 'אני מאשר כללי מעבדה בכסף אמיתי', 'כלל שעבר את המעבדה פועל גם בכסף'),
    'experiment': ('ניסוי בכסף קטן', 'real', False, 'אני מאשר ניסוי בכסף קטן', 'רעיון מהמפעל רץ בתקציב קטן עם תקרת הפסד'),
    # V0.11 (stage 0, RISK-1; engine_safety.one_down_only): without it the one decision's real route only lowers the core's exposure below V7
    'one_real': ('ההחלטה האחת: צעד מעל V7 בכסף אמיתי', 'real', False, None, 'ההחלטה האחת רשאית להעלות את יעד הליבה מעל היעד של V7 (בחלק מהצעד ובגבול שקבעת), 24 שעות אחרי האישור, וכל עוד המסלול בכסף אמיתי (האישור לא מעביר אותו לכסף אמיתי)'),
    'envelope': ('מעטפת תקציב', 'decisions', False, 'אני מאשר מעטפת תקציב', 'הלולאה מקבלת תקציב שבתוכו היא מזיזה כסף'),
    'route_accept': ('אישור מסלול לכסף', 'decisions', False, 'אני מאשר מעטפת תקציב', 'מסלול שהלולאה הציעה מקבל כסף'),
    'autonomy': ('אוטונומיה במעטפת', 'decisions', False, 'אני מאשר אוטונומיה במעטפת', 'הסולם מעלה ומוריד מסלולים לבד, בתוך המעטפת (כשהמתג raise_by_owner על on, כל העלאה מחכה קודם לאישור שלך)'),
    'ai_authority': ('סמכות למוח AI', 'decisions', False, 'אני מאשר מוח AI בכסף אמיתי', 'מוח ה-AI מזיז את יעד הליבה, עם כל המנעולים שלו'),
    'margin_discover': ("גילוי פעולות מרג'ין", 'margin', False, "אני מאשר גילוי פעולות מרג'ין", 'בודק אילו פעולות מרג׳ין קיימות בחשבון, בלי לפתוח דבר'),
    'margin_live': ("מרג'ין בכסף אמיתי", 'margin', True, "אני מאשר מסחר במרג'ין בכסף אמיתי", 'שורט במינוף: אפשר להפסיד יותר מהסכום שבחשבון המרג׳ין'),
    'margin_pre': ("אישור מראש למרג'ין", 'margin', True, "אני מאשר מסחר במרג'ין בכסף אמיתי", 'מרג׳ין עובר לכסף אמיתי לבד כשכל הבדיקות עוברות'),
    'margin_test': ("פוזיציית בדיקה במרג'ין", 'margin', True, "אני מאשר מסחר במרג'ין בכסף אמיתי", 'פותח וסוגר מיד את השורט הקטן ביותר'),
    'resume': ('המשך אחרי עצירה', 'safety', True, 'אני בדקתי את היתרה ומאשר להמשיך', 'המסחר נעצר בגלל יתרה שלא תואמת או פקודה לא מוכרת; ממשיך רק אחרי שבדקת'),
    'twin': ('המשך אחרי עותק שני', 'safety', True, 'סגרתי את העותק השני של הבוט', 'עותק אחר של הבוט סחר באותו חשבון; ממשיך רק אחרי שסגרת אותו'),
    'risk_reset': ('איפוס שיא רשות הסיכון', 'safety', False, 'אני מאפס את שיא רשות הסיכון', 'הירידה מהשיא נמדדת מעכשיו'),
    # V0.11 stage 1, batch F4 (FB-16): the account loss stop enforces (it can deny new entries of the real-money sleeves): only by this click
    'loss_stop': ('עצירת הפסד בחשבון: אכיפה', 'safety', False, None, 'כשהשרוולים בכסף אמיתי (תנודה, קציר, מעבדה) והסטיות מ-V7ns יורדים מהשיא שלהם יותר מהגבול: הם לא נכנסים לפוזיציות חדשות, והליבה חוזרת ליעד של V7ns אם היא מעליו. יציאות ממשיכות תמיד. בלי האישור: צל, רישום בלבד'),
    'cancel_foreign': ('ביטול פקודה שהבוט לא שלח', 'safety', False, 'בטל', 'מבטל בבורסה פקודה שנשלחה מהאתר או מתוכנה אחרת'),
    # V0.11 stage 1, batch MB1A (T4): the owner approves the running code and settings after an upgrade, a restore or a change that did not come
    # through the page (enforce.manifest_guard; in shadow nothing waits for it: a record and this row)
    'manifest': ('אישור הקוד וההגדרות שרצים', 'safety', False, None, 'הטביעה של הקוד וההגדרות שרצים עכשיו נרשמת כמאושרת (אחרי שדרוג, שחזור, או שינוי שלא דרך הדף), עם רשומת אישור ביומן. בשלב הזה זה רישום בלבד: שום דבר לא נעצר בלי האישור'),
    # V0.11 stage 1, batch P58: one rule, percentage or the tax profile changed on the rules page (/rules); a change that makes trading more
    # aggressive waits the 24-hour governance, one that lowers risk applies at once
    'gate_states': ('השער, מצבי המסחר והמעקב (V0.11 שלב 2)', 'safety', False, None, 'שורה לקריאה: מצב השער לפני כל פקודה (צל: "היה נדחה" בלבד), כמה פקודות היו נדחות ובאיזה קוד, אילו בדיקות "לא רלוונטיות" כי הספק שלהן עוד לא קיים, מצב המסחר שהיה נקבע (רישום בלבד) עם הסיבה וכמה חידושים נשארו (כשהרישום ממתין לאישור שלך, הכפתור שלו בשורה "אישור רישום מצבי המסחר"), כמה קניות נחות בבורסה לפי התכנון, והתראות "יציאה לא יצאה בזמן". השינוי עצמו בדף הכללים'),
    # V0.11 stage 2, S2A second fix round (M3): the trading states' record has its own ticket; it clears the record and nothing else
    'states_ticket': ('אישור רישום מצבי המסחר', 'safety', False, None, 'מנקה רק את הרישום של מצבי המסחר שממתין לאישור שלך. לא מסיר שום עצירה או חסימה של המסחר, לא מבטל ולא שולח שום פקודה; עצירה אמיתית מסירים בשורה "המשך אחרי עצירה", אחרי בדיקה'),
    # V0.11 stage 2, batch S2D (X1, X3): an answer that really lifts a hold: "the data is right" while enforce.dq is 'on' (new buys go again), or an
    # alarm answered while enforce.slo_freeze is 'on' (requests that raise risk go again). In shadow nothing is held and no approval is asked
    'hold_release': ('שחרור החזקה של ניטור הנתונים או של ההתחייבויות', 'safety', False, None, 'כשניטור הנתונים פועל: קניות חדשות מותרות שוב למרות הממצא. כשהקפאת ההתחייבויות פועלת: אפשר שוב לבקש שינוי שמגדיל סיכון. מכירות ויציאות לא מוחזקות אף פעם'),
    # V0.11 stage 2, batch S2C (M9, T1): an approval of one real-money route with an expiry; a sleeve stopped now; a stopped sleeve started again
    'route_approve': ('אישור או חידוש של מסלול בכסף אמיתי', 'real', False, None, 'המסלול רשאי לסטות מ-V7ns עד המספרים שכתובים ליד הכפתור (סטייה, הזזה ביום; לניסוי: תקציב ותקרת הפסד), עד מועד התפוגה. אישור חדש, או חידוש במספר גדול מזה שבתוקף, נכנס לתוקף אחרי 24 שעות; חידוש במספר שווה או קטן מיד'),
    'sleeve_stop': ('עצירת מסלול', 'safety', False, None, 'הפקודות של המסלול מבוטלות, ומה שהוא מחזיק והכסף הפנוי שלו עוברים לליבה מיד (בלי מכירה בשוק). כשהיעד של V7 מעל 0 הליבה קונה בכסף הזה ביטקוין; הסכומים כתובים ליד הכפתור'),
    'sleeve_restart': ('הפעלה מחדש של מסלול שנעצר', 'real', True, None, 'המסלול חוזר להיכנס לפוזיציות; תקציב ההפסד שלו נספר מהתחלה. נכנס לתוקף אחרי 24 שעות'),
    # V0.11 stage 2, batch S2E: the modules between real money and shadow, the harvest's money that is kept out of the core, the one list of proposals
    'module_shadow': ('העברת מסלול מכסף אמיתי לצל', 'safety', False, None, 'מיד: אין קניות חדשות של המסלול בכסף אמיתי, הפקודות שלו שמחכות לקנייה מבוטלות, ומה שהוא מחזיק יוצא ביציאות שלו. הליבה מוכרת את מה שהיא מחזיקה. הכסף של הקציר נשמר בצד. המסלול ממשיך על הנייר'),
    'module_real': ('החזרת מסלול מצל לכסף אמיתי', 'real', False, None, 'המסלול חוזר לקנות בכסף אמיתי לפי הכלל שלו. מגדיל סיכון: נכנס לתוקף אחרי 24 שעות, וניתן לביטול'),
    'hv_release': ('שחרור הכסף של הקציר לליבה', 'real', False, None, 'הכסף ששמור בצד אחרי שהקציר יצא מכסף אמיתי עובר לליבה, והיא סוחרת בו לפי היעד של V7. מגדיל את הסיכון של הליבה: נכנס לתוקף אחרי 24 שעות, וניתן לביטול'),
    'proposal_answer': ('תשובה להצעה', 'decisions', False, None, 'הורדה של מסלול לצל חלה מיד. קידום לכסף אמיתי ממתין 24 שעות וניתן לביטול. דחייה מסירה את ההצעה עד שהראיות משתנות. זמן ההמתנה של לימיט: קצר יותר חל מיד, ארוך יותר אחרי 24 שעות, ודחייה מסתירה את ההצעה ל-28 ימים'),
    'harm_answer': ('תשובה להצעת שומר הנזק', 'safety', False, None, 'הורדה של סטייה מ-V7ns שנמדדה כמזיקה, או דחייה של ההצעה. הורדה של שרוול עוצרת אותו: מה שהוא מחזיק והכסף הפנוי שלו עוברים לליבה מיד, והיא סוחרת בהם לפי היעד של V7 (הסכומים כתובים בהצעה)'),
    'rules_edit': ('שינוי בדף הכללים', 'decisions', False, None, 'ערך אחד של כלל, אחוז או פרופיל המס משתנה, אחרי בדיקה מול הגבולות שלו. שינוי שהופך את המסחר לאגרסיבי יותר (אחוז נמוך יותר, מסלול שנדלק, גבול שעולה) ממתין 24 שעות וניתן לביטול; הקטנת סיכון חלה מיד'),
    'migrate': ('העברת היסטוריה מתיקייה קודמת', 'data', False, 'העבר', 'מעתיק את המצב של תיקייה קודמת לכאן (הישן נשמר בצד)'),
    'continue': ('המשך מתיקייה קודמת', 'data', False, None, 'עוצר את הבוט הישן ומעביר לכאן את המצב, הנתונים, המפתחות וההגדרות'),
    'move_back': ('החזרה לתיקייה הקודמת', 'data', False, None, 'מחזיר את המצב לתיקייה שממנה הגיע'),
    'quarantine_keys': ('העברת המפתחות של התקנה אחרת להסגר', 'data', False, None, 'מעביר את קבצי המפתחות של התקנה אחרת במחשב לתיקיית הסגר שלה, כדי שלא תסחר על אותו חשבון אם תופעל שוב (אפשר להחזיר)'),
    'stop_other': ('עצירת התקנה אחרת שרצה', 'safety', False, None, 'מבקש מהבוט שבתיקייה האחרת לעצור (הוא שומר קודם)'),
    'perf_restart': ('נקודת התחלה חדשה לביצועים', 'real', False, None, 'הרווח, התשואה המשוקללת והשיא נמדדים מעכשיו; ההפקדות והמשיכות הקודמות נשמרות בצד. שום פקודה לא נשלחת'),
    'backup_keys': ('גיבוי והורדה עם מפתחות', 'data', True, 'מפתחות', 'הקובץ יכלול את מפתחות הבורסה: מי שמחזיק בו יכול לסחור בחשבון'),
    'account_remove': ('מחיקת חשבון', 'data', True, 'מחק', 'החשבון מוסר מהבוט (המפתחות שלו נמחקים מהתיקייה)'),
    'liquidate': ('מכירת חירום של כל הביטקוין', 'emergency', True, 'מכור הכול', 'כל הביטקוין בחשבון נמכר במחיר השוק, והמסחר נעצר'),
    'harvest_sell_all': ('מכירת כל מנות הקציר', 'emergency', True, 'מכור', 'כל המנות הפתוחות של הקציר נמכרות במחיר השוק'),
}
_T = {}; _L = threading.Lock()


def critical(kind): return bool((KINDS.get(kind) or (None, None, False))[2])


def ticket(kind, preview=None):
    """step 1 of a critical action: a one-time ticket and the preview the page shows"""
    if kind not in KINDS: return dict(ok=False, error='פעולה לא מוכרת')
    now = time.time(); tok = 'tk_' + secrets.token_hex(12)
    with _L:
        for k in [k for k, v in _T.items() if v[2] < now]: _T.pop(k, None)
        _T[tok] = (kind, now, now + float(CFG['ticket_s']))
    K = KINDS[kind]
    return dict(ok=True, ticket=tok, kind=kind, he=K[0], what=K[4], preview=preview, wait_s=3, expires_s=int(CFG['ticket_s']))


def redeem(kind, tok, now=None):
    """a ticket of this action, between min_wait_s and ticket_s after it was made, used once (a ticket of another action stays unused)"""
    now = time.time() if now is None else now
    with _L:
        v = _T.get(tok)
        if not v or v[0] != kind: return False
        _T.pop(tok, None)
    return v[1] + float(CFG['min_wait_s']) <= now <= v[2]


def _log(kind, how):
    if not LOG_PATH: return
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, 'a', encoding='utf-8') as f: f.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), kind=kind, he=KINDS.get(kind, ('?',))[0], how=how), ensure_ascii=False) + '\n')
    except Exception: pass


def ok(kind, given):
    """is this action approved? (the old phrase, a click for an ordinary action, a valid ticket for a critical one)"""
    K = KINDS.get(kind); phrase = K[3] if K else None
    g = given.strip() if isinstance(given, str) else given
    if phrase and g == phrase: _log(kind, 'phrase'); return True
    if not CFG.get('click', True) or not K: return False
    if K[2]:
        r = isinstance(g, str) and g.startswith('tk_') and redeem(kind, g)
        if r: _log(kind, 'ticket')
        return bool(r)
    r = g == CLICK or g is True
    if r: _log(kind, 'click')
    return r


def err(kind):
    K = KINDS.get(kind)
    if not CFG.get('click', True) and K and K[3]: return f'הקלד בדיוק: {K[3]}'
    old = f' (או המשפט הישן: {K[3]})' if K and K[3] else ''
    if K and K[2]: return f'{K[0]}: צריך אישור בחלון האישור (תקף לפעם אחת, לדקה). לחץ שוב על הכפתור, כאן או בדף "בקרה"{old}.'
    return f'{(K or ("הפעולה",))[0]}: צריך אישור בלחיצה{old}'


def log_tail(n=50):
    try: L = open(LOG_PATH, encoding='utf-8').read().splitlines()[-n:]
    except Exception: return []
    out = []
    for l in reversed(L):
        try: out.append(json.loads(l))
        except Exception: pass
    return out


def kinds_view():
    return dict(click=CFG.get('click', True), groups=[dict(key=g, he=h) for g, h in GROUPS],
                kinds={k: dict(he=v[0], group=v[1], critical=v[2], what=v[4]) for k, v in KINDS.items()}, click_value=CLICK)
