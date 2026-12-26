"""9.9.17: the fixed numbers the bot behaves by, in one list (the user's question: why 5% or 10% when the market does not move by round
numbers). Two kinds, and they are not the same:
  gate      a bar a test must clear, fixed BEFORE its result is seen. It has to stay fixed: a bar that moves after the result is no test.
  behaviour a number the bot acts by. It need not be one number for every market. For each: whether it already follows the market
            (in units of volatility, or graded instead of yes/no), and what a test of changing it showed when one was run.
The list is read by the learning page. It changes nothing by itself."""

ROWS = [
    dict(k='v7_step', he='הצעד של יעד הליבה', value='25 נקודות', kind='behaviour', adaptive='לא', tested='9.9.17, v7lab: צעדים של 12.5 נקודות נכשלו בשער (טובים ב-2018-2021, גרועים ב-14% מ-2022)'),
    dict(k='v7_volsize', he='גודל הליבה לפי תנודתיות', value='אין (גודל קבוע)', kind='behaviour', adaptive='לא', tested='9.9.17, v7lab: יעד 50%, 60%, 70% נכשלו בשער (טובים מ-2022, גרועים ב-12% עד 27% ב-2018-2021)'),
    dict(k='min_round', he='עיגול פער קטן לפקודת מינימום', value='מחצי המינימום של הבורסה', kind='behaviour', adaptive='חלקית: לא מעגל נגד הפקודה האחרונה (9.9.10)', tested='9.9.17, v7lab: שתי חלופות לא טובות מהכלל של היום'),
    dict(k='wait_h', he='זמן ההמתנה של לימיט לפני פקודה מיידית', value='4 שעות', kind='behaviour', adaptive=None, tested='9.9.14: אין חלופה מובהקת בעמלות של החשבון. המחקר ההוא מדד כל פקודה יממה אחרי הרגע שבו V7 סוחר (תוקן ב-V0.11), ולכן צריך לקרוא את התוצאה מחדש; הבדיקה החדשה בחלק "למידת הביצוע"'),          # (adaptive: WAIT)
    dict(k='one_cap', he='כמה ההחלטה האחת רשאית לפגר אחרי V7', value='3 נקודות', kind='behaviour', adaptive='כן: גדל וקטן עם התנודתיות של 30 יום, בין חצי לכפול (9.9.16)', tested='לא'),
    dict(k='one_need', he='הנטייה המשוקללת שמזיזה את ההחלטה האחת', value='0.5', kind='behaviour', adaptive='מדורג: החלק מהצעד גדל עם עוצמת הנטייה (9.9.16)', tested='לא: נשפט קדימה'),
    dict(k='board_margin', he='כמה סיכוי צריך להתרחק משיעור הבסיס כדי להיחשב נטייה', value='3 נקודות', kind='behaviour', adaptive='לא', tested='לא'),
    dict(k='board_move', he='התנועה שנטייה צריכה כדי להיחשב נכונה', value='0.5%', kind='behaviour', adaptive='כן, מ-9.9.17: לפחות רבע מהתנודתיות הצפויה לאופק, ולא פחות מ-0.5%', tested='לא'),
    dict(k='ladder_steps', he='צעדי הסולם', value='25%, 50%, 100%, 14 ימים לצעד', kind='behaviour', adaptive='לא', tested='לא'),
    dict(k='hv_loss_cap', he='תקרת ההפסד של קציר הטווח', value='50% מהתקציב', kind='behaviour', adaptive='לא; אפשר לבטל מהדף (9.9.15)', tested='לא'),
    dict(k='onchain_age', he='גיל נתוני ה-on-chain שמעביר למצב מופחת', value='3 ימים', kind='behaviour', adaptive='לא', tested='לא'),
    dict(k='loop_t', he='הסף של המעגל למועמדות', value='t של 2.5', kind='gate', adaptive='קבוע בכוונה', tested='כויל בסימולציה (9.9.11): כ-4% מועמדים שגויים בשנה'),
    dict(k='loop_days', he='ימים חיים לפסק דין', value='14 עם שחזור, 56 בלי', kind='gate', adaptive='קבוע בכוונה', tested='לא'),
    dict(k='v7lab_gate', he='השער לשדרוג של V7', value='2% מעל הבסיס בשתי התקופות', kind='gate', adaptive='קבוע בכוונה', tested='—'),
    dict(k='exec_t', he=None, value='t של 2- על אירועים שלא נראו', kind='gate', adaptive='קבוע בכוונה', tested='—'),
]


# V0.11 FINB, second fix round (OWN-1): what the two rows of the waiting time say, by what the execution study may do with it now (engine.exec_mode; the card of the study
# on the same page reads the same mode): (is the wait adapted, the name of the t threshold)
WAIT = dict(propose=('לא: מחקר הביצוע רק מציע המתנה אחרת, בשורה אחת בדף הכללים, ואתה מאשר. ארוכה יותר נכנסת לתוקף 24 שעות אחרי האישור, קצרה יותר מיד', 'הסף להצעה של זמן המתנה אחר'),
            auto=('כן: מחקר הביצוע משנה אותו לבד כשיש חלופה זולה במובהק, ומחזיר אם המציאות גרועה (exec_propose כבוי)', 'הסף לשינוי אוטומטי של זמן ההמתנה'),
            off=('לא: מחקר הביצוע לא משנה אותו ולא מציע (exec_auto כבוי)', 'הסף להצעה של זמן המתנה אחר (עכשיו אין הצעות: exec_auto כבוי)'))


def view(wait='propose', hours=None):
    """the rows for the page. wait: what the execution study may do with the waiting time now; hours: the wait in force (None: the setting's default)"""
    a, t = WAIT[wait]; R = [dict(r, adaptive=a, **({} if hours is None else dict(value=f'{float(hours):g} שעות'))) if r['k'] == 'wait_h' else dict(r, he=t) if r['k'] == 'exec_t' else r for r in ROWS]
    return dict(rows=R, n=len(R), adaptive=sum(1 for r in R if r['kind'] == 'behaviour' and r['adaptive'].startswith(('כן', 'מדורג'))), behaviour=sum(1 for r in R if r['kind'] == 'behaviour'))
