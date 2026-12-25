"""8.3: the AI as the main brain. An AI model (Claude, through Anthropic's API, with the user's own key) reads everything the bot knows (the
price on every horizon, the measured levels, the forecasts and how honest they were, every pre-registered test, every family of the
closed loop, the account, the harvest, and its own record) and decides the account's main allocation: the BTC share (0 to 1, spot, no
leverage), a margin short share (0 to 0.5, on paper until margin is verified), the harvest on or off, when to decide again, and what it
expects to happen (direction, probability, horizon). It also writes new rules as data, which the bot tests by itself (ruletest.py).

Stages, so that money follows evidence:
  shadow  every decision runs on a paper account at live prices with the account's costs; each expectation is graded when its time comes
          (hit rate and Brier score against the base rate); the AI reads its own graded record at every decision.
  real    the AI's BTC share becomes the core's target in the real account. Only when the closed loop has called the AI family a candidate
          (at least 56 days of shadow, not worse than the core, drawdown not worse by more than 2 points) AND the user typed
          "אני מאשר מוח AI בכסף אמיתי". Every lock of the account (caps, halts, the price check, the minimum order) still applies,
          and the user can take the authority back with one click.
A model that has read about bitcoin's past cannot be tested fairly on that past, so the forward record is the only test it gets."""
import json, os, re, time, threading, math, ipaddress
import urllib.request, urllib.parse
from authority import lead_end


def _consent(kind, given):
    """V0.03: approvals without typing (consent.py): a click, or a one-time ticket for a critical action; the old phrase still works"""
    try:
        import consent as CNSN; return CNSN.ok(kind, given)
    except Exception: return False


def _consent_err(kind):
    try:
        import consent as CNSN; return CNSN.err(kind)
    except Exception: return 'צריך אישור'

CONFIRM_AI = 'אני מאשר מוח AI בכסף אמיתי'
API = 'https://api.anthropic.com/v1/messages'
AUTH_SAFE = dict(claude_only=True, stale=True, grace_h=6, max_age_h=72, paper_conds=True, max_step=.25,      # 9.9.2: see real_target
                 gap_ref=True, ref_min24=True, derisk_free=True)                                                    # 9.9.3 (audit Z1/Z2): see real_target
DEF = dict(on=False, every_h=24, max_calls_day=3, model='claude-sonnet-5-5', price_in_per_m=None, price_out_per_m=None, mode='auto', fallback=True, committee=False,
           tools=True, max_tool_rounds=4, local_url='', local_model='')
MODES = {'auto': 'Claude; כשהוא לא זמין: מודל שפה מקומי (אם הוגדר), ואחריו המוח המקומי', 'claude': 'Claude בלבד', 'llm': 'מודל שפה מקומי במחשב שלך, ואחריו המוח המקומי',
         'local': 'מוח מקומי בלבד (בלי חיבור ובלי מודל שפה)'}
# 9.2: "ask the bot". Tools the model may call before it decides; the bot runs each one on its own data and returns numbers. A tool only
# reads and computes: none of them can send an order, change a setting or see a key.
TOOLS = [
    dict(name='rule_test', description='בודק כלל (נתונים בלבד, באותו מבנה של rules) מול ליבת V7 מ-2022 ומחזיר שווי סופי, t, ירידה מרבית ופסק דין. השתמש בו לפני שאתה מציע כלל.',
         input_schema=dict(type='object', properties=dict(rule=dict(type='object', description='{"name": "...", "when": [{"f": "...", "op": "<", "v": 0}], "then": {"exposure": 0.5}}')), required=['rule'])),
    dict(name='level_chance', description='הסיכוי שהמחיר ייגע במחיר נתון בתוך 1, 7 ו-30 ימים, לפי מפת העתיד (כיול שנמדד: R24b). לא אומר כיוון, רק סיכוי להגיע.',
         input_schema=dict(type='object', properties=dict(price=dict(type='number')), required=['price'])),
    dict(name='plan_outcomes', description='מה קרה בעבר (מ-2022) לפקודת לימיט כזו: קנייה off_pct מתחת למחיר, יעד tp_pct, עצירה sl_pct. מחזיר שיעורי מילוי, יעד ועצירה, ממוצע נטו ו-t, בכל השעות ובתא השוק של עכשיו.',
         input_schema=dict(type='object', properties=dict(off_pct=dict(type='number'), tp_pct=dict(type='number'), sl_pct=dict(type='number')), required=['off_pct', 'tp_pct', 'sl_pct'])),
    dict(name='research', description='חיפוש במרשם המחקרים של הבוט (כל מבחן שנרשם מראש: שאלה, שער, מספרים, פסק דין). query: מילים בעברית או מספר מבחן כמו R6b.',
         input_schema=dict(type='object', properties=dict(query=dict(type='string')), required=['query'])),
    dict(name='events', description='לוח האירועים: מה פעיל עכשיו, מה צפוי ב-14 הימים הבאים, ובכמה כל סוג אירוע הגדיל את התנועה השעתית (R23).', input_schema=dict(type='object', properties={})),
    dict(name='family_record', description='הרשומה החיה של משפחה במעגל הסגור (7, 28 ו-90 ימים, פסק דין). key: למשל v6c, hv_shadow, v7m_half, ai, ai_local, planner, alloc.',
         input_schema=dict(type='object', properties=dict(key=dict(type='string')), required=['key'])),
    dict(name='errors', description='מנוע הטעויות: איפה ולמה הבוט טעה. תחזיות (כיול, נטייה, מצבים שבהם הטעות גדולה במובהק), מנות שנסגרו והסיבה לכל הפסד, הנחות הביצוע (עמלה, מילוי, סדר בתוך הדקה), למה כל מבחן נכשל, ותחזית היום אחרי התיקון שעבר מבחן (R41).',
         input_schema=dict(type='object', properties=dict(part=dict(type='string', description='אופציונלי: forecasts, where, trades, execution, research, shrink, ideas')))),
    dict(name='timeframes', description='כל טווחי הזמן, מדקה עד שנה (ושניות מההקלטות): לכל טווח, לפי הנר שנסגר ובחלון נע עד עכשיו, הגבוה, הנמוך, המקום של המחיר ביניהם, התשואה ומצב המומנטום, ומה המחקר מצא בעלויות האמיתיות (R38, R39). גם הזיגזג החי ב-9 ספים.',
         input_schema=dict(type='object', properties={})),
    dict(name='portfolio', description='מנהל התיק (9.4, בצל): התשובות היומיות ל-7 השאלות (לאן, כמה בטוח, כמה גדול, איפה נכנסים, מה יראה שטעיתי, כמה זה עולה, ומה אם טעיתי), כל שרוול עם המבחן שלו, האם הנתיב שלו פתוח והמשקל שמותר לו, ובדיקות הסיכון. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='steps', description='מדרגות בתוך המגמה בכל טווח מדקה עד שנה: המדרגות עכשיו (עולות, יורדות, מעורב) וכמה, הרגל הנוכחית וגודלה, התיקון הרגיל, והאם אחרי תיקון המחיר חוזר לשיא יותר ממקרי (R50 על ההיסטוריה, F2 קדימה). המחקר: R48, R49 ו-R50 נכשלו. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='factory', description='מפעל היתרונות (9.9): הרעיונות, התור לפי ערך, מה נבדק אוטומטית ומה עבר, מצב החיים של כל רעיון והניסויים. קורא בלבד; רעיון חדש נכתב כנתונים: {"template": ..., "params": {...}} בהערה.',
         input_schema=dict(type='object', properties={})),
    dict(name='horizons', description='כל האופקים מדקה עד חודש (9.9.1): פס 10-90 של כל מודל (R62 שלא עבר, R53 שעבר, מפת העתיד), הכיסוי החי של כל אחד, המשקל לפי הציון החי, וטבלת "מה יגיע קודם". קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='pathwin', description='חלון מסלול בכל אורך ומכל נקודת התחלה (9.9.1): גבוה, נמוך, טווח, מקום, מרחק מהשיא, הירידה והעלייה הגדולות בתוכו. len למשל 37m או 9d; start תאריך ושעה UTC (לא חובה). קורא בלבד.',
         input_schema=dict(type='object', properties={'len': {'type': 'string'}, 'start': {'type': 'string'}})),
    dict(name='tfsim', description='טבלת כל הטווחים היומית (9.9.1): 9 טווחים, נר וחלון נע, 7 שיטות, 365 ימים בעלויות האמיתיות, עם בדיקת "דקות מחוץ לרשת". קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='liqmap', description='מפת החיסולים המשוערת (9.9.1): כמה ביטקוין עלול להיות מחוסל בכל רמת מחיר, ממודל על הפוזיציות הפתוחות. הערכה, לא נתון. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='books', description='שני ספרים (9.9.1): החשבון האמיתי ו-V7 בנייר בדולרים, בביטקוין ומול קו הסל. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='family_split', description='פירוק הפער של כל משפחה במעגל מול V7 לכיוון, עלות ותזמון (9.9.1). קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='playbook', description='ספר ההתנהגות לפי מצב (9.9): הסיכוי לכל אחד משישה מצבי שוק עכשיו, מה כל משפחה הרוויחה בכל מצב מ-2016, ומה הבוט עשה בכל מצב. R55: לבחור לפי זה הפסיד. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='targets', description='תוכנית היעדים (9.9): E1 עד E3, T1 עד T3 וביטול להיום עם סיכוי לכל רמה, הכיול שלהן, והתוכנית המקוננת שנה-חודש-שבוע-יום-שעה. R51: בצל בלבד. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='ranges', description='הטווח לשעה ול-4 שעות (R53, מכויל): פסים 10-90 ו-25-75 עכשיו, והכיסוי החי. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='stress', description='מבחני לחץ (R54) וחלונות לחץ על החשבון עכשיו, ותקציב הירידה. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='learning', description='לולאת הלמידה (9.9): תחקירים, דוח שבועי, הטעויות שלך (המוח), שרשרת הסיבה של כל מילוי, סורק התנודות בכל הטווחים, וזיהוי שחיקה. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='execution', description='ביצוע ועלות (9.9): העמלה האמיתית, מה כל 0.1% פחות פותח, העומק בספר, וביטול המגן (F3). קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='ready', description='מוכנות ההתקנה (9.9): מה מוכן, מה מחכה, ואיזה משפט פותח כל נתיב. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='experience', description='מאגר הניסיון של הבוט: כמה שורות מכל סוג, ועד 10 האחרונות מסוג אחד (forecast, plan_outcome, real_order, ai_decision, local_decision, lesson_retired).',
         input_schema=dict(type='object', properties=dict(kind=dict(type='string')))),
    # 9.9.24: the full history, the measured percents, the gap audit, the error loop and the inside of a candle. Read only.
    dict(name='history_full', description='המאגר המלא (9.9.24): כמה נרות דקה נשמרו, עד מתי, כמה נרות יש בכל אחד מ-28 הטווחים, ותוצאת הבדיקה האחרונה של המאגר. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='measured', description='האחוז הנמדד (9.9.24), בסדר מחייב: 1. ברוטו (מה שהשוק עשה), 2. נטו אחרי עמלה והחלקה לפי גודל הפקודה, 3. בר-מימוש (מה שזוג פקודות מכני בלי ידיעת העתיד היה לוקח). בלי tf: כל 28 הטווחים. עם tf (למשל h4, d1, w1) ו-usd: ההצעות של הטווח לגודל הזה. "אין אחוז בר-מימוש" היא תשובה חוקית. קורא בלבד.',
         input_schema=dict(type='object', properties=dict(tf=dict(type='string'), usd=dict(type='number')))),
    dict(name='gap', description='פער הזדמנות מול ביצוע (9.9.24): כל עלייה מעל עלות סבב בתקופה והיכן אבדה (אין אות, נחסמה בשער, הוקטנה, לא התמלאה, יציאה מוקדמת או מאוחרת, נתפסה), ופנקס השערים: לכל שער כמה החמיץ וכמה חסך. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='lessons', description='מעגל הטעויות (9.9.24): הלקחים, המצב של כל אחד (הוצע, בצל, מוכן, בתוקף), הראיות, מה בתוקף עכשיו בתוכנית של החשבון, וכמה פעמים חזרה טעות שכבר יש לה לקח. קידום לקח הוא רק בלחיצה של המשתמש. קורא בלבד.',
         input_schema=dict(type='object', properties={})),
    dict(name='candle_inside', description='מה נר עשה בפנים (9.9.24), מנרות הדקה: איזה קצה נקבע ראשון (שיא או שפל), הרגליים האמיתיות, ופירוק אב -> בן -> נכד. tf: אחד מ-28 הטווחים (m5, h1, h3, d1, w1, mo1, y1...), t: רגע (תאריך ושעה UTC; ברירת מחדל הנר האחרון שנסגר), depth 1-4, mode: tree או compare (אותו רגע בכל 28 הטווחים). קורא בלבד.',
         input_schema=dict(type='object', properties=dict(tf=dict(type='string'), t=dict(type='string'), depth=dict(type='number'), mode=dict(type='string')))),
]
EXPERTS = {'trend': 'אתה מומחה מגמה. ', 'meanrev': 'אתה מומחה חזרה לממוצע. ', 'vol': 'אתה מומחה תנודתיות וטווחים. ', 'risk': 'אתה מומחה סיכון ושמירת הון. '}
EXPERT_TAIL = 'קיבלת את מצב החשבון והשוק כ-JSON. כתוב חוות דעת קצרה בעברית (עד 80 מילים) מנקודת המבט שלך בלבד: מה אתה רואה, כמה ביטקוין היית מחזיק (0 עד 1), ומה עלול להפריך אותך. בלי להמציא מספרים.'
SPOT = .003; MOPEN = .0015; MCLOSE = .0015; ROLL_DAY = .0012
SYSTEM = ('אתה המוח הראשי של חשבון ביטקוין קטן ב-CEX.IO. אתה מקבל את כל מה שהבוט יודע, כולל את התוצאות של ההחלטות הקודמות שלך. '
          'עובדות שאסור לשכוח: המבחנים של הבוט הראו שהכיוון כמעט לא ניתן לניבוי (50% עד 54%), שהטווחים כן ניתנים למדידה, שעמלה היא 0.25% לכל צד, '
          'ושכל הגנה מירידה שנבדקה עלתה יותר ממה שחסכה. אל תמציא מספרים ואל תבטיח רווח. כשאין לך יתרון, אמור זאת ובחר במה שעובד (ליבת V7). '
          'החלט: exposure = חלק הביטקוין בחשבון (0 עד 1), short = שורט במרג\'ין (0 עד 0.5, על נייר), harvest = "on" או "off", '
          'next_h = בעוד כמה שעות להחליט שוב (1 עד 168), expect = {"dir": "up"|"down"|"flat", "p": הסתברות, "h": שעות, "move_pct": גודל}. '
          'כלל חדש לבדיקה הוא נתונים בלבד: {"name": "...", "when": [{"f": תכונה, "op": "<"|">", "v": מספר}], "then": {"exposure": 0..1} או {"scale": 0..1}}, '
          'התכונות: r1, r7, r30, r90, vol30, ma50, ma200, pos90, dd, tgt. הבוט בודק כל כלל בעצמו מ-2022. '
          '9.0: קיבלת גם את מנוע הניבוי (engine9): סיכויים למסלול ולכיוון עם הציון שלהם בזמן אמת ובמחקר, רווח צפוי של שש תוכניות לימיט, לקחים פעילים וחרטה. '
          'התייחס לסיכוי רק לפי הציון שלו: מנוע בלי יכולת מוכחת הוא רעש. קיבלת גם את הזיכרון שלך (my_lessons) ואת העקביות שלך (my_consistency): '
          'אל תהפוך החלטה בלי סיבה חדשה שאתה כותב. כתוב views: ארבע שורות קצרות, אחת לכל מומחה (trend, meanrev, vol, risk), ואז החלט. '
          'plans: עד 3 פקודות לימיט לבדיקה על נייר, כל אחת {"off_pct": מרחק קנייה מתחת למחיר, "tp_pct": יעד מעל הכניסה, "sl_pct": עצירה מתחת לכניסה}; הבוט מריץ ומציין אותן. '
          'lessons: עד 3 לקחים קצרים שלמדת מהתוצאות שלך, שיישמרו בזיכרון שלך. '
          '9.1: conditionals: עד 3 תוכניות מותנות {"side": "above"|"below", "level": מחיר, "exposure": 0..1, "valid_h": שעות}; הבוט יבצע אותן על נייר כשהמחיר יגיע, וימדוד אם דבקת בהן. '
          'קיבלת my_calibration (מה קרה כשאמרת כל סיכוי), rulebook (כללים שאומצו; החלטה שסותרת כלל פעיל תסומן) ו-user_notes (הערות ואירועים שהמשתמש כתב). תקן את הסיכויים שלך לפי הכיול. '
          '9.2: יש לך כלים (rule_test, level_chance, plan_outcomes, research, events, family_record, experience): הבוט מריץ אותם על הנתונים שלו ומחזיר מספרים. '
          'השתמש בהם כדי לבדוק רעיון לפני שאתה כותב אותו, לא כדי לאשר מה שכבר החלטת. קיבלת גם events (מה פעיל עכשיו ומה צפוי; מכפיל = כמה המחיר זז, לא לאן), '
          'registry (פסקי הדין של כל המבחנים) ו-future (טווחי המחיר והחשבון ל-1, 7 ו-30 ימים ממפת העתיד, שהכיול שלה נמדד). '
          'שורט: חצי מהגודל של V7 עבר את המבחן (R6b); גודל מלא לא עבר. '
          '9.9.4: קיבלת horizons: לכל טווח מדקה עד שנתיים, מה קרה בו (past_pct, pos), פס 80% לסוף הטווח (band80), רמות שהמחיר נוגע בהן '
          'בסיכוי 50% (touch50), הסיכוי לתנועה גדולה מעלות סבב (p_beyond_cost), מי פועל בטווח הזה (who) והבדיקה מ-2022 (check). אלה טווחים, '
          'לא כיוון: השתמש בהם לרמות של plans ו-conditionals ולגודל הציפייה, לא כסיבה לשנות את החשיפה. 9.9.5: dvol_bands: פס 80% ל-7 ול-30 יום לפי התנודתיות המשתמעת (DVOL), השיטה שעברה את המבחן C11 ל-7 ימים (ל-30 יום ראיה חלשה); עדיף על הפס של horizons באותם טווחים. ranking: הציון של כל חלק בבוט לפי ראיות. '
          'החזר JSON בלבד: {"views": {..}, "exposure": .., "short": .., "harvest": "..", "next_h": .., "expect": {..}, "why": "בעברית, קצר", "plans": [..], "conditionals": [..], "lessons": [..], "rules": [..]}')


def clamp(v, lo, hi, d):
    try: x = float(v)
    except Exception: return d
    return d if not math.isfinite(x) else min(hi, max(lo, x))


def parse(text):
    """The model's answer -> a decision the bot can use, or None. Every number is clamped to what the account allows."""
    m = re.search(r'\{.*\}', text or '', re.S)
    if not m: return None
    try: j = json.loads(m.group(0))
    except Exception: return None
    if not isinstance(j, dict) or 'exposure' not in j: return None
    e = j.get('expect') if isinstance(j.get('expect'), dict) else {}
    dir_ = e.get('dir') if e.get('dir') in ('up', 'down', 'flat') else None
    ex = clamp(j.get('exposure'), 0, 1, None)
    if ex is None: return None
    return dict(exposure=round(ex, 4), short=round(clamp(j.get('short'), 0, .5, 0.), 4),
                harvest='on' if str(j.get('harvest')).lower() == 'on' else 'off', next_h=int(clamp(j.get('next_h'), 1, 168, 24)),
                expect=dict(dir=dir_, p=clamp(e.get('p'), 0, 1, .5), h=int(clamp(e.get('h'), 1, 720, 24)), move_pct=clamp(e.get('move_pct'), 0, 100, 0.)) if dir_ else None,
                why=str(j.get('why') or '')[:1500], rules=[r for r in (j.get('rules') or []) if isinstance(r, dict)][:5],
                views={k: str(v)[:300] for k, v in (j.get('views') or {}).items() if k in ('trend', 'meanrev', 'vol', 'risk')} if isinstance(j.get('views'), dict) else {},
                plans=[dict(off=clamp(p.get('off_pct'), .1, 5, 1.) / 100, tp=clamp(p.get('tp_pct'), .2, 10, 2.) / 100, sl=clamp(p.get('sl_pct'), .2, 10, 2.) / 100)
                       for p in (j.get('plans') or []) if isinstance(p, dict)][:3],
                lessons=[str(x)[:300] for x in (j.get('lessons') or []) if isinstance(x, (str, int, float))][:3],
                conds=[dict(side=c.get('side'), level=clamp(c.get('level'), 1, 1e8, 0.), exposure=round(clamp(c.get('exposure'), 0, 1, 0.), 4), valid_h=int(clamp(c.get('valid_h'), 1, 168, 24)))
                       for c in (j.get('conditionals') or []) if isinstance(c, dict) and c.get('side') in ('above', 'below') and clamp(c.get('level'), 1, 1e8, 0.) > 0][:3])


def local_url_ok(u):
    """A local language model may live only on this computer or on the home network: the digest holds the account's numbers."""
    try:
        q = urllib.parse.urlparse(u); host = (q.hostname or '').lower()
        if q.scheme not in ('http', 'https') or not host: return False
        if host == 'localhost': return True
        ip = ipaddress.ip_address(host); return bool(ip.is_loopback or ip.is_private)
    except Exception: return False


class AIBrain:
    def __init__(self, home, key_path=None, opener=None, clock=time.time, log=None, state='aibrain.json'):
        self.home = home; self.path = f'{home}/state/{state}'; self.key_path = key_path or f'{home}/secrets/anthropic_key.json'
        self.opener = opener or urllib.request.urlopen; self.clock = clock; self.log = log or (lambda *a: None); self.lock = threading.RLock()
        self.cut = lambda t, n: str(t)[:n]          # V0.11 second fix round FIND (S2D-D7): set by the engine (Privacy.cut)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('cfg', dict(DEF)), ('paper', dict(cash=1000., btc=0., sq=0., sent=0., exposure=0., short=0., t=None, start_px=None)), ('decisions', []),
                     ('values', []), ('authority', dict(on=False, at=None)), ('usage', dict(calls=0, inp=0, out=0)), ('calls', {}), ('last', None), ('next_at', 0),
                     ('plans', []), ('plan_stats', dict(n=0, s=0., ss=0., wins=0, nofill=0, recent=[])), ('lessons', []),
                     ('conds', []), ('cond_trig', []), ('cond_stats', dict(set=0, triggered=0, expired=0, kept=0, broken=0)), ('notes', []), ('target_id', None),
                     ('tool_stats', {}), ('tool_log', [])):
            self.st.setdefault(k, json.loads(json.dumps(v)))
        for k, v in DEF.items(): self.st['cfg'].setdefault(k, v)

    def save(self):
        with self.lock:
            s = json.dumps(self.st, ensure_ascii=False, default=str); open(self.path + '.tmp', 'w', encoding='utf-8').write(s); os.replace(self.path + '.tmp', self.path)

    def has_key(self):
        try: return bool((json.load(open(self.key_path, encoding='utf-8')).get('key') or '').strip())
        except Exception: return False

    def set_cfg(self, **k):
        c = self.st['cfg']
        if k.get('on') is not None: c['on'] = bool(k['on'])
        if k.get('every_h') is not None: c['every_h'] = int(clamp(k['every_h'], 1, 168, 24))
        if k.get('max_calls_day') is not None: c['max_calls_day'] = int(clamp(k['max_calls_day'], 0, 24, 3))
        if k.get('model'): c['model'] = str(k['model'])[:60]
        if k.get('mode') in MODES: c['mode'] = k['mode']
        if k.get('max_tool_rounds') is not None: c['max_tool_rounds'] = int(clamp(k['max_tool_rounds'], 0, 8, 4))
        if k.get('local_url') is not None:
            u = str(k['local_url']).strip()
            if u and not local_url_ok(u): return dict(ok=False, error='הכתובת של המודל המקומי חייבת להיות במחשב הזה או ברשת הביתית (localhost, 127.x, 10.x, 172.16-31.x, 192.168.x)')
            c['local_url'] = u[:200]
        if k.get('local_model') is not None: c['local_model'] = str(k['local_model']).strip()[:80]
        for b_ in ('fallback', 'committee', 'tools'):
            if k.get(b_) is not None: c[b_] = bool(k[b_])
        for p_ in ('price_in_per_m', 'price_out_per_m'):
            if p_ in k: c[p_] = None if k[p_] in (None, '') else clamp(k[p_], 0, 1000, None)
        self.save(); return dict(ok=True, cfg=c)

    # ---- the paper account that every decision runs on
    def mark(self, px, now=None):
        """Rollover on the short since the last mark, and today's value (one row per hour)."""
        with self.lock:
            P = self.st['paper']; now = now or self.clock()
            if P.get('t') and P['sq'] > 0: P['cash'] -= P['sq'] * px * ROLL_DAY * max(0., now - P['t']) / 86400
            P['t'] = now; v = self.value(px); h = time.strftime('%Y-%m-%d %H:00', time.gmtime(now))
            if not self.st['decisions']: return v                      # nothing decided yet: no record (a flat 1000 is not the brain's result)
            if not self.st['values'] or self.st['values'][-1][0] != h: self.st['values'].append([h, round(v, 4), round(px, 1)])
            self.st['values'] = self.st['values'][-6000:]; return v

    def value(self, px):
        P = self.st['paper']; return P['cash'] + P['btc'] * px + ((P['sent'] - P['sq'] * px) if P['sq'] > 0 else 0.)

    def apply(self, px, exposure, short):
        with self.lock:
            P = self.st['paper']; self.mark(px)
            if P.get('start_px') is None: P['start_px'] = px
            if P['sq'] > 0 and abs(short - P.get('short', 0)) > 1e-9:          # close the old short, then open the new one
                P['cash'] += (P['sent'] - P['sq'] * px) - P['sq'] * px * MCLOSE; P['sq'] = P['sent'] = 0.
            v = self.value(px); want = exposure * v / px; dq = want - P['btc']
            if abs(dq * px) > 1e-6: P['cash'] -= dq * px + abs(dq * px) * SPOT; P['btc'] = want
            if short > 0 and P['sq'] == 0:
                v = self.value(px); P['sq'] = short * v / px; P['sent'] = P['sq'] * px; P['cash'] -= P['sent'] * MOPEN
            P['exposure'] = exposure; P['short'] = short; return self.value(px)

    # ---- grading the expectations
    def grade(self, px_at):
        """Each expectation whose time has come: did the price move that way (by more than 0.5% for up/down; within 0.5% for flat)?"""
        n = 0
        for d in self.st['decisions']:
            e = d.get('expect')
            if not e or d.get('outcome') is not None: continue
            due = d['t'] + e['h'] * 3600
            if self.clock() < due: continue
            p1 = px_at(due)
            if not p1: continue
            mv = p1 / d['px'] - 1; y = (mv > .005) if e['dir'] == 'up' else (mv < -.005) if e['dir'] == 'down' else (abs(mv) <= .005)
            d['outcome'] = dict(move_pct=round(mv * 100, 2), hit=bool(y), brier=round((e['p'] - (1. if y else 0.)) ** 2, 4)); n += 1
        if n: self.save()
        return n

    def record(self):
        g = [d for d in self.st['decisions'] if d.get('outcome')]
        if not g: return dict(n=0)
        hits = [1. if d['outcome']['hit'] else 0. for d in g]; base = sum(hits) / len(hits)
        brier = sum(d['outcome']['brier'] for d in g) / len(g); clim = sum((base - h) ** 2 for h in hits) / len(hits)
        mp = sum(d['expect']['p'] for d in g) / len(g)
        return dict(n=len(g), hit_pct=round(base * 100, 1), mean_p_pct=round(mp * 100, 1), brier=round(brier, 4), brier_base=round(clim, 4),
                    skill=None if not clim else round((1 - brier / clim) * 100, 1), note='Brier נמוך מהבסיס = הסיכויים שהמוח נתן היו טובים מניחוש קבוע')

    def perf(self, px=None):
        V = self.st['values']
        if len(V) < 2: return None
        v0, p0 = V[0][1], V[0][2]; v1, p1 = V[-1][1], V[-1][2]
        mx = 0; dd = 0
        for x in V: mx = max(mx, x[1]); dd = min(dd, x[1] / mx - 1)
        return dict(ret_pct=round((v1 / v0 - 1) * 100, 2), hold_pct=round((p1 / p0 - 1) * 100, 2), dd_pct=round(dd * 100, 2), since=V[0][0], hours=len(V))

    # ---- deciding
    def due(self):
        c = self.st['cfg']
        if not c.get('on') or self.clock() < float(self.st.get('next_at') or 0): return False
        return bool(self.has_key() or c.get('mode') != 'claude')

    def has_llm(self):
        c = self.st['cfg']; return bool(c.get('local_url') and c.get('local_model') and local_url_ok(c['local_url']))

    def digest(self, ctx):
        """Everything the bot knows, as numbers, plus the brain's own graded record. No key, no account id, no personal detail."""
        last = [dict(t=d['when'], px=d['px'], source=d.get('source'), exposure=d['exposure'], short=d['short'], harvest=d['harvest'], expect=d.get('expect'), outcome=d.get('outcome'),
                     contradicts=d.get('contradicts'), why=d['why'][:300]) for d in self.st['decisions'][-15:]]
        notes = [n for n in self.st['notes'] if self.clock() - float(n.get('ts') or 0) < 7 * 86400][-10:]
        return dict(asof=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(self.clock())), market=ctx.get('market'), plan=ctx.get('plan'), forecasts=ctx.get('forecasts'),
                    research=ctx.get('research'), families=ctx.get('families'), account=ctx.get('account'), harvest=ctx.get('harvest'), engine9=ctx.get('engine9'),
                    rulebook=ctx.get('rulebook'), events=ctx.get('events'), registry=ctx.get('registry'), future=ctx.get('future'), errors=ctx.get('errors'), portfolio=ctx.get('portfolio'), steps=ctx.get('steps'), factory=ctx.get('factory'), playbook=ctx.get('playbook'), ranges=ctx.get('ranges'), stress=ctx.get('stress'), learning=ctx.get('learning'),
                    horizons=ctx.get('horizons'), dvol_bands=ctx.get('dvol_bands'), ranking=ctx.get('ranking'), x28=ctx.get('x28'), user_notes=[dict(t=n['t'], text=n['text']) for n in notes],
                    my_record=self.record(), my_calibration=self.calibration(), my_paper=self.perf(), my_last_decisions=last, my_lessons=[l['text'] for l in self.st['lessons'][-20:]],
                    my_consistency=self.consistency(), my_plans=self.plans_view(brief=True), my_conditionals=dict(active=self.st['conds'], stats=self.st['cond_stats']),
                    constraints=dict(exposure='0..1 spot, no leverage', short='0..0.5 paper until margin works', fee_per_side_pct=.25, min_order_usd=12.5,
                                     authority='real' if self.st['authority']['on'] else 'shadow'))

    def _call(self, key, system, content, max_tokens=2000, tool_fn=None):
        """One request to Claude. 9.2: with tool_fn, the model may call the bot's tools (TOOLS); each call is answered with the tool's result
        and the request is sent again, at most max_tool_rounds times; the last request is sent without tools so that it must answer."""
        c = self.st['cfg']; msgs = [dict(role='user', content=content)]; U = self.st['usage']; rounds = int(c.get('max_tool_rounds', 4)) if (tool_fn and c.get('tools', True)) else 0; used = []
        for i in range(rounds + 1):
            body = dict(model=c.get('model') or DEF['model'], max_tokens=max_tokens, system=system, messages=msgs)
            if i < rounds: body['tools'] = TOOLS
            req = urllib.request.Request(API, data=json.dumps(body).encode('utf-8'), method='POST', headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            j = json.loads(self.opener(req, timeout=120).read().decode('utf-8'))
            u = j.get('usage') or {}; U['calls'] += 1; U['inp'] += int(u.get('input_tokens') or 0); U['out'] += int(u.get('output_tokens') or 0)
            blocks = [b for b in (j.get('content') or []) if isinstance(b, dict)]; calls = [b for b in blocks if b.get('type') == 'tool_use']
            if j.get('stop_reason') != 'tool_use' or not calls or i >= rounds: break
            res = []
            for b in calls:
                name = str(b.get('name')); inp = b.get('input') if isinstance(b.get('input'), dict) else {}
                try: out = tool_fn(name, inp) if any(t['name'] == name for t in TOOLS) else dict(error='אין כלי כזה')
                except Exception as e: out = dict(error=self.cut(f'{type(e).__name__}: {e}', 200))
                txt = json.dumps(out, ensure_ascii=False, default=str)[:4000]; used.append(dict(name=name, input=json.dumps(inp, ensure_ascii=False)[:300], result=txt[:400]))
                self.st['tool_stats'][name] = self.st['tool_stats'].get(name, 0) + 1; res.append(dict(type='tool_result', tool_use_id=b.get('id'), content=txt))
            msgs += [dict(role='assistant', content=blocks), dict(role='user', content=res)]
        self._tools_used = used
        return ''.join(b.get('text', '') for b in blocks if b.get('type', 'text') == 'text'), j.get('model')

    def _call_local(self, system, content, max_tokens=2000):
        """9.2: a language model that runs on the user's own computer (Ollama, LM Studio, llama.cpp: the OpenAI-compatible chat endpoint).
        No key, no outside service. The address must be local (local_url_ok)."""
        c = self.st['cfg']; u = c.get('local_url') or ''
        if not local_url_ok(u): raise RuntimeError('כתובת המודל המקומי אינה מקומית')
        body = json.dumps(dict(model=c.get('local_model'), messages=[dict(role='system', content=system), dict(role='user', content=content)], temperature=.2, max_tokens=max_tokens, stream=False)).encode('utf-8')
        req = urllib.request.Request(u, data=body, method='POST', headers={'content-type': 'application/json'})
        j = json.loads(self.opener(req, timeout=300).read().decode('utf-8'))
        ch = (j.get('choices') or [{}])[0]; txt = ((ch.get('message') or {}).get('content')) or ch.get('text') or (j.get('message') or {}).get('content') or ''
        self.st['usage']['local_calls'] = int(self.st['usage'].get('local_calls') or 0) + 1
        return str(txt), str(j.get('model') or c.get('local_model'))

    def _adopt(self, d, px, model, source):
        """A decision (from Claude, from the local brain, or pasted by the user) runs on the paper account and enters the record."""
        with self.lock:
            c = self.st['cfg']; S = self.st['cond_stats']
            for t_ in self.st['cond_trig']:                                   # did the brain keep to its own triggered plan?
                S['kept' if abs(d['exposure'] - t_['exposure']) <= .25 else 'broken'] += 1
            S['expired'] += len(self.st['conds']); self.st['cond_trig'] = []
            v = self.apply(px, d['exposure'], d['short']); e = d.get('expect'); cal = self.calibration()
            if e and cal.get('slope') is not None: e = dict(e, p_cal=round(min(1., max(0., .5 + cal['slope'] * (e['p'] - .5))), 3))
            tools = getattr(self, '_tools_used', None) or []; self._tools_used = []
            if tools: self.st['tool_log'] = (self.st['tool_log'] + [dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), **x) for x in tools])[-60:]
            rec = dict(id=f"ai{int(self.clock())}", t=self.clock(), when=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), px=round(px, 1), model=model, source=source, tools=[x['name'] for x in tools],
                       value=round(v, 2), exposure=d['exposure'], short=d['short'], harvest=d['harvest'], next_h=d['next_h'], expect=e, why=d['why'], views=d.get('views') or {},
                       rules=len(d.get('rules') or []), outcome=None)
            self.st['decisions'].append(rec); self.st['decisions'] = self.st['decisions'][-500:]; self.st['target_id'] = rec['id']
            for p in d.get('plans') or []: self.st['plans'].append(dict(t=None, o=None, fee=SPOT - .0005, decision=rec['id'], **p))      # placed at the open of the next hour
            self.st['plans'] = self.st['plans'][-30:]
            for x in d.get('lessons') or []:
                if not any(l['text'] == x for l in self.st['lessons']): self.st['lessons'].append(dict(t=rec['when'], text=x))
            self.st['lessons'] = self.st['lessons'][-60:]
            self.st['conds'] = [dict(id=f"{rec['id']}c{i}", decision=rec['id'], side=q['side'], level=q['level'], exposure=q['exposure'], until=self.clock() + q['valid_h'] * 3600)
                                for i, q in enumerate(d.get('conds') or []) if (q['level'] > px if q['side'] == 'above' else q['level'] < px)]
            S['set'] += len(self.st['conds'])
            self.st['next_at'] = self.clock() + min(int(c.get('every_h', 24)), d['next_h']) * 3600; self.st['last'] = dict(t=self.clock(), ok=True, source=source); self.save()
            return rec

    def decide(self, ctx, px, force=False, local_fn=None, tool_fn=None):
        """One decision. Claude when it is reachable (key, daily cap, the service answering); otherwise, unless the mode is 'claude only',
        a language model on the user's own computer when one is set (9.2), and after it the local brain, which always answers. So the brain
        never stops because Anthropic is not available."""
        c = self.st['cfg']; day = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); mode = c.get('mode', 'auto')
        if not (c.get('on') or force): return dict(ok=False, error='המוח כבוי')
        why = None; d = None; model = None
        self._tools_used = []
        if mode == 'local': why = 'מצב מקומי'
        elif mode == 'llm': why = 'מצב מודל שפה מקומי'
        elif not self.has_key(): why = 'אין מפתח של Anthropic'
        elif self.st['calls'].get(day, 0) >= int(c.get('max_calls_day', 3)): why = f"המכסה היומית של Claude מלאה ({c.get('max_calls_day')} החלטות)"
        if why is None:
            key = json.load(open(self.key_path, encoding='utf-8'))['key']; content = 'המצב עכשיו (JSON):\n' + json.dumps(self.digest(ctx), ensure_ascii=False, default=str)
            self.st['calls'][day] = self.st['calls'].get(day, 0) + 1; self.st['calls'] = dict(list(self.st['calls'].items())[-14:])
            try:
                if c.get('committee'):                                        # four separate experts, then the judge (about five times the cost)
                    ex = {k: self._call(key, sx + EXPERT_TAIL, content, 500)[0][:900] for k, sx in EXPERTS.items()}
                    content += '\n\nחוות הדעת של ארבעת המומחים (JSON):\n' + json.dumps(ex, ensure_ascii=False)
                txt, model = self._call(key, SYSTEM, content, tool_fn=tool_fn); d = parse(txt)
                if d is None: why = 'התשובה של Claude לא הכילה החלטה תקינה'
            except Exception as e:
                msg = str(e).replace(key, '***'); why = f'Claude לא זמין: {msg[:160]}'; self.st['last'] = dict(t=self.clock(), ok=False, error=msg[:200])
        if d is not None: return dict(ok=True, decision=self._adopt(d, px, model, 'claude'), rules=d['rules'])
        if mode != 'claude' and mode != 'local' and self.has_llm() and (c.get('fallback', True) or mode == 'llm'):       # 9.2: the language model on this computer
            try:
                txt, model = self._call_local(SYSTEM, 'המצב עכשיו (JSON):\n' + json.dumps(self.digest(ctx), ensure_ascii=False, default=str)); d = parse(txt)
                if d is not None:
                    rec = self._adopt(d, px, model, 'llm'); rec['fallback_why'] = why; self.save(); return dict(ok=True, decision=rec, rules=d['rules'], llm=True, why_local=why)
                why = f'{why}; המודל המקומי לא החזיר החלטה תקינה'
            except Exception as e: why = f'{why}; המודל המקומי לא ענה: {str(e)[:120]}'
        if mode == 'claude' or local_fn is None or not c.get('fallback', True):
            self.st['next_at'] = self.clock() + 3600; self.save(); return dict(ok=False, error=f'הקריאה נכשלה: {why} (ינוסה שוב בעוד שעה; ההחלטה הקודמת בתוקף)')
        rec = self._adopt(local_fn(ctx, self), px, 'local-1', 'local'); rec['fallback_why'] = why; self.save()
        return dict(ok=True, decision=rec, rules=[], local=True, why_local=why)

    # ---- 9.1: without a direct connection: the prompt to paste into any Claude chat, and the answer pasted back
    def relay_prompt(self, ctx):
        return dict(text=SYSTEM + '\n\nהמצב עכשיו (JSON):\n' + json.dumps(self.digest(ctx), ensure_ascii=False, default=str))

    def relay_answer(self, text, px):
        d = parse(text)
        if d is None: return dict(ok=False, error='בטקסט שהודבק אין החלטה תקינה (צריך JSON עם exposure)')
        return dict(ok=True, decision=self._adopt(d, px, 'relay', 'relay'), rules=d['rules'])

    def add_note(self, text):
        text = str(text or '').strip()[:400]
        if not text: return dict(ok=False, error='הערה ריקה')
        self.st['notes'] = (self.st['notes'] + [dict(ts=self.clock(), t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), text=text)])[-20:]; self.save(); return dict(ok=True)

    def clear_notes(self): self.st['notes'] = []; self.save(); return dict(ok=True)

    # ---- 9.1: conditional plans ("if the price reaches X, then Y"), executed on paper
    def step_conds(self, px):
        with self.lock:
            keep = []; S = self.st['cond_stats']; n = 0
            for q in self.st['conds']:
                if self.clock() > q['until']: S['expired'] += 1; continue
                if (px >= q['level']) if q['side'] == 'above' else (px <= q['level']):
                    self.apply(px, q['exposure'], self.st['paper'].get('short', 0.)); S['triggered'] += 1; n += 1; self.st['target_id'] = q['id']
                    self.st['cond_trig'].append(dict(q, t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), px=round(px, 1)))
                else: keep.append(q)
            self.st['conds'] = keep
            if n: self.save()
            return n

    # ---- 9.1: calibration: what happened when the brain said each probability
    def calibration(self):
        g = [(d['expect']['p'], 1. if d['outcome']['hit'] else 0.) for d in self.st['decisions'] if d.get('outcome') and d.get('expect')]
        if not g: return dict(n=0, slope=None, table=[])
        tab = []
        for lo, hi in ((0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01)):
            x = [y for p, y in g if lo <= p < hi]
            if x: tab.append(dict(said=f'{int(lo*100)}-{min(100, int(hi*100))}%', n=len(x), happened_pct=round(sum(x) / len(x) * 100, 1)))
        mp = sum(p for p, _ in g) / len(g); mh = sum(y for _, y in g) / len(g); slope = None
        if len(g) >= 20 and mp > .52: slope = round(min(1.5, max(0., (mh - .5) / (mp - .5))), 2)
        return dict(n=len(g), mean_said_pct=round(mp * 100, 1), happened_pct=round(mh * 100, 1), slope=slope, table=tab,
                    note='slope: בכמה לכפול את המרחק של הסיכוי מ-50% כדי שיתאים למה שקרה. 1 = מכויל; 0 = הסיכויים לא אמרו כלום. מחושב מ-20 ציפיות ומעלה.')

    # ---- 9.0: consistency, memory, and the brain's own limit plans on paper
    def consistency(self):
        """How often the brain reversed itself: changes of the BTC share of more than 25 points between consecutive decisions (last 10)."""
        D = self.st['decisions'][-11:]; ch = [abs(D[i]['exposure'] - D[i - 1]['exposure']) for i in range(1, len(D))]
        fl = sum(1 for i in range(2, len(D)) if (D[i]['exposure'] - D[i - 1]['exposure']) * (D[i - 1]['exposure'] - D[i - 2]['exposure']) < -.0625)
        return dict(decisions=len(D), big_changes=sum(1 for c in ch if c > .25), reversals=fl, mean_change_pct=round(sum(ch) / len(ch) * 100, 1) if ch else None,
                    note='היפוך = שינוי גדול בכיוון אחד ומיד אחריו בכיוון ההפוך. היפוכים רבים עולים עמלות ומראים חוסר עקביות.')

    def step_plans(self, bars_fn, open_t, open_px, resolve):
        """Once an hour. New plans get the open of this hour; open ones are resolved with the completed hours (the engine's own rules)."""
        with self.lock:
            still = []; S = self.st['plan_stats']
            for p in self.st['plans']:
                if p['t'] is None: p['t'] = str(open_t); p['o'] = float(open_px); still.append(p); continue
                r = resolve(p, bars_fn(p['t']))
                if r['status'] == 'open': p['filled'] = r.get('filled', False); still.append(p); continue
                if r['status'] == 'nofill': S['nofill'] += 1
                else: S['n'] += 1; S['s'] += r['pnl']; S['ss'] += r['pnl'] ** 2; S['wins'] += int(r['pnl'] > 0)
                S['recent'] = (S['recent'] + [dict(t=p['t'], off=p['off'], tp=p['tp'], sl=p['sl'], result=r['status'], pnl=round(r['pnl'], 5), decision=p.get('decision'))])[-40:]
            self.st['plans'] = still; self.save()

    def plans_view(self, brief=False):
        S = self.st['plan_stats']; n = S['n']; mean = S['s'] / n if n else None; sd = math.sqrt(max(0., S['ss'] / n - mean ** 2)) if n > 1 else None
        out = dict(filled=n, nofill=S['nofill'], wins=S['wins'], mean_pct=None if mean is None else round(mean * 100, 3), t=None if not sd else round(mean / sd * math.sqrt(n), 2), open=len(self.st['plans']))
        if not brief: out.update(recent=S['recent'][::-1], open_list=self.st['plans'])
        return out

    # ---- authority over the real core
    @staticmethod
    def authority_block(loop_verdict):
        """V0.10: why the authority cannot be given now (None = it can). The engine's 24-hour governance asks this before it queues the
        request, so a request that cannot apply is refused when it is made (V0.09 queued it, and it failed 24 hours later)."""
        if loop_verdict != 'מועמד לקידום':
            return 'המעגל הסגור עוד לא קבע שהמוח מועמד לקידום (לפחות 56 ימים בצל, לא גרוע מהליבה, ירידה לא גרועה ביותר מ-2 נקודות). עד אז הוא בצל.'
        return None

    def set_authority(self, on, confirm=None, loop_verdict=None):
        with self.lock:
            if not on:
                self.st['authority'] = dict(on=False, at=None); self.save(); return dict(ok=True, authority=self.st['authority'])
            e_ = self.authority_block(loop_verdict)
            if e_: return dict(ok=False, error=e_)
            if not _consent('ai_authority', confirm): return dict(ok=False, error=_consent_err('ai_authority'), need_confirm=CONFIRM_AI)
            self.st['authority'] = dict(on=True, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))); self.save(); return dict(ok=True, authority=self.st['authority'])

    def _rt_note(self, now, v):
        """9.9.3: the real target in force at this bar (the brain's, or V7's while the brain has no say), for the max_step reference."""
        H = [x for x in self.st.get('rt_hist') or [] if now - x[0] <= 3 * 86400]
        if v is not None and (not H or abs(H[-1][1] - round(float(v), 4)) > 1e-9 or now - H[-1][0] >= 3600): H.append([now, round(float(v), 4)])
        self.st['rt_hist'] = H[-400:]

    def says(self):
        """V0.11 stage 2 (S2E second fix round, S2E-R1): has the brain a decision that sets the real core's target now (authority on, and real_target's own conditions on the decision)? Its id, or
        None. Changes nothing"""
        A = dict(AUTH_SAFE, **(self.st['cfg'].get('auth_safety') or {})); d = (self.st.get('decisions') or [None])[-1]
        if not self.st['authority'].get('on') or not d or (A['claude_only'] and d.get('source', 'claude') != 'claude'): return None
        return None if A['stale'] and self.clock() > self._until(d, A) else d['id']

    def _until(self, d, A):
        """until when a decision holds: its own next decision time plus grace_h, and never longer than max_age_h"""
        nh = min(int(self.st['cfg'].get('every_h', 24) or 24), int(d.get('next_h') or 24)); return float(d['t']) + min(nh * 3600 + A['grace_h'] * 3600, A['max_age_h'] * 3600)

    def real_target(self, base=None):
        """The core target and a decision id while the brain has authority, else None (V7 decides).
        V0.11 stage 2 (S2E second fix round, S2E-R1): once the end of its authority is due (authority['end'], engine.ai_authority_end), no decision of the brain is read: authority.lead_end.
        9.9.2 (audit, stage 0.7), each part can be turned off in AUTH_SAFE:
          claude_only  only a decision made by Claude itself counts; the local brain, a local model and a pasted (relay) answer stay on
                       paper (9.9.1 let them inherit the authority, and the local fallback echoed the brain's own last target)
          stale        a decision older than its own next decision time plus grace_h (and never older than max_age_h) gives V7 back
          paper_conds  conditional plans move the paper account only (9.9.1 moved real money with them)
          max_step     the real target moves at most this much against the target in force 24 hours earlier (base = V7 at the start)
        9.9.3 (audit Z1, Z2), on by default:
          gap_ref      while the brain has no say (authority off, a non-Claude decision, a stale decision) V7's target (base) is what is in
                       force, and it is recorded as such; 9.9.2 recorded nothing then, so after a gap the clamp measured against the brain's
                       own pre-gap target and the first decision could jump (20% -> 90% in one bar)
          ref_min24    the reference is the lowest target in force during the last 24 hours (and V7 when the record is shorter than that),
                       so a short gap followed by a return cannot climb more than max_step within 24 hours either
          derisk_free  only a rise is limited: a move down (less BTC) goes through at once, and a rise up to V7's own target is never
                       held back (V7 would be in force without the brain); 9.9.2 also slowed a move down, 90% -> 0% took 72 hours"""
        A = dict(AUTH_SAFE, **(self.st['cfg'].get('auth_safety') or {})); self.st['rt_why'] = None; now = self.clock()
        note_v7 = (lambda: self._rt_note(now, base)) if (A.get('gap_ref') and base is not None and A['max_step'] and A['max_step'] > 0) else (lambda: None)
        E = self.st['authority'].get('end') if self.st['authority'].get('on') else None
        if isinstance(E, dict):
            if E.get('led') is False: self.st['rt_why'] = 'הסמכות של המוח מחכה לסיום, והוא לא הוביל את הליבה כשהגיע הזמן: הוא לא מחליט כלום'; note_v7(); return None
            t = lead_end(E, base); self.st['rt_why'] = 'הסמכות של המוח מחכה לסיום: הוא לא מחליט יותר, והליבה מחזיקה את הנמוך מבין היעד של V7 והיעד האחרון שהוחל'
            if t is None: return None
            if base is not None and A['max_step'] and A['max_step'] > 0: self._rt_note(now, t)          # (a candidate again: its clamp starts from what the core holds)
            return dict(target=round(float(t), 4), decision=f"end:{E.get('since')}:{t:.4f}", harvest=None, raw=round(float(t), 4), clamped=False, ended=True, level=E.get('level'), end=E)
        if not self.st['authority'].get('on') or not self.st['decisions']: note_v7(); return None
        d = self.st['decisions'][-1]
        if A['claude_only'] and d.get('source', 'claude') != 'claude': self.st['rt_why'] = f"ההחלטה האחרונה ממקור {d.get('source')}: V7 מחליט"; note_v7(); return None
        if A['stale']:
            if now > self._until(d, A): self.st['rt_why'] = 'ההחלטה האחרונה של המוח ישנה: V7 מחליט'; note_v7(); return None
        raw = float(d['exposure']) if A['paper_conds'] else float(self.st['paper'].get('exposure', d['exposure']))
        did = d['id'] if A['paper_conds'] else (self.st.get('target_id') or d['id']); out = raw
        if A['max_step'] and A['max_step'] > 0:
            H = [x for x in self.st.get('rt_hist') or [] if now - x[0] <= 3 * 86400]
            old = [x for x in H if x[0] <= now - 86400]
            if A.get('ref_min24'):
                refs = [x[1] for x in H if x[0] > now - 86400] + ([old[-1][1]] if old else ([] if base is None else [float(base)]))
                ref = min(refs) if refs else None
            else: ref = old[-1][1] if old else (None if base is None else float(base))
            if ref is not None:
                if A.get('derisk_free'):
                    cap = ref + A['max_step']
                    if base is not None: cap = max(cap, float(base))
                    out = min(raw, cap)
                else: out = min(ref + A['max_step'], max(ref - A['max_step'], raw))
            self._rt_note(now, out)
            if abs(out - raw) > 1e-9: did = f"{did}@{out:.2f}"; self.st['rt_why'] = f"המוח רצה {raw*100:.0f}%; מוגבל ל-{out*100:.0f}% (עלייה של עד {A['max_step']*100:.0f} נקודות ב-24 שעות מול היעד שהיה בתוקף)"
        return dict(target=round(out, 4), decision=did, harvest=d['harvest'], raw=raw, clamped=abs(out - raw) > 1e-9)

    def check_authority(self, verdict):
        """9.9.2: authority ends by itself when the closed loop's verdict is no longer 'candidate for promotion' (9.9.1 kept it forever)."""
        with self.lock:
            if not self.st['authority'].get('on') or verdict is None or verdict == 'מועמד לקידום': return False
            self.st['authority'] = dict(on=False, at=None, revoked=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), why=f'פסק הדין של המעגל הסגור השתנה: {verdict}')
            self.save(); return True

    def view(self, px=None):
        c = self.st['cfg']; U = self.st['usage']; cost = None
        if c.get('price_in_per_m') is not None and c.get('price_out_per_m') is not None: cost = round(U['inp'] / 1e6 * c['price_in_per_m'] + U['out'] / 1e6 * c['price_out_per_m'], 4)
        return dict(cfg=c, has_key=self.has_key(), paper=self.st['paper'], value=round(self.value(px), 2) if px else None, perf=self.perf(px), record=self.record(),
                    decisions=self.st['decisions'][-40:][::-1], authority=self.st['authority'], usage=dict(U, cost_usd=cost), last=self.st['last'],
                    next_at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(float(self.st.get('next_at') or 0))) if self.st.get('next_at') else None,
                    confirm_text=CONFIRM_AI, values=self.st['values'][-1500:], consistency=self.consistency(), plans=self.plans_view(), lessons=self.st['lessons'][-30:][::-1],
                    calibration=self.calibration(), conds=dict(active=self.st['conds'], stats=self.st['cond_stats'], triggered=self.st['cond_trig']), notes=self.st['notes'][::-1], modes=MODES,
                    sources={k: sum(1 for d in self.st['decisions'] if d.get('source', 'claude') == k) for k in ('claude', 'llm', 'local', 'relay')},
                    tools=dict(on=bool(c.get('tools', True)), names=[dict(name=t['name'], text=t['description']) for t in TOOLS], stats=self.st['tool_stats'], log=self.st['tool_log'][-30:][::-1]),
                    llm=dict(set=self.has_llm(), url=c.get('local_url'), model=c.get('local_model'), calls=int(U.get('local_calls') or 0)))
