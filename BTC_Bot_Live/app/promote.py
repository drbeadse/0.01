#!/usr/bin/env python3
"""V0.11 stage 2, batch S2C (T1 of the rule-enforcement design): the inventory of the trading rules. Each rule is an algorithm with an owner, its own
money, state, limits, approval, kill switch and expiry; one rule's failure is its own (the controllers: tradestate.py, LiveBot._ctl_*).
The promotion pipeline of T3 (batch B6, not built) will share this list. A reading of the books, the approvals and the switches: it changes nothing.

inventory(facts) is pure: facts is what the engine reads from one account (LiveBot.rule_facts) with its approvals (envelope.approvals_of) and the rules'
own money (ledger(books))."""
STATES = ('paper', 'shadow', 'live-small', 'live', 'retired', 'off')
STATE_HE = {'paper': 'נייר', 'shadow': 'צל', 'live-small': 'כסף אמיתי קטן', 'live': 'כסף אמיתי', 'retired': 'פרש', 'off': 'כבוי'}
# rule: (Hebrew, purpose, its kill switch on the pages, the envelope's route or None)
# V0.11 stage 2 (S2E): the rules that are modules: each moves between real money and shadow by the owner's click, and has a paper twin (twins.py). The
# experiment, the manual lot and the margin account have their own switches (a budget and a loss cap; the owner's own hands; paper) and are no modules
MODULES = ('core', 'bid', 'harvest', 'swing', 'lab')
RULES = dict(
    core=('ליבה (V7ns)', 'היעד של V7 הקפוא: הרצפה שאליה הכול חוזר', 'דף הבקרה: כיבוי המסחר בכסף אמיתי', None),
    bid=('קניית טווח', 'המסלול השני של V7 עצמו (לא סטייה ממנו)', 'הגדרות החשבון: sleeves.bid', None),
    harvest=('קציר טווח', 'קנייה במדרגות בירידה ומכירה ביעד, בתקציב משלו', 'דף הבקרה: עצור את המסלול', 'harvest_real'),
    swing=('תנודה קצרה', 'כניסה לפי אות התנודה, יעד ועצירה', 'דף הבקרה: עצור את המסלול', 'swing'),
    lab=('כללי מעבדה', 'כללים שעברו את המעבדה, בנתח קטן', 'דף הבקרה: עצור את המסלול', 'lab_rule'),
    experiment=('ניסוי בכסף קטן', 'רעיון של המפעל בחשבון נפרד עם תקרת הפסד', 'דף הבקרה: סיום הניסוי', 'experiment'),
    manual=('ידני', 'ביטקוין שקנית או מכרת בעצמך; הבוט לא מחליט עליו', 'אתה', None),
    margin=("מרג'ין (נייר)", "שורט במינוף בחלונות של V7: נייר", 'דף הבקרה: חזרה לקריאה בלבד', None))


def ledger(st):
    """each rule's own money in the account's books: the BTC it holds, the dollars its ladder keeps, what its open buys need and its open sells offer"""
    num = lambda x: float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else 0.
    sec = lambda k: st.get(k) if isinstance(st.get(k), dict) else {}
    O = [r for r in list(sec('orders').values()) if isinstance(r, dict) and not r.get('final') and not r.get('external')]; h = sec('harvest').get('real'); h = h if isinstance(h, dict) else {}; out = {}
    btc = dict(core=num(sec('core').get('btc')), harvest=sum(num(x.get('q')) for x in h.get('lots') or [] if isinstance(x, dict)), **{k: num(sec(k).get('lot')) for k in ('bid', 'swing', 'lab', 'manual')})
    for k, v in btc.items():
        o = [(r, max(num(r.get('qty')) - num(r.get('filled')), 0.)) for r in O if r.get('sleeve') == k]
        out[k] = dict(btc=round(v, 8), cash=round(num(h.get('cash')), 2) if k == 'harvest' else None, open=len(o), buys_usd=round(sum(q * num(r.get('price') or r.get('mid')) for r, q in o if r.get('side') == 'buy'), 2), sells_btc=round(sum(q for r, q in o if r.get('side') == 'sell'), 8))
    return out


def inventory(f):
    """[dict(rule, he, owner, purpose, state, limits, approval, expires, assessment, kill, flags, ctl)] of one account; f: LiveBot.rule_facts()"""
    out = []; A = f.get('approvals') or {}; C = f.get('ctl') or {}; H = f.get('harm') or {}
    for k, (he, purpose, kill, route) in RULES.items():
        s = (f.get('state') or {}).get(k) or 'off'; a = A.get(route) if route else None; c = C.get(k) or {}; fl = []
        if route is None:
            ap = dict(ticket=None, src='האישור שלך למסחר בכסף אמיתי', state='ok') if k in ('core', 'bid') and s == 'live' else None; ex = None        # the core at the floor F: the live consent, no expiry, never on the renewal list
        else:
            ap = dict(ticket=a.get('id'), t=a.get('t'), src=a.get('src'), state=a.get('state')) if a else None; ex = (a or {}).get('expires')
            if s in ('live', 'live-small') and (a or {}).get('state') != 'ok': fl.append('בלי אישור בתוקף')
        if c.get('state') not in (None, 'ACTIVE'): fl.append('בקר: ' + str(c.get('state')) + (' (' + str(c.get('why')) + ')' if c.get('why') else ''))
        if c.get('spent'): fl.append('תקציב ההפסד נגמר')
        if (H.get(k) or {}).get('alarm'): fl.append('אזעקת נזק ממתינה לתשובה שלך')
        if k in ('harvest', 'swing', 'lab') and not (f.get('budget') or {}).get(k): fl.append('אין תקציב הפסד (לא נקבע)')
        out.append(dict(rule=k, he=he, owner='הבעלים', purpose=purpose, module=k in MODULES, moved=(f.get('modules') or {}).get(k) == 'shadow', state=s, state_he=STATE_HE.get(s, s), limits=(f.get('limits') or {}).get(k) or {}, approval=ap, expires=ex, assessment=(f.get('assessed') or {}).get(k),
                        kill=kill, flags=fl, route=route, ledger=(f.get('ledger') or {}).get(k), ctl={q: c.get(q) for q in ('state', 'why', 't', 'n_exc', 'cum', 'dd', 'spent', 'stopped', 'cost', 'wait')} if c else None))
    return out
