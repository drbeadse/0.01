"""9.9.9: one answer to "is every learning job alive". Each learning / self-grading part of the bot leaves a stamp when it works (a
state file it rewrites, or a log it appends to). This module reads the stamps, compares each with the period the part should run at,
and says: alive, stale (not written for more than 3 periods), never (nothing written although the bot has been up long enough), or
starting. Nothing here trades, and nothing here can stop a job: it only tells. The engine asks once a minute (heartbeat), shows the
table on the learning page and in the export, and sends ONE message when a part becomes stale and one when it is alive again.

Why: the audit of 9.9.8 found parts that had done nothing for weeks while every page looked normal (an exception swallowed inside the
job, a job that never got its slot, a flag left set). A stamp does not lie about that: a part that does not write is not working."""
import os, time, json

# name, Hebrew label, stamp (file or folder under the bot's home; a folder = its newest file), period in seconds, what stops when it is dead
PARTS = [
    ('loop', 'המעגל (פסקי דין יומיים)', 'state/loop.json', 86400, 'אין פסקי דין ואין הצעות'),
    ('learner', 'השכבה הלומדת (יומי)', 'learn/latest.json', 86400, 'התחזית המשולבת קופאת'),
    ('predictions', 'יומן התחזיות והדירוג שלהן', 'state/predictions.csv', 86400, 'תחזיות לא נרשמות ולא מדורגות'),
    ('errors', 'מנוע הטעויות (יומי)', 'state/errors.json', 86400, 'אין רעיונות חדשים מהטעויות'),
    ('factory', 'מפעל היתרונות (רעיון אחד ביום)', 'data/factory/state.json', 86400, 'שום רעיון לא נבדק'),
    ('path9', 'מנוע הניבוי של 4 שעות (שעתי)', 'state/path9.json', 3600, 'למוח המקומי אין ציפייה'),
    ('brain_local', 'המוח המקומי (כל 4 שעות, דירוג שעתי)', 'state/ailocal.json', 4 * 3600, 'המוח לא מחליט ולא נבדק'),
    ('brain_shadow', 'המוח הרציף בצל (שעתי)', 'state/brain_shadow.json', 3600, 'משפחת המוח במעגל לא מתקדמת'),
    ('allhz', 'כל הטווחים עכשיו (שעתי)', 'state/allhz.json', 3600, 'הטווחים בדף ובהקשר של המוח ישנים'),
    ('ranges', 'טווח לשעה ול-4 שעות (שעתי)', 'data/ranges', 3600, 'הטווחים לא נרשמים לבדיקה'),
    ('horizons', 'כל האופקים (כל דקה)', 'data/horizons', 600, 'פסי האופקים לא נרשמים'),
    ('lab', 'מעבדת הכללים (כל נר, נשמר כל 30 דקות)', 'state/lab', 1800, 'כ-390 כללי הנייר לא מתקדמים'),
    ('scen', 'מנוע התרחישים: מסחר מדומה חי (כל נר)', 'data/scen', 900, 'המסחר המדומה והיומן לא מתקדמים'),
    ('f4', 'מבחן קדימה F4 (יומי)', 'data/forward', 86400, 'המבחן לא צובר ימים'),
    ('missed', 'דוח הזדמנויות שהוחמצו (יומי)', 'state/missed', 86400, 'אין דוח יומי'),
    ('decisions', 'רשומת ההחלטות (כל נר)', 'state/decisions', 900, 'אין רישום של מחזורי ההחלטה'),
    ('one', 'ההחלטה האחת על נייר (יומי)', 'state/one.json', 86400, 'ההחלטה המשולבת לא נרשמת'),
    ('research', 'המחקר שרץ לבד (שאלה ביום)', 'state/research.json', 7 * 86400, 'שאלות שהבוט מעלה לא נענות'),
    ('super', 'מנוע-העל: ביקורת המחקרים והתחזיות (יומי)', 'state/superaudit.json', 2 * 86400, 'מחקרים שנסגרו מוקדם מדי ותחזיות שטעו בתזמון לא מסומנים'),
    ('replay', 'מכונת הזמן: הרצה על העבר (כל שעה)', 'state/replay.json', 2 * 3600, 'ההרצה על העבר לא מתקדמת ושער ההצצה לא נבדק'),
    ('multi', 'מסלולי המטבעות על נייר (כל שעה)', 'state/multi.json', 3600, 'המסלולים על כמה מטבעות לא נשפטים והרשומה החיה שלהם לא מתקדמת'),
    ('arena', 'הזירה (כל שעה)', 'state/arena.json', 3600, 'חשבונות הזירה לא נשפטים ולא מתחלפים'),
    ('consensus', 'לוח "מה כל חלק חושב" (יומי)', 'state/consensus.jsonl', 86400, 'סתירות בין החלקים לא נרשמות ולא נבדקות'),
    # 9.9.24
    ('hist28', 'המאגר המלא ו-28 הטווחים (שעתי)', 'state/hist28.json', 3600, 'נרות חדשים לא נכנסים למאגר, והמדידה והלומד עובדים על היסטוריה ישנה'),
    ('measure28', 'ברוטו, נטו ובר-מימוש ב-28 הטווחים (יומי)', 'state/measure/summary.json', 86400, 'האחוזים הנמדדים והחותמת לא מתעדכנים'),
    ('learn28', 'הלומד על 28 הטווחים (יומי)', 'state/learn28/summary.json', 86400, 'הטבלאות המותנות לא מתעדכנות והמקורות שלהן יוצאים מהלוח'),
    ('models28', 'שני מודלי הניבוי החדשים (יומי)', 'state/gbm28.json', 86400, 'שני המודלים החדשים לא מתעדכנים, והתחזיות שלהם יוצאות מהלוח'),
    ('magnitude', 'חיזוי גודל התנועה (יומי)', 'state/magnitude.json', 86400, 'התחזית של גודל התנועה לא מתעדכנת, והרשומה החיה שלה נעצרת'),
    ('gap28', 'פער הזדמנות מול ביצוע (יומי)', 'state/gap/latest.json', 86400, 'פנקס השערים לא מתעדכן ולקחים לא מקבלים ראיות'),
    ('lessons28', 'מעגל הטעויות (יומי)', 'state/lessons/lessons.json', 86400, 'טעויות והחמצות לא הופכות ללקחים'),
]
STATE_HE = dict(alive='חי', stale='נעצר', never='לא רץ אף פעם', starting='מתחיל', missing='אין קובץ')


def _not_own(home, rel):
    """V0.11 (S0-25, continuity.safe_chains): sub-folders under rel that hold another folder's records, not this bot's work: the decision
    records the history merge imported (state/decisions/imported/). Off: none (V0.10)."""
    if rel != 'state/decisions': return ()
    for f in ('config.json', 'config.example.json'):
        try: return ('imported',) if (json.load(open(os.path.join(home, f), encoding='utf-8')).get('continuity') or {}).get('safe_chains', True) is not False else ()
        except Exception: continue
    return ('imported',)


def _stamp(home, rel):
    """The newest write under rel (a file, or the newest file of a folder, one level of sub-folders). None when there is nothing."""
    p = os.path.join(home, rel)
    try:
        if os.path.isfile(p): return os.path.getmtime(p)
        if os.path.isdir(p):
            best = None; skip = _not_own(home, rel)
            for root, dirs, files in os.walk(p):
                if root[len(p):].count(os.sep) > 1: dirs[:] = []
                if skip and root == p: dirs[:] = [d for d in dirs if d not in skip]
                for f in files:
                    try: t = os.path.getmtime(os.path.join(root, f))
                    except OSError: continue
                    if best is None or t > best: best = t
            return best
    except OSError: pass
    return None


def check(home, started, now=None, parts=None, off=()):
    """rows: name, label, state, age_s, period_s, effect. started: when the bot came up (a part is not 'never' or 'stale' before it had
    2 periods of running time, at least 20 minutes). off: names of parts switched off in the settings (not reported)."""
    now = time.time() if now is None else now; up = max(0., now - float(started or now)); rows = []
    for name, he, rel, per, eff in (parts or PARTS):
        if name in off: continue
        t = _stamp(home, rel); age = None if t is None else max(0., now - t); grace = max(2 * per, 1200)
        if t is None: st = 'never' if up > grace else 'starting'
        elif age > 3 * per: st = 'stale' if up > grace else 'starting'
        else: st = 'alive'
        rows.append(dict(name=name, label=he, state=st, state_he=STATE_HE[st], age_s=None if age is None else round(age), period_s=per, effect=eff,
                         last=None if t is None else time.strftime('%Y-%m-%d %H:%M', time.gmtime(t))))
    return rows


class Watch:
    """Keeps what was already told (state/liveness.json), so one message goes out when a part stops and one when it is back."""

    def __init__(self, home, notify=None, log=None):
        self.home = home; self.notify = notify or (lambda t: None); self.log = log or (lambda *a: None); self.path = os.path.join(home, 'state', 'liveness.json')
        try: self.told = json.load(open(self.path, encoding='utf-8')).get('told') or {}
        except Exception: self.told = {}
        self.rows = []

    def step(self, started, now=None, off=()):
        rows = check(self.home, started, now, off=off); self.rows = rows; changed = False
        for r in rows:
            bad = r['state'] in ('stale', 'never'); was = self.told.get(r['name'])
            if bad and not was:
                self.told[r['name']] = r['state']; changed = True
                age = '' if r['age_s'] is None else f" (נכתב לאחרונה לפני {r['age_s'] / 3600:.1f} שעות)"
                msg = f"⚠️ למידה: {r['label']} {r['state_he']}{age}. המשמעות: {r['effect']}. הפרטים בדף \"לולאת הלמידה\"."
                self.log('liveness', msg)
                try: self.notify(msg)
                except Exception: pass
            elif not bad and was and r['state'] == 'alive':
                self.told.pop(r['name'], None); changed = True
                try: self.notify(f"✅ למידה: {r['label']} חזר לעבוד.")
                except Exception: pass
        if changed:
            try:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(dict(told=self.told), f, ensure_ascii=False)
                os.replace(self.path + '.tmp', self.path)
            except Exception: pass
        return rows

    def view(self):
        rows = self.rows; bad = [r for r in rows if r['state'] in ('stale', 'never')]
        return dict(rows=rows, ok=not bad, bad=len(bad), text='כל משימות הלמידה חיות' if rows and not bad else (f'{len(bad)} משימות למידה לא עובדות: ' + ', '.join(r['label'] for r in bad) if bad else 'עוד לא נבדק'))
