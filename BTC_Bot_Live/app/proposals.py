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
KIND_HE = dict(demote='הורדה', promote='קידום', info='לידיעה')


def _row(id_, acct, kind, module, he, why, src, trials=None, trials_he=None, value=None, note=None, yes=None, no='דחה', gov=False, sig=None, link=None, state='waiting'):
    """yes: the text of the approve button (None: nothing to approve); gov: the approval waits the 24 hours; value: what the evidence is worth, in words"""
    return dict(id=id_, acct=acct, kind=kind, kind_he=KIND_HE[kind], module=module, he=he, why=str(why or '')[:900], src=src, trials=trials, trials_he=trials_he or ('מספר הניסיונות לא ידוע' if trials is None else f'{trials} ניסיונות'), vault=False,
                value=value or FWD_NOTE, note=note, yes=yes, no=no, gov=bool(gov), sig=hashlib.sha256(str(sig if sig is not None else why).encode()).hexdigest()[:16], link=link, state=state)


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
    x = P.get('harvest_up')
    if x and x.get('state') == 'waiting':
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


def build(F, dismissed=None):
    """F: dict(accts={name: facts}, loop=[...waiting promotions], auth=[...], g1=hvgate.view(...), candidates=[...], move=minmove summary, trials={family: n}). Rows that raise or lower risk first"""
    out = []; T = F.get('trials') or {}
    for n, a in (F.get('accts') or {}).items(): out += _acct_rows(n, dict(a, trials=T))
    for p in F.get('loop') or []:
        out.append(_row('loop:' + str(p.get('id')), p.get('account') or 'main', 'promote', 'harvest', f"קציר טווח לכסף אמיתי ({float(p.get('budget') or 0):.0f}$)", p.get('why'), 'הלולאה', trials=T.get('loop'), yes='אשר (24 שעות)', gov=True, sig=p.get('day')))
    for p in F.get('auth') or []:
        out.append(_row('auth:' + str(p.get('kind')), 'main', 'promote', None, p.get('he') or p.get('kind'), p.get('text'), 'הסמכות', trials=T.get('loop'), yes='אשר (24 שעות)', gov=True, sig=p.get('since')))
    G = F.get('g1') or {}
    for p in G.get('proposals') or []:
        k = (p.get('numbers') or {}).get('trials')
        out.append(_row('g1:' + str(p.get('id')), 'main', 'info', 'harvest', p.get('what') or p.get('variant'), p.get('evidence'), 'קציר בצל (H61, G1)', trials=k, value=G1_NOTE, note=p.get('how'), no='ראיתי', sig=p.get('id')))
    for c in F.get('candidates') or []:
        out.append(_row('cand:' + str(c.get('family')), 'main', 'info', None, f"{c.get('he') or c.get('family')}: עבר את מבחן הלולאה", c.get('why'), 'הלולאה', trials=T.get('loop'), note='אין למסלול הזה דרך לכסף אמיתי: קודם צריך כלל כתוב ובדיקה שנרשמה מראש.', no='ראיתי', sig=c.get('day') or c.get('family')))
    M = F.get('move') or {}
    if M.get('mode') == 'shadow' and sum(int((x or {}).get('n') or 0) for x in (M.get('by') or {}).values()):
        n = sum(int(x.get('n') or 0) for x in M['by'].values()); s = sum(int(x.get('stricter') or 0) for x in M['by'].values()); l = sum(int(x.get('looser') or 0) for x in M['by'].values())
        out.append(_row('move', 'main', 'info', None, 'מדיניות התנועה המינימלית, בצל', f'ב-31 הימים האחרונים היא הייתה משנה {n} החלטות: {s} לכיוון מחמיר, {l} לכיוון מקל. זו ספירה בלבד: היא לא אומרת אם ההחלטות היו טובות יותר.', 'צל של המדיניות', trials=1, trials_he='מדיניות אחת, שאתה קבעת', no=None, link='#mm', sig='move'))
    D = dismissed or {}; out = [r for r in out if (D.get(r['id']) or {}).get('sig') != r['sig']]
    return sorted(out, key=lambda r: ({'demote': 0, 'promote': 1, 'info': 2}[r['kind']], r['id']))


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
