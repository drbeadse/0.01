"""V0.11 stage 2, batch S2E (the owner's request, task 60; O24(a)): one list of every open proposal to move something between shadow and real money.

A proposal never does anything by itself: a promotion and a demotion both wait for the owner's click. What a click does: a demotion lowers risk and holds at once
(the module moves to shadow; the harvest's money is set aside); a promotion raises risk, so it goes through the 24-hour governance and is checked again when it comes due.

Every row carries its evidence, how many trials stand behind it, and what the evidence is worth. The harvest gate's rule G1 stays a proposal signal (O13): a rule
that takes a ladder with no edge for a good one in 0.148 of the simulated worlds of V7's bootstrap is not proof at the level of the research vault, and each of
its rows says so. A module whose paper twin failed P0-C1 supports no proposal: its row says unfaithful and has no button.

build() is pure: facts in, rows out. The engine gathers the facts (modules_api) and carries out an answer (proposal_answer)."""
import json, os, hashlib

G1_FALSE = .148        # O13: G1's 'costs' check passes a ladder with no edge this often in the V7 bootstrap world
G1_NOTE = f'האות הזה (G1) אינו ראיה ברמת הכספת: בבדיקה בעולם של V7 הוא אישר מסלול בלי יתרון ב-{G1_FALSE:g} מהמקרים. הוא רק הצעה לבדוק.'
FWD_NOTE = 'ראיה מנייר בזמן אמת בלבד: לא נבדקה בכספת המחקר.'
NO_ROUTE = 'אין למסלול הזה דרך לכסף אמיתי: קודם צריך כלל כתוב ובדיקה שנרשמה מראש.'
KIND_HE = dict(demote='הורדה', promote='קידום', change='שינוי', info='לידיעה')
EXEC_HIDE_D = 28          # V0.11 FINB (OWN-1): a refused wait of the execution study is proposed again after this many days (the owner's decision)

# S2E fix round (O24(a)): THE table of every act that the loop, the authority or the lessons they set do by themselves on real money: its direction and where the code does it.
#   d      'lower' = enforce.demote_by_owner; 'raise' = enforce.raise_by_owner (a mixed or an unknown direction is a raise); 'split' = by what it does now, asked each time
#          'lock'  = a safety lock or the end of a permission the owner gave for as long as it holds: at once, never a proposal
#          'click' = a part of the owner's own click (he turned the authority on or off, released its freeze, approved a proposal, sent a request)
#   by     who acts; he: the act in words (the page and KNOWN_LIMITS name them from here); at: (file, function, what is called or set there)
# tests/test_v011_s2e.py reads the code (authority.py, loop.py, lessons.py, and the setters' calls in engine.py): an act or a place that is not here, or that is here and not in the code, fails it.
def _a(d, by, he, *at): return dict(d=d, by=by, he=he, at=tuple(at))
AUTO = dict(
    demote=_a('lower', 'authority', 'השהיית הקציר כשהמבחן שלו לא מחזיק', ('authority.py', 'daily', 'auto_pause'), ('authority.py', 'daily', 'set_harvest')),
    paused=_a('lower', 'loop', 'השהיית הקציר לפי פסק הדין של הלולאה', ('loop.py', 'decide', 'auto_pause'), ('loop.py', 'decide', 'set_harvest')),
    ladder_paused=_a('lower', 'loop', 'השהיית הקציר בידי הסולם', ('loop.py', '_ladder', 'auto_pause'), ('loop.py', '_ladder', 'set_harvest')),
    gates_on=_a('lower', 'authority', 'הדלקת האכיפה של המקצה ושל מצב השוק', ('authority.py', '_do', 'route:gates'), ('authority.py', '_do', 'A:gates'), ('authority.py', '_connect', 'route:gates')),
    lessons_a=_a('lower', 'lessons', 'לקח מהדק שנכנס לתוקף במצב a שהסמכות הפעילה', ('lessons.py', '_apply_mode', 'active'), ('lessons.py', 'cycle', 'active')),
    ladder_up=_a('raise', 'loop', 'הסולם מעלה את הקציר לכסף אמיתי או צעד', ('loop.py', '_raise', 'auto_raise'), ('loop.py', '_raise', 'set_harvest'), ('loop.py', '_ladder', '_raise')),
    promoted=_a('raise', 'loop', 'הלולאה מעלה את הקציר לכסף אמיתי', ('loop.py', 'decide', '_raise')),
    release_cash=_a('raise', 'authority', 'הסמכות מעבירה כסף פנוי של הקציר לליבה', ('authority.py', 'daily', 'hv_release_cash'), ('authority.py', 'daily', 'set_harvest'), ('authority.py', 'apply', 'route:release')),
    ai_on=_a('raise', 'authority', 'מוח ה-AI מקבל סמכות על יעד הליבה', ('authority.py', 'daily', 'set_authority'), ('authority.py', 'daily', 'A:ai_by_authority'), ('authority.py', 'ai_approved', 'A:ai_by_authority')),
    follow_on=_a('raise', 'authority', 'הליבה מתחילה לעקוב אחרי האלוף', ('authority.py', '_connect', 'A:champion'), ('authority.py', 'apply', 'A:champion'), ('authority.py', 'apply', 'C:approved')),
    follow_step=_a('raise', 'authority', 'הליבה עולה שלב במעקב אחרי האלוף', ('authority.py', '_do', 'C:step')),
    experiment=_a('raise', 'authority', 'ניסוי בכסף קטן', ('authority.py', '_connect', 'route:experiment'), ('authority.py', '_connect', 'A:experiment'), ('authority.py', 'apply', 'route:experiment'), ('authority.py', 'apply', 'A:experiment')),
    cons_off=_a('raise', 'authority', 'הליבה חוזרת מהמצב השמרני ל-V7', ('authority.py', '_do', 'route:core_mode'), ('authority.py', '_do', 'A:cons')),
    gates_off=_a('raise', 'authority', 'כיבוי האכיפה של המקצה ושל מצב השוק', ('authority.py', '_do', 'route:gates'), ('authority.py', '_do', 'A:gates')),
    hv_variant_off=_a('raise', 'authority', 'הקציר חוזר לשער הרגיל שלו', ('authority.py', '_do', 'A:hv_variant')),
    promote_lesson=_a('split', 'authority', 'קידום לקח (מהדק: הורדה; מרחיב: העלאה)', ('authority.py', 'daily', 'promote'), ('authority.py', 'apply', 'promote')),
    hv_variant=_a('split', 'authority', 'הקציר לוקח את השער של הגרסה השעתית (שער ראשון: הורדה; שער אחר במקומו: העלאה)', ('authority.py', '_do', 'A:hv_variant')),
    cons_on=_a('split', 'authority', 'הליבה עוברת למצב השמרני (V8) (הורדה; במקום ניסוי שרץ בליבה: העלאה)', ('authority.py', '_do', 'route:core_mode'), ('authority.py', '_do', 'A:cons')),
    follow_off=_a('split', 'authority', 'הליבה מפסיקה לעקוב אחרי האלוף (הורדה כשהוא מחזיק יותר מ-V7 עכשיו; אחרת העלאה)', ('authority.py', '_do', 'A:champion')),
    ai_off=_a('split', 'loop', 'הסמכות של מוח ה-AI נגמרת כשפסק הדין השתנה (הורדה כשהוא מחזיק יותר מ-V7 עכשיו; אחרת העלאה)', ('engine.py', 'ai_authority_end', 'check_authority'), ('engine.py', 'ai_off_apply', 'check_authority')),
    lead_held=_a('lock', 'authority', 'מוביל שהסיום שלו הגיע ומחכה לתשובה שלך (מוח ה-AI שפסק הדין שלו השתנה, אלוף שכבר לא מועמד 14 ימים) לא מחליט יותר כלום: הליבה מחזיקה את הנמוך מבין היעד של V7 והיעד האחרון שהוחל', ('authority.py', '_ended', 'C:end'), ('authority.py', '_connect', 'C:end')),
    frozen=_a('lock', 'authority', 'ההקפאה של הסמכות: אין הגדלות, והאלוף לא מוביל את הליבה (עם raise_by_owner על on הליבה לא עולה בגללה מעל היעד הנמוך שהאלוף החזיק)', ('authority.py', 'daily', 'A:frozen'), ('authority.py', 'daily', 'autonomy:0')),
    l4_ramp=_a('lock', 'loop', 'הרמפה של כללי L4: המעקב אחרי האלוף נשאר מתחת לשלב שאושר, ואף פעם לא מעליו', ('loop.py', '_l4', 'F:ramp')),
    ladder_down=_a('lock', 'authority', 'סולם שהסמכות של V0.10 הפעילה חוזר לרמה 1 (לא מזיז כסף)', ('authority.py', '_ladder_own', 'set_autonomy')),
    experiment_decay=_a('lock', 'factory', 'ניסוי שנחלש מול ההבטחה שלו נעצר (factory.decay_stops_experiment, כבוי)', ('engine.py', 'rc99_daily', 'stop_experiment')),
    authority_on=_a('click', 'owner', 'הפעלה, כיבוי ושחרור של הסמכות', ('authority.py', 'set', 'set_envelope'), ('authority.py', 'set', 'set_autonomy'), ('authority.py', 'set', 'set_mode'), ('authority.py', 'set', 'set_authority'),
                    ('authority.py', 'set', 'A:ai_by_authority'), ('authority.py', 'set', 'A:frozen'), ('authority.py', 'release', 'A:frozen'), ('authority.py', 'release', 'set_autonomy'), ('authority.py', 'daily', 'route:gates'), ('authority.py', 'daily', 'A:gates')),
    envelope_size=_a('click', 'owner', 'המעטפת נשארת בגודל החשבון, כפי שאישרת כשהפעלת את הסמכות (גבול לחישוב; כל העלאה בתוכה היא פעולה נפרדת בטבלה הזו)', ('authority.py', 'daily', 'E:total_usd')),
    accept=_a('click', 'owner', 'הצעה של הלולאה שאישרת', ('loop.py', 'accept', 'hv_owner_real'), ('loop.py', 'accept', 'set_harvest')))
AUTO_SWITCH = dict(lower='demote_by_owner', **{'raise': 'raise_by_owner'})
AUTO_NOT = ('error', 'strike', 'demote_wait', 'rejected', 'experiment_blocked', 'release', 'on', 'off')          # records of the authority with no act of its own on real money


def auto_he(lower, raise_, cash=None):
    """what the loop and the authority do by themselves on real money, by the owner's two switches as they are now (the page; the acts are named from AUTO)"""
    names = lambda d: '; '.join(a['he'] for a in AUTO.values() if a['d'] == d)
    say = dict(on='הן הצעות שמחכות לך ברשימה, ושום דבר לא קורה בלי התשובה שלך', shadow='עדיין קורות לבד, וכל אחת נרשמת ביומן השערים', off='עדיין קורות לבד')
    t = f"העלאות סיכון של הלולאה והסמכות {say.get(raise_, say['off'])}{'; אחרי האישור הן ממתינות עוד 24 שעות ונבדקות שוב' if raise_ == 'on' else ''} (raise_by_owner: {raise_}): {names('raise')}. "
    t += f"הורדות סיכון שלהן {say.get(lower, say['off'])} (demote_by_owner: {lower}){'' if lower == 'on' else '; כשהמתג על on הן מחכות לך, והסיכון נשאר עד שתענה'}: {names('lower')}. "
    t += f"לפי מה שהן עושות באותו רגע, הורדה או העלאה: {names('split')}. "
    if raise_ == 'on': t += AUTO['lead_held']['he'] + ', ולכן היא יכולה להישאר מתחת ל-V7 כל עוד אין תשובה. '          # S2E second fix round (S2E-R1)
    if cash is not None: t += 'כסף של קציר מושהה נשמר בצד עד שתאשר שחרור (hv_move_cash: on). ' if cash == 'on' else f'כסף פנוי של קציר מושהה עובר לליבה לבד אחרי שעה (hv_move_cash: {cash}). '
    return t + 'עצירות הבטיחות פועלות תמיד לבד.'


def _row(id_, acct, kind, module, he, why, src, trials=None, trials_he=None, value=None, note=None, yes=None, no='דחה', gov=False, sig=None, link=None, state='waiting', hide_d=None):
    """yes: the text of the approve button (None: nothing to approve); gov: the approval waits the 24 hours; value: what the evidence is worth, in words; hide_d: a refused row
    comes back after this many days even when its sig is the same (None: only when the sig changes)"""
    return dict(id=id_, acct=acct, kind=kind, kind_he=KIND_HE[kind], module=module, he=he, why=str(why or '')[:900], src=src, trials=trials, trials_he=trials_he or ('מספר הניסיונות לא ידוע' if trials is None else f'{trials} ניסיונות'), vault=False,
                value=value or FWD_NOTE, note=note, yes=yes, no=no, gov=bool(gov), sig=hashlib.sha256(str(sig if sig is not None else why).encode()).hexdigest()[:16], link=link, state=state, **({'hide_d': hide_d} if hide_d else {}))


def _acct_rows(n, a):
    out = []; he = a.get('sleeve_he') or {}; T = a.get('trials') or {}; label = a.get('label') or n
    for c in a.get('harm') or []:
        if c.get('state') != 'waiting': continue
        s = c.get('stream'); mv = s in (a.get('modules') or {})
        out.append(_row(f'harm:{n}:{s}', n, 'demote', s, c.get('he') or he.get(s, s), c.get('text'), 'שומר הנזק (T5)', trials=1, trials_he='מבחן אחד, נקבע מראש; אזעקת שווא בפחות מ-5% מהמקרים, גם כשמסתכלים כל יום',
                        yes=None if c.get('act', '') is None else 'העבר לצל' if mv else 'הורד', note=(a.get('say') or {}).get(s) if mv else None, sig=c.get('id')))
    P = a.get('demote') or {}
    x = P.get('harvest')
    if x and x.get('state') == 'waiting':
        out.append(_row(f'pause:{n}', n, 'demote', 'harvest', 'השהיה של קציר הטווח', x.get('why'), 'הסמכות' if x.get('by') == 'authority' else 'הלולאה', trials=T.get('loop'), yes='העבר לצל', note=(a.get('say') or {}).get('harvest'), sig=x.get('id')))
    x = a.get('lpause')          # S2E fix round: the loop's own verdict on a harvest in real money that it may not pause (no envelope): a row, and the owner's yes moves it to shadow at once
    if x and (P.get('harvest') or {}).get('state') != 'waiting':
        out.append(_row(f'lpause:{n}', n, 'demote', 'harvest', 'קציר הטווח: פסק הדין של הלולאה הוא להשהות', str(x.get('why') or '') + f". הלולאה לא משהה אותו לבד: {x.get('missing')}.", 'הלולאה', trials=T.get('loop'), yes='העבר לצל', note=(a.get('say') or {}).get('harvest'), sig=x.get('day')))
    x = P.get('harvest_up')
    if x and x.get('state') == 'waiting' and x.get('gone'):
        out.append(_row(f'raise:{n}', n, 'info', 'harvest', 'קציר הטווח: הסולם הציע להעלות אותו', f"{x.get('why')}. אי אפשר לאשר עכשיו: {x['gone']}.", 'סולם הלולאה', trials=T.get('loop'), no='הסר', sig=x.get('id')))
    elif x and x.get('state') == 'waiting':
        out.append(_row(f'raise:{n}', n, 'promote', 'harvest', 'קציר הטווח: ' + ('לכסף אמיתי' if (x.get('kw') or {}).get('mode') else 'הגדלת התקציב') + f" ({float((x.get('kw') or {}).get('budget') or 0):.0f}$)", x.get('why'), 'סולם הלולאה', trials=T.get('loop'), yes='אשר (24 שעות)', gov=True, sig=x.get('id')))
    c1 = (a.get('twin') or {}).get('c1') or {}; v = c1.get('verdict')
    for m, y in (a.get('paper') or {}).items():
        if (a.get('modules') or {}).get(m) != 'shadow': continue
        tx = f"{y['n']} ימים מלאים על הנייר, {y['mean']:+.2f} נקודות בסיס מהחשבון ביום בממוצע (סה\"כ {y['sum']:+.1f})"
        if v == 'fail': out.append(_row(f'twin:{n}:{m}', n, 'info', m, f'{he.get(m, m)} בצל', tx + '. התאום נכשל במבחן הנאמנות (P0-C1), ולכן התוצאה הזו לא תומכת באף הצעה.', 'התאום על הנייר', trials=T.get('twins'), value='לא נאמן: לא ראיה', no='הבנתי', sig='unfaithful'))
        elif y.get('alarm') and v == 'pass':
            out.append(_row(f'twin:{n}:{m}', n, 'promote', m, f'{he.get(m, m)}: חזרה לכסף אמיתי', tx + f". מונה הראיות הגיע ל-{y['alarm'].get('e')} (הסף 20).", 'התאום על הנייר', trials=T.get('twins'), yes='אשר (24 שעות)', gov=True, sig=y['alarm'].get('day'), note='התוצאה נמדדה מול מזומן, אחרי עמלות.'))
        else: out.append(_row(f'twin:{n}:{m}', n, 'info', m, f'{he.get(m, m)} בצל', tx + ('. אין עדיין הצעה: ' + ('הראיות לא הגיעו לסף' if v == 'pass' else 'נאמנות התאום עוד לא הוכרעה (P0-C1)')) + '.', 'התאום על הנייר', trials=T.get('twins'), no=None, sig='wait'))
    return out


def _exec_row(x):
    """V0.11 FINB (OWN-1): the execution study's proposal for the wait of a limit (engine.exec_prop). Longer than now = an unfilled exit stays open longer: 24 hours"""
    now, to = float(x['now']), float(x['to']); up = to > now
    why = {'study': f"הבחירה של המחקר היא שוב ההמתנה שבהגדרה, {to:g} שעות.", 'fills': f"המילויים האמיתיים מאז השינוי עלו {x.get('base_bp')} נקודות בסיס לפקודה, מול {x.get('was_bp')} לפניו."}.get(x.get('back')) or \
        f"{x.get('label')}: זולה מ-4 שעות ב-{-float(x['bp']):.1f} נקודות בסיס לפקודה, t={x['t']}, על {x['n']} שינויי יעד של V7 שלא שימשו לבחירה (מתוך {x.get('events')}, {x.get('since')} עד {x.get('until')})."
    r = _row('exec_wait:main', 'main', 'change', None, f'זמן ההמתנה של פקודת לימיט: מ-{now:g} ל-{to:g} שעות', why + f' ההמתנה עכשיו: {now:g} שעות; המוצעת: {to:g}. המחקר נקרא מחדש בכל יום ורץ שוב על מדגם שגדל (כל 30 יום, ואחרי 20 מילויים חדשים), וה-t לא מתוקן לקריאות החוזרות: תוצאה מקרית סבירה יותר ממה שהמספר אומר.',
             'מחקר הביצוע', trials=5, trials_he='5 זמני המתנה נבדקו על אותם שינויי יעד', value='מדידה על נייר, על נרות דקה: לא נבדקה בכספת המחקר.', yes='אשר (24 שעות)' if up else 'אשר', no=f'דחה ל-{EXEC_HIDE_D} ימים', gov=up, sig=f'{to:g}', hide_d=EXEC_HIDE_D,
             note='המתנה ארוכה יותר משאירה גם מכירה שלא התמלאה פתוחה יותר זמן.' if up else None)
    return dict(r, wait=dict(now=now, to=to))


def build(F, dismissed=None):
    """F: dict(accts={name: facts}, loop=[...waiting promotions], auth=[...], g1=hvgate.view(...), candidates=[...], move=minmove summary, trials={family: n}). Rows that raise or lower risk first"""
    out = []; T = F.get('trials') or {}
    for n, a in (F.get('accts') or {}).items(): out += _acct_rows(n, dict(a, trials=T))
    for p in F.get('loop') or []:
        out.append(_row('loop:' + str(p.get('id')), p.get('account') or 'main', 'promote', 'harvest', f"קציר טווח לכסף אמיתי ({float(p.get('budget') or 0):.0f}$)", p.get('why'), 'הלולאה', trials=T.get('loop'), yes='אשר (24 שעות)', gov=True, sig=p.get('day')))
    for p in F.get('auth') or []:
        lo = p.get('dir') == 'lower'          # S2E fix round: an act of the authority that lowers risk is a demotion: his yes holds at once
        out.append(_row('auth:' + str(p.get('kind')), p.get('acct') or 'main', 'demote' if lo else 'promote', None, str(p.get('he') or p.get('kind')) + (f" (אישור המסלול שייכנס לתוקף איתו: {p['route_he']})" if p.get('route_he') else ''), p.get('text'), p.get('src') or 'הסמכות', trials=T.get('loop'), yes='אשר (חל מיד)' if lo else 'אשר (24 שעות)', gov=not lo, sig=p.get('since')))
    if F.get('exec'): out.append(_exec_row(F['exec']))
    G = F.get('g1') or {}
    for p in G.get('proposals') or []:
        k = (p.get('numbers') or {}).get('trials')
        out.append(_row('g1:' + str(p.get('id')), 'main', 'info', 'harvest', p.get('what') or p.get('variant'), p.get('evidence'), 'קציר בצל (H61, G1)', trials=k, value=G1_NOTE, note=p.get('how'), no='ראיתי', sig=p.get('id')))
    for c in F.get('candidates') or []:          # information only: never an approve button; missing: what stands between it and real money now (S2E fix round: every candidate, also one whose route is off)
        out.append(_row('cand:' + str(c.get('family')), 'main', 'info', None, f"{c.get('he') or c.get('family')}: עבר את מבחן הלולאה", c.get('why'), 'הלולאה', trials=T.get('loop'), note=c.get('missing') or NO_ROUTE, no='ראיתי', sig=str(c.get('day') or c.get('family')) + '|' + str(c.get('missing') or '')))
    M = F.get('move') or {}
    if M.get('mode') == 'shadow' and sum(int((x or {}).get('n') or 0) for x in (M.get('by') or {}).values()):
        n = sum(int(x.get('n') or 0) for x in M['by'].values()); s = sum(int(x.get('stricter') or 0) for x in M['by'].values()); l = sum(int(x.get('looser') or 0) for x in M['by'].values())
        out.append(_row('move', 'main', 'info', None, 'מדיניות התנועה המינימלית, בצל', f'ב-31 הימים האחרונים היא הייתה משנה {n} החלטות: {s} לכיוון מחמיר, {l} לכיוון מקל. זו ספירה בלבד: היא לא אומרת אם ההחלטות היו טובות יותר.', 'צל של המדיניות', trials=1, trials_he='מדיניות אחת, שאתה קבעת', no=None, link='#mm', sig='move'))
    D = dismissed or {}; out = [r for r in out if (D.get(r['id']) or {}).get('sig') != r['sig'] or (r.get('hide_d') and float(F.get('now') or 0.) - float(D[r['id']].get('t') or 0.) >= r['hide_d'] * 86400.)]
    return sorted(out, key=lambda r: ({'demote': 0, 'promote': 1, 'change': 1, 'info': 2}[r['kind']], r['id']))


def benefit(days):
    """a module in shadow against cash: the anytime-valid count of T5 (monitors.HarmE) on its daily paper result, with the sign of a gain. days: [(day, bp of equity)]"""
    import monitors as MO
    st = {}; E = MO.HarmE(st)
    for d, y in days: E.update(y, d)
    n = len(days); s = sum(y for _, y in days)
    return dict(n=n, sum=round(s, 2), mean=round(s / n, 4) if n else 0., alarm=st.get('alarm'))


def load(p):
    try:
        with open(p, encoding='utf-8') as f: x = json.load(f)
        return x if isinstance(x, dict) else {}
    except Exception: return {}


def dismiss(p, id_, sig, t):
    """the owner's no: the row leaves the list until its evidence changes"""
    x = load(p); x[str(id_)] = dict(sig=str(sig), t=round(float(t))); x = dict(sorted(x.items(), key=lambda kv: kv[1].get('t') or 0)[-200:])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(x, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)
