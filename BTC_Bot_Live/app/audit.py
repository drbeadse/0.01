"""9.1 (items and scores updated in 9.2 after research_9.2): the audit and the ranking. One page that answers "what is each part of this bot worth, by evidence":
  * every trading method, every forecast and the infrastructure gets a score of 0-100 and a grade, from three parts that are written here
    before any live result: the pre-registered research (0-50), the live record (0-35) and where it stands operationally (0-15);
  * capture: what each family made, against holding and against a perfect daily forecast of the same days;
  * small moves: at each time scale (1 minute to a day), how many moves a day are larger than the costs, and the fee at which the best
    simple causal rule breaks even (research_9.1, R17);
  * the real orders, one by one: how much better the price could have been in the next 24 hours, and how close an unfilled order came;
  * the recorded order book (obmodel.py): does its imbalance say where the price goes next, by more than the fee.
9.2: fmap_live() grades the map of the future forward: each day's 10%-90% band for the price 7 days later, against what happened.
Nothing here trades."""
import json, math, os, time
import numpy as np, pandas as pd

ITEMS = [  # key, loop family, category, name, research score (0-50), the research in words, where it stands. 9.2: after research_9.2; 9.3: after research_9.3
    dict(key='core', fam='v6c', cat='מסחר', name='ליבת V7 בספוט', research=50, verdict='אומצה: 3,198 מול 1,633 בהחזקה מ-2022. 9.2: איזון מחדש בפסים (R22) לא שיפר', op=15, state='כסף אמיתי'),
    dict(key='harvest', fam='hv_shadow', cat='מסחר', name='קציר טווח', research=45, verdict='R3 עבר; נעילת רווח (R8) ותזמון תנודתיות (R19, 9.2) לא שיפרו', op=15, state='כסף אמיתי לפי הגדרה'),
    dict(key='ailocal', fam='ai_local', cat='מסחר', name='מוח מקומי (בלי חיבור)', research=45, verdict='9.2: המדיניות שלו היא יעד V7 וחצי מהשורט של V7, שעברה מבחן (R6b). הציפיות והתוכניות שלו נמדדות בנפרד', op=10, state='צל'),
    dict(key='margin', fam='v7m_half', cat='מסחר', name="V7 + שורט במרג'ין בחצי גודל", research=45, verdict='R6b (9.2) עבר: 3,371 מול 3,198 מ-2022, ירידה ‎-32.6% מול ‎-30.6%; גם ב-2016-2021. הגודל המלא (R6) לא עבר', op=5,
         state='צל; כסף אמיתי מחכה לגילוי הפעולות ולמשפט שלך'),
    dict(key='cons', fam='v7v', cat='מסחר', name='ליבה שמרנית (V8)', research=25, verdict='R1 לא עבר כתחליף; ירידה ‎-26.9% מול ‎-30.6%, שווי 2,619 מול 3,198. בחירה של סיכון נמוך, לא שיפור', op=10, state='לבחירה בחשבון'),
    dict(key='alloc', fam='alloc', cat='מסחר', name='מקצה: תערובת המשפחות שעברו מבחן', research=15, verdict='9.2: אין מבחן אפשרי על העבר (המשקלים תלויים ברשומה החיה); נשפט קדימה, 56 ימים', op=10, state='צל'),
    dict(key='ai', fam='ai', cat='מסחר', name='מוח AI (Claude)', research=15, verdict='אין מבחן על העבר: נשפט רק קדימה, 56 ימים. 9.2: קיבל כלים, לוח אירועים, מרשם ומפת עתיד; הציון ישתנה רק מהרשומה החיה', op=10, state='צל'),
    dict(key='hv_dir4', fam='hv_h_dir4', cat='מסחר', name='קציר עם שער כיוון ל-4 שעות', research=10, verdict='R18x (גישוש): 1,314 מול 1,369 בלי השער', op=10, state='צל'),
    dict(key='hv_dir4e', fam='hv_h_dir4e', cat='מסחר', name='קציר עם שער מהמודל העשיר', research=10, verdict='R18e (9.2) לא עבר: 1,350 מול 1,369 בלי השער', op=10, state='צל'),
    dict(key='planner', fam='planner', cat='מסחר', name='מתכנן פקודות עם לקחים', research=5, verdict='R11, R16 ו-R11b (9.2, רשימה לבנה) לא עברו: ‎-0.26% לעסקה בעמלה של 0.25%', op=10, state='צל'),
    dict(key='planner_raw', fam='planner_raw', cat='מסחר', name='מתכנן פקודות בלי לקחים', research=5, verdict='R11 לא עבר', op=10, state='צל'),
    dict(key='mom_w', fam='mom_w', cat='מסחר', name='מומנטום על נר שבוע', research=10, verdict='9.3: R39 עבר רמה 1 אבל לא את שומר המזל; לצד V7 (R40) לא הוסיף. רגיש לסף: חצי נקודה משנה את התוצאה מ-1,783 ל-2,668', op=10, state='נייר, מבחן קדימה F1 של 90 ימים'),
    dict(key='brain', fam='brain', cat='מסחר', name='מוח רציף (מצבים דומים)', research=5, verdict='R4 לא עבר; R4b (9.2, עם שער הכיוון) לא עבר: ‎-0.58% לעסקה', op=10, state='צל'),
    dict(key='levels', cat='ניבוי', name='רמות וטווח יומי (סיכויי נגיעה)', research=50, verdict='9.2, R25b עבר: לפי סוג היום, פער של 0.3 נקודות בימי חול ו-2.6 בסופי שבוע מ-2022 (עם מכפיל אחד: 5.2 ו-11.8)', op=15, state='בשימוש בתוכנית'),
    dict(key='fmap', cat='ניבוי', name='מפת העתיד (טווחים ל-7 ול-30 ימים)', research=45, verdict='R24 ו-R24b (9.2) עברו: הטווח של 10% עד 90% הכיל את המציאות 79.7% מהפעמים ל-7 ימים ו-78.0% ל-30 ימים, בלי הסחף של העבר', op=15, state='בשימוש בדף מפת העתיד'),
    dict(key='dir0e', cat='ניבוי', name='כיוון ל-4 שעות, המודל העשיר', research=30, verdict='R12e (9.2): יכולת ‎+0.49%, t 3.37. מובהק, אבל מתחת לשער של 1%', op=10, state='בצל, עם ציון'),
    dict(key='dir0', cat='ניבוי', name='כיוון ל-4 שעות, המודל של 9.0', research=25, verdict='R12d: יכולת ‎+0.36%, t 2.18 (השער: 1%, 2.4)', op=10, state='בצל, עם ציון'),
    dict(key='r10', cat='ניבוי', name='כיוון יומי בלמידת מכונה', research=10, verdict='R10: 51.5% מול 49.3%, Brier גרוע מהבסיס', op=5, state='לא בשימוש'),
    dict(key='dir1', cat='ניבוי', name='כיוון ל-24 שעות', research=5, verdict='R12d: יכולת ‎-0.53%; גם במודל העשיר בלי יכולת מובהקת (‎+0.26%, t 0.81)', op=10, state='בצל, עם ציון'),
    dict(key='path0', cat='ניבוי', name='מסלול: ‎+1% לפני ‎-1%', research=5, verdict='R12: יכולת ‎-0.46%; במודל העשיר ‎-0.27%', op=10, state='בצל, עם ציון'),
    dict(key='path1', cat='ניבוי', name='מסלול: ‎+2% לפני ‎-2%', research=5, verdict='R12: יכולת ‎-2.22%; במודל העשיר ‎-0.79%', op=10, state='בצל, עם ציון'),
    dict(key='small', cat='ניבוי', name='תנודות קטנות (דקה עד שעה)', research=5, verdict='R17: עמלת האיזון של הכלל הטוב ביותר 0.001% לצד, מול 0.25%. 9.3: R33 (רשת על כל המסלול) ו-R38 (כל הטווחים, לפי נר ובלי נר) לא עברו', op=5, state='לא בשימוש'),
    dict(key='dir1d_c2', cat='ניבוי', name='תחזית יום אחרי תיקון מהטעויות', research=30, verdict='9.3, R41 עבר בקושי: Brier 0.25093 מול 0.25128 מ-2022, וגם ב-2018-2021. התחזית עצמה כמעט בלי יכולת (‎+0.1% מ-2022). כיול מחדש (R41x) החמיר', op=5, state='מוצג ונבדק כל יום מול הגולמי; לא מזיז כסף'),
]
GRADES = ((80, 'A'), (65, 'B'), (50, 'C'), (0, 'D'))
RULES = dict(research='0-50: עבר מבחן שנרשם מראש = 45-50; נכשל בשער אחד מתוך כמה = 25-35; אין מבחן אפשרי = 15; נכשל = 5-10',
             live='0-35. שיטה: 28 ימים בספר הצל מול הליבה: ‎+1 נקודה ומעלה = 35, עד ‎-1 = 25, פחות = 10, אין עדיין 28 ימים = 15. תחזית: 100 ציונים ומעלה: יכולת מעל 1% = 35, מעל 0 = 25, אחרת 10; פחות מ-100 = 15',
             op='0-15: עובד בכסף אמיתי או בשימוש = 15; רץ בצל = 10; מחכה או לא בשימוש = 5', grades='A מ-80, B מ-65, C מ-50, D מתחת')


def grade(x): return next(g for lo, g in GRADES if x >= lo)


def rank(loop_fams=None, skill=None, infra=None, extra_live=None):
    """loop_fams: {key: family view of the closed loop}; skill: engine9 skill; infra: dict(tests_fail, tests_total, job_fails, restarts, halts)."""
    loop_fams = loop_fams or {}; skill = skill or {}; rows = []
    bench = ((loop_fams.get('v6c') or {}).get('m28') or {}).get('ret_pct')
    for it in ITEMS:
        live = 15; lv = 'אין עדיין נתונים חיים'
        if it['cat'] == 'מסחר':
            f = loop_fams.get(it.get('fam')) or {}; m = (f.get('m28') or {}).get('ret_pct'); days = f.get('days') or 0
            if it['key'] == 'core': live, lv = (25, f'{days} ימים בספר הצל') if days >= 28 else (15, f'{days} מתוך 28 ימים')
            elif m is not None and bench is not None and days >= 28:
                gap = m - bench; live = 35 if gap >= 1 else (25 if gap >= -1 else 10); lv = f'28 ימים: {gap:+.1f} נקודות מול הליבה'
            elif days: lv = f'{days} מתוך 28 ימים'
        elif it['key'] in skill:
            s = skill[it['key']]; n = s.get('n') or 0; b = s.get('bss_pct')
            if n >= 100 and b is not None: live = 35 if b > 1 else (25 if b > 0 else 10); lv = f'{n} ציונים, יכולת {b:+.2f}%'
            elif n: lv = f'{n} מתוך 100 ציונים'
        elif it['key'] in (extra_live or {}): live, lv = extra_live[it['key']]                 # 9.2: a forecast with its own forward record (the map of the future)
        elif it['key'] == 'levels': live, lv = 25, 'נמדד על ההיסטוריה; כנות התחזיות בדף התחזיות'
        tot = it['research'] + live + it['op']
        rows.append(dict(key=it['key'], cat=it['cat'], name=it['name'], research=it['research'], live=live, op=it['op'], score=tot, grade=grade(tot), verdict=it['verdict'], live_text=lv, state=it['state']))
    I = infra or {}
    for key, name, ok, txt in (('tests', 'בדיקות אוטומטיות', I.get('tests_fail') == 0 and (I.get('tests_total') or 0) > 0, f"{I.get('tests_total', 0)} בדיקות, {I.get('tests_fail', '?')} נכשלו"),
                               ('jobs', 'עבודות כבדות (בלי דחייה)', (I.get('job_fails') or 0) == 0, f"{I.get('job_fails', 0)} כשלים מאז ההפעלה"),
                               ('threads', 'תהליכי רקע', (I.get('restarts') or 0) == 0, f"{I.get('restarts', 0)} הפעלות מחדש"),
                               ('books', 'התאמת ספרים לבורסה', not I.get('halts'), 'בלי עצירות' if not I.get('halts') else f"עצירה פעילה: {I.get('halts')}")):
        sc = 90 if ok else 55; rows.append(dict(key=key, cat='תשתית', name=name, research=None, live=None, op=None, score=sc, grade=grade(sc), verdict=txt, live_text='', state='פועל' if ok else 'דורש בדיקה'))
    rows.sort(key=lambda r: (['מסחר', 'ניבוי', 'תשתית'].index(r['cat']), -r['score']))
    return dict(rows=rows, rules=RULES, made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()))


def capture(ledger):
    """ledger: {family: [[day, value], ...]} with 'hold' in it. For each family over its own days: its return, holding's, and the return of a
    perfect daily forecast (in BTC on every day that rose, out on every other day, no fees): the ceiling for a daily long-only method."""
    # 9.9.4: a ledger row is [day, value] or, since 9.9.1, [day, value, exposure]; 9.9.3 unpacked two and the scorecard page failed
    H = {x[0]: x[1] for x in (ledger.get('hold') or []) if len(x) >= 2}; out = []
    for f, L in ledger.items():
        if len(L) < 2 or f == 'hold': continue
        days = [x[0] for x in L if len(x) >= 2 and x[0] in H]
        if len(days) < 2: continue
        ret = L[-1][1] / L[0][1] - 1; hp = [H[d] for d in days]; hold = hp[-1] / hp[0] - 1
        perfect = float(np.prod([max(1., hp[i] / hp[i - 1]) for i in range(1, len(hp))]) - 1)
        out.append(dict(family=f, days=len(days), ret_pct=round(ret * 100, 2), hold_pct=round(hold * 100, 2), perfect_pct=round(perfect * 100, 2),
                        capture_pct=None if perfect <= 0 else round(ret / perfect * 100, 1)))
    return sorted(out, key=lambda r: -r['ret_pct'])


def scales(home):
    try: R = json.load(open(f'{home}/research_9.1/r17.json', encoding='utf-8'))['R17']
    except Exception: return []
    out = []
    for s, row in R.items():
        a = row['2022+']; best = max(('momentum', 'reversal', 'after_big'), key=lambda k: a[k]['breakeven_fee_pct']); mv = a['moves_per_day_above_cost']
        out.append(dict(scale=s, mean_move_pct=round(a['mean_abs_bp'] / 100, 3), ac1=a['ac1'], moves_025=mv['0.25%'], moves_010=mv['0.1%'], moves_005=mv['0.05%'], moves_0=mv['0%'],
                        best_rule={'momentum': 'המשך', 'reversal': 'היפוך', 'after_big': 'אחרי נר גדול'}[best], breakeven_fee_pct=a[best]['breakeven_fee_pct'], t=a[best]['t'],
                        breakeven_2018_pct=row['2018-2021'][best]['breakeven_fee_pct'], passed=any(row['passed'].values())))
    return out


def order_whatif(orders, m, horizon_h=24):
    """Every real order, against the minutes after it. A filled buy: how much lower the price went in the next 24 hours (a sell: how much
    higher), and where the price was after 24 hours. An unfilled limit: how close the price came. m: minute bars (UTC index, high, low, close)."""
    rows = []
    if m is None or not len(m): return dict(rows=[], n=0)
    for cid, r in (orders or {}).items():
        if not r.get('final') or r.get('sleeve') in ('test', 'stale'): continue
        t0 = r.get('first_fill_at') or r.get('placed')
        try: ts = pd.Timestamp(float(t0), unit='s', tz='UTC')
        except Exception: continue
        w = m[(m.index >= ts) & (m.index < ts + pd.Timedelta(hours=horizon_h))]
        if len(w) < 5: continue
        buy = r.get('side') == 'buy'; filled = float(r.get('filled') or 0); px = float(r.get('avg') or r.get('price') or 0)
        if px <= 0: continue
        row = dict(t=str(ts)[:16], sleeve=r.get('sleeve'), side='קנייה' if buy else 'מכירה', price=round(px, 1), filled=filled > 0)
        if filled > 0:
            best = float(w.low.min()) if buy else float(w.high.max()); row['better_pct'] = round(((px / best - 1) if buy else (best / px - 1)) * 100, 2)
            row['after_pct'] = round(((float(w.close.iloc[-1]) / px - 1) * (1 if buy else -1)) * 100, 2)
        else:
            near = float(w.low.min()) if buy else float(w.high.max()); row['missed_by_pct'] = round(((near / px - 1) if buy else (px / near - 1)) * 100, 2)
        rows.append(row)
    f = [x for x in rows if x['filled']]
    return dict(rows=rows[-40:][::-1], n=len(rows), filled=len(f), mean_better_pct=None if not f else round(sum(x['better_pct'] for x in f) / len(f), 2),
                mean_after_pct=None if not f else round(sum(x['after_pct'] for x in f) / len(f), 2),
                note='"היה אפשר טוב יותר" הוא בדיעבד: המחיר הטוב ביותר ב-24 השעות שאחרי. הוא לא היה ידוע בזמן הפקודה.')


def fmap_live(track):
    """track: [dict(day, lo, hi, due, real)] of the map of the future's 7-day bands. Returns (live score 0-35, text) by the audit's rule:
    with 30 graded bands or more, 70% to 90% inside = 35, otherwise 10; fewer than 30 = 15."""
    g = [x for x in (track or []) if x.get('real') is not None]; n = len(g)
    if not n: return 15, 'עוד אין טווחים שהגיע זמנם (7 ימים אחרי כל יום)'
    ins = sum(1 for x in g if x['lo'] <= x['real'] <= x['hi']) / n * 100
    if n < 30: return 15, f'{n} מתוך 30 טווחים; {ins:.0f}% בפנים עד עכשיו'
    return (35 if 70 <= ins <= 90 else 10), f'{n} טווחים של 7 ימים: {ins:.0f}% בפנים (היעד: 80%)'
