"""V0.11 stage 2, batch S2F: the goal and expectation cards (engine_safety.goal_cards, display only) and the glide dial's arithmetic (D1.4, enforce.glide).

Six cards on the risk page, each with two kinds of numbers that are never mixed:
  research   from the V0.11 research files (research_V0.11/RESULTS.md, out/D7, out/D14, out/D2, out/D3, out/D1), in sample, up to 2025-12-08, a simulation of
             V7ns. Every such number is labelled so on the page: a description of one good history, not a forecast.
  own        from the bot's own books: this account and V7ns on paper in this bot. A missing one says so and is never replaced. Every number of the account that a
             new starting point begins again (return, holding, drawdown, days, gap) says from which point it is counted (_since); before one full day there is
             none. A number of the whole journal (fees, this year's sales) names its own base.

  D7.3  the drawdowns V7ns had and the ones to expect    D7.4  what a small account loses to the exchange's minimum order    D14.4  timing luck: the decision
  hour, and beside it the start date                      D1.4  the glide dial (an option of the owner, off by default)
  D2.2  the accountant flag: at which tax rate holding wins after tax. Generic rule types only (policy.TAX_TYPES, the empty profile of P58): no country is
        named, guessed or asked for                       D3.3  a second venue: what splitting costs and when it pays

Nothing here reads a file, a key or the network, and no decision, order or limit reads a card. glide() is the one function the executor uses (livebot._glide_step)."""

GLIDE_DIAL = .75          # D1.4's registered fixed dial
GLIDE_MONTHS = 36         # D1.4's deposit plan: three years of the monthly amount
SRC = 'מחקר V0.11, בתוך המדגם, עד 8.12.2025'
NOT_YET = 'עוד אין נתון'


def _f(x):
    try: v = float(x)
    except (TypeError, ValueError): return None
    return v if v == v and abs(v) != float('inf') else None


def glide(W, monthly):
    """D1.4: the largest share of V7ns's target the account should take: min(1, 0.75 x (1 + H/W)), H = 36 x the monthly deposit, W = the account's value. Never
    under 0.75, never over 1. None when W or the plan is not known."""
    W, m = _f(W), _f(monthly)
    if W is None or m is None or W <= 0 or m < 0: return None
    return min(1., GLIDE_DIAL * (1. + GLIDE_MONTHS * m / W))


def binds_over(monthly):
    """the account value from which the glide is under 1 (three times the plan)"""
    m = _f(monthly); return None if m is None or m < 0 else round(GLIDE_MONTHS * m * GLIDE_DIAL / (1 - GLIDE_DIAL), 2)


# ---------------------------------------------------------------- the research's numbers (constants; the source of each is on its card)
DD = {'1': {'30': (56.0, 94.0, 99.6), '50': (9.3, 34.2, 59.3), '65': (.7, 6.5, 15.1)}, '0.75': {'30': (30.5, 72.6, 93.4), '50': (1.7, 9.4, 21.0), '65': (.0, .7, 2.2)},
      '0.5': {'30': (5.9, 23.8, 44.4), '50': (.0, .5, 1.6), '65': (.0, .0, .0)}}          # D7.3: P(a drawdown of at least d within 1 / 3 / 6 years), %
DD_SPLIT = {'30': ((67.9, 97.5, 99.9), (18.9, 56.1, 82.8)), '50': ((14.9, 45.9, 73.8), (.4, 4.2, 10.8)), '65': ((2.0, 10.6, 22.8), (.0, .2, .8))}      # from the years to 2021 alone, from 2022 on alone
NAV = {'70': (17.8, 22.4, 22.9), '50': (3.3, 5.9, 6.2), '35': (.2, 1.3, 1.5)}               # D7.3: P(the value ever under x% of today)
DD_HIST = -65.5
FRICTION = dict(n=28, mean=-.86, p10=-1.96, median=-.50, p90=.40, worst=-4.51, worse_share=75)
HOURS = dict(lo=49.0, hi=71.7, median=62.0, sd=6.6, own=71.0, rank=2, worst_hour=11, dd_lo=-76.6, dd_hi=-63.9, dd_median=-67.7, own_s2=43.7, median_s2=29.5)
STARTS = dict(n=28, lo=-44.5, p10=-1.4, p25=20.7, median=54.0, p75=90.3, p90=276.6, hi=652.9, neg=3)          # from the 28 one-year windows of D7.4 that end before 2025-12-09
TAX = dict(t_sold=65.2, t_never=45.2, w_never=37.0, beat={'F20': (89.3, 73.8), 'F40': (77.4, 39.3), 'NO20': (60.7, 52.4), 'NO40': (2.4, 0.), 'B45|F20': (51.2, 29.8)})          # 5-year windows: V7ns ends above a hold that was sold / never sold
VENUE = dict(cost=2., cost_lo=1.9, cost_hi=2.6, pays=4, of=24, haz=2, single=18.1, split=3.2, s2_small=0, s2_big=2, s2_of=12)          # s2: the runs that start in 2022 (rows that pay: a small account, 1,000$; of how many each)
GLIDE_R = {'10': dict(over=1080, median=.9717, p10=.9206, wins=21.1), '25': dict(over=2700, median=.9919, p10=.9346, wins=34.7), '50': dict(over=5400, median=.9947, p10=.9359, wins=43.2)}


# why the glide shown is not a fresh decision (the codes of livebot._glide_stuck and engine.glide_plan_state)
STUCK = dict(no_plan='לא קבעת תוכנית הפקדות', plan_unreadable='הקובץ של תוכנית ההפקדות לא נקרא. שמור את התוכנית כאן מחדש',
             plan_unapproved='תוכנית ההפקדות נכתבה ביד בקובץ ולא אושרה בדף. כדי שתחול, שמור אותה כאן', no_equity='שווי החשבון לא ידוע עכשיו', no_day='אין עדיין יום החלטה של V7',
             no_engine='המנוע לא שולח תוכנית עדכנית', error='תקלה בחישוב של החוגה (הפרטים ביומן)', acct_off='המסחר בחשבון כבוי', not_yet='עוד לא חושבה מאז השינוי האחרון; החישוב בצעד הבא של הבוט')
WAIT_UNKNOWN = 'למה זה ממתין: התוכנית שבתוקף לא ידועה ({why}), ולכן אי אפשר לדעת אם זו הגדלה, והיא מטופלת כהגדלה. עד אז החשיפה נשארת בערכה האחרון.'


def glide_words(g):
    """S2F second fix round (S2F-r2): the state of the glide in words, for the risk page's card and for the live page alike (livebot.glide_note), so the two never disagree. g: mode,
    dial (the exposure in force), why (a code of STUCK) and why_since. now = the state; why, note = why it stands still and what stays meanwhile; line = all of it in one line"""
    md = g.get('mode') or 'off'; why = g.get('why') if md != 'off' else None; dl = _f(g.get('dial'))
    now = {'off': 'כבויה: שום פקודה לא תלויה בה', 'shadow': 'בצל: נרשם מה היא הייתה עושה', 'on': 'פועלת: החשיפה היא הנמוכה מבין החשיפה שקבעת והחוגה' + (f', עכשיו ×{dl:.2f}' if dl is not None else '')}[md]
    if not why: return dict(now=now, why=None, note=None, line=now)
    now = 'עומדת: ' + ('החשיפה נשארת בערכה האחרון' + (f', ×{dl:.2f}' if dl is not None else '') if md == 'on' else 'בצל, ואין עכשיו מה לרשום')
    he = STUCK.get(why, str(why)); note = (f"מאז {g['why_since']} UTC. " if g.get('why_since') else '') + {'on': 'החשיפה נשארת בערכה האחרון ולא עולה עד שהחוגה מחושבת שוב', 'shadow': 'שום פקודה לא תלויה בה'}[md]
    return dict(now=now, why=he, note=note, line=f'{now}. {he}. {note}')


def gap_words(since, new_point):
    """S2F second fix round (S2F-r5): from which date the gap from V7's paper twin counts, in words, for the risk page's card and for the live page's table (livebot.bases)"""
    return f'שני הצדדים נמדדים מ-{since}' if since else 'עוד לא נמדד מנקודת ההתחלה האחרונה: החשבון והתאום צריכים להימדד מאותו יום' if new_point else None


def _r(he, v, note=None): return dict(he=he, value=v, src='research', note=note)
def _o(he, v, note=None, usd=None): return dict(he=he, value=NOT_YET if v is None and usd is None else v, usd=usd, src='own', note=note)
def _p(x, d=1, sign=True): return None if _f(x) is None else _s(float(x), d, '%') if sign else f'{float(x):.{d}f}%'
def _s(x, d=None, u=''):          # a signed number inside Hebrew text keeps its sign on its left and its unit on its right
    return '\u2066' + (f'{x:+g}' if d is None else f'{x:+.{d}f}') + u + '\u2069'
def _days(n): return None if _f(n) is None else f'{float(n):.0f} ימים'
def _since(own):          # the base of the account's own numbers, in words (engine.goal_own: livebot.perf_base)
    return None if not own.get('since') else ('מאז נקודת ההתחלה האחרונה, ' if own.get('new_point') else 'מאז ההתחלה, ') + str(own['since'])
def _span(own, more=''):
    s = _since(own); return None if s is None else s + (' (פחות מיממה)' if own.get('days') is None else f", {_days(own['days'])}") + more
def _card(id, title, say, rows, note, research, table=None): return dict(id=id, title=title, say=say, rows=rows, table=table, note=note, research=research, src=SRC)


def drawdown(own):
    v = own.get('v7ns') or {}
    T = dict(head=['ירידה מהשיא של לפחות', 'בתוך שנה', 'בתוך 3 שנים', 'בתוך 6 שנים', '3 שנים (עד 2021)', '3 שנים (מ-2022)'],
             rows=[[f'{d}%'] + [f'{x:g}%' for x in DD['1'][d]] + [f'{s[1]:g}%' for s in DD_SPLIT[d]] for d in ('30', '50', '65')])
    return _card('D7.3', 'ירידות: מה היה ולמה לצפות', 'ירידה עמוקה היא חלק רגיל מ-V7ns, לא סימן לתקלה.', [
        _o('הירידה המרבית בחשבון שלך', _p(own.get('max_dd_pct')), _span(own, ', בלי הפקדות ומשיכות')),
        _o('הירידה המרבית של V7ns על נייר בבוט', _p(v.get('max_dd_pct')), None if v.get('days') is None else (f"מאז תחילת הרישום שלו, {v['since']}, " if v.get('since') else '') + _days(v['days'])),
        _r('הירידה העמוקה ביותר של V7ns, 2014 עד 8.12.2025', _p(DD_HIST)),
        _r('הסיכוי שהשווי יירד אי פעם מתחת לחצי מהיום, תוך 3 שנים', f"{NAV['50'][1]:g}%", f"מתחת ל-70% מהיום: {NAV['70'][1]:g}%"),
        _r('חשיפה של 0.75: סיכוי לירידה של 50% בתוך 3 שנים', f"{DD['0.75']['50'][1]:g}%", f"בחשיפה מלאה: {DD['1']['50'][1]:g}%")],
        'הטבלה: הסיכוי לראות ירידה כזו לפחות פעם אחת. שתי העמודות האחרונות הן אותו חישוב רק לפי השנים עד 2021, ורק לפי השנים מ-2022: המרחק ביניהן הוא אי הוודאות האמיתית. '
        'תיאור של היסטוריה אחת, לא תחזית.', 'out/D7/RESULTS_D7.md D7.3 (5,000 מסלולים מוגרלים מהתשואות היומיות)', T)


def friction(own):
    m, e = _f(own.get('min_usd')), _f(own.get('equity')); st = None if not m or not e or e <= 0 else m / e * 100; ot = 'כולל גם עמלות, מילויים ומסלולים אחרים, לא רק את המינימום'
    gw = gap_words(own.get('gap_since'), own.get('new_point')); gap = (gw + '. ' if gw else '') + ot
    return _card('D7.4', 'חיכוך של חשבון קטן', 'בחשבון קטן חלק מהצעדים של V7 קטנים מהמינימום של הבורסה, ולכן הם מחכים או מתעגלים.', [
        _o('הצעד הקטן ביותר שהחשבון שלך יכול לבצע', _p(st, sign=False), 'המינימום של הבורסה חלקי השווי: שינוי יעד קטן מזה ממתין'),
        _o('הפער בין החשבון שלך לתאום של V7 על נייר', None if _f(own.get('divergence_pct')) is None else f"{_s(float(own['divergence_pct']), 2)} נקודות", gap),
        _o('עמלות ששולמו בפועל', None, 'מכל היומן' + (f", מ-{own['fees_since']}" if own.get('fees_since') else '') + (', גם לפני נקודת ההתחלה האחרונה' if own.get('new_point') else ''), usd=_f(own.get('fees_usd'))),
        _r('הפער של חשבון קטן מחשבון של 10,000$, בשנה', f"{_s(FRICTION['mean'], 2)} נקודות בממוצע", f"חציון {_s(FRICTION['median'], 2)}. בעשירית מהשנים מתחת ל {_s(FRICTION['p10'], 2)}. הגרועה {_s(FRICTION['worst'], 2)}"),
        _r('בכמה מהשנים החשבון הקטן פיגר', f"{FRICTION['worse_share']}%", f"{FRICTION['n']} חלונות של שנה")],
        'המחקר הריץ את אותו V7ns בחשבון של פחות מ-100$ ובחשבון של 10,000$, בלי עמלה. הפער קטן ליד התנודות של V7 עצמו, והוא נעלם כשהחשבון גדל.', 'out/D7/RESULTS_D7.md D7.4')


def timing(own):
    H, S = HOURS, STARTS; new = own.get('new_point'); st = own.get('started'); d = 'פחות מיממה' if own.get('since') and own.get('days') is None else _days(own.get('days'))
    return _card('D14.4', 'מזל של תזמון', 'חלק מהתוצאה הוא השעה שבה מחליטים והיום שבו התחלת, לא האיכות של הכלל.', [
        _o('נקודת ההתחלה האחרונה של המספרים שלך' if new else 'מתי החשבון התחיל', own.get('since'), d if not new else f"{d}. החשבון עצמו התחיל ב-{st}; המספרים שלפני הנקודה נשמרים בצד" if st else d),
        _o('התשואה שלך מאז, בלי הפקדות ומשיכות', _p(own.get('twr_pct')), _since(own) if _f(own.get('hold_pct')) is None else f"{_since(own)}. החזקה באותו זמן: {_p(own['hold_pct'])}. נקודת התחלה אחת לא מספיקה כדי לשפוט את הכלל"),
        _r('תשואה שנתית לפי שעת ההחלטה, 24 שעות', f"{H['lo']:g}% עד {H['hi']:g}%", f"חציון {H['median']:g}%, סטיית תקן {H['sd']:g} נקודות"),
        _r('השעה של הבוט (00:00 UTC)', f"{H['own']:g}%", f"מקום {H['rank']} מ-24. מ-2022 בלבד: {H['own_s2']:g}% מול חציון {H['median_s2']:g}%. חלק מהיתרון הזה יכול להיות התאמה לעבר"),
        _r('הירידה המרבית לפי שעת ההחלטה', f"{_s(H['dd_lo'], u='%')} עד {_s(H['dd_hi'], u='%')}", f"חציון {_s(H['dd_median'], u='%')}"),
        _r('תשואה של שנה אחת לפי תאריך ההתחלה', f"{_s(S['p10'], u='%')} עד {_s(S['p90'], u='%')}", f"שמונה מכל עשר התחלות, מתוך {S['n']}. חציון {_s(S['median'], u='%')}, הקצוות {_s(S['lo'], u='%')} ו {_s(S['hi'], u='%')}, {S['neg']} הסתיימו בהפסד")],
        'שתי הפרדות: השעה (D14.4) ותאריך ההתחלה (מאותם חלונות של D7.4). הציפייה הזהירה היא החציון של 24 השעות, לא השעה של הבוט. פיצול ההחלטה בין כמה שעות נבדק ונכשל, ולכן השעה לא משתנה.',
        'out/D14/RESULTS_D14.md (a), out/D7/RESULTS_D7.md D7.4')


def accountant(own, tax=None, types=None):
    k = tax if tax in (types or {}) and tax else None; b = TAX['beat'].get(k); n = own.get('sells_year')
    return _card('D2.2', 'דגל לרואה חשבון', f"אם שיעור המס על הרווח גבוה מ-{TAX['t_never']:.0f}% בערך, החזקה בלי מכירה ניצחה את V7ns אחרי מס.", [
        _o('סוג כלל המס שקבעת', types.get(k) if k else 'לא נקבע', 'נקבע בדף הכללים. סוג כללי בלבד: הבוט לא שואל, לא מנחש ולא מציג מדינה'),
        _o('מכירות בחשבון שלך השנה', None if n is None else str(n), 'מ-1 בינואר, מכל היומן. כל מכירה היא מימוש'),
        _r('שיעור המס האחיד שבו V7ns שווה להחזקה שלא נמכרה', f"{TAX['t_never']:g}%", f"חציון של חלונות של 5 שנים: {TAX['w_never']:g}%. מול החזקה שנמכרת בסוף: {TAX['t_sold']:g}%")]
        + ([_r('לפי הסוג שקבעת: V7ns ניצח אחרי מס', f'{b[0]:g}% מהחלונות של 5 שנים', f'מול החזקה שלא נמכרה: {b[1]:g}%')] if b else
           [_r(f'{h}: V7ns ניצח אחרי מס', f"{TAX['beat'][t][0]:g}% מהחלונות של 5 שנים", f"מול החזקה שלא נמכרה: {TAX['beat'][t][1]:g}%") for t, h in
            (('F20', 'מס אחיד 20% עם קיזוז הפסדים'), ('F40', 'מס אחיד 40% עם קיזוז הפסדים'), ('NO40', 'מס 40% בלי קיזוז הפסדים'), ('B45|F20', 'הבוט כהכנסה עסקית 45%, ההחזקה 20%'))]),
        'ארבע שאלות לרואה חשבון, לפני שהחשבון גדל: 1. האם הפסדים מקוזזים מול רווחים ועוברים לשנים הבאות, או שכל מכירה ממוסה לבד? 2. עשרות מכירות בשנה, החזקה של ימים ואוטומציה מלאה: האם זו השקעה '
        'או הכנסה עסקית? 3. האם יש פטור או שיעור מופחת אחרי תקופת החזקה, וממתי? 4. האם מותר לבחור איזו מנה נמכרת, ואיך מתעדים את הבחירה בכל מכירה? זה חישוב כללי, לא ייעוץ מס.', 'out/D2/RESULTS_D2.md D2.2')


def venue(own):
    V = VENUE
    return _card('D3.3', 'בורסה שנייה', 'פיצול בין שתי בורסות עולה כסף כל שנה, ומשתלם רק אם בורסה נופלת ולוקחת הכול.', [
        _o('כמה בורסות מחזיקות את החשבון שלך', '1', 'הכסף שהבוט מנהל יושב ב-CEX.IO בלבד'),
        _r('העלות של פיצול, לפני כל נפילה', f"כ-{V['cost']:g} נקודות תשואה בשנה", f"{V['cost_lo']:g} עד {V['cost_hi']:g}: עמלות ומינימום בשני חשבונות קטנים"),
        _r('באילו הנחות הפיצול השתלם', f"{V['pays']} מ-{V['of']}", f"רק בסיכוי נפילה של {V['haz']}% בשנה עם אובדן מלא. אותה תוצאה בחשבון קטן ובחשבון של 1,000$. בהרצות שמתחילות ב-2022 בלבד: {V['s2_small']} מ-{V['s2_of']} בחשבון קטן, {V['s2_big']} מ-{V['s2_of']} בחשבון של 1,000$, באותן הנחות"),
        _r(f"סיכוי להפסיד יותר מחצי בתוך 10 שנים, בהנחה של {V['haz']}% ואובדן מלא", f"{V['single']:g}% בבורסה אחת, {V['split']:g}% בשתיים")],
        'סיכויי הנפילה הם הנחות של המחקר, לא מדידה של CEX.IO. אם לפתוח חשבון נוסף, ואם אתה רשאי, זו החלטה שלך. הבוט לא מעביר כסף בין בורסות.', 'out/D3/RESULTS_D3.md D3.3')


def glide_card(g):
    """g: livebot.glide_view() with the engine's dep90 facts and waiting. S2F fix round (issue 4): 'on' reads as working only when the last decision used the plan, the
    account's value and the engine's plan of now; else a row says why it stands still, since when, and that the exposure stays at its last value"""
    md = g.get('mode') or 'off'; m = _f(g.get('monthly')); x = _f(g.get('g')); own = _f(g.get('dial_own'))
    why = g.get('why'); wh = STUCK.get(why, str(why)) if why else None; w = glide_words(g)          # (the live page writes the same words: glide_words)
    if x is None: s = 'לא חושבה: ' + (wh or ('לא קבעת תוכנית הפקדות' if m is None else 'אין עדיין שווי חשבון'))
    elif own is not None and own <= x + 1e-9: s = f'×{x:.2f}: לא מקטינה (החשיפה שלך ×{own:g})'
    else: s = f'×{x:.2f} במקום ×{own:g}' if own is not None else f'×{x:.2f}'
    T = dict(head=['הפקדה בחודש', 'מתחילה להקטין משווי של', 'סוף חציוני מול חשיפה מלאה', 'העשירון הגרוע מול חשיפה מלאה', 'חלונות שבהם סיימה גבוה יותר'],
             rows=[[f'{k}$', f"{v['over']:,}$", _p((v['median'] - 1) * 100), _p((v['p10'] - 1) * 100), f"{v['wins']:g}%"] for k, v in GLIDE_R.items()])
    dep = 'אם ההפקדות לא מגיעות, הקטן את התוכנית' + (f". נספר מ-{g['dep90_since']}" if g.get('dep90_since') else '') + (f". בלי {g['dep90_gaps']} פערי פתיחה: שינוי שנמצא אחרי שעות בלי קריאת יתרה, ולא ידוע אם הוא הפקדה" if g.get('dep90_gaps') else '')
    return dict(_card('D1.4', 'חוגת גלישה לפי ההפקדות (אפשרות שלך)', 'כשההפקדות העתידיות גדולות מול החשבון, הוא נשאר בחשיפה מלאה. כשהחשבון גדל, החשיפה יורדת בהדרגה עד 0.75.', [
        _o('המצב', w['now'])] + ([_o('למה היא עומדת', w['why'], w['note'])] if w['why'] else []) + [_o('החוגה עכשיו', s),
        _o('תוכנית ההפקדות שלך, בחודש', (STUCK['plan_unapproved'] if why == 'plan_unapproved' else NOT_YET) if m is None else None, 'נשמרת במחשב שלך בלבד. מה שאושר בדף הוא מה שקובע; במסמכי האישור יש רק טביעה שלה, לא הסכום', usd=m),
        _o('החוגה מקטינה מעל שווי של', NOT_YET if m is None else None, 'פי 3 מ-36 הפקדות', usd=binds_over(m)),
        _o('הפקדות נטו ב-90 הימים האחרונים', None, dep, usd=_f(g.get('dep90_usd'))),
        _o('בכמה הליבה קטנה בגללה' if md == 'on' else 'בכמה הליבה הייתה קטנה יותר אילו פעלה', None, 'לפי היעד של היום. הפרש שמתחת למינימום של הבורסה לא נשלח כפקודה', usd=_f(g.get('less_usd')))],
        'החוגה נמוכה מהכלל של היום או שווה לו, אף פעם לא גבוהה ממנו. המחיר: ברוב החלונות של המחקר היא סיימה מתחת לחשיפה מלאה (הטבלה), עם פחות דולרים בסיכון בירידות. מול חשיפה קבועה של 0.75 היא הייתה טובה '
        'יותר בכל שלוש ההפקדות, כמעט מעצם ההגדרה. הפעלה חלה מיד; כיבוי או הגדלת התוכנית כשהיא פועלת מגדילים סיכון, ולכן ממתינים 24 שעות.', 'out/D1/RESULTS_D1.md D1.4 (95 חלונות של 4 שנים, מחשבון קטן, הפקדה כל חודש)', T), glide=dict(mode=md, waiting=g.get('waiting')))


def build(own=None, glide_facts=None, tax=None, types=None):
    """every card; one that raises is shown with its error and the others stay"""
    own = own or {}; out = []
    for id, fn in (('D7.3', lambda: drawdown(own)), ('D7.4', lambda: friction(own)), ('D14.4', lambda: timing(own)), ('D1.4', lambda: glide_card(glide_facts or {})), ('D2.2', lambda: accountant(own, tax, types)), ('D3.3', lambda: venue(own))):
        try: out.append(fn())
        except Exception as e: out.append(dict(id=id, title=id, error=f'{type(e).__name__}: {str(e)[:120]}', rows=[]))
    return out
