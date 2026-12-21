"""8.0: the decision board. Every input the bot computes, its value now, the role it has in decisions, and the test that set that role.
An input that does not decide orders is shown with the test where it failed, so it is clear it was checked and not forgotten.
Built every minute from what the engine already publishes; it adds no new computation and sends nothing."""

ROUND_TRIP = .005          # 0.25% a side on the user's CEX.IO account

ROLES = {  # key: (name, role in 8.0, level, why / test)
    'core': ('יעד הליבה של V7', 'קובע פקודות', 'decides', 'עבר את כל הבדיקות שנקבעו מראש (סבבים 1–7); אחרי תיקון למספר הניסיונות הראיה חלשה'),
    'short': ('חלון השורט של V7', 'המלצה בלבד (פקודות רק במסלול מרג\'ין, 8.1)', 'advice', 'עבר, אבל שביר: +6.7% בשנה מ-2022, p ‏0.14, ב-2024 פיגר ב-27 נקודות'),
    'bid': ('קניית טווח של V7', 'קובע פקודות', 'decides', 'חלק מ-V7; מסנן המימון מועמד חזק (מושפע מאירוע LUNA)'),
    'ranges': ('טווחים מכוילים', 'מחיר הפקודות מראש ושער העלות', 'decides', 'מכוילים מ-2022: נאמר 20/30/50/70/80%, קרה 19.9/30.0/50.0/70.0/80.0% (1,777 ימים)'),
    'cost_gate': ('שער העלות לשעה', 'שער לכל מסלול "כל תנודה" (8.1)', 'gate', 'עלות סבב 0.5% מול הטווח הצפוי; מבחן 14א'),
    'vol': ('תנודתיות צפויה', 'שער לקניית הטווח, ושער העלות', 'decides', 'HAR מדויק יותר מממוצע נע (0.595 מול 0.816)'),
    'direction': ('כיוון, בכל הטווחים', 'תצוגה בלבד', 'display', 'אין יתרון מוכח: פגיעה 50%–54% (שעה 51.6% מול 49.9% מקרי)'),
    'state': ('מצב שוק', 'תצוגה בלבד', 'display', 'מתאר את מה שקרה, לא מנבא את מה שיקרה'),
    'flow': ('זרימה וספר פקודות', 'תצוגה בלבד', 'display', 'נבדק במבחן 14ה; אין עדיין 30 ימי הקלטה'),
    'lab': ('כללי המעבדה', 'נתח ניסוי רק אחרי אישור שלך', 'trial', '386 כללים נבדקו במחשב שלך, 0 עברו'),
    'swing': ('מודל התנודה הקצרה', 'קובע פקודות בחלק התנודה', 'decides', '+0.60% לעסקה אחרי עלויות, t ‏1.31: לא מוכח, בנתח קטן'),
    'events': ('אירועי מאקרו (ריבית, CPI)', 'מונע קניות סביב האירוע (אם הופעל)', 'gate', 'כלל זהירות; לא נבדק כיתרון'),
    'fng': ('מדד פחד ותאוות בצע', 'לא בשימוש', 'unused', 'סבב 13 במחשב שלך: אף כלל לא עבר'),
    'binance_lead': ('בינאנס מקדימה ב-1 דקה', 'לא בשימוש', 'unused', 'סבב 13: אמיתי אבל זעיר (R² ‏0.091%), +0.0033% לעסקה מול עלות 0.6%'),
}
import re
LEVEL_HE = {'decides': 'קובע', 'gate': 'שער', 'advice': 'המלצה', 'trial': 'ניסוי', 'display': 'תצוגה', 'unused': 'לא בשימוש'}


def _f(x, d=2):
    try: return f'{float(x):,.{d}f}'
    except Exception: return '—'


def build(s, live=None, now=None, move=None):
    """s: the engine snapshot (dict). live: the main real account status (dict) or None. Returns rows + a one-line summary.
    move (V0.11 stage 1, P58): the minimum-move policy's threshold for the cost gate (minmove.use('cost_gate', ...), with fee_hidden); None =
    the stage-0 gate and text exactly. 'on' / 'measured': the gate opens above the minimum move; 'shadow': the stage-0 gate decides and the
    row says whether the minimum move would have opened it (would_open)."""
    s = s or {}; live = live or {}; rows = []; px = s.get('price')
    def add(k, value, extra=None):
        n, role, lvl, test = ROLES[k]; rows.append(dict(key=k, name=n, value=value, role=role, level=lvl, level_he=LEVEL_HE[lvl], test=test, **(extra or {})))
    v7 = s.get('v7') or {}
    t = v7.get('target'); add('core', '—' if t is None else f'{float(t):.0f}% ביטקוין', dict(num=t))
    sb = v7.get('short_btc') or 0
    add('short', (f'פתוח: {sb:.6f} BTC מ-{_f(v7.get("short_entry"), 0)}$' if sb else 'סגור'), dict(num=sb))
    o = v7.get('order') or {}
    st = {0: 'אין פקודה', 1: 'ממתינה', 2: 'מולאה'}.get(o.get('state'), str(o.get('state')))
    add('bid', st + (f' ב-{_f(o.get("level"), 0)}$' if o.get('level') else '') + (f' · תנודתיות פי {_f(o.get("vol_ratio"), 2)} (צריך {_f(o.get("vol_needed"), 1)})' if o.get('vol_ratio') else ''))
    r = (s.get('ranges') or {}).get('1d') or {}; lv = r.get('levels') or {}
    add('ranges', (f'יום: סיכוי 50% לגעת ב-{_f((lv.get("50") or {}).get("low"), 0)} למטה או ב-{_f((lv.get("50") or {}).get("high"), 0)} למעלה; 20% ב-{_f((lv.get("20") or {}).get("low"), 0)} / {_f((lv.get("20") or {}).get("high"), 0)} · טווח צפוי {_f(r.get("expected_range_pct"))}%') if lv else 'עוד לא חושב')
    aw = s.get('aware') or {}; hz = {h.get('h'): h for h in aw.get('horizons') or []}; h1 = hz.get('1h') or {}
    mv = h1.get('move_pct')
    mm = move if isinstance(move, dict) and move.get('mode') in ('off', 'shadow', 'on', 'measured') else None
    if mv is not None and mm is None:
        open_ = float(mv) / 100 > ROUND_TRIP + .0005          # the move to either edge must cover a round trip and a margin
        add('cost_gate', f'שעה (80%): ±{_f(mv)}% מול עלות סבב {ROUND_TRIP * 100:.1f}% ועוד 0.05% · ' + ('פתוח' if open_ else 'סגור: התנועה הצפויה קטנה מהעלות'), dict(open=open_))
    elif mv is not None:
        # V0.11 stage 1 (P58): the threshold from the policy (in shadow the stage-0 one, exactly: ROUND_TRIP + .0005)
        s0_ = mm['mode'] in ('off', 'shadow'); th_ = ROUND_TRIP + .0005 if s0_ else float(mm['use'])
        open_ = float(mv) / 100 > th_; ex_ = dict(open=open_, threshold_pct=round(th_ * 100, 4), mode=mm['mode'])
        if mm['mode'] == 'shadow': ex_['would_open'] = float(mv) / 100 > float(mm['policy'])
        if mm.get('fee_hidden'): what_ = f"סף ההחלטה {th_ * 100:.2f}%" + ('' if s0_ else ' (התנועה המינימלית)')
        else: what_ = f'עלות סבב {ROUND_TRIP * 100:.1f}% ועוד 0.05%' if s0_ else f"התנועה המינימלית {th_ * 100:.2f}%"
        add('cost_gate', f'שעה (80%): ±{_f(mv)}% מול {what_} · ' + ('פתוח' if open_ else 'סגור: התנועה הצפויה קטנה מהסף'), ex_)
    else: add('cost_gate', 'אין טווח לשעה כרגע')
    sent = [x.strip() for x in re.split(r'\.\s', aw.get('summary') or '') if x.strip()]
    add('vol', next((x for x in sent if 'תנודתיות' in x), '—'))
    if hz:
        add('direction', ' · '.join(f"{h.get('name')}: {_f(h.get('p_up'), 1)}% עלייה" for h in list(hz.values())[:4]))
    else: add('direction', '—')
    br = (s.get('brain') or {}).get('now') or {}
    add('state', f"{br.get('name') or aw.get('phase') or '—'}" + (f" מאז {br.get('since')}" if br.get('since') else ''))
    summ = aw.get('summary') or ''
    add('flow', ' · '.join(x for x in sent if 'ספר' in x or 'קונים' in x or 'מוכרים' in x) or '—')
    lab = s.get('lab') or {}; ap = live.get('lab') or {}
    add('lab', f"{len(ap.get('rules') or [])} כללים מאושרים במסחר · " + str((lab.get('micro') or {}).get('status') or ''))
    sw = s.get('swing') or {}
    add('swing', ('סיכוי עכשיו ' + _f(sw.get('p_now'), 1) + '%') if isinstance(sw, dict) and sw.get('p_now') is not None else '—')
    rt = live.get('router') or {}; ev = rt.get('event_now')
    add('events', ('עכשיו בחלון אירוע: ' + str(ev)) if ev else ('אין אירוע קרוב' if rt.get('event_guard') else 'כבוי'))
    add('fng', 'לא משמש להחלטות'); add('binance_lead', 'לא משמש להחלטות')
    dec = [x['name'] for x in rows if x['level'] in ('decides', 'gate')]
    return dict(rows=rows, price=px, summary=f"{len(rows)} קלטים · {len(dec)} קובעים או שערים · השאר תצוגה, המלצה או ניסוי, כל אחד עם הבדיקה שקבעה את תפקידו")
