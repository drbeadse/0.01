"""9.4: the portfolio manager (מנהל התיק), the one place that decides, in shadow.

Every day it answers seven questions about the account in numbers (direction, how sure, how big, where to enter, what would show it is
wrong, what it costs, what happens if it is wrong), lists every sleeve with its test, its route and the weight it may get, and checks the
risk limits. It writes one decision record a day (data/portfolio/decisions.jsonl). It never places an order and never opens a route:
a sleeve gets money only when its test passed in the registry AND the user typed that route's own phrase.

Why the weights are what they are (research_9.4): giving each passed sleeve the same risk (R42) lowered the drawdown but also the money
(2,863 against V7's 3,248 from 2022), so the core keeps V7's own size. The plan of versions 9.4 to 10.0 is in PLAN below and on the page."""
import json, math, os, time

SLEEVES = [
    dict(key='v7', he='ליבת V7', tests=['R35', 'R1'], gate=[], passed=True, route='core', money='החשבון האמיתי, בגודל של V7', why='הבסיס: עבר את כל השערים, וכל מבחן השוואה נמדד מולו'),
    dict(key='half_short', he='שורט בחצי גודל (מרג\'ין)', tests=['R6b'], gate=['R6b'], passed=True, route='margin', money='רק אחרי גילוי פעולות המרג\'ין והמשפט שלו', why='עבר בשתי התקופות; מוסיף כ-9% מ-2016 על נייר'),
    dict(key='harvest', he='קציר טווח', tests=['R3'], gate=['R3'], passed=True, route='harvest', money='יתרה שאתה קובע, אחרי המשפט שלו', why='עבר לבד; כשהוא מתווסף לליבה במשקל קבוע (R42) השווי יורד'),
    dict(key='risk_eq', he='שקלול לפי סיכון', tests=['R42'], gate=['R42'], passed=False, route=None, money='לא', why='ירידה קטנה יותר (‎-24.1% מול ‎-30.7%) אבל פחות כסף: בחירה של סיכון, לא שיפור'),
    dict(key='mom_w', he='מומנטום על נר שבוע', tests=['R39', 'R40', 'F1'], gate=['R39', 'F1'], passed=False, route=None, money='לא', why='נייר בלבד; מבחן קדימה של 90 ימים (F1)'),
    dict(key='steps', he='מדרגות בתוך המגמה', tests=['R48', 'R50', 'F2'], gate=['R50', 'F2'], passed=False, route=None, money='לא', why='ההמשך אחרי תיקון הוא כמו מטבע; מבחן קדימה (F2)'),
    dict(key='small_tf', he='מגמות קטנות (15 דקות עד 4 שעות)', tests=['R38', 'R49'], gate=['R38'], passed=False, route=None, money='לא', why='גם בעמלה 0% אף מקרה לא עבר: האות עצמו לא מנבא'),
]
PLAN = [
    dict(ver='9.4', name='מנהל התיק ומדרגות', state='נבנה', what='ליבה מחליטה בצל עם 7 השאלות, בדיקות סיכון ורשומה יומית; דף מדרגות לכל הטווחים; מבחנים R42, R48, R49, R50; מבחן קדימה F2',
         gate='אין כסף חדש: רק מה שכבר עבר', result='ארבעת המבחנים נכשלו; המנהל והמדרגות מזהים ומודדים'),
    dict(ver='9.5', name='מקורות חדשים', state='נבדק ב-9.9', what='מימון קיצוני, פוזיציות פתוחות וחיסולים כאותות (R45); carry על הדולרים כשהליבה בחוץ, עם סיכון הפער (R44); ביטקוין ואתריום יחד (R46); סולם עם כמה כניסות ברמות הנמוכות המכוילות של היום ויעד לכל מנה (R51)',
         gate='כל מבחן נכתב מראש, מול V7, בשתי התקופות', result='R44, R45, R46 ו-R51 לא עברו (R51 מ-2022: נטו ‎-0.11% עד ‎-0.58% למנה; כל הגרסאות הרבה מתחת לסולם הקציר); הסולם רץ בצל בדף "יעדים"'),
    dict(ver='9.6', name='ביצוע ועלות', state='נבנה ב-9.9', what='פקודות מייקר בלבד, ביטול מגן לפי ההקלטות (F3), מדידת עלות לכל פקודה, עומק ופיצול, המדרגה הקטנה לפי העלות (R61)',
         gate='עלות נמדדת לפני ואחרי, באותם ימים', result='דף "סיכון וביצוע". R61 לא עבר. F3 מחכה ל-7 ימי הקלטה. פיצול לפי עומק: הגדרה, כבויה'),
    dict(ver='9.7', name='לולאת למידה', state='נבנה ב-9.9', what='מפעל יתרונות יומי: רעיון, רישום מראש, מבחן, נייר, ניסוי; זיהוי שחיקה; מקדם לכל ניסיון חוזר; תחקיר ודוח שבועי',
         gate='שער, שומר מזל, מקור שני', result='דפים "מפעל היתרונות" ו"לולאת הלמידה"; R58-R60 בדקו את מה שעבר: V7 עמיד, הקציר לא שביר, המומנטום השבועי רגיש למקור'),
    dict(ver='9.9', name='מוכן להפצה', state='נבנה', what='כל מה שבלוחות: יעדים ותוכנית מקוננת, טווח שעה מכויל (R53), מצבי שוק (R55), מבחני לחץ (R54), ודאות (R56), ניסוי בכסף קטן, דף מוכנות, מסמכי הפצה',
         gate='אין כסף חדש: רק מה שכבר עבר, וכל נתיב רק במשפט שלו', result='R53 עבר (טווח בלבד, לא כיוון); R52b עבר (קרבה לשפל, בלי רווח בקנייה). R55, R56, R57 לא עברו. R54: אף שרוול לא מתחת ל-‎-50%'),
    dict(ver='9.9.1', name='כל מה שנשאר בלוחות', state='עכשיו', what='מודל אחד לכל האופקים (R62) ומשקל לפי ציון חי, מדרגות גדולות (R63), שני ספרים בכל דף, חלון בכל אורך, טבלת כל הטווחים היומית עם בדיקת קפיצה, פירוק לכל משפחה, מפת חיסולים, מעברי מצב, עלות לכל מילוי, תוכנית עלות, תקציב סקרנות וטריגרים, לולאה בכל דקה ובכל מילוי', gate='R62 ו-R63 נכתבו מראש; שניהם לא עברו, ולכן שום שינוי בכסף', result='R62: פס 10-90 מכויל רק לדקה; R63: פחות ירידה, פחות כסף. כל השאר נבנה ורץ בצל או נמדד'),
    dict(ver='10.0', name='קידום לכסף', state='בסוף', what='השרוול או הרעיון הראשון שעבר ורץ 56 ימים בצל מקבל תקציב קטן (ניסוי בכסף קטן), ורק אחריו הצעה לכסף',
         gate='56 ימים בצל, מעל V7, והמשפט שלך', result=None),
]
TARGETS = [('מעל קו הסל', 'לפחות 90% מהימים, בכסף אמיתי'), ('ירידה מרבית', 'עד ‎-35%'), ('מול V7', 'שיטה או תיק שעוברים אותו במבחן שנכתב מראש'), ('קצב', 'מבחן חדש בכל חודש')]
LIMITS = dict(dd_warn=-25., dd_stop=-35., exposure=(0., 1.), vol_hi_pctile=90.)
COST_SIDE = .003


def _f(x):
    try: return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)
    except Exception: return None


def decide(ctx):
    """ctx (every key optional): day, price, v7 (target_pct, prev_target_pct, short_pct, exposure_pct, value, peak), forecasts (combined rows), shrink1d, vol (daily, pctile),
    real (mode, equity, exposure_pct, has_keys, not_trading), harvest (mode, lots, budget), margins (list of stages), registry (passed ids),
    events (fed_day, active), errors (headline), steps (rows), mom_w (F1), f2."""
    p = _f(ctx.get('price')); v7 = ctx.get('v7') or {}; tgt = _f(v7.get('target_pct')); prev = _f(v7.get('prev_target_pct')); val = _f(v7.get('value')); peak = _f(v7.get('peak'))
    vol = ctx.get('vol') or {}; sd = _f(vol.get('daily')); pct = _f(vol.get('pctile')); real = ctx.get('real') or {}; eq = _f(real.get('equity'))
    fc = {int(r.get('h')): _f(r.get('p_up')) for r in (ctx.get('forecasts') or []) if r.get('h') is not None}; shr = ctx.get('shrink1d') or {}
    reg = set(ctx.get('registry') or []); ev = ctx.get('events') or {}; Q = []
    x = (tgt or 0) / 100; base = eq if eq else val
    # 1. direction
    p1 = fc.get(1); p7 = fc.get(7); p30 = fc.get(30); c2 = _f(shr.get('p_up')) if shr.get('active') else None
    lean = None if p1 is None else ('למעלה' if (c2 or p1) > 55 else 'למטה' if (c2 or p1) < 45 else 'בלי כיוון ברור')
    agree = None if tgt is None or lean is None else ((tgt >= 50) == (lean == 'למעלה')) if lean != 'בלי כיוון ברור' else None
    Q.append(dict(q='לאן?', a=(f'V7 מחזיק {tgt:.0f}% בביטקוין' if tgt is not None else 'יעד V7 עוד לא ידוע') + (f'; התחזית ליום: {(c2 or p1):.1f}% למעלה ({lean})' if p1 is not None else ''),
                  n=dict(v7_target_pct=tgt, p_up_1d=p1, p_up_1d_corrected=c2, p_up_7d=p7, p_up_30d=p30, agree=agree),
                  note='הכיוון של V7 הוא ההחלטה. התחזיות מוצגות, ולא משנות גודל: לא הוכח שהן מוסיפות לליבה (R10, R12e).'))
    # 2. how sure
    Q.append(dict(q='כמה בטוח?', a=('תחזית היום המתוקנת פעילה (R41)' if shr.get('active') else 'תחזית היום בלי תיקון פעיל') + '; ההחלטה לא נשענת על ודאות התחזית',
                  n=dict(c2_active=bool(shr.get('active')), c2_status=shr.get('status')), note='תחזיות כיוון לטווח יום עד חודש קרובות ל-50%. מה שנמדד היטב הוא הטווח (R24, R24b), לא הכיוון.'))
    # 3. how big
    r1 = r7 = None
    if base and sd: r1 = round(base * x * sd, 2); r7 = round(base * x * sd * math.sqrt(7) * 2, 2)
    Q.append(dict(q='כמה גדול?', a=(f'{x * 100:.0f}% מההון, כמו V7' + (f'; תנודה יומית רגילה {sd * 100:.2f}% (אחוזון {pct:.0f})' if sd and pct is not None else '')),
                  n=dict(exposure_pct=round(x * 100, 1), equity=base, risk_1sd_day_usd=r1, risk_2sd_week_usd=r7, vol_daily_pct=round(sd * 100, 3) if sd else None, vol_pctile=pct),
                  note='גודל לפי תנודתיות (R1/R43) ושקלול לפי סיכון (R42) נבדקו: פחות ירידה ופחות כסף. לכן הגודל הוא של V7.'))
    # 4. where to enter
    ch = None if tgt is None or prev is None else round(tgt - prev, 1)
    Q.append(dict(q='איפה נכנסים?', a=('שינוי של V7 היום: ' + (f'\u200e{ch:+.0f} נקודות' if ch else 'אין') + '; שינוי מתבצע בפתיחת היום, בשוק'),
                  n=dict(change_pts=ch), note='המתנה ללימיט במחיר טוב יותר (R35) ומדרגות בתוך המגמה (R48) הפסידו לביצוע מיידי.'))
    # 5. what would show it is wrong
    dd = None if not (val and peak) else round((val / peak - 1) * 100, 1) + 0.          # + 0. turns -0.0 into 0.0
    Q.append(dict(q='מה יראה שטעיתי?', a=(f'ירידה מהשיא עכשיו \u200e{dd:.1f}%; אזהרה בירידה של {abs(LIMITS["dd_warn"]):.0f}%, הגבול של התוכנית {abs(LIMITS["dd_stop"]):.0f}%' if dd is not None else 'ירידה מהשיא עוד לא ידועה'),
                  n=dict(dd_pct=dd, warn=LIMITS['dd_warn'], limit=LIMITS['dd_stop']), note='הגבול הוא קנה מידה להצלחה, לא כלל מכירה: חיתוך אוטומטי בירידה (R7) עלה יותר ממה שחסך.'))
    # 6. what it costs
    cost = None if not (base and ch) else round(abs(ch) / 100 * base * COST_SIDE, 2)
    Q.append(dict(q='כמה זה עולה?', a=(f'השינוי של היום: כ-{cost:.2f}$' if cost else 'אין שינוי היום, אין עלות') + '; V7 משנה כ-13 פעמים בשנה',
                  n=dict(cost_today_usd=cost, changes_per_year=13.4, cost_per_side_pct=COST_SIDE * 100), note='עמלה 0.25% והחלקה 0.05% לכל צד, כמו בחשבון.'))
    # 7. if wrong
    Q.append(dict(q='ומה אם טעיתי?', a=((f'שבוע רע (2 סטיות) עולה כ-{r7:.0f}$' if r7 >= 1 else 'שבוע רע (2 סטיות) עולה פחות מ-1$') if r7 else 'אין חשיפה, אין הפסד מתנועה') + '; הבוט לא חותך לבד, הוא מתריע',
                  n=dict(loss_2sd_week_usd=r7), note='כשהליבה בחוץ, הדולרים לא מרוויחים כלום היום. carry (R44) מתוכנן ל-9.5.'))
    # sleeves: passed in the registry AND the route open
    rt = dict(core=bool(real.get('has_keys')) and real.get('mode') == 'live', harvest=(ctx.get('harvest') or {}).get('mode') == 'real',
              margin=any((m or {}).get('stage') == 'live' for m in (ctx.get('margins') or [])))
    sl = []
    for s in SLEEVES:
        ok = (all(t in reg for t in s['gate']) if reg else s['passed']) and s['passed']; opened = rt.get(s['route']) if s['route'] else False
        sh = _f(v7.get('short_pct')) or 0.
        w = (x if s['key'] == 'v7' else .5 * sh / 100 if s['key'] == 'half_short' else None) if ok and opened else 0.
        sl.append(dict(s, test_ok=bool(ok), route_open=bool(opened), weight=w, state=('בכסף' if ok and opened else 'עבר, הנתיב סגור' if ok else 'נייר או צל')))
    # risk checks
    ck = [dict(name='חשיפה בין 0 ל-100%', ok=0 <= x <= 1, value=f'{x * 100:.0f}%'),
          dict(name='שורט רק במרג\'ין שאושר', ok=True, value='שורט בכסף רק במרג\'ין' + (' (פתוח)' if rt['margin'] else ' (סגור)')),
          dict(name='ירידה מהשיא מעל האזהרה', ok=dd is None or dd > LIMITS['dd_warn'], value=None if dd is None else f'\u200e{dd:.1f}%'),
          dict(name='תנודתיות לא קיצונית', ok=pct is None or pct < LIMITS['vol_hi_pctile'], value=None if pct is None else f'אחוזון {pct:.0f}'),
          dict(name='יום החלטת ריבית', ok=not ev.get('fed_day'), value='כן' if ev.get('fed_day') else 'לא', soft=True),
          dict(name='נכס אחד בלבד', ok=False, value='ביטקוין 100% מהסיכון; פיזור (R46) מתוכנן ל-9.5', soft=True)]
    warn = [c['name'] for c in ck if not c['ok'] and not c.get('soft')]
    m7 = map7(ctx, dict(tgt=tgt, ch=ch, x=x, base=base, sd=sd, r7=r7, dd=dd, cost=cost, p1=p1, c2=c2, reg=reg))
    return dict(day=ctx.get('day'), made=time.strftime('%Y-%m-%d %H:%M'), price=p, questions=Q, map7=m7, level=certainty(ctx, tgt), cases=cases(ctx, tgt), sleeves=sl, checks=ck, warnings=warn,
                action=('אין שינוי' if not ch else f'V7 משנה ל-{tgt:.0f}%'), shadow=True, routes=rt)


# ---------------- 9.9: the map's own seven questions, certainty levels, the three cases and the judge, the event loop
EV_ACTIONS = [  # tested, per action, after costs (research files named in each row)
    dict(action='לא לעשות כלום', ev='0 (תמיד אפשרי)', test='—'),
    dict(action='לבצע את השינוי של V7 מיד', ev='V7 מ-2022: 3,288 מול 1,635 בהחזקה; המתנה לפער הפסידה (R35)', test='R1, R35'),
    dict(action='מנת קציר בסולם', ev='+4.39% למנה סגורה, +2.03% כולל פתוחות (t 3.83)', test='R3'),
    dict(action='קנייה ב-E1..E3 עם יעד לכל מנה', ev='מ-2022: ‎-0.11% עד ‎-0.58% למנה; 2018-2021: ‎+0.12% עד ‎-0.90%, וגם החיובי נגמר ב-1,222 מול 2,382 של הקציר', test='R51'),
    dict(action='עסקה על מגמה קטנה (15 דקות עד 4 שעות)', ev='שלילי בכל עמלה, גם 0%', test='R49'),
    dict(action='קנייה אחרי תיקון בתוך מדרגות', ev='-0.40% עד -0.53% לעסקה', test='R50')]


def certainty(ctx, tgt):
    """Four levels from tested signals that agree (V7 in, the weekly lead in, the hour's range normal, one clear market state). Shown
    only: sizing by certainty (R56) and by volatility (R1) both lowered the money, so the size stays V7's."""
    pts = 0; why = []
    if tgt is not None and tgt >= 50: pts += 1; why.append('V7 בפנים')
    if ctx.get('weekly_state') == 1: pts += 1; why.append('המוביל השבועי בפנים')
    r = (ctx.get('ranges') or {}).get('1h') or {}; sp = ctx.get('state') or {}
    if r.get('sigma_pct') is not None and r['sigma_pct'] < .6: pts += 1; why.append('טווח השעה רגיל')
    if sp.get('probs') and max(sp['probs'].values()) >= .6: pts += 1; why.append('מצב שוק ברור')
    lv = {4: 'גבוהה', 3: 'בינונית', 2: 'נמוכה', 1: 'נמוכה מאוד', 0: 'נמוכה מאוד'}[pts]
    return dict(points=pts, level=lv, why=why, size_effect='אין: R56 ו-R1 הראו שהקטנה לפי ודאות או תנודתיות מורידה את הכסף')


def cases(ctx, tgt):
    """The bull, bear and neutral cases from facts on hand, and the judge."""
    sp = ctx.get('state') or {}; dm = sp.get('dist_ma_pct'); w = ctx.get('weekly_state'); r = (ctx.get('ranges') or {}).get('4h') or {}
    bull = [x for x in [f'מעל ממוצע 100 הימים ב-{dm:.1f}%' if dm is not None and dm > 0 else None, 'המומנטום השבועי בפנים' if w == 1 else None, f'V7 מחזיק {tgt:.0f}%' if tgt else None] if x]
    bear = [x for x in [f'מתחת לממוצע 100 הימים ב-{-dm:.1f}%' if dm is not None and dm < 0 else None, 'המומנטום השבועי בחוץ' if w == 0 else None, 'V7 בחוץ' if tgt == 0 else None] if x]
    neutral = [f"80% מ-4 השעות הבאות בין {r['q10']:,.0f} ל-{r['q90']:,.0f}"] if r.get('q10') else []
    return dict(bull=bull, bear=bear, neutral=neutral, judge='V7 מחליט: אף ניבוי כיוון לא עבר מבחן (R10, R12e, R45; ו-R52b מצא קרבה לשפל בלי רווח בקנייה), ולכן הטיעונים מוצגים ולא משנים גודל.')


def map7(ctx, n):
    """The map's seven questions (board, part 1), answered from what exists."""
    sp = ctx.get('state') or {}; lab = ctx.get('state_label'); pb = ctx.get('playbook_row') or {}; rg = ctx.get('ranges') or {}; plan = ctx.get('plan') or {}
    stress = ctx.get('stress') or {}; reg = n['reg']; f = ctx.get('forward') or {}
    q = []
    q.append(dict(n=1, q='מה המצב עכשיו, ועד כמה אני בטוח?', a=(f"{lab}" if lab else 'המצב עוד לא חושב') + (f"; V7 {n['tgt']:.0f}%" if n['tgt'] is not None else '') + f"; ודאות {certainty(ctx, n['tgt'])['level']}",
                  numbers=dict(state_probs=sp.get('probs'), v7_target_pct=n['tgt'], p_up_1d=n['p1'], p_up_1d_corrected=n['c2'])))
    q.append(dict(n=2, q='מתי היה מצב דומה, ומה קרה אחריו?', a=(f"{pb.get('months')} חודשים כאלה מ-2016: V7 ממוצע {((pb.get('mean_pct') or {}).get('ליבת V7'))}% לחודש, החזקה {((pb.get('mean_pct') or {}).get('החזקה'))}%" if pb.get('months') else 'אין עדיין טבלה למצב הזה'),
                  numbers=dict(months=pb.get('months'), mean_pct=pb.get('mean_pct'), best=pb.get('best')), note='R55: לבחור שיטה לפי זה הפסיד ל-V7'))
    r1 = rg.get('1h') or {}; r4 = rg.get('4h') or {}
    q.append(dict(n=3, q='מה הטווח, ומה הסיכוי לכל מחיר?', a=(f"שעה: 80% בין {r1['q10']:,.0f} ל-{r1['q90']:,.0f}; 4 שעות: בין {r4['q10']:,.0f} ל-{r4['q90']:,.0f}" if r1.get('q10') and r4.get('q10') else 'הטווח של השעה עוד לא חושב')
                  + (f"; היום: E1 {plan['entries'][0]['price']:,.0f} (70%), T1 {plan['targets'][0]['price']:,.0f} (70%)" if plan.get('entries') else ''), numbers=dict(h1=r1, h4=r4), note='R53 ו-R25b: מכוילים'))
    q.append(dict(n=4, q='כמה שווה כל פעולה אחרי עלויות, כולל לא לעשות כלום?', a='לפי המבחנים: רק V7 והקציר שווים משהו אחרי עלויות; השאר שליליים', table=EV_ACTIONS,
                  numbers=dict(cost_today_usd=n['cost'])))
    q.append(dict(n=5, q='מה הכי גרוע שיכול לקרות, והאם אעמוד בזה?', a=(f"אם חלון לחץ יחזור עכשיו: עד {stress.get('worst_now_pct')}% לחשבון" if stress.get('worst_now_pct') is not None else 'חלונות הלחץ עוד לא חושבו לחשבון')
                  + (f"; שבוע רע (2 סטיות) כ-{n['r7']:.0f}$" if n['r7'] else '') + (f"; ירידה מהשיא עכשיו {n['dd']:.1f}% מתוך תקציב 35%" if n['dd'] is not None else ''),
                  numbers=dict(worst_now_pct=stress.get('worst_now_pct'), loss_2sd_week_usd=n['r7'], dd_pct=n['dd'])))
    proven = [x for x, ok in (('ליבת V7 (R1, R35, R58 עמיד)', True), ('הטווחים (R24, R25b, R53)', all(t in reg for t in ('R24', 'R25b'))), ('קציר הטווח (R3)', 'R3' in reg), ('שורט בחצי (R6b)', 'R6b' in reg)) if ok]
    q.append(dict(n=6, q='היכולת שלי כאן הוכחה, או שאני מנחש?', a='הוכח: ' + ', '.join(proven) + '. לא הוכח: כיוון ליום עד חודש, מגמות קטנות, מדרגות, מימון כאות',
                  numbers=dict(passed=sorted(reg))))
    q.append(dict(n=7, q='מה אבדוק, מתי, ומה ישנה את דעתי?', a='; '.join(x for x in [f.get('F1'), f.get('F2'), f.get('F3'), f.get('factory')] if x) or 'מבחני הקדימה רצים',
                  numbers=f, note='רק מבחן שעובר משנה משהו בכסף; ירידה מעבר ל-35% היא אזהרה (חסימה רק עם risk.dd_block)'))
    return q


TRIG = dict(move_sigmas=2., event_within_h=1.)


def triggers(last, now):
    """The event loop (rec 21): what happened since the last decision that should make the manager look again."""
    out = []
    if not last: return ['ההחלטה הראשונה']
    try:
        p0, p1, s = float(last.get('price') or 0), float(now.get('price') or 0), float(now.get('sigma_1h_pct') or 0) / 100
        if p0 and p1 and s and abs(math.log(p1 / p0)) >= TRIG['move_sigmas'] * s: out.append(f'המחיר זז {(p1 / p0 - 1) * 100:+.2f}% (מעל {TRIG["move_sigmas"]:g} סטיות של שעה)')
    except Exception: pass
    if (now.get('fills') or 0) > (last.get('fills') or 0): out.append('מילוי חדש בחשבון')
    if now.get('event_in_h') is not None and now['event_in_h'] <= TRIG['event_within_h'] and last.get('event_in_h') != now.get('event_in_h'): out.append('אירוע מתקרב: ' + str(now.get('event') or ''))
    if now.get('state') and last.get('state') and now['state'] != last['state']: out.append('מצב השוק השתנה')
    if now.get('v7_target') is not None and last.get('v7_target') is not None and now['v7_target'] != last['v7_target']: out.append('V7 שינה יעד')
    return out


def loop_log(home, row, keep=2000):
    p = os.path.join(home, 'data', 'portfolio', 'loop.jsonl'); os.makedirs(os.path.dirname(p), exist_ok=True)
    rows = []
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try: rows.append(json.loads(ln))
            except Exception: pass
    rows = (rows + [row])[-keep:]; tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(tmp, p); return rows


def loop_rows(home, n=60):
    p = os.path.join(home, 'data', 'portfolio', 'loop.jsonl'); out = []
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try: out.append(json.loads(ln))
            except Exception: pass
    return out[-n:]


def _path(home): return os.path.join(home, 'data', 'portfolio', 'decisions.jsonl')


def record(home, dec, keep=400):
    """One record a day (the day's last one wins)."""
    p = _path(home); os.makedirs(os.path.dirname(p), exist_ok=True); rows = load(home)
    rows = [r for r in rows if r.get('day') != dec.get('day')] + [dec]; rows = rows[-keep:]
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(tmp, p); return len(rows)


def load(home):
    p = _path(home); out = []
    if not os.path.exists(p): return out
    for ln in open(p, encoding='utf-8'):
        try: out.append(json.loads(ln))
        except Exception: pass
    return out


def view(home, live=None):
    rows = load(home); last = live or (rows[-1] if rows else None)
    hist = [dict(day=r.get('day'), action=r.get('action'), exposure=((r.get('questions') or [{}] * 3)[2].get('n') or {}).get('exposure_pct'),
                 dd=((r.get('questions') or [{}] * 5)[4].get('n') or {}).get('dd_pct'), warnings=r.get('warnings')) for r in rows[-120:]]
    return dict(ok=True, last=last, history=hist, plan=PLAN, targets=TARGETS, limits=LIMITS, sleeves=SLEEVES if not last else last.get('sleeves'), records=len(rows), loop=loop_rows(home)[::-1], ev_actions=EV_ACTIONS)


def digest(v):
    """For the AI brain: the seven answers in one line each."""
    l_ = (v or {}).get('last')
    if not l_: return None
    return dict(action=l_.get('action'), answers={q['q']: q['a'] for q in l_.get('questions') or []}, warnings=l_.get('warnings'),
                money=[s['he'] for s in l_.get('sleeves') or [] if s.get('state') == 'בכסף'])
