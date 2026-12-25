#!/usr/bin/env python3
"""V0.11 stage 1, batch MB1A (M1 of the rule-enforcement design): the typed switch registry and policy-as-data.

Every switch the bot reads (live.safety.*, engine_safety.*, guardian.*, margin.safety.*, and the new enforce.* section) and every
limit (the account's caps, the governance delay, the guardian's stall time) is declared here once, with:
  type       bool | int | float | mode (off/shadow/on) | enum | json
  default    the value the code uses when nothing is set
  lo, hi     the allowed range of a number (zero_off: 0 is also allowed and means "off")
  values     the allowed values of a mode or an enum
  off_means  what turning it off gives back (Hebrew, for the management page)
  deny       whether it can deny or delay an entry when it is on
  risk       which change raises risk: 'off' (turning it off), 'on' (turning it on), 'up'/'down' (a number moving that way), None
  since, expires   the version it came in and the version it should be reviewed by (Hodgson's toggle hygiene; never reused)
  interp     for a limit: the written interpretation of the number (rules as data with a recorded meaning)

validate(key, value) is called by LiveBot.set_safety, the engine's safety setter and the guardian's config reader
(enforce.registry; off = stage 0: any value of a known key is accepted). Nothing here changes a value by itself, places an order or
reads the network. allows() / tighter() are the pure interpretation of the order limits that the pre-trade gate (M2, a later batch)
will use; here they are only tested (a tighter limit set never allows an order the looser one denied).

The registry feeds the management page (built later in this stage) through table() and the engine's GET /api/policy."""
import ast, json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MODES = ('off', 'shadow', 'on')
NOW_V = 'V0.11'

# ---------------------------------------------------------------- the enforce section (new in V0.11): one key per mechanism
# key: (values, default, deny, off_means, he)
ENFORCE = {
    'registry': (('off', 'shadow', 'on'), 'on', False, 'set_safety מקבל כל ערך של מתג מוכר (שלב 0)',
                 'רישום המתגים: ערך לא חוקי (טיפוס או טווח, למשל kill_orders_h=0 או stale_hold_s=0) נדחה עם קוד bad_value; מתג שנקרא בקוד ולא היה ברשימה ניתן לשינוי מהדף; הרחבת גבול דורשת סיבה. צל = נרשם "היה נדחה" ומתקבל כמו בשלב 0'),
    'guard_persist': (('off', 'on'), 'on', False, 'השומרים בזיכרון כמו בשלב 0 (העצירות, ההשהיות והתקרה היומית כבר נשמרים בקובץ המצב)',
                      'מצב השומרים נשמר כחלק מקובץ המצב של כל חשבון (באותה כתיבה של הספרים) ונטען לפני הפקודה הראשונה; דרישות של השומר והמנוע נקראות מקבצים משלהם בתחילת כל צעד. רישום בלבד עד שמצבי המסחר (M3) נבנים: לא חוסם כניסה'),
    'audit': (('off', 'on'), 'on', False, 'יומן האישורים (consent_log) בלבד',
              'יומן ביקורת בשרשרת גיבוב (state/audit.jsonl), רשומות אישור (state/approvals.jsonl) של כל שינוי מהדף, טביעת הקוד וההגדרות (manifest), ורשימת החידוש של מסלולי הכסף האמיתי. רישום בלבד; בהפעלה על ספרים ישנים או אבודים, '
              'מה שעצרת, הורדת או העברת לצל אחרי שהם נכתבו חוזר ממנו לתוקף (מה שמעלה: רק כשהוא הפעולה האחרונה, עם האישור שלך)'),
    'manifest_guard': (('off', 'shadow'), 'shadow', True, 'אין בדיקת טביעה',
                       'טביעת הקוד וההגדרות מול זו שאישרת: בצל נרשם "היה ממתין לאישור" (שדרוג, שחזור) או "היה עוצר" (שינוי בדרך אחרת), ושום דבר לא נעצר. "on" ייבנה עם מצבי המסחר (M3) ורק באישורך'),
    'switch_gov': (('off', 'shadow', 'on'), 'shadow', True, 'כיבוי מתג בטיחות חל מיד עם סיבה (שלב 0)',
                   'כיבוי מתג בטיחות או הרחבת גבול מהדף ממתינים 24 שעות (governance.delay_h) וניתנים לביטול; הדלקה והידוק חלים מיד. בצל: חל מיד כמו בשלב 0 ונרשם "היה ממתין"'),
    # V0.11 stage 1, batch MB1B (X2): research hygiene; research only, never money (it cannot deny or delay an entry)
    'hygiene': (('off', 'shadow', 'on'), 'on', False, 'ריצות מחקר לא נבדקות ולא נספרות (שלב 0)',
                'היגיינת מחקר: ריצת מחקר שנספרת כמבחן לא רצה בלי מזהה רישום מוקדם (PREREG) שהגיבוב של הקטע שלו מופיע בקובץ שנשמר ב-git; כל ריצה (גם של '
                'המפעל, של ה-AI ושל האנליסט, וגם ריצה חוזרת) נרשמת ביומן הניסיונות לפני שהיא רצה, עם גיבוב של ההגדרות, חלון הנתונים והקוד; ריצה בלי רישום מוקדם '
                'מסומנת גישושית ולעולם לא מאששת. צל = נספרת ונרשם "היה נדחה" בלי לדחות. נוגע במחקר בלבד, אף פעם לא בכסף'),
    # V0.11 stage 2, batch S2A (M2, M3, M10): the pre-trade gate (one sender, coded denials, in-flight and resting orders, n/a for a check
    # whose provider or stage-0 item is missing), its per-check sub-switches, the trading states (a record only), the post-trade and temporal
    # monitors (alerts only) and the phone's /status and /kill. Each can deny or delay an entry when on, so each ships in 'shadow'.
    'gate': (('off', 'shadow', 'on'), 'shadow', True, 'אין שער: קווי העצירה, ההשהיה והתקרה של שלב 0 מחליטים לבד',
             'השער לפני כל פקודה: כל פקודה של הבוט (הליבה, הקציר, קניית הטווח, התנודה, המעבדה, הידנית, מכירת החירום ופקודות הבדיקה) עוברת בשולח אחד '
             'ובודקת יעד ישן, גודל וכיוון מול התוכנית (כולל פקודות שבדרך ופקודות ממתינות), כסף פנוי, תקרת חשיפה, מינימום, 20 פקודות, תקציב קריאות, '
             'שעון וצמד. בצל (ברירת המחדל) נרשם "היה נדחה" עם קוד ועם המחיר מול V7ns, ושום פקודה לא משתנה. יציאות לעולם לא נחסמות (רק נחתכות לגבול). '
             'בדיקה שהספק שלה עוד לא קיים מסומנת "לא רלוונטי" ולא עוברת בשקט'),
    'states': (('off', 'shadow', 'on'), 'shadow', True, 'אין רישום של מצב מסחר',
               'מצבי המסחר (פעיל / הקטנה בלבד / עצור) עם הסיבה, מאז מתי וכמה חידושים אוטומטיים נשארו, ותקציב ההפעלות מחדש (3 ב-10 דקות): '
               'רישום בלבד עד שתחליט מה המשמעות של כפתורי העצירה (C9a). עצירות שלב 0 מחליטות על כל פקודה כמו קודם. הרישום מחזיק סיבה של שלמות נתונים 15 דקות '
               'אחרי שנעלמה, מתחדש לבד עד פעמיים ביממה, וסיבה של כלל כסף מחזיק עד שתאשר: כשהרישום ממתין לאישור שלך, הכפתור "אשר את הרישום" בדף השליטה מנקה רק אותו ולא מסיר שום עצירה ("המשך מסחר" מחדש את המסחר עצמו, ומנקה גם את הרישום)'),
    'integrity_mode': (('stage0', 'reducing'), 'stage0', True, 'מצב העצירה שלך (halt_mode) מחליט כמו בשלב 0',
                       'במצב stage0 (ברירת המחדל) מצב העצירה שבחרת (warn) מחליט כמו קודם; reducing (מעברים אוטומטיים להקטנה בלבד) ייבנה עם מצבי המסחר ורק באישורך'),
    'post_trade': (('off', 'shadow', 'on'), 'shadow', True, 'אין מעקב זמנים אחרי הפקודות',
                   'מעקב אחרי הפקודות לאורך זמן: כל פקודה שמוסיפה סיכון מסתיימת בזמן, אין קנייה אחרי עצירה עד שתחדש, כל החלטה של הליבה מבוצעת בחלון שלה, '
                   'ו"יציאות לעולם לא נחסמו": שומר שמוכיח שכל יציאה של הליבה יצאה בזמן, מול היעד שהיא עצמה חישבה לאחרונה (ניסיון ראשון בתוך 2 צעדים, ניסיון חי כל N_exit דקות, הושלמה בתוך T_exit), '
                   'והתאמה מול הבורסה (רצוי מול מה שיש בפועל). בצל: התראות ורישום בלבד, שום פקודה לא משתנה'),
    'late_target': (('off', 'shadow', 'on'), 'shadow', False, 'הליבה לוקחת יעד פעם אחת ביום ההחלטה, גם כשהיעד שלקחה היה יעד מוחזק (V0.10)',
                    'יעד שהגיע מאוחר באותו יום: כשהליבה לקחה בבוקר יעד מוחזק (נתוני on-chain ישנים), והערך של V7 לאותו יום הגיע אחר כך והוא נמוך יותר. בצל: נרשם מה הייתה מוכרת '
                    'ומתי, והיא מחכה ליום הבא כמו היום. on (רק בלחיצה שלך): לוקחת את היעד הנמוך מיד. יעד גבוה יותר לא נלקח אף פעם מוקדם, ויעד שהאלוף או ההחלטה האחת שינו '
                    'מחכה ליום הבא כמו קודם'),
    'phone': (('off', 'shadow', 'on'), 'shadow', True, 'אין פקודות נכנסות מטלגרם',
              'פקודות מהטלפון (טלגרם), רק מהצ\'אטים שברשימה: /status עונה מצב (קריאה בלבד); /kill = כפתור העצירה של היום (עצירה ידנית וביטול קניות הבוט). '
              'בצל /kill נרשם ונענה "לא הופעל"; on רק בלחיצה שלך. שום פקודה לא מעלה סיכון, ו-/stopentry והכפתורים החדשים ממתינים להחלטה C9a'),
    # V0.11 stage 2, batch S2B (B3: M4, M5, M6, X4 and the D13.2 sentinel): the price collar (D10.4 arm C on the three-source median, O7), the
    # flow brake and order-flow conservation (D9.6, D8.3), the headroom brake per sleeve with the guardian's audit (D8.6), the venue ladder with
    # the fee watchdog, and the jump sentinel. Each one that can deny or delay an entry ships in 'shadow'. flow_brake, headroom and venue_freeze
    # act through a money-rule (or L2) REDUCING that only the owner lifts, so their 'on' waits for the enforced trading states (C9a, like states).
    'collar': (('off', 'shadow', 'on'), 'shadow', True, 'השהיית המחיר של שלב 0 בלבד (CEX.IO רחוק 2% מ-Bitstamp); מצב השוק רישום בלבד',
               'רצועת מחיר כפולה לפני כל פקודה שמוסיפה סיכון (D10.4 זרוע C): רצועה 1 סביב הקצה של CEX.IO, רצועה 2 סביב חציון של שלושה מקורות (Bitstamp, '
               'Binance מתוקן לדולר, האמצע של CEX.IO; כל מקור עם בדיקת טריות משלו), עצירת מהירות (תנועה של יותר מ-2% ב-5 דקות), ומחיר ישן של CEX.IO '
               '(L1a/L1b של סולם הזירה). הרצועה חד-צדדית: קנייה רחוקה מתחת לשוק ומכירה רחוקה מעליו מותרות. גרסת "Bitstamp לבד" נרשמת לצד (צל). '
               'השהיית המחיר של 2% נשארת כמו שהיא. בצל: נרשם "היה נדחה" בלבד. on (בלחיצתך, עם השער ובדיקת הרצועה שלו): פקודה שמוסיפה סיכון מחוץ לרצועה '
               'לא נשלחת; יציאות לעולם לא נחסמות (בגרסה הזו המחיר המתוקן של יציאה נרשם בלבד, וההשהיות של שלב 0 ממשיכות להחזיק אותה)'),
    'flow_brake': (('off', 'shadow', 'on'), 'shadow', True, 'מתג העצירה האוטומטי של שלב 0 בלבד (12 פקודות בשעה, וסופר גם מכירות)',
                   'בלם זרימה (D9.6): מה שהבוט שולח מול מה שהבורסה מאשרת (ממוצעים נעים, ובדיקת התאמה של כל שליחה לאישור שלה), שימור זרימה לכל כוונה '
                   '(D8.3: מה שמולא + מה שעוד חי לא עובר את הכמות המתוכננת + מנה, ומספר פקודות-בת חסום), ותקרת מחזור יומית (פי m מהמוסבר + מנות). '
                   'המוסבר = שינויי היעד של V7ns ומה שהמסלולים המאושרים תכננו לאותו יום. ניסיונות יציאה נספרים לדיווח בלבד ולא מזינים אף בלם. '
                   'בצל: נרשם "היה עובר להקטנה בלבד" ו"היה נדחה". on ייבנה עם מצבי המסחר האכיפים '
                   '(C9a): בלם שנעצר משוחרר רק על ידך'),
    'headroom': (('off', 'shadow', 'on'), 'shadow', True, 'השומר בודק רק תקיעה של המנוע והמבצע',
                 'מרווח מתחת לתקרות שהגדרת מתחת ל-100% ולתקציב של כל מסלול בנפרד (D8.6): החשיפה כולל קניות פתוחות בגודל מלא, מול התקרה פחות הפקודה הגדולה '
                 'ביותר, ורק כשהיא גם מעבר למה שהתוכנית מסבירה. השומר בודק את אותו דבר מהבורסה עצמה, משווה את הפקודות בבורסה לרישום לפני השליחה, '
                 'ונותן למבצע 5 דקות אחרי הפעלה; רישום של המבצע שלא התחדש 3 דקות לא נשפט. תוכנית שיושבת בתקרה איננה הפרה, גם כשהמחיר זז. '
                 'בצל: השומר רושם "היה פועל" בלבד, ולא מבטל דבר. on ייבנה עם מצבי המסחר האכיפים (C9a)'),
    'venue': (('off', 'on'), 'on', False, 'רישום בריאות הזירה של שלב 0 בלבד (venue_health)',
              'סולם בריאות הזירה (VEN Q5, ספים קבועים, כל פער מול שתי זירות הייחוס ולאותו כיוון): L1 (מחיר ישן עם פער, היסט שעתי, מרווח רחב) מזין את '
              'רצועת המחיר; L2 (פער מתמשך, משיכות חסומות, עמלה שעלתה מעל 0) ו-L3 (חשד לכשל, מעובדות שנמדדו בלבד) שולחים התראה בעברית עם רשימת היציאה. '
              'מסמך משפטי של הזירה שהשתנה נאמר בשמו, ואתה בודק אם הוא שלך (הבוט לא יודע איזה מסמך חל עליך). רישום והתראות בלבד: לא מוכר ולא מושך לעולם. '
              'שומר העמלה מתריע כשעמלה שנמדדה במילוי עולה מעל 0 (לא משנה אף פקודה)'),
    'venue_freeze': (('off', 'shadow', 'on'), 'shadow', True, 'אין הקפאת קניות בגלל אזעקת זירה',
                     'הקפאת קניות חדשות באזעקת L2 של הזירה (הקטנה בלבד, יציאות ממשיכות). בצל: נרשם "היה מקפיא". on ממתין לאישורך את הסולם והספים שלו (C10) '
                     'ולמצבי המסחר האכיפים'),
    'sentinel': (('off', 'shadow'), 'shadow', False, 'אין זקיף קפיצות',
                 'זקיף קפיצות (D13.2): תנועה של 5 דקות חלקי התנודתיות הצפויה לאותה משבצת; מעל 11.5 בזירה אחת = תקלה בזירה, בשתי זירות = קפיצה אמיתית '
                 '(היו מורדות קניות ממתינות של המסלולים ל-30 דקות). רישום בלבד, לא משנה אף פקודה'),
    # V0.11 stage 2, batch S2C (B4: M8, M9, T1, T5). lookup_before_resend is the one that ships 'on' although it can delay a buy: the design (M8, A.6)
    # and the batch order say so, because a resend without the lookup is the duplicate it closes; it never denies a buy, never adds one, and every
    # delay is recorded and priced (G_LOOKUP_WAIT).
    'lookup_before_resend': (('off', 'on'), 'on', True, 'שליחה חוזרת אחרי 120 שניות בלי תשובה (מכירה) או אחרי שעתיים (קנייה), גם כשאף בדיקה לא נענתה, ובגודל שבספרים (שלב 1)',
                             'בדיקה מול הבורסה לפני שליחה חוזרת (M8): פקודה קודמת שלא ידוע מה קרה לה נבדקת לפי המזהה שלה (וגם בארכיון) לפני שיוצאת פקודה נוספת '
                             'לאותה כוונה. קנייה ממתינה לתשובה (נרשם G_LOOKUP_WAIT עם המחיר); היא מתעכבת, אף פעם לא נדחית ולא מתווספת. מכירה לא ממתינה יותר '
                             'מ-120 שניות: יוצאת מכירה חוזרת אחת, בגודל שהיתרה בבורסה מאפשרת מהביטקוין של הבוט בלבד (המנה הידנית שלך לא נוגעת בה; רק אחרי 10 דקות של "לא נמצאה", '
                             'כשגם הדולרים לא מראים אם הראשונה בוצעה, היא יוצאת בגודל המלא שבספרים ויכולה לקחת ממנה, לכל היותר בגודל של הראשונה). פקודה שבאה אחרי '
                             'פקודה שבוטלה לא חוזרת על מה שהיתרה מראה שהקודמת מילאה רגע לפני הביטול, גם כשהרשומה שלה עוד לא מראה את זה; כשלא ברור של איזו פקודה המילוי היא ממתינה '
                             'לקריאה של הקודמת, כ-40 שניות (מכירה: לכל היותר 120)'),
    'intent_ids': (('off', 'shadow', 'on'), 'shadow', True, 'מזהה פקודה לפי שעה ושתי ספרות אקראיות (שלב 1), בלי כוונה',
                   'מזהי כוונה (D8.4): לכל פקודה נרשמת הכוונה שלה (מסלול, החלטה, רגל) יחד עם כל הניסיונות שלה, באותה כתיבה שלפני השליחה, כך שגם אחרי נפילה ידוע מה כבר נשלח. '
                   'המזהה: bl + מסלול + זמן השליחה + 4 ספרות של הכוונה + מספר הניסיון. בצל: המזהה הקיים יוצא, החדש מחושב ונבדק לידו, ונרשם "היה נדחה" כשלכוונה כבר יש פקודה חיה'),
    'order_fsm': (('off', 'shadow', 'on'), 'shadow', True, 'אין בדיקה של מעברי מצב של פקודה',
                  'מכונת המצבים של פקודה: מעבר לא חוקי (מילוי אחרי ביטול, כמות שירדה, פקודה דחויה שנפתחה) נרשם כאזעקה, וקנייה שהתוצאה שלה לא ידועה יותר מכמה דקות: '
                  '"המסלול היה עובר להקטנה בלבד". רישום בלבד; on ממתין למצבי המסחר האכיפים (C9a)'),
    # M9: A.6 ships it 'on'. Here it ships 'shadow': with an override of the core active it can change a real-money order, and a change of that kind
    # goes to 'on' only by the owner's click (the job's rule); with no override it changes nothing in any mode (tests/test_v011_s2c.py)
    'envelope': (('off', 'shadow', 'on'), 'shadow', True, 'הסמכות "רק להורדה" של שלב 0 לבדה; אין אישור עם תוקף למסלולים',
                 'המעטפת (Simplex, M9): מי שמזיז את הליבה (מוח AI, האלוף, ההחלטה האחת, ניסוי בכסף קטן) מציע, ו-V7ns מחליט. יעד הליבה הוא V7ns אחרי ההמתנה וההחזקה של נתוני '
                 'on-chain, אלא אם להצעה יש אישור שלך בתוקף (או מקום ברשימת החידוש עד המועד), היא בתוך הסטייה שאישרת (param.envelope.delta_lots; לניסוי: התקציב בדולרים שאישרת '
                 'בלחיצה שמתחילה אותו), הקלט שלה טרי, הקוד מאושר ואין לה אזעקת נזק. כל ספק מחזיר ל-V7ns; עלייה חזרה אליו עד מנה ביום. בצל: נרשם מה היה קורה, ושום יעד לא '
                 'משתנה. on: רק בלחיצה שלך. קניות של השרוולים (קציר, תנודה קצרה, מעבדה) המעטפת לבדה לא עוצרת, גם ב-on: היא רק רושמת מי מהם בלי אישור. קנייה של שרוול בלי '
                 'אישור נעצרת רק כששלושת המתגים on יחד: enforce.gate, enforce.gate.envelope ו-enforce.envelope. מכירות לא נעצרות אף פעם'),
    'sleeve_ctl': (('off', 'shadow', 'on'), 'shadow', True, 'try/except לכל מסלול, בלי מצב משלו (שלב 1)',
                   'בקר לכל מסלול (T1): שלוש תקלות ב-10 דקות מעבירות את המסלול הזה בלבד להקטנה בלבד; תקציב הפסד (לא נקבע עד שתקבע אותו) עוצר אותו עד שתפעיל מחדש; עלות מדודה '
                   'מעל 0.13 נקודות שארפ בשנה מעבירה לצל. הליבה והיציאות לא נחסמות אף פעם. בצל: רישום בלבד. "עצור את המסלול" בדף הבקרה פועל תמיד: הפקודות שלו מבוטלות ומה שהוא מחזיק עובר לליבה'),
    'harm': (('off', 'shadow'), 'shadow', False, 'אין מדידת נזק של הסטיות מ-V7ns',
             'שומרי נזק (T5): כל סטייה מ-V7ns (שרוול, או מסלול שמזיז את הליבה) נמדדת כל יום מול V7ns; כשהראיות שהיא מזיקה חזקות (e מעל 20, מיום 28), נכתבת הצעה לך להוריד אותה. '
             'רישום והצעה בלבד: שום דבר לא יורד לבד (החלטה O24), ושתיקה של השומר איננה ראיה לטובת המסלול'),
    # V0.11 stage 2, batch S2E (the owner's request, task 60): the two-way real / shadow layer with twins. The move itself is a button (live.safety.module_moves)
    'twins': (('off', 'shadow'), 'shadow', False, 'אין תאום על נייר לחשבון; אין מדידה של נאמנות ואין הצעות שנשענות עליו',
              'תאום על נייר לכל מסלול בכסף אמיתי: אותו קוד, אותן הגדרות, אותה תוכנית ואותם מחירים, עם מודל המילוי הנמדד. מודד כל יום את ההפרש בין האמיתי לתאום בנקודות בסיס '
              'מהחשבון (P0-C1), וממשיך להריץ מסלול שהעברת לצל. נייר ורישום בלבד: אף פקודה, יעד או סכום אמיתי לא תלויים בו'),
    'hv_move_cash': (('off', 'shadow', 'on'), 'shadow', False, 'הכסף של הקציר עובר לליבה לבד כשהוא יוצא מכסף אמיתי או לא יכול לקנות (V0.09)',
                     'לאן הולך הכסף הפנוי של הקציר כשהוא מפסיק לסחור (השהיה, צל, כיבוי, עצירת מסלול, מבחן שלא עובר): בצל נרשם כמה עבר לליבה בלי אישור; on: הכסף נשמר בצד עד '
                     'שתאשר שחרור (24 שעות), והליבה לא גדלה ממנו. "העבר לצל" בדף הכללים תמיד שומר את הכסף בצד, בכל מצב של המתג'),
    'demote_by_owner': (('off', 'shadow', 'on'), 'shadow', False, 'הלולאה והסמכות מורידות סיכון לבד (V0.10)',
                        'כל הורדת סיכון של הלולאה ושל הסמכות היא הצעה שלך להחליט (O24): השהיית הקציר, הליבה השמרנית (V8), האכיפה של המקצה, שער ראשון לקציר, לקח מהדק, וסיום של מעקב '
                        'או של סמכות AI שמחזיקים יותר מ-V7. בצל: הן מתבצעות לבד כמו קודם, ונרשמות; on: הן לא מתבצעות, וכל אחת מחכה כהצעה לתשובה שלך. עצירות הבטיחות (תקרת הפסד, '
                        'מתג העצירה, ההקפאה של הסמכות) לא משתנות. המעבר ל-on משאיר סיכון שהיה יורד לבד, ולכן ממתין 24 שעות, ורק אתה מחליט עליו'),
    # the owner's decision of the S2E fix round: ships 'on' (it withholds an automatic raise of risk; it stops no order of the core, no click of the owner and no exit)
    'raise_by_owner': (('off', 'shadow', 'on'), 'on', True, 'הלולאה (רמה 2 של הסולם) והסמכות מעלות סיכון לבד במקומות שבהם הן עשו זאת קודם (9.9.13, V0.02)',
                       'כל העלאת סיכון של הלולאה ושל הסמכות היא הצעה שלך להחליט (O24): צעדי הסולם, שלבי המעקב אחרי האלוף, חזרה מהליבה השמרנית ל-V7, כיבוי האכיפה של המקצה, שער '
                       'מקל יותר לקציר, וכסף של הקציר שעובר לליבה בידי הסמכות; וגם מה שהכיוון שלו מעורב או לא ידוע. on (ברירת המחדל): היא לא מתבצעת, וממתינה לאישור שלך ואז 24 '
                       'שעות, ונבדקת שוב; בצל: היא מתבצעת כמו קודם ונרשמת. לא עוצר אף מכירה ואף פקודה של הליבה. מוביל (מוח ה-AI, האלוף) שהסיום שלו מחכה לך לא מחליט יותר כלום: '
                       'הליבה מחזיקה את הנמוך מבין היעד של V7 והיעד האחרון שהוחל, ולכן יכולה להישאר מתחת ל-V7 עד שתענה'),
    # V0.11 stage 2, batch S2F: the goal and expectation cards' two mechanisms. The glide is an option of the owner (D1.4), so it ships off; the band has no 'on' at all
    'glide': (('off', 'shadow', 'on'), 'off', True, 'החשיפה היא זו שקבעת (חוגת הסיכון), כמו בשלב 1',
              'חוגת הגלישה (D1.4): החשיפה המרבית היא 0.75 כפול (1 ועוד 36 הפקדות חודשיות חלקי השווי), לא יותר מ-1. נמוכה מהכלל של היום או שווה לו, ומחושבת פעם ביום ההחלטה. '
              'צל: נרשם מה הייתה מקטינה; on: החשיפה היא הנמוכה מבין שלך והחוגה, וההקטנה חלה מיד. יציאה מ-on מגדילה חשיפה, ולכן תמיד ממתינה 24 שעות. '
              'תוכנית ההפקדות נקבעת בדף סיכון ונשמרת במחשב שלך בלבד; רק תוכנית ששמרת שם קובעת, ובלעדיה החוגה עומדת בערכה האחרון'),
    'band_pid': (('off', 'shadow'), 'shadow', False, 'הפס השני ל-4 השעות לא מחושב ולא נרשם',
                 'פס 80% שני ל-4 השעות הבאות (B7.5, בקר PID), שנרשם קדימה כל שעה ליד R53 ונבדק באיחוד של ארבע הפאזות. משקל 0: שום החלטה, יעד או פקודה לא קוראים אותו. במחקר הוא עבר רק '
                 'בפאזה אחת מארבע ונכשל באיחוד שלהן, ולכן זה תיעוד ולא ראיה'),
    # V0.11 stage 2, batch S2D (B5): operations, data quality, forward data, privacy, security
    'slo': (('off', 'on'), 'on', False, 'ההתראות והדופק כמו בשלב 1',
            'התחייבויות השירות (X3): הדופק החיצוני נשלח רק כשההחלטה טרייה וגם המבצע סיים צעד תקין; החלטה יומית שלא בוצעה מדווחת מיד; שיעור הנרות שהתוכנית שלהם הגיעה למבצע נמדד '
            'מול תקציב שגיאות; עד 6 התראות מיידיות בשנה, והשאר בסיכום יומי אחד (שורה יוצאת ממנו רק כשנמסרה). לא חוסם פקודה'),
    'slo_freeze': (('off', 'shadow', 'on'), 'shadow', True, 'תקציב שגיאות שנגמר לא מקפיא דבר',
                   'תקציב שגיאות שנגמר, או התראה על אי-התאמה בספרים (יתרה, פקודה לא מוסברת, כפל, פער, היסטוריה), מקפיאים שינויים שמגדילים סיכון (בקשות שממתינות 24 שעות); אף פעם לא פקודה, מכירה או הקטנה. בצל: נרשם מה היה נדחה'),
    'dq': (('off', 'shadow', 'on'), 'shadow', True, 'אין בדיקה של הנתונים מול מקור שני',
           'ניטור איכות הנתונים (X1): קפיצה במחיר מול Binance, נרות שחוזרים, מחיר קפוא, יום חסר, on-chain חריג או ישן; נבדק לפני ההחלטה היומית. בצל: רישום; on: עוצר רק קניות חדשות. '
           'ההיסטוריה השמורה לא משתנה, ומכירות לא נעצרות'),
    'decision_feed': (('off', 'shadow'), 'shadow', False, 'אין חישוב של היעד על מחיר משולב',
                      'מקור המחיר להחלטה (D11.2): היעד של V7ns מחושב גם על סגירה יומית שהיא הממוצע של Bitstamp ו-Binance, ונרשם ליד היעד האמיתי. רישום בלבד: הליבה ממשיכה לפי Bitstamp'),
    'asof': (('off', 'on'), 'on', False, 'הקהל והזירה מצרפים נתונים לפי התאריך שלהם',
             'צירוף לפי הזמן שבו הנתון באמת פורסם (D13.3): נתוני Binance היומיים אחרי יומיים, סדרות FRED מיום העסקים הבא. משפיע רק על מקורות שבמשקל 0 ועל הזירה'),
    'collect': (('off', 'on'), 'on', False, 'רק האוסף של שלב 1',
                'איסוף נתונים קדימה (X5): כל ערך נשמר עם הרגע שבו נראה לראשונה, הכתובת והתשובה הגולמית; זרמים שהספק מוחק (DVOL לדקה, מימון, put/call) עם שורה בסיכום היומי בחצי מהזמן שהוא שומר, והודעה אחת לכל המאחרים בשלושה רבעים. כתובות ציבוריות בלבד'),
    'drills': (('off', 'on'), 'on', False, 'אין תרגילי שחזור',
               'תרגיל שחזור חודשי (X3): הגיבוי האחרון נפתח לתיקייה זמנית, קובץ המצב של כל חשבון (גם מרג\'ין, וגם העותקים הישנים) נקרא, והספרים מושווים. תרגיל שנכשל מדווח וחוסם את הגרסה הבאה; אחרי 3 כישלונות ברצף הניסיון הבא בעוד שבוע. לא נוגע במצב החי'),
    'privacy': (('off', 'on'), 'on', False, 'הניקוי של שלב 1 (מפתחות וטלגרם בלבד)',
                'ניקוי פרטיות (X6): יומנים, ייצוא, דוחות והודעות עוברים ניקוי של מפתחות, מזהים, יתרות ונתיבים אישיים. בייצוא כל קובץ תחת state ו-data נחשב של החשבון, חוץ מרשימה סגורה (נתוני שוק, מודלים, חשבונות נייר), ומספר נשאר בו רק כשהשם שלו (ובמשפט: מה שלידו) אומר מחיר, אחוז, יחס, זמן או ספירה. גם תצוגות המנוע נחשבות של החשבון, חוץ מתצוגות שוק ומחקר, ומעבר אחרון מחפש בכל הקבצים את המספרים שהוסתרו ומדווח כמה נמצאו. כותרות חדשות מנורמלות, בלי קישורים. off: סכומי החשבון נכללים בייצוא כמו קודם; העותק השבועי לדיסק אחר מנוקה תמיד'),
    'security': (('off', 'on'), 'on', False, 'אין בדיקות אבטחה',
                 'בדיקות אבטחה (X7): אישור הרשאות המפתח כל 90 יום, פעילות במטבע או בצמד אחר (הודעה לטלפון עד שתענה "זה אני", לכל היותר אחת בשעה לכל נכס), מיקום פרטי הגישה, הרשאות התיקייה, החבילות המותקנות, וכותרות חדשות שלא מגיעות למוח ה-AI. אזהרות בלבד; חשבונות ספוט בלבד'),
    'security_act': (('off', 'shadow'), 'shadow', True, 'בדיקות האבטחה לא רושמות מה היו עוצרות',
                     'מה שבדיקת אבטחה הייתה עוצרת: הפעלת כסף אמיתי בלי אישור המפתח, מעבר להקטנה בלבד אחרי 7 ימים, עצירה כשבחשבון שאושר "ביטקוין ודולר בלבד" מופיע נכס אחר. בצל: נרשם בלבד'),
}
# the gate's sub-switches, one per check (enforce.gate.<check>): the effective mode of a check is the weaker of the gate's and its own
GATE_SUB_HE = dict(state='מצב המסחר (M3)', plan='תוכנית טרייה, יעד לא ישן וחלקי הבטיחות של התוכנית', safety='קלטי בטיחות חסרים או ישנים נכשלים סגור (D9.5)',
                   exch='מינימום ודיוק של הבורסה, בלי פקודת שוק גולמית', side_size='כיוון וגודל מול התוכנית (D8.1)', inflight='פקודות שבדרך ופקודות ממתינות, וביטול קניות כשהיעד יורד (D8.2)',
                   budget='תקציב המסלול', cash='דולרים פנויים כולל עמלה', exposure='תקרת החשיפה של רשות הסיכון, ומרווח מתחת לתקרות (M6, enforce.headroom)', dup_intent='כפילות כוונה: לכוונה הזו כבר יש פקודה חיה (M8, enforce.intent_ids)',
                   collar='רצועת המחיר (M4, enforce.collar)', flow='בלם הזרימה ושימור הזרימה (M5, enforce.flow_brake)', venue='20 פקודות ותקציב הקריאות של הבורסה', clock='שעון המחשב מול הבורסה',
                   envelope='המעטפת והאישור של מסלולי הכסף האמיתי (M9, enforce.envelope)', pair='רק BTC-USD')
for _c, _h in GATE_SUB_HE.items():
    ENFORCE['gate.' + _c] = (('off', 'shadow', 'on'), 'shadow', True, f'הבדיקה {_c} לא נבדקת', f'שער לפני כל פקודה, בדיקה {_c}: {_h}. בצל: נרשם בלבד; off: לא נבדקת')
ENFORCE_NOT_YET = {'manifest_guard': ('on',), 'states': ('on',), 'integrity_mode': ('reducing',), 'post_trade': ('on',),      # values reserved for a later batch (refused with code not_yet)
                   'flow_brake': ('on',), 'headroom': ('on',), 'venue_freeze': ('on',),      # V0.11 S2B: they act through an owner-only REDUCING (M3 'on', C9a)
                   'decision_feed': ('on',), 'security_act': ('on',),      # V0.11 S2D: a live feed switch is a money-path change (the owner's approval + 24 h, D11.2); the stops of S1/S3 need the enforced states (C9a)
                   'order_fsm': ('on',)}                                                     # V0.11 S2C: an unknown order's REDUCING needs the enforced states too
# V0.11 stage 2 (S2E): the enforce keys whose 'on' leaves more real-money risk than their 'off' (every other mode only lowers it): moving one up is the change that
# raises risk, so it needs the reason and always waits the 24-hour governance, whatever enforce.switch_gov says (engine._switch_gov)
ENFORCE_RISK_ON = {'demote_by_owner'}
# V0.11 stage 2 (S2F): the enforce keys whose 'on' only lowers the real exposure while 'off' and 'shadow' do the same with money: leaving 'on' is the one move that
# raises risk, and it always waits the 24-hour governance, whatever enforce.switch_gov and engine_safety.rules_gov say
# (S2E fix round: and hv_move_cash, where 'on' keeps the harvest's cash out of the core, and raise_by_owner, where 'on' withholds the automatic raises)
ENFORCE_CUTS_ON = {'glide', 'hv_move_cash', 'raise_by_owner'}
ENFORCE_WAITS = ENFORCE_RISK_ON | ENFORCE_CUTS_ON
# (S2F second fix round: and an account's own switch of the same kind: 'on' reads the expectation floors at the days since the last starting point, so it only stops earlier)
LIVE_CUTS_ON = {'expect_perf_base'}


def always_waits(key):
    """V0.11 stage 2 (S2F second fix round): the change of this key that raises risk waits the 24-hour governance at both doors (the control page's switches and the rules
    page), whatever enforce.switch_gov and engine_safety.rules_gov say. key: the full name (enforce.*, live.safety.*)"""
    sec, _, k = str(key).rpartition('.'); return k in ENFORCE_WAITS if sec == 'enforce' else sec == 'live.safety' and k in LIVE_CUTS_ON


# V0.11 stage 2 (S2A): the numeric parameters of the gate, the states and the monitors. They live here and PREREG fixes them; every one is at the
# design's stated default and is marked uncalibrated until its pre-registered calibration ran. key: (type, default, lo, hi, Hebrew, source)
PARAMS = {
    'gate.n_shadow': ('int', 30, 1, 1000, 'מספר החלטות הליבה בצל שהשער צריך לראות לפני "on"', 'M2 (PREREG N_shadow, default 30 [?])'),
    'gate.settle_s': ('float', 30., 0., 600., 'שניות אחרי סיום פקודה שבהן מילוי מאוחר עוד אפשרי (המתנה, לא דחייה)', 'D8.2 settle_s'),
    'gate.points_exec': ('float', 110., 1., 200., 'נקודות לדקה שהמבצע רשאי להשתמש בהן (מתוך 150 + 25 לביטולים)', 'M2 check 13 (default [?])'),
    'gate.points_reserve': ('float', 25., 0., 100., 'נקודות לדקה שמוחזקות לביטולים', 'M2 check 13'),
    'gate.clock_deny_s': ('float', 15., 1., 300., 'הפרש שעון מהבורסה (שניות) שמעליו אין סיכון חדש', 'M2 check 14 (EXE-R5)'),
    'gate.clock_alert_s': ('float', 5., 1., 300., 'הפרש שעון מהבורסה (שניות) שמעליו יש אזהרה', 'M2 check 14'),
    'states.restart_n': ('int', 3, 1, 100, 'מספר ההפעלות מחדש שמותר בחלון לפני מעבר להקטנה בלבד', 'M3 / D9.2 (REL-H6 proposal, default 3 [?])'),
    'states.restart_window_s': ('float', 600., 10., 86400., 'חלון ההפעלות מחדש בשניות', 'M3 / D9.2 (default 600 s [?])'),
    'states.n_resume': ('int', 2, 0, 100, 'חידושים אוטומטיים מותרים ב-24 שעות לסיבה של שלמות נתונים', 'M3 (PAT-H10V proposal, default 2 [?])'),
    'states.t_clear_s': ('float', 900., 0., 86400., 'כמה זמן סיבת שלמות צריכה להיעלם לפני חידוש אוטומטי', 'M3 (default 15 min [?])'),
    'monitors.n_exit_min': ('float', 5., .5, 240., 'כל כמה דקות יציאה שלא התמלאה צריכה ניסיון חי', 'M10 / 0.3-3 (PREREG N_exit, default 5)'),
    'monitors.t_exit_min': ('float', 60., 1., 1440., 'תוך כמה דקות מהניסיון הראשון יציאה צריכה להסתיים', 'M10 / 0.3-3 (PREREG T_exit, default 60)'),
    'monitors.terminal_h': ('float', 6., .1, 168., 'תוך כמה שעות כל פקודה שמוסיפה סיכון מגיעה למצב סופי', 'M10 (d) (the L1a/L1b cap, 6 h)'),
    'monitors.recon_lots': ('float', 1., .1, 100., 'פער (במנות) בין הרצוי למה שיש בבורסה שמעליו יש התראה', 'M10 / D9.3'),
    'monitors.recon_cycles': ('int', 2, 1, 1000, 'מספר צעדים רצופים עם פער לפני התראה', 'M10 / D9.3 (converged within 2 cycles)'),
    # V0.11 stage 2, batch S2B (B3). The collar: D10.4 arm C's a-priori values (c 2, M 24, velocity 2% in 5 minutes) with M4's floors; the venue
    # ladder's own thresholds are VEN Q5's fixed values (venuewatch.py, not parameters). The flow brake: D9.6's tested values (M5's text names a
    # 10-minute half-life and r = 3 as defaults; D9.6 is the design that passed). Every one is at its design default until PREREG fixes it.
    'collar.c': ('float', 2., .5, 10., 'מכפיל הרצועות (c): רצועה 1 = c × חצי המרווח הגדול ב-24 השעות הקודמות, רצועה 2 = c × הפער הגדול ב-M השעות הקודמות', 'D10.4 arm C (c = 2)'),
    'collar.m_hours': ('int', 24, 1, 168, 'כמה שעות שלמות קודמות קובעות את הרצועות (M)', 'D10.4 arm C (M = 24)'),
    'collar.w1_floor_bp': ('float', 30., 0., 500., 'רוחב מינימלי של רצועה 1 מעבר לקצה (נקודות בסיס): קנייה עד ask × 1.003', 'M4 band 1 (GIF I10 IOC allowance 0.3%)'),
    'collar.w2_floor_bp': ('float', 40., 0., 500., 'רוחב מינימלי של רצועה 2 מול מחיר הייחוס (נקודות בסיס)', 'M4 band 2 (w2 = max(40 bp, c2 × basis))'),
    'collar.vel_pct': ('float', 2., .1, 50., 'עצירת מהירות: תנועה באחוזים בתוך חלון הדקות שמעליה אין סיכון חדש', 'D10.4 arm C (2% in 5 minutes)'),
    'collar.vel_min': ('int', 5, 1, 60, 'חלון עצירת המהירות בדקות', 'D10.4 arm C (L = 5)'),
    'collar.bs_max_age_s': ('float', 60., 5., 3600., 'גיל מרבי של מחיר Bitstamp ברצועה 2 (שניות)', 'M4 (Bitstamp at most 60 s old)'),
    'collar.bn_max_age_s': ('float', 120., 5., 3600., 'גיל מרבי של מחיר Binance ברצועה 2 (שניות)', 'M4 (each source its own staleness; the recorder keeps 120 s)'),
    'collar.quote_max_age_s': ('float', 60., 5., 3600., 'גיל מרבי של המחיר מ-CEX.IO לפקודה שמוסיפה סיכון (שניות)', 'M4 / D9.5 (a stale safety input fails closed)'),
    'collar.cool_off_min': ('float', 30., 1., 1440., 'אחרי קפיצה אמיתית בשתי זירות: כמה דקות קניות של המסלולים ממתינות', 'M4 velocity (default 30 minutes)'),
    'flow.h_min': ('float', 5., .5, 120., 'בלם הזרימה: זמן מחצית של הממוצעים הנעים (דקות; כל דקה מחזור)', 'D9.6 (h = 5 cycles); M5 text default 10 minutes'),
    'flow.r': ('float', 2., 1.1, 20., 'בלם הזרימה: יחס שליחות לאישורים שמעליו הבלם נעצר', 'D9.6 (r = 2); M5 text default 3'),
    'flow.s_min': ('float', .3, .01, 20., 'בלם הזרימה: ממוצע שליחות מינימלי לבדיקת היחס', 'D9.6 (E_send >= 0.3)'),
    'flow.theta': ('float', .5, .05, 20., 'בלם הזרימה: ממוצע ההודעות שלא הותאמו שמעליו הבלם נעצר', 'D9.6 (theta = 0.5)'),
    'flow.window_s': ('float', 600., 60., 7200., 'שימור זרימה: חלון השווי המתגלגל בשניות', 'M5 (b) / D8.3 (600 s)'),
    'flow.k_slack': ('int', 2, 0, 50, 'שימור זרימה: פקודות-בת נוספות מעבר לנגזר ממסלול הקוד (שליחות חוזרות אחרי דחייה)', 'M5 (b) k from the code path; D8.3 (2 re-sends)'),
    'flow.turnover_m': ('float', 2., 1., 20., 'תקרת המחזור היומי: פי כמה מהמוסבר', 'M5 (c) m = 2'),
    'flow.turnover_k_lots': ('float', 4., 0., 1000., 'תקרת המחזור היומי: כמה מנות מינימום מעבר למוסבר', 'M5 (c) k_lots (PREREG; no design value: 4 [?])'),
    'headroom.grace_s': ('float', 300., 0., 7200., 'השומר: כמה שניות אחרי שהמבצע סיים את הסנכרון הראשון לפני שפקודה בלי רישום נחשבת', 'M6 (default 5 minutes [?])'),
    'headroom.apply_s': ('float', 120., 10., 3600., 'השומר: כמה שניות המבצע מקבל ליישם דרישה לפני שהשומר מבטל קניות בעצמו', 'M6 (2 minutes)'),
    # V0.11 stage 2, the third fix round of S2A and S2B: the owner's cap (live.safety.cap_unknown_waits, cap_core_first)
    'cap.decision_max_s': ('float', 600., 60., 3600., 'תקרת החשיפה: מאיזה גיל (שניות) החלטה של רשות הסיכון כבר לא נחשבת אמירה על התקרה עכשיו (בדיקה 9 והמרווח, במתגים שלהן)', 'M6 / D9.5 (two bars, the owner session 2026-12-24)'),
    'cap.ask_s': ('float', 30., 5., 600., 'תקרת החשיפה: כל כמה שניות לכל היותר המבצע מבקש החלטה חדשה כשהסכום של התקרה לא ידוע (הבקשה הראשונה מיד)', 'M6 (no design value; 30 s [?])'),
    'cap.core_wait_s': ('float', 120., 0., 900., 'תקרת החשיפה: כמה שניות לכל היותר פקודה של הליבה ממתינה לאישור הביטול של קניית הטווח שהיא קודמת לה', 'M6 (no design value; 120 s = S0-10 lost [?])'),
    # V0.11 stage 2, batch S2C (B4). M8: the transit bound is the exchange's own window for an order's timestamp (30 s, trade.cex.io/docs) plus room for a
    # clock that is off; the exit's wait is S0-10's lost threshold; both uncalibrated until their pre-registered tests (REL-H8V, PAT-H12V) ran
    'send.transit_s': ('float', 60., 30., 900., 'שליחה חוזרת: כמה שניות אחרי השליחה פקודה עוד יכולה להגיע לבורסה (הבורסה דוחה פקודה שחותמת הזמן שלה בת יותר מ-30 שניות); רק אז "לא נמצאה" פירושו שאינה', 'D8.4 (transit bound); CEX.IO docs: a 30,000 ms timestamp window'),
    'send.n_unknown_exit_s': ('float', 120., 60., 900., 'שליחה חוזרת: אחרי כמה שניות בלי תשובה מכירה יוצאת פעם נוספת', 'M8 rule 2b (PREREG N_unknown_exit, default 120 = S0-10)'),
    'send.t_unknown_min': ('float', 10., 1., 1440., 'מצבי פקודה: אחרי כמה דקות קנייה שהתוצאה שלה לא ידועה הייתה מעבירה את המסלול להקטנה בלבד', 'M8 rule 5 (N minutes: no design value; 10 [?])'),
    'send.lookup_points': ('float', 66., 20., 150., 'תקציב הבדיקות: כמה מ-200 הנקודות לדקה של המפתח רשאיות בדיקות של פקודות (קריאה חוזרת אחרי סיום, חיפוש פקודה שלא נענתה) לקחת, כדי ששליחת יציאה לא תחכה להן', 'M8 (a third of the key; a lookup is 2 calls of 5 points)'),
    'send.cash_tol_pct': ('float', 2., .1, 10., 'שליחה חוזרת: בכמה אחוזים, לכל צד, עליית הדולרים יכולה להיות שונה ממה שמכירה שלא נמצאה הייתה מביאה במחירים של זמנה, כדי שהיא תיחשב לבוצעה (הביטקוין שלה חסר בבורסה)', 'M8 (no design value; 2% [?])'),
    'send.old_fill_wait_s': ('float', 1800., 900., 86400., 'מילוי ישן מלפני ההפעלה שהיתרה עוד לא מראה: כמה שניות הרישום שלו ממתין לפני שהוא נרשם לפי התשובה של הבורסה על הפקודה, עם הודעה (הארכיון של הבורסה יכול לאחר, והבוט עצמו מחכה 15 דקות לפני שפקודה נחשבת לאבודה); כל עוד פקודה בלי תשובה יכולה להסתיר אותו, עד פי ארבעה מזה. יציאות לא מחכות לו', 'M8 (no design value; twice the 900 s after which the bot calls an order lost [?])'),
    'send.exit_points': ('float', 30., 10., 100., 'תקציב הבדיקות: כמה מ-200 הנקודות לדקה של המפתח נשארות פנויות ליציאות עצמן (קריאת יתרה היא 5 נקודות, שליחה היא 1): כשהן קצרות נבדקת בכל צעד רק הפקודה הראשונה בתור, והשאר בצעדים הבאים', 'M8 (no design value; 30 = two balance reads, one lookup with its archive read and ten sends [?])'),
    'envelope.delta_lots': ('float', 1., 0., 100., 'המעטפת: כמה מנות מינימום מסלול שאישרת רשאי לסטות מ-V7ns', 'M9 rule 2 (live-small default: one lot; REL-R6)'),
    'envelope.approval_days': ('float', 30., 1., 365., 'המעטפת: כמה ימים אישור של מסלול בתוקף', 'M9 / T3 (the renewal list uses 30 days [?])'),
    'envelope.turn_max': ('float', 1., .05, 20., 'המעטפת: כמה מסלול רשאי להזיז את היעד ביום (חלק מהחשבון)', 'M9 rule 6 (the throttle: no design value; 1.0 [?])'),
    'sleeve_ctl.exc_n': ('int', 3, 1, 1000, 'בקר מסלול: כמה תקלות בחלון מעבירות אותו להקטנה בלבד', 'T1 (R = 3)'),
    'sleeve_ctl.exc_window_s': ('float', 600., 10., 86400., 'בקר מסלול: חלון התקלות בשניות', 'T1 (T = 10 minutes)'),
    'sleeve_ctl.clear_s': ('float', 900., 0., 86400., 'בקר מסלול: כמה זמן בלי תקלות לפני חזרה לבד', 'M3 T_clear (15 minutes [?])'),
    'sleeve_ctl.n_resume': ('int', 2, 0, 100, 'בקר מסלול: כמה חזרות לבד ב-24 שעות', 'M3 N_resume (2 [?])'),
    'sleeve_ctl.cost_sr': ('float', .13, .01, 5., 'בקר מסלול: גבול העלות הנמדדת בנקודות שארפ לשנה', 'T1 (BKS-R9)'),
    'sleeve_ctl.budget_harvest': ('float', 0., 0., 1e6, 'תקציב הפסד של הקציר בדולרים (0 = לא נקבע)', 'T1 (unset until the owner sets it, C10)'),
    'sleeve_ctl.budget_swing': ('float', 0., 0., 1e6, 'תקציב הפסד של התנודה הקצרה בדולרים (0 = לא נקבע)', 'T1 (unset, C10)'),
    'sleeve_ctl.budget_lab': ('float', 0., 0., 1e6, 'תקציב הפסד של כללי המעבדה בדולרים (0 = לא נקבע)', 'T1 (unset, C10)'),
    'harm.c': ('float', 100., 1., 10000., 'שומר הנזק: קבוע התערובת של ה-e-process', 'PREREG-2 O1(b) (c = 100)'),
    'harm.alpha': ('float', .05, .001, .5, 'שומר הנזק: אזעקה כש-e מגיע ל-1/alpha', 'PREREG-2 O1(b) (e >= 20)'),
    'harm.n_min': ('int', 28, 5, 1000, 'שומר הנזק: מאיזה יום פעיל אפשר להתריע', 'PREREG-2 O1(b) (day 28)'),
    'harm.pages_year': ('int', 6, 0, 365, 'שומר הנזק: כמה הודעות לטלפון בשנה, לכל השומרים יחד', 'T5 (at most 6 pages a year)'),
    # V0.11 stage 2, batch S2D (B5). Every value is the design's; X1's thresholds are D10.1's, tested on 2014-2025 (6.3 false alarms a year)
    # V0.11 stage 2, batch S2E. The first four are P0-C1's own pass rule (PREREG-2), 'plan_sd_bp' its planning value until P0-C1 has measured it
    'twin.daily_bp': ('float', 5., .1, 1000., 'תאום: ההפרש היומי המותר מהאמיתי, בנקודות בסיס מהחשבון', 'PREREG-2 P0-C1 (5 bp)'),
    'twin.day_share': ('float', .95, .5, 1., 'תאום: באיזה חלק מהימים ההפרש צריך להיות בתוך המותר', 'PREREG-2 P0-C1 (95% of days)'),
    'twin.te_pts': ('float', .5, .01, 50., 'תאום: ההפרש המצטבר המותר, בנקודות אחוז לחודש', 'PREREG-2 P0-C1 (0.5 points a month)'),
    'twin.days': ('int', 90, 5, 1000, 'תאום: כמה ימים של שתי הסדרות לפני פסק דין', 'PREREG-2 P0-C1 (90 days)'),
    'twin.plan_sd_bp': ('float', 5., .1, 1000., 'תאום: פיזור ההפרש היומי לתכנון, עד שיימדד', 'PREREG-2 P0-C2 (planning value 5 bp of equity a day)'),
    'twin.gap_min': ('float', 30., 1., 1440., 'תאום: הפסקה ארוכה מזו (דקות) במחירים היא יום בלי שתי הסדרות', 'S2E (no design value; 30 [?])'),
    'twin.dense_fills': ('int', 200, 20, 100000, 'תאום: מכמה מילויים של המסלול עצמו מודל המילוי נלקח מהם', 'PREREG-2 section 10 (calibrate where data are dense; 200 [?])'),
    'twin.save_s': ('float', 60., 5., 3600., 'תאום: כל כמה שניות הספרים שלו נשמרים', 'S2E (no design value; 60 [?])'),
    # V0.11 stage 2, batch S2F: the glide's 0.75 and 36 months are D1.4's registered definition (goalcards.py) and the band's numbers are B7.5's (bandpid.SPEC): no parameters
    'band_pid.late_s': ('float', 900., 60., 3600., 'הפס השני ל-4 שעות: תוך כמה שניות מתחילת השעה הוא חייב להירשם כדי להיות רשומה קדימה', 'S2F (no design value; 900 [?])'),
    'slo.pages_year': ('int', 6, 0, 365, 'התחייבויות: כמה התראות מיידיות בשנה, לכל הסוגים יחד', 'X3 (c) (at most 6 pages a year)'),
    'slo.plan_applied_target': ('float', .995, .5, .9999, 'התחייבויות: שיעור הנרות שהתוכנית שלהם מיושמת תוך 60 שניות', 'X3 (b) (99.5%, to be set from measured data)'),
    'slo.min_bad': ('int', 3, 1, 100, 'התחייבויות: כמה נרות מאחרים בחלון הקצר לפני התראה', 'X3 (one late bar never pages; 3 [?])'),
    'slo.postmortem_share': ('float', .2, .01, 1., 'התחייבויות: איזה חלק מתקציב 4 השבועות באירוע אחד דורש סיכום עם פעולה', 'X3 (b) (20%)'),
    'slo.step_ok_s': ('float', 300., 60., 3600., 'התחייבויות: כמה שניות אחרי הצעד התקין האחרון של המבצע הדופק עוד נשלח', 'X3 (a) (5 minutes [?])'),
    'dq.xv_k': ('float', 8., 2., 50., 'איכות נתונים: קפיצה מול Binance, פי כמה מהפיזור הרגיל', 'D10.1 check a'),
    'dq.xv_floor': ('float', .03, .001, .5, 'איכות נתונים: קפיצה מינימלית מול Binance (חלק מהמחיר)', 'D10.1 check a'),
    'dq.rep_n': ('int', 10, 3, 240, 'איכות נתונים: כמה נרות זהים ברצף', 'D10.1 check b'),
    'dq.stale_min': ('int', 30, 5, 720, 'איכות נתונים: כמה דקות בלי שינוי מחיר', 'D10.1 check c'),
    'dq.stale_move': ('float', .005, .0005, .2, 'איכות נתונים: התנועה ב-Binance שבזמן שלה המחיר קפוא', 'D10.1 check c'),
    'dq.day_min_frac': ('float', .95, .1, 1., 'איכות נתונים: איזה חלק מהדקות של יום צריך להיות', 'D10.1 check d'),
    'dq.cm_jump': ('float', 5., 1.5, 100., 'איכות נתונים: קפיצה בעמודת on-chain מול חציון 7 ימים (פי כמה)', 'D10.1 check e'),
    'dq.cm_stale_cols': ('int', 5, 1, 50, 'איכות נתונים: כמה עמודות on-chain שחוזרות על עצמן', 'D10.1 check e'),
    'dq.cm_age_days': ('float', 4., 1., 60., 'איכות נתונים: גיל מרבי של שורת ה-on-chain האחרונה (ימים)', 'X1 (4 days stale)'),
    'collect.alarm_frac': ('float', .5, .05, .95, 'איסוף: אחרי איזה חלק מהזמן שהספק שומר נתון שלא נאסף הוא שורה בסיכום היומי', 'X5 (50% of the window)'),
    'collect.alarm_last_frac': ('float', .75, .1, .98, 'איסוף: אחרי איזה חלק מהזמן שהספק שומר יוצאת הודעה אחת לטלפון על כל האיסופים שמאחרים', 'S2D fix round (75% of the window)'),
    'collect.disk_floor_gb': ('float', 5., 0., 500., 'איסוף: מתחת לכמה ג׳יגה פנויים בדיסק נמחקות ההקלטות הישנות (אחרי שנשמרו הסיכומים)', 'X5 (a free-disk floor; 5 [?])'),
    'drills.every_days': ('float', 30., 1., 365., 'תרגיל שחזור: כל כמה ימים', 'X3 (d) (monthly)'),
    'security.attest_days': ('float', 90., 1., 365., 'אבטחה: כל כמה ימים מאשרים שוב את הרשאות המפתח', 'X7 S1 (90 days)'),
    'security.grace_days': ('float', 7., 0., 90., 'אבטחה: כמה ימי אזהרה לפני שהחשבון היה עובר להקטנה בלבד', 'X7 S1 (7 days)'),
    'sentinel.z': ('float', 11.5, 3., 50., 'זקיף הקפיצות: הסף של התנועה ב-5 דקות חלקי התנודתיות הצפויה', 'D13.2 (theta* = 11.50; read as about 11-12)'),
}

# ---------------------------------------------------------------- live.safety: numbers and enums (bools are read from livebot)
# key: (type, lo, hi, zero_off, risk, deny)
LIVE_NUM = {
    'exit_hold_s': ('float', 0., 3600., True, None, False), 'fee_min_fills': ('int', 1, 1000, False, None, False),
    'halt_cancel_max_gap_s': ('float', 0., 3600., True, None, False), 'twin_slack_s': ('float', 0., 3600., True, None, False),
    'plan_max_age_s': ('float', 60., 86400., True, 'up', True), 'px_max_age_s': ('float', 10., 86400., True, 'up', True),
    'swing_max_share': ('float', 0., 1., False, 'up', False), 'lab_share_cap': ('float', 0., 1., False, 'up', False),
    'min_buffer': ('float', 1., 5., False, None, False), 'core_band': ('float', 0., .2, False, None, True), 'core_band_min_usd': ('float', 0., 1e6, False, None, True),
    'cliff_alert_usd': ('float', 0., 1e7, False, None, False), 'chase_gtd_h': ('float', .1, 48., False, None, False),
    'kill_orders_h': ('int', 1, 1000, False, 'up', True), 'kill_rejects_30m': ('int', 1, 1000, False, 'up', True),
    'stale_hold_s': ('float', 60., 86400., False, 'down', False), 'old_fill_h': ('float', .5, 720., False, None, False), 'gap_flow_h': ('float', .5, 720., False, None, False),
    'hv_release_h': ('float', 0., 720., False, None, False), 'hv_release_paused_h': ('float', 0., 720., False, None, False),
    'state_gen_s': ('float', 30., 86400., False, None, False), 'lost_hold_h': ('float', .1, 168., False, 'down', True), 'lost_watch_days': ('float', 1., 90., False, 'down', False),
    'state_gen_hold_min': ('float', 0., 1440., False, 'down', True), 'expect_lift_h': ('float', .1, 720., False, 'down', False),
    'daycap_sell_x': ('float', 0., 100., True, None, False), 'step_fail_alert_n': ('int', 0, 1000, True, None, False),
    'loss_stop_pct': ('float', .1, 100., False, 'up', True), 'loss_stop_min_usd': ('float', 0., 1e6, False, 'up', True),
}
LIVE_ENUM = {'quote_policy': (('current', 'inside_peg'), None, False), 'loss_stop': (('off', 'shadow', 'on'), 'mode', True),
             # V0.11 stage 2 (S2F second fix round, S2F-N1): only 'on' stops more; 'off' and 'shadow' do the same with money
             'expect_perf_base': (('off', 'shadow', 'on'), 'modecut', True),
             # V0.11 stage 1 (H61, task 61): paper ladders only, so no direction of money risk and no denial; 'on' is not a value in this version
             # (the softened gate reaches real money only through a proposal the owner approved)
             'hv_buy_shadow': (('off', 'shadow'), None, False), 'hv_soft_gate': (('off', 'shadow'), None, False)}
# boolean live switches whose ON state can deny or delay an entry (the rest only record, fix a measurement, or protect an exit)
LIVE_DENY = {'plan_max_age_s', 'px_max_age_s', 'swing_needs_confirm', 'lab_needs_confirm', 'twin_guard', 'risk_gate', 'lessons_gate', 'alloc_gate', 'dq_clock_entry_only',
             'resume_needs_kind', 'mode_halt_pending', 'core_v006', 'core_room_open_buys', 'cap_all_sleeves', 'cap_core_first', 'cap_unknown_waits', 'kill_switch', 'hv_test_gate', 'state_unreadable_halt', 'wal_place', 'lost_hold', 'state_gen_hold', 'one_gate',
             'twin_entry_always', 'fit_min', 'plan_parts_gate', 'guards_failclosed', 'hv_reserve', 'hv_reserve_band', 'sync_gate', 'sync_isolate', 'cap_min_floor', 'old_fill_guard',
             'net_orders', 'churn_alert', 'manual_sell_free', 'daycap_sell_rejects', 'halt_phrases', 'dq_pause', 'no_min_flip'}
# switches whose ON state raises risk (turning them on needs the reason, not turning them off)
LIVE_RISK_ON = {'swing_real', 'expect_lift', 'hv_release_gate', 'manage_manual'}
# the switches the executor reads with self.safe() that were never declared (deferred E45): default, Hebrew
LIVE_EXTRA = {
    'sync_gate': (True, 'קריאת הפקודות מהבורסה שנכשלה בצעד: אין קנייה חדשה בצעד הזה (יציאות ממשיכות)'),
    'sync_isolate': (True, 'כשל בקריאת פקודה אחת לא מפיל את כל הסנכרון של הצעד'),
    'fills_monotonic': (True, 'כמות מולאה של פקודה לא יורדת אחורה בספרים'),
    'manage_manual': (True, 'ביטקוין שקנית באתר נכנס למנה הידנית ומשם לליבה (שתמכור אותו כש-V7 יורד ל-0%)'),
    'own_capital': (True, 'כל מסלול מחשב את הגודל שלו מהון משלו ולא מכל החשבון'),
    'core_retry': (True, 'פקודת ליבה שנדחתה מנוסה שוב באותה החלטה'),
    'no_min_flip': (True, 'הליבה לא מעגלת לפקודה בגודל המינימום שמבטלת את הקודמת'),
    'halt_phrases': (None, 'עצירה מוסרת רק במשפט שלה (ברירת המחדל: רק במצב stop)'),
    'dq_pause': (True, 'איכות נתונים ירודה משהה כניסות חדשות'),
    'exec_auto': (True, 'מחקר הביצוע רשאי לקבוע את זמן ההמתנה של לימיט: אחרי אישור שלך (engine_safety.exec_propose), או לבד כשהוא כבוי. כבוי = תמיד chase_max_hours'),
    'hv_reject_backoff': (True, 'קציר: אחרי דחייה של הבורסה, ניסיון חוזר במרווח שגדל'),
    'hv_test_alert': (True, 'קציר: הודעה כשהמבחן שנקבע מראש מפסיק לעבור'),
    'under_target_alert': (True, 'הודעה כשהליבה מתחת ליעד של V7 זמן רב'),
    'core_resize_on_budget': (True, 'שינוי תקציב (כסף שחוזר מהקציר) משנה את גודל הליבה מיד'),
    'dd_flow_adjusted': (True, 'הירידה מהשיא נמדדת בלי הפקדות ומשיכות'),
    'scen_shadow': (True, 'מנוע התרחישים רץ בצל ליד הליבה (רישום בלבד)'),
    'test_sell_fallback': (True, 'בדיקת החיבור: אם קנייה לא אפשרית, נבדקת מכירה קטנה'),
}
# the margin account's own switches (margin.py MarginBot.safe; no page setter): default, Hebrew
MARGIN_EXTRA = {
    'auto_down_only': (True, "מרג'ין: מעבר לכסף אמיתי רק בלחיצה שלך (לא לבד)"), 'close_wait_read': (True, "מרג'ין: סגירה ממתינה לקריאה שמאשרת אותה"),
    'confirm_text': (True, "מרג'ין: הודעת האישור מפורטת"), 'dq_pause': (True, "מרג'ין: איכות נתונים ירודה משהה כניסות"),
    'fresh_checks': (True, "מרג'ין: הבדיקות לפני פתיחה נעשות על נתונים טריים"), 'leave_retry': (True, "מרג'ין: יציאה שנכשלה מנוסה שוב"),
    'open_confirm': (True, "מרג'ין: פתיחה נבדקת מול הבורסה"), 'plan_wait': (True, "מרג'ין: ממתין לתוכנית טרייה לפני פעולה"),
    'read_fail_close_n': (3, "מרג'ין: אחרי כמה קריאות כושלות ברצף הפוזיציה נסגרת"), 'read_fail_close_s': (0, "מרג'ין: אחרי כמה שניות של קריאות כושלות (0 = לא לפי זמן)"),
    'strict_parse': (True, "מרג'ין: תשובה של הבורסה שלא מובנת נדחית"),
    'plan_max_age_s': (0, "מרג'ין: אין פעולה חדשה כשהתוכנית ישנה מזה (0 = כבוי)"), 'px_max_age_s': (0, "מרג'ין: אין פעולה חדשה כשהמחיר החי ישן מזה (0 = כבוי)"),
    'risk_gate': (True, "מרג'ין: רשות הסיכון חוסמת כניסות"),
    # V0.11 stage 1 (MB1A fix round): the four margin.DEF['safety'] keys margin.py reads through its local alias S = self.safe (the first scan missed them)
    'caps_on_fresh_px': (True, "מרג'ין: תקרות ההפסד נבדקות על מחיר טרי גם כשהתוכנית ישנה"),
    'gone_reads': (3, "מרג'ין: אחרי כמה קריאות טריות ברצף בלי פוזיציה השורט שבספרים נחשב סגור (0 = קריאה אחת, 9.9.2)"),
    'halted_reconcile': (True, "מרג'ין: גם בעצירה הבוט משווה לבורסה (שורט שנסגר באתר נרשם)"),
    'open_timeout_s': (600, "מרג'ין: פתיחה שלא אושרה נמחקת רק בקריאה שנעשתה כך וכך שניות אחריה"),
}
MARGIN_NUM = {'read_fail_close_n': ('int', 1, 100, False, 'up', False), 'read_fail_close_s': ('float', 0., 86400., True, 'up', False),
              'plan_max_age_s': ('float', 60., 86400., True, 'up', True), 'px_max_age_s': ('float', 10., 86400., True, 'up', True),
              'gone_reads': ('int', 1, 100, True, 'down', True), 'open_timeout_s': ('float', 0., 86400., True, 'down', True)}
# the engine's switches read with ES() that ENGINE_V006 does not list (deferred E45 for the engine): default, Hebrew
ENGINE_EXTRA = {
    'arena': (True, 'הזירה ומחולל הכללים (מוקפא ב-freeze)'), 'attrib': (True, 'פירוק התשואה של החשבון מול V7'), 'autoresearch': (True, 'המחקר האוטומטי'),
    'bar_cache': (True, 'מטמון הנרות של המנוע'), 'cancel_on_exit': (True, 'ביטול קניות הבוט ביציאה מסודרת מהתוכנה'), 'combined_after_learner': (True, 'התחזית המשולבת אחרי הלומד'),
    'consensus': (True, 'לוח ההסכמה'), 'd_newday_bar': (True, 'יום חדש נסגר בנר הראשון שלו'), 'days_close_fix': (True, 'סגירת יום לפי השעון של הבורסה'),
    'decision_log': (True, 'יומן ההחלטות של כל נר'), 'dvol_bands': (True, 'רצועות התנודתיות המשתמעת'), 'exec_auto': (True, 'מחקר הביצוע עוסק בזמן ההמתנה של לימיט: מציע לך לשנות אותו (exec_propose), או משנה אותו לבד כש-exec_propose כבוי. כבוי = לא מציע ולא משנה'),
    'exec_propose': (True, 'V0.11: מחקר הביצוע רק מציע זמן המתנה אחר ללימיט, ואתה מאשר בדף הכללים: ארוך יותר נכנס לתוקף אחרי 24 שעות, קצר יותר מיד. כבוי = הבוט משנה אותו לבד כמו קודם, על פי הזמנים המתוקנים של המחקר'),
    'exit_cancel_wait_s': (30, 'כמה שניות ממתינים לביטולים ביציאה מהתוכנה'), 'f_fresh': (True, 'התחזית של הנר הזה גם כש-V4 נכשל'),
    'fail_counts_end': (True, 'מוני הכשלים מתאפסים בסוף הנר'), 'forecast_check_n': (36, 'כמה תחזיות נבדקות בכל בדיקה'), 'fsync_writes': (True, 'כתיבת קבצי מצב עד הדיסק'),
    'halt_parallel': (True, 'עצירה של כל החשבונות במקביל'), 'hb_loop_alert_s': (600, 'אחרי כמה שניות בלי התקדמות הדופק מודיע'), 'http_backlog': (64, 'תור החיבורים של השרת המקומי'),
    'liveness_watch': (True, 'שומר החיות של המשימות'), 'margin_find': (True, "חיפוש יומי של מפתח מרג'ין"), 'margin_paper_auto': (True, "מרג'ין עובר לנייר לבד אחרי הקריאה"),
    'margin_px_live': (True, "מרג'ין מקבל את המחיר החי"), 'margin_window_day_lock': (True, "חלון השורט נעול ליום"), 'merge_fast': (True, 'איחוד מהיר של ההיסטוריה'),
    'merge_view': (True, 'תצוגת האיחוד'), 'money_path_alert_s': (60, 'אחרי כמה שניות נתיב כסף איטי מדווח'), 'multi': (True, 'מטבעות נוספים (מוקפא ב-freeze)'),
    'onchain_default_migrate': (True, 'העברת ברירת המחדל של on-chain'), 'onchain_expected_change': (True, 'הודעה על שינוי צפוי ב-on-chain'), 'onchain_mode_alert': (True, 'הודעה על מצב on-chain'),
    'onchain_wait_start': (True, 'המתנה לנתוני on-chain בהפעלה'), 'one_instance': (True, 'מנוע אחד לכל תיקייה'), 'ops_task_limit_s': (120, 'מגבלת זמן למשימת תפעול'),
    'pace': (True, 'קצב ההרצות של החשבונות על נייר'), 'pre_money_label': (True, 'תווית "לפני נתיב הכסף" בנר'), 'prep_walk_cache': (True, 'מטמון ההכנה של הקציר'),
    'reconcile_same_onchain': (True, 'התאמה מול אותם נתוני on-chain'), 'replay': (True, 'ההיסטוריה המשוחזרת'), 'rt_lock': (True, 'נעילת המחיר החי'),
    'seed_v7_family': (True, 'נקודות פתיחה למשפחת V7'), 'super': (True, 'המפקח'), 'tg_queue_max': (200, 'אורך התור של טלגרם'), 'tg_retry': (True, 'ניסיון נוסף לשליחה בטלגרם'),
    'tls_os_check': (True, 'בדיקת תעודות HTTPS כמו מערכת ההפעלה'), 'view_budget_export_s': (25, 'זמן לתצוגה בייצוא'), 'view_budget_s': (2., 'זמן לתצוגה בבקשה רגילה'),
    'view_cache_routes': ([], 'תצוגות שנשמרות במטמון'), 'view_money_wait_s': (120, 'כמה שניות תצוגה ממתינה לנתיב הכסף'), 'view_ttl': ({}, 'גיל מרבי לכל תצוגה במטמון'),
    'view_workers': (2, 'חוטי חישוב של התצוגות'), 'ws_coalesce': (True, 'התראה אחת על ניתוק המחיר החי'), 'ws_down_alert_s': (60, 'אחרי כמה שניות ניתוק מדווח'),
    'x28_max_age_s': (900, 'גיל מרבי של תמונת 28 הטווחים'),
    # V0.11 stage 1 (MB1A fix round): read straight from conf at the engine's import (Windows only; the first scan looked for ES() and cfgv() only)
    'replace_retry': (True, 'ב-Windows: החלפת קובץ שנכשלה כי תוכנה אחרת תופסת אותו לרגע מנוסה שוב'),
}
ENGINE_NUM = {'exit_cancel_wait_s': ('float', 0., 600., True, None, False), 'forecast_check_n': ('int', 0, 10000, True, None, False), 'hb_loop_alert_s': ('float', 0., 86400., True, None, False),
              'http_backlog': ('int', 1, 4096, False, None, False), 'money_path_alert_s': ('float', 0., 86400., True, None, False), 'ops_task_limit_s': ('float', 1., 86400., False, None, False),
              'tg_queue_max': ('int', 0, 100000, True, None, False), 'view_budget_export_s': ('float', 0., 600., True, None, False), 'view_budget_s': ('float', 0., 600., True, None, False),
              'view_money_wait_s': ('float', 0., 3600., True, None, False), 'view_workers': ('int', 1, 16, False, None, False), 'ws_down_alert_s': ('float', 0., 86400., True, None, False),
              'x28_max_age_s': ('float', 0., 86400., True, None, False)}
ENGINE_JSON = {'view_cache_routes': list, 'view_ttl': dict}
ENGINE_DENY = {'twins_guard', 'failclosed_parts', 'one_down_only', 'gov_delay', 'gov_pre_check', 'startup_lock', 'one_instance', 'dq_pause'}
# the guardian (config.json "guardian"): default, type, lo, hi, Hebrew
GUARDIAN = {
    'on': (True, 'bool', None, None, 'השומר פועל'), 'stall_min': (20, 'float', 1., 1440., 'אחרי כמה דקות בלי החלטה השומר מבטל את קניות הבוט'),
    'dry': (False, 'bool', None, None, 'השומר רק רושם מה היה מבטל'), 'every_s': (60, 'float', 5., 3600., 'כל כמה שניות השומר בודק'),
    'watch_executor': (True, 'bool', None, None, 'השומר בודק גם את המבצע של כל חשבון'), 'money_ok': (True, 'bool', None, None, 'נר נחשב מוחלט רק כשהתוכנית לכסף אמיתי נבנתה'),
    'hb_needs_decision': (True, 'bool', None, None, 'דופק ישן אינו תקיעה כל עוד נכתבות תוכניות לכסף אמיתי'),
}
# ---------------------------------------------------------------- limits: the account's caps and the governance, each with its interpretation
# key: (type, default, lo, hi, zero_off, risk, deny, interp)
LIMITS = {
    'live.risk_dial': ('float', 1., .05, 1., False, 'up', False, 'חלק מהיעד של V7 שהליבה מחזיקה (1 = כל היעד); הורדה מקטינה את הליבה מיד'),
    'live.max_equity_usd': ('float', 0., 0., 1e9, True, 'up', True, 'ההון המרבי בדולרים שהבוט מנהל (0 = בלי תקרה); מעליו הקניות נחתכות'),
    'live.max_order_usd': ('float', 0., 0., 1e9, True, 'up', True, 'הגודל המרבי של פקודה אחת בדולרים (0 = בלי תקרה); לא חותך מכירה מתחת למינימום'),
    'live.max_orders_per_day': ('int', 30, 1, 1000, False, 'up', True, 'מספר הפקודות המרבי ביום UTC (מכירות לא נספרות כש-daycap_sells_free פועל)'),
    'live.price_check_pct': ('float', 2., .1, 50., False, 'up', True, 'מרחק מרבי באחוזים בין CEX.IO ל-Bitstamp; מעליו השהיה של כניסות'),
    'live.lab_trial_share': ('float', .1, 0., .5, False, 'up', False, 'החלק של החשבון לניסוי של כלל מעבדה'),
    'live.divergence_alert_pct': ('float', 3., 0., 100., False, None, False, 'פער מהתאום על נייר שמעליו יש התראה'),
    'live.reconcile_tolerance_pct': ('float', 1., 0., 100., False, 'up', False, 'פער מותר בין היתרה לספרים לפני עצירה'),
    'live.chase_minutes': ('float', 15., .05, 1440., False, None, False, 'כל כמה דקות לימיט מתומחר מחדש'),
    'live.chase_max_hours': ('float', 4., .01, 48., False, None, False, 'אחרי כמה שעות מרדף עובר למחיר מיידי'),
    'live.reprice_minutes': ('float', None, 1., 240., False, None, False, 'כל כמה דקות פקודת ליבה מתומחרת מחדש (ריק = לפי chase_minutes)'),
    'live.stop_arm_pct': ('float', 1.5, 0., 50., False, None, False, 'מרחק הדריכה של עצירה בבורסה באחוזים'),
    'live.shadow_usd': ('float', 100., 0., 1e9, False, None, False, 'היתרה של חשבון ההצללה'),
    'live.poll_sec': ('float', 10., .5, 3600., False, None, False, 'כל כמה שניות המבצע עושה צעד'),
    'governance.delay_h': ('float', 24., 0., 720., True, 'down', True, 'שינוי שמעלה סיכון נכנס לתוקף אחרי מספר זה של שעות וניתן לביטול עד אז (0 = מיד)'),
    'governance.retry_min': ('float', 30., 0., 1440., True, None, False, 'כמה דקות בקשה שהגיע זמנה מנוסה שוב'),
}
# ---------------------------------------------------------------- V0.11 stage 1, batch P58: the minimum-move policy and the tax profile (the rules page)
# move_policy.* is minmove.py's section (config.json "move_policy"); its risk is computed by minmove.loosens() from the decisions it moves
# (risk None here: the page asks minmove), except min_move_pct (a lower minimum move is a lower real-money floor: 'down').
# tax.profile: the owner's generic tax rule type, '' = not set yet ("set later"): the analyses stay generic. Generic rule types only, from
# the after-tax research note (gap_after_tax_goal_by_rule_type, "Rule types simulated"): no country is named or guessed here.
TAX_TYPES = {'': 'לא נקבע (ייקבע בהמשך): הניתוחים כלליים', 'T0': 'בלי מס', 'F20': 'מס שנתי אחיד 20% על רווח ממומש נטו, קיזוז הפסדים ללא הגבלה',
             'F40': 'מס שנתי אחיד 40% על רווח ממומש נטו, קיזוז הפסדים ללא הגבלה', 'X20': 'פטור מלא אחרי 365 יום; רווח קצר 20%; הפסד ארוך לא מקוזז',
             'X40': 'פטור מלא אחרי 365 יום; רווח קצר 40%; הפסד ארוך לא מקוזז', 'RR': 'שיעור מופחת אחרי 365 יום (40% קצר, 20% ארוך)',
             'B45|F20': 'סיווג מחדש: פעילות הבוט כהכנסה עסקית 45%; ההחזקה 20%', 'B45|X20': 'סיווג מחדש: הבוט 45%; ההחזקה בפטור אחרי שנה',
             'M45|F20': 'סימון לשוק לבוט (ממומש ולא ממומש) 45%; ההחזקה 20%', 'MS20': 'שניהם מסומנים לשוק, 20%', 'WL15': 'היטל על השווי (1.5% בשנה), בלי מס רווחים',
             'NO20': 'בלי קיזוז הפסדים: כל מימוש רווחי ממוסה 20%', 'NO40': 'בלי קיזוז הפסדים: כל מימוש רווחי ממוסה 40%'}
MOVE_HE = {
    'mode': ("התנועה המינימלית: מצב. off = העמלה קובעת (שלב 0); shadow = העמלה קובעת ונרשם מה התנועה המינימלית הייתה משנה; on = התנועה המינימלית קובעת; "
             "measured = העלות שנמדדה קובעת (עמלות המילויים, ולא פחות מעלות הלוך ושוב של costs.py), ולא פחות מ-0.25%. יעד הליבה של V7 לא משתנה"),
    'min_move_pct': 'התנועה המינימלית באחוזים (0.5): רצפת יעד המכירה של הקציר ושל התנועה הקצרה, והסף של דוח הפספוסים ושל שער העלות, כשהמדיניות פעילה',
    'measured_fallback_pct': 'במצב "עלות נמדדת": הסף באחוזים כשאין עדיין עמלה שנמדדה במילויים, והסף הנמוך ביותר שהעלות הנמדדת יכולה לתת (0.25)'}


def _move():
    import minmove as MM
    out = {}
    out['move_policy.mode'] = _e('move_policy.mode', 'move', 'mode', MM.DEF['mode'], MOVE_HE['mode'], values=MM.MODES, risk=None, deny=True,
                                 off_means='העמלה קובעת כל החלטה כמו בשלב 0 (2 × עמלה + 0.3% בקציר, 0.51% בדוח הפספוסים, 0.55% בשער העלות)', since=NOW_V, expires='V0.13')
    for k in ('min_move_pct', 'measured_fallback_pct'):
        lo, hi = MM.BOUNDS[k]
        out['move_policy.' + k] = _e('move_policy.' + k, 'move', 'float', MM.DEF[k], MOVE_HE[k], lo=lo, hi=hi, risk='down', deny=True, since=NOW_V, expires='V0.13', interp=MOVE_HE[k],
                                     off_means='בשימוש רק כשהמצב on או measured')
    out['tax.profile'] = _e('tax.profile', 'tax', 'enum', '', 'פרופיל המס: סוג כלל כללי (לא מדינה). ריק = ייקבע בהמשך, והניתוחים נשארים כלליים', values=tuple(TAX_TYPES), risk=None, deny=False,
                            off_means='ריק = לא נקבע: הניתוחים כלליים', since=NOW_V)
    return out


_CACHE = {}


def _num(v):
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): x = float(v)
    elif isinstance(v, str):
        try: x = float(v.strip())
        except Exception: return None
    else: return None
    return x if math.isfinite(x) else None


def _e(key, scope, type_, default, he, lo=None, hi=None, zero_off=False, values=None, risk='off', deny=False, off_means=None, since=None, expires=None, interp=None, json_t=None, uncal=False):
    return dict(key=key, scope=scope, type=type_, default=default, he=he, lo=lo, hi=hi, zero_off=zero_off, values=values, risk=risk, deny=deny,
                off_means=off_means or 'כבוי = ההתנהגות של הגרסה שלפני המתג', since=since, expires=expires, interp=interp, json_t=json_t, uncal=bool(uncal))


def _off_means(he):
    """the "off = ..." part of a switch's own Hebrew text (V006_SAFE writes it as 'כבוי = V0.10'), else None. V0.11 FINB (S2C-B7): the clause that says it ('כבוי =' or
    'כבוי:', not the first time the word is written), up to its end: the closing bracket of a bracket opened inside it stays, one opened before it ends it"""
    m = re.search(r'(?<!\w)כבוי\s*[=:]', str(he or '')); d = 0
    if not m: return None
    t = str(he)[m.start():]
    for i, c in enumerate(t):
        d += (c == '(') - (c == ')')
        if d < 0: t = t[:i]; break
    return t.strip()


def set_engine_switches(d):
    """the engine gives its ENGINE_V006 at its start (no parse of its own source then)"""
    _CACHE['engine_src'] = {str(k): str(v) for k, v in (d or {}).items()}; _CACHE.pop('engine', None)


def engine_switches(path=None):
    """ENGINE_V006 of engine.py, read from its source (no import: the engine starts threads and opens ports when imported)"""
    if path is None and _CACHE.get('engine_src'): return dict(_CACHE['engine_src'])
    p = path or os.path.join(HERE, 'engine.py'); out = {}
    try: t = ast.parse(open(p, encoding='utf-8').read())
    except Exception: return out
    for n in ast.walk(t):
        kws = None
        if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'ENGINE_V006' for x in n.targets) and isinstance(n.value, ast.Call): kws = n.value.keywords
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'update' and isinstance(n.func.value, ast.Name) and n.func.value.id == 'ENGINE_V006': kws = n.keywords
        for k in kws or []:
            if k.arg and isinstance(k.value, ast.Constant): out[k.arg] = str(k.value.value)
    return out


def _live():
    import livebot as LB
    R = {}
    for k, d in (LB.DEF.get('safety') or {}).items(): R[k] = (d, None)
    for k, (d, he) in LB.V006_SAFE.items(): R[k] = (d, he)
    for k, (d, he) in LIVE_EXTRA.items(): R.setdefault(k, (d, he))
    out = {}
    for k, (d, he) in R.items():
        he = he or LIVE_EXTRA.get(k, (None, None))[1] or k
        name = 'live.safety.' + k; om = _off_means(he)
        if k in LIVE_ENUM:
            vals, kind, deny = LIVE_ENUM[k]
            out[name] = _e(name, 'live', 'mode' if kind in ('mode', 'modecut') else 'enum', d, he, values=vals, risk={'mode': 'down', 'modecut': 'modecut'}.get(kind), deny=deny, off_means=om)
        elif k in LIVE_NUM:
            t, lo, hi, zo, risk, deny = LIVE_NUM[k]
            out[name] = _e(name, 'live', t, d, he, lo=lo, hi=hi, zero_off=zo, risk=risk, deny=deny or k in LIVE_DENY, off_means=om)
        else:
            out[name] = _e(name, 'live', 'bool', d, he, risk='on' if k in LIVE_RISK_ON else 'off', deny=k in LIVE_DENY, off_means=om,
                           since=NOW_V if k in LIVE_EXTRA and k not in (LB.DEF.get('safety') or {}) and k not in LB.V006_SAFE else None)
    return out


def _engine():
    out = {}
    for k, he in engine_switches().items():
        out['engine_safety.' + k] = _e('engine_safety.' + k, 'engine', 'bool', True, he, risk='off', deny=k in ENGINE_DENY, off_means=_off_means(he))
    for k, (d, he) in ENGINE_EXTRA.items():
        name = 'engine_safety.' + k
        if name in out: continue
        if k in ENGINE_NUM:
            t, lo, hi, zo, risk, deny = ENGINE_NUM[k]; out[name] = _e(name, 'engine', t, d, he, lo=lo, hi=hi, zero_off=zo, risk=risk, deny=deny, since=NOW_V)
        elif k in ENGINE_JSON: out[name] = _e(name, 'engine', 'json', d, he, risk=None, json_t=ENGINE_JSON[k].__name__, since=NOW_V)
        else: out[name] = _e(name, 'engine', 'bool', d, he, risk='off', deny=k in ENGINE_DENY, since=NOW_V)
    return out


def _small():
    out = {}
    for k, (vals, d, deny, om, he) in ENFORCE.items():
        md_ = set(vals) <= set(MODES)                # V0.11 S2A: integrity_mode (stage0 / reducing) is an enum with no off-shadow-on direction
        out['enforce.' + k] = _e('enforce.' + k, 'enforce', 'mode' if md_ else 'enum', d, he, values=vals, risk=('modeup' if k in ENFORCE_RISK_ON else 'modecut' if k in ENFORCE_CUTS_ON else 'down') if md_ else None, deny=deny, off_means=om, since=NOW_V, expires='V0.13')
    for k, (t, d, lo, hi, he, src) in PARAMS.items():           # V0.11 S2A: the design's defaults, uncalibrated until PREREG fixes them
        out['param.' + k] = _e('param.' + k, 'param', t, d, he, lo=lo, hi=hi, risk=None, deny=False, since=NOW_V, expires='V0.13', interp=f'{he} ({src}; לא מכויל: ברירת המחדל של התכנון)',
                               off_means='פרמטר, לא מתג: הערך של התכנון עד שהכיול שנרשם מראש קובע אותו', uncal=True)
    for k, (d, t, lo, hi, he) in GUARDIAN.items():
        out['guardian.' + k] = _e('guardian.' + k, 'guardian', t, d, he, lo=lo, hi=hi, risk=('on' if k == 'dry' else 'off') if t == 'bool' else 'up' if k == 'stall_min' else None)
    for k, (d, he) in MARGIN_EXTRA.items():
        name = 'margin.safety.' + k
        if k in MARGIN_NUM:
            t, lo, hi, zo, risk, deny = MARGIN_NUM[k]; out[name] = _e(name, 'margin', t, d, he, lo=lo, hi=hi, zero_off=zo, risk=risk, deny=deny, since=NOW_V)
        else: out[name] = _e(name, 'margin', 'bool', d, he, risk='off', deny=k in ('dq_pause', 'risk_gate'), since=NOW_V)
    for k, (t, d, lo, hi, zo, risk, deny, it) in LIMITS.items():
        out[k] = _e(k, 'limit', t, d, it, lo=lo, hi=hi, zero_off=zo, risk=risk, deny=deny, interp=it, off_means='אין מתג: גבול, ערך בלבד')
    try: out.update(_move())                      # V0.11 stage 1 (P58)
    except Exception: pass
    return out


def registry(scope=None):
    """every declared switch and limit: {full key: entry}. scope: 'live', 'engine', 'enforce', 'guardian', 'margin', 'limit' (None: all)"""
    if 'small' not in _CACHE: _CACHE['small'] = _small()
    R = dict(_CACHE['small'])
    if scope in (None, 'live'):
        if 'live' not in _CACHE: _CACHE['live'] = _live()
        R.update(_CACHE['live'])
    if scope in (None, 'engine'):
        if 'engine' not in _CACHE: _CACHE['engine'] = _engine()
        R.update(_CACHE['engine'])
    return R if scope is None else {k: v for k, v in R.items() if v['scope'] == scope}


def spec(key):
    """one key's declaration. V0.11 stage 1 (MB1A fix round): a key of the small sections (enforce, guardian, margin, the limits, move_policy,
    tax) is looked up in them alone: the first round built the whole registry for it, so the guardian (the independent second process) imported
    the executor (livebot and its exchange modules) and parsed engine.py to check its own 7 settings, and a broken executor module silently
    turned the guardian's check off."""
    if key.startswith('live.safety.'): return registry('live').get(key)
    if key.startswith('engine_safety.'): return registry('engine').get(key)
    if 'small' not in _CACHE: _CACHE['small'] = _small()
    return _CACHE['small'].get(key)


def live_keys(): return {k[len('live.safety.'):] for k in registry('live')}


def validate(key, value):
    """dict(ok, value) with the value in its declared type, or dict(ok=False, code, error). Codes: unknown, bad_type, bad_value, not_yet."""
    e = spec(key)
    if e is None: return dict(ok=False, code='unknown', error='מתג לא מוכר')
    t = e['type']; nm = key.rsplit('.', 1)[-1]
    if t == 'bool':
        if isinstance(value, bool): return dict(ok=True, value=value)
        if isinstance(value, int) and value in (0, 1): return dict(ok=True, value=bool(value))
        if isinstance(value, str) and value.strip().lower() in ('true', 'on', '1', 'false', 'off', '0'): return dict(ok=True, value=value.strip().lower() in ('true', 'on', '1'))
        if value is None and e['default'] is None: return dict(ok=True, value=None)
        return dict(ok=False, code='bad_type', error=f'{nm}: ערך לא חוקי (מתג כן/לא)')
    if t in ('mode', 'enum'):
        v = str(value).strip() if isinstance(value, str) else value
        if v in (ENFORCE_NOT_YET.get(nm) or ()) and key.startswith('enforce.'): return dict(ok=False, code='not_yet', error=f'{nm}: הערך {v} ייבנה בשלב מאוחר יותר')
        if v not in (e['values'] or ()): return dict(ok=False, code='bad_value', error=f"{nm}: ערך לא מוכר (אחד מ: {', '.join(e['values'] or ())})")
        return dict(ok=True, value=v)
    if t == 'json':
        want = list if e.get('json_t') == 'list' else dict
        return dict(ok=True, value=value) if isinstance(value, want) else dict(ok=False, code='bad_type', error=f'{nm}: ערך לא חוקי')
    x = _num(value)
    if x is None:
        if value is None and e['default'] is None: return dict(ok=True, value=None)
        return dict(ok=False, code='bad_type', error=f'{nm}: ערך לא חוקי (מספר)')
    if t == 'int':
        if abs(x - round(x)) > 1e-9: return dict(ok=False, code='bad_type', error=f'{nm}: מספר שלם בלבד')
        x = int(round(x))
    if e.get('zero_off') and x == 0: return dict(ok=True, value=x)
    lo, hi = e.get('lo'), e.get('hi')
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        rng = f'{lo:g} עד {hi:g}' + (' (או 0 = כבוי)' if e.get('zero_off') else '')
        return dict(ok=False, code='bad_value', error=f'{nm}: {x:g} מחוץ לטווח ({rng})')
    return dict(ok=True, value=x)


def _rank(e, v):
    """a number on the 'looser' axis of a switch: a bigger rank is looser (more risk). None: not comparable."""
    t = e['type']; r = e.get('risk')
    if t == 'bool':
        if v is None: return None
        b = 1. if v else 0.
        return (1. - b) if r == 'off' else b if r == 'on' else None
    if t == 'mode':
        if v not in MODES: return None
        return float(2 - MODES.index(v)) if r == 'down' else float(MODES.index(v) == 2) if r == 'modeup' else float(MODES.index(v) != 2) if r == 'modecut' else None          # (S2E: 'off' and 'shadow' do the same with money; only 'on' leaves risk in)
    x = _num(v)
    if x is None or r not in ('up', 'down'): return None
    if e.get('zero_off') and x == 0: return math.inf          # 0 = no cap / off: the loosest
    return x if r == 'up' else -x


def loosens(key, cur, new):
    """True when moving key from cur to new raises risk (a safety switch off, a cap up, a mode down): needs a reason, and with
    enforce.switch_gov on, the governance delay"""
    e = spec(key)
    if e is None: return False
    a, b = _rank(e, cur), _rank(e, new)
    return a is not None and b is not None and b > a


def has_direction(key):
    """V0.11 stage 1 (P58 fix round): the rule declares which way raises risk (a bool's risk 'on' / 'off', a mode's 'down', a number's 'up' /
    'down'); a rule without one (core_band, min_buffer, quote_policy, a time or a size) cannot be judged by loosens(), so the rules page makes
    a change of it wait as one that raises risk"""
    e = spec(key) or {}; t = e.get('type'); r = e.get('risk')
    return bool((t == 'bool' and r in ('on', 'off')) or (t == 'mode' and r in ('down', 'modeup', 'modecut')) or (t in ('int', 'float') and r in ('up', 'down')))


def same_value(a, b):
    """the same value (numbers compared as numbers: 6 and 6.0)"""
    if a == b: return True
    x, y = _num(a), _num(b)
    return x is not None and y is not None and x == y and not isinstance(a, bool) and not isinstance(b, bool)


def check_values(prefix, values):
    """the values of one section that fail their declaration: [(key, value, code, error)]; nothing is changed"""
    out = []
    for k, v in (values or {}).items():
        if str(k).startswith('_'): continue
        e = spec(prefix + str(k))
        if e is None: continue
        r = validate(prefix + str(k), v)
        if not r['ok']: out.append((str(k), v, r['code'], r['error']))
    return out


def mode(enf, key):
    """an enforce key's value from a config 'enforce' section (a missing or unknown value: the declared default; V0.11 S2A: a value this
    build reserves for a later batch, ENFORCE_NOT_YET, is read as the default too, so a hand-edited config cannot switch it on)"""
    d = ENFORCE[key][1]
    try: v = (enf or {}).get(key, d)
    except Exception: return d
    return v if v in ENFORCE[key][0] and v not in (ENFORCE_NOT_YET.get(key) or ()) else d


def param(key, conf=None):
    """V0.11 S2A: a numeric parameter of PARAMS (its design default; a value in conf['params'] only when it validates)"""
    t, d, lo, hi, _, _ = PARAMS[key]
    try:
        v = ((conf or {}).get('params') or {}).get(key)
        if v is not None and validate('param.' + key, v)['ok']: return int(v) if t == 'int' else float(v)
    except Exception: pass
    return d


def uncalibrated():
    """the parameters still at the design's default (for the page and the batch report)"""
    return sorted('param.' + k for k in PARAMS)


# ---------------------------------------------------------------- the policy-relevant config subset (the manifest hashes it, T4)
LIVE_SUBSET = ('risk_dial', 'max_equity_usd', 'max_order_usd', 'max_orders_per_day', 'price_check_pct', 'lab_trial_share', 'divergence_alert_pct', 'reconcile_tolerance_pct',
               'chase_minutes', 'chase_max_hours', 'reprice_minutes', 'stop_arm_pct', 'limit_only', 'use_post_only', 'use_exchange_stop', 'sleeves', 'lab_rules', 'exec_split')


def subset_live(cfg):
    """an account's policy-relevant settings: every declared live.safety key and the caps (the enforce section is the engine's part)"""
    c = cfg or {}; s = c.get('safety') or {}; keys = live_keys()
    return dict(safety={k: s[k] for k in sorted(s) if k in keys}, limits={k: c.get(k) for k in LIVE_SUBSET if k in c})


def subset_engine(conf, engine_set=None):
    """the engine's policy-relevant settings: engine_safety (with the safety page's changes), enforce, governance, guardian, risk"""
    c = conf or {}; es = dict(c.get('engine_safety') or {})
    for k, x in (engine_set or {}).items():
        if isinstance(x, dict) and 'v' in x: es[k] = x['v']
    keep = lambda d: {k: v for k, v in sorted((d or {}).items()) if not str(k).startswith('_')}
    return dict(engine_safety=keep(es), enforce=keep(c.get('enforce')), governance=keep(c.get('governance')), guardian=keep(c.get('guardian')), risk=keep(c.get('risk')))


# ---------------------------------------------------------------- the order limits as pure functions (used by the gate in M2; tested here)
ORDER_LIMITS = ('max_order_usd', 'max_equity_usd', 'max_orders_per_day', 'kill_orders_h', 'price_check_pct', 'swing_max_share', 'lab_share_cap')
_LIM_SPEC = {'max_order_usd': 'live.max_order_usd', 'max_equity_usd': 'live.max_equity_usd', 'max_orders_per_day': 'live.max_orders_per_day',
             'kill_orders_h': 'live.safety.kill_orders_h', 'price_check_pct': 'live.price_check_pct', 'swing_max_share': 'live.safety.swing_max_share', 'lab_share_cap': 'live.safety.lab_share_cap'}


def tighter(a, b):
    """True when the limit set a is at least as tight as b on every order limit (a missing limit: no limit)"""
    for k in ORDER_LIMITS:
        e = spec(_LIM_SPEC[k]); ra = _rank(e, a.get(k, 0 if e.get('zero_off') else math.inf)); rb = _rank(e, b.get(k, 0 if e.get('zero_off') else math.inf))
        ra = math.inf if ra is None else ra; rb = math.inf if rb is None else rb
        if ra > rb: return False
    return True


def allows(order, lim):
    """the order limits' interpretation for one risk-adding order: [] when every limit allows it, else the codes of the ones that deny.
    order: usd (its size), equity_after (the bot's exposure after it), n_today (orders sent today), n_hour (orders in the last hour),
    px_gap_pct (CEX.IO from the reference, %), sleeve, share_after (the sleeve's share of the account after it). Exits never come here."""
    out = []; L = lim or {}

    def cap(k, zero_off=True):
        try: x = float(L.get(k) or 0) if zero_off else float(L[k])
        except Exception: return None
        return None if (zero_off and x <= 0) else x
    c = cap('max_order_usd')
    if c is not None and float(order.get('usd') or 0) > c: out.append('max_order_usd')
    c = cap('max_equity_usd')
    if c is not None and float(order.get('equity_after') or 0) > c: out.append('max_equity_usd')
    if L.get('max_orders_per_day') is not None and int(order.get('n_today') or 0) >= int(L['max_orders_per_day']): out.append('max_orders_per_day')
    if L.get('kill_orders_h') is not None and int(order.get('n_hour') or 0) >= int(L['kill_orders_h']): out.append('kill_orders_h')
    if L.get('price_check_pct') is not None and abs(float(order.get('px_gap_pct') or 0)) > float(L['price_check_pct']): out.append('price_check_pct')
    sl = order.get('sleeve'); k = 'swing_max_share' if sl == 'swing' else 'lab_share_cap' if sl == 'lab' else None
    if k and L.get(k) is not None and float(order.get('share_after') or 0) > float(L[k]): out.append(k)
    return out


def table(live_cfg=None, engine_vals=None, enforce_vals=None, guardian_vals=None, move_vals=None, tax_vals=None):
    """the rows of the management page: every declared switch and limit, its declaration and its value now (when given)"""
    rows = []
    lc = live_cfg or {}; ls = lc.get('safety') or {}
    for k, e in sorted(registry().items()):
        nm = k.rsplit('.', 1)[-1]; now = None
        if e['scope'] == 'live': now = ls.get(nm, e['default'])
        elif e['scope'] == 'engine': now = (engine_vals or {}).get(nm, e['default'])
        elif e['scope'] == 'enforce': now = mode(enforce_vals, k[len('enforce.'):])          # V0.11 S2A: a dotted key (gate.<check>)
        elif e['scope'] == 'guardian': now = (guardian_vals or {}).get(nm, e['default'])
        elif e['scope'] == 'limit' and k.startswith('live.'): now = lc.get(k[5:], e['default'])
        elif e['scope'] == 'move':
            import minmove as MM
            now = MM.cfg_of(move_vals).get(nm, e['default'])
        elif e['scope'] == 'tax': now = str((tax_vals or {}).get(nm) or '')
        else: now = e['default']
        r = {x: e[x] for x in ('key', 'scope', 'type', 'default', 'lo', 'hi', 'zero_off', 'values', 'risk', 'deny', 'off_means', 'since', 'expires', 'interp', 'he')}
        r['uncal'] = bool(e.get('uncal'))           # V0.11 S2A: a parameter still at the design's default (not calibrated yet)
        r['now'] = now if isinstance(now, (bool, int, float, str, type(None), list, dict)) else str(now)
        r['valid'] = validate(k, now)['ok'] if now is not None or e['default'] is not None else True
        rows.append(r)
    return rows


def view(live_cfg=None, engine_vals=None, enforce_vals=None, guardian_vals=None, move_vals=None, tax_vals=None):
    rows = table(live_cfg, engine_vals, enforce_vals, guardian_vals, move_vals, tax_vals)
    by = {}
    for r in rows: by[r['scope']] = by.get(r['scope'], 0) + 1
    return dict(ok=True, n=len(rows), by_scope=by, bad=[dict(key=r['key'], now=r['now']) for r in rows if not r['valid']], rows=rows,
                enforce={k: mode(enforce_vals, k) for k in ENFORCE},
                note='כל מתג וגבול עם הטיפוס, הטווח, ברירת המחדל, מה הכיבוי נותן, והאם הוא יכול לחסום כניסה. ערך לא חוקי נדחה בשינוי מהדף (enforce.registry).')
