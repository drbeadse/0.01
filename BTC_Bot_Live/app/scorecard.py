"""7.9: the scorecard (one verdict for everything the bot does), the daily Telegram report and the data alerts.

Everything here is a pure function of the dictionaries the engine already publishes (accounts, paper accounts, lab, forecasts,
data, research), so it can be tested without an engine. Nothing here places or changes an order. No key, secret or token ever
enters a scorecard or a report: only the fields listed below are read.
"""
import datetime as dt
import json
import os
import time

LEVELS = ('ok', 'info', 'warn', 'bad')
RANK = {k: i for i, k in enumerate(LEVELS)}
LEVEL_HE = {'ok': 'תקין', 'info': 'לידיעה', 'warn': 'לבדוק', 'bad': 'דחוף'}
MODE_HE = {'live': 'כסף אמיתי', 'shadow': 'צל (נייר במחירי CEX.IO)', 'off': 'כבוי'}
MODE_SHORT = {'live': 'כסף אמיתי', 'shadow': 'צל', 'off': 'כבוי'}
STAGE_HE = {'read': 'קריאה בלבד', 'paper': 'נייר', 'live': 'כסף אמיתי'}
LAB_ST_HE = {'testing': 'בבדיקה', 'eligible': 'עבר, מחכה לאישורך', 'approved': 'מאושר', 'rejected': 'נדחה', 'demoted': 'הורד'}
STREAM_ALERT_MIN = 10.             # a recording stream silent this long is an alert
VERIFY_STALE_H = 26.               # the verification runs once a day
REPORT_MAX = 3900                  # Telegram's limit is 4096 characters
MEM_WARN_MB = 5000.                # the engine normally uses 2.5-3.2 GB, plus about 1.2 GB for a few minutes in the daily runs (README)


def _n(x, d=2):
    try: return f'{float(x):,.{d}f}'
    except (TypeError, ValueError): return '—'


def _pct(x, d=1, sign=True):
    try: return f'{float(x):+.{d}f}%' if sign else f'{float(x):.{d}f}%'
    except (TypeError, ValueError): return '—'


def V(level, area, text, action=None):
    return dict(level=level, area=area, text=text, action=action)


def worst(vs):
    return max((v['level'] for v in vs), key=lambda k: RANK[k], default='ok')


# ---------------------------------------------------------------- accounts
def spot_account(a):
    """a: name, label, running, mode, equity, start_equity, pnl_pct, hold_pct, divergence_pct, divergence_alert_pct, max_dd_pct, days (since: from
    which date they count; point: the last starting point, when newer), fills, fees, costs (cost_report), halts, pauses, value_per100, warn_floor, halt_floor, dial."""
    vs = []; lab = a.get('label') or a.get('name')
    if not a.get('running'):
        vs.append(V('bad', lab, 'המבצע של החשבון לא עלה. בדוק את הקובץ של המפתחות ואת הלוג.', 'עמוד "אמיתי"'))
        return dict(a, verdicts=vs, level=worst(vs))
    hs = [h.get('kind') or str(h) for h in (a.get('halts') or [])]; ps = list((a.get('pauses') or {}).keys()) if isinstance(a.get('pauses'), dict) else list(a.get('pauses') or [])
    if hs: vs.append(V('bad', lab, 'החשבון עצור: ' + ', '.join(hs) + '. המסחר לא ימשיך עד שתבדוק ותחדש.', 'עמוד "אמיתי" ← חידוש'))
    if ps: vs.append(V('warn', lab, 'השהיה זמנית: ' + ', '.join(ps) + '.'))
    md = a.get('mode') or 'off'
    if md == 'off': vs.append(V('info', lab, 'כבוי: אין פקודות, גם לא על נייר.'))
    else:
        days = a.get('days'); dv = a.get('divergence_pct'); lim = float(a.get('divergence_alert_pct') or 3.)
        # V0.11 stage 2 (S2F second fix round): the days count from the account's real start and the profit from the last starting point: the text says both dates
        frm = f" מ-{a['since']}" if a.get('since') else ''; pt = f" הרווח, ההחזקה והירידה נספרים מנקודת ההתחלה האחרונה, {a['point']}." if a.get('point') else ''
        if days is None or days < 30: vs.append(V('info', lab, f"{MODE_HE.get(md, md)}: מוקדם מדי לשפוט ({_n(days or 0, 1)} ימים{frm}; צריך 30 לפחות).{pt}"))
        if dv is not None:
            if abs(dv) > 2 * lim: vs.append(V('bad', lab, f'פער של {dv:+.1f} נקודות מול התאום על נייר (גבול האזהרה {lim:g}). כנראה שהביצוע או הנתונים שונים ממה שהתאום מניח.', 'עמוד "אמיתי" ← השוואה לתאום'))
            elif abs(dv) > lim: vs.append(V('warn', lab, f'פער של {dv:+.1f} נקודות מול התאום על נייר (גבול האזהרה {lim:g}).'))
        c = a.get('costs') or {}
        if (c.get('fills') or 0) >= 5 and c.get('cost_bp') is not None and c.get('model_bp') is not None:
            if c['cost_bp'] > c['model_bp'] + 10: vs.append(V('warn', lab, f"הביצוע עולה {_n(c['cost_bp'], 1)} נק' בסיס למילוי מול {_n(c['model_bp'], 1)} במודל ({c['fills']} מילויים ב-{c.get('days')} ימים).", 'נתב: מרווח המחיר, פקודות מייקר'))
            else: vs.append(V('ok', lab, f"עלות הביצוע {_n(c['cost_bp'], 1)} נק' בסיס מול {_n(c['model_bp'], 1)} במודל; {_n(c.get('maker_pct'), 0)}% מייקר."))
        v, w, h = a.get('value_per100'), a.get('warn_floor'), a.get('halt_floor')
        if v is not None and h is not None and v < h: vs.append(V('bad', lab, f'השווי {_n(v, 1)} לכל 100 מתחת לרצפת העצירה ({_n(h, 1)}).'))
        elif v is not None and w is not None and v < w: vs.append(V('warn', lab, f'השווי {_n(v, 1)} לכל 100 מתחת לרצפת האזהרה ({_n(w, 1)}).'))
        if not any(x['level'] in ('warn', 'bad') for x in vs) and days is not None and days >= 30:
            vs.append(V('ok', lab, f"כמצופה: {_pct(a.get('pnl_pct'))} מול החזקה {_pct(a.get('hold_pct'))}, ירידה מרבית {_pct(a.get('max_dd_pct'), sign=False)}, פער מהתאום {_n(dv, 1)} נקודות." + (f" {_n(days, 1)} ימים{frm}." if frm else '') + pt))
    return dict(a, verdicts=vs, level=worst(vs))


def margin_account(m):
    """m: name, label, running, stage, halted, paper (now: equity, pnl_pct, wanted, why), positions, checks_ok, leverage."""
    vs = []; lab = m.get('label') or m.get('name')
    if not m.get('running'): vs.append(V('bad', lab, 'חשבון המרג\'ין לא עלה.')); return dict(m, verdicts=vs, level=worst(vs))
    if m.get('halted'): vs.append(V('bad', lab, 'מרג\'ין עצור: ' + str(m.get('halted')) + '.', 'עמוד "אמיתי" ← מרג\'ין'))
    st = m.get('stage') or 'read'; p = m.get('paper') or {}
    if st == 'read': vs.append(V('info', lab, 'קריאה בלבד: הבוט רק קורא את החשבון.'))
    elif st == 'paper': vs.append(V('info', lab, f"נייר: {_n(p.get('equity'))}$ ({_pct(p.get('pnl_pct'))}), חשיפה רצויה {_n((p.get('wanted') or 0) * 100, 0)}%: {p.get('why') or ''}".strip()))
    else: vs.append(V('ok', lab, f"כסף אמיתי, מינוף ×{m.get('leverage') or 1:g}; {len(m.get('positions') or [])} פוזיציות פתוחות."))
    return dict(m, verdicts=vs, level=worst(vs))


# ---------------------------------------------------------------- paper V7
def paper_accounts(rows):
    """rows: perf()['accounts'] items: key, name, value, bot_pct, hold_pct, stats(ret_pct, hold_pct, max_dd_pct, n, btc_mult, vs_hold_pp)."""
    out = []
    for r in rows or []:
        s = r.get('stats') or {}; days = s.get('n'); vs = []
        if not s: vs.append(V('info', r.get('name') or r.get('key'), 'אין עדיין שני ימים של תוצאות.'))
        elif (days or 0) < 90: vs.append(V('info', r.get('name') or r.get('key'), f"{_pct(s.get('ret_pct'))} מול החזקה {_pct(s.get('hold_pct'))} ב-{days} ימים: מוקדם מדי לשפוט (צריך 90 לפחות)."))
        else:
            d = s.get('vs_hold_pp')
            vs.append(V('ok' if (d or 0) >= 0 else 'info', r.get('name') or r.get('key'),
                        f"{_pct(s.get('ret_pct'))} מול החזקה {_pct(s.get('hold_pct'))} ({_n(d, 1)} נקודות), ירידה מרבית {_pct(s.get('max_dd_pct'), sign=False)}" + (f", בביטקוין פי {_n(s.get('btc_mult'), 2)}" if s.get('btc_mult') else '') + '.'))
        out.append(dict(key=r.get('key'), name=r.get('name'), value=r.get('value'), bot_pct=r.get('bot_pct'), hold_pct=r.get('hold_pct'), stats=s, verdicts=vs, level=worst(vs)))
    return out


# ---------------------------------------------------------------- lab
def lab_part(L, now=None):
    """L: lab_view() without detail."""
    vs = []
    if not L or L.get('error'): return dict(verdicts=[V('warn', 'מעבדה', 'המעבדה לא עלתה: ' + str((L or {}).get('error') or ''))], level='warn')
    st = L.get('by_status') or {}; rows = L.get('rows') or []; R = L.get('rules') or {}
    live_days = max([x.get('live_days') or 0 for x in rows] or [0]); el = [x for x in rows if x.get('status') == 'eligible']
    if el: vs.append(V('warn', 'מעבדה', f"{len(el)} כללים עברו את מבחן הקידום ומחכים להחלטה שלך: " + ', '.join(x['name'] for x in el[:5]) + '.', 'עמוד "מעבדה" ← אישור'))
    for x in rows:
        if x.get('status') == 'demoted': vs.append(V('warn', 'מעבדה', f"הכלל המאושר '{x['name']}' הורד אחרי 90 ימים חלשים. נתח הניסוי שלו לא יקבל כסף חדש."))
    if L.get('error') or L.get('daily_error'): vs.append(V('warn', 'מעבדה', 'שגיאה בחישוב: ' + str(L.get('error') or L.get('daily_error'))[:160]))
    ls = (L.get('last_step') or {}).get('t')
    if ls and now is not None:
        try:
            age = (now - dt.datetime.strptime(ls, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc)).total_seconds() / 60
            if age > 30: vs.append(V('warn', 'מעבדה', f'המבחן קדימה לא התקדם {age:.0f} דקות.'))
        except ValueError: pass
    md = R.get('min_days', 90)
    vs.append(V('info', 'מעבדה', f"{L.get('n')} כללים: " + ', '.join(f"{LAB_ST_HE.get(k, k)} {v}" for k, v in sorted(st.items())) +
                f". המבחן קדימה בן {live_days} ימים; קידום אפשרי רק אחרי {md} ימים, t≥{R.get('t', 2.4)} ודגימה חוזרת ≥{R.get('boot', 0.9)}. על כל ההיסטוריה עברו {L.get('history_passes', 0)}."))
    r13 = L.get('r13') or {}; parts = []
    for k, nm in (('A', 'פחד ותאוות בצע'), ('C', 'CEX.IO מול Bitstamp')):
        p = r13.get(k) or {}; parts.append(f"{nm}: {p.get('status') or 'עוד לא רץ'}" + (f" ({p.get('days')} ימים)" if p.get('days') else ''))
    b = (r13.get('B') or {}); parts.append('Binance מוביל: ' + ', '.join(f"{k} {(b.get(k) or {}).get('status') or '—'}" for k in ('B1', 'B2') if b))
    vs.append(V('info', 'סבב 13', '; '.join(parts) + '.'))
    return dict(n=L.get('n'), by_status=st, live_days=live_days, eligible=[dict(id=x['id'], name=x['name']) for x in el], history_passes=L.get('history_passes'),
                approved=[dict(id=x['id'], name=x['name'], live_excess=x.get('live_excess'), live_t=x.get('live_t')) for x in rows if x.get('status') == 'approved'],
                best_live=sorted([dict(name=x['name'], days=x.get('live_days'), excess=x.get('live_excess'), t=x.get('live_t')) for x in rows if x.get('live_excess') is not None], key=lambda z: -(z['excess'] or -1e9))[:5],
                verdicts=vs, level=worst(vs))


# ---------------------------------------------------------------- forecasts
H_HE = {1: 'מחר', 7: 'שבוע', 30: 'חודש'}


def forecast_part(F, cur=None):
    """F: forecasts_view(); cur: snapshot()['forecast'] (the current direction forecasts)."""
    vs = []; rows = []
    if not F or F.get('error'): return dict(rows=[], verdicts=[V('warn', 'תחזיות', 'לוח התחזיות לא עלה.')], level='warn')
    for d in F.get('dir') or []:
        w = (d.get('windows') or {}).get('90') or (d.get('windows') or {}).get('all') or {}; h = d.get('h')
        lv = 'info' if (w.get('n') or 0) < 30 else ('ok' if (w.get('skill_pct') or 0) > 0 else 'warn')
        rows.append(dict(h=h, n=w.get('n'), skill_pct=w.get('skill_pct'), hit_pct=w.get('hit_pct'), verdict=w.get('verdict'), level=lv))
        vs.append(V(lv, 'תחזיות', f"כיוון ל{H_HE.get(h, str(h) + ' ימים')}: {w.get('n') or 0} תחזיות שנבדקו ב-90 יום, מיומנות {_pct(w.get('skill_pct'))} מול התחזית הנאיבית ({w.get('verdict') or '—'})."))
    hist = (F.get('history') or {}).get('dir') or []
    if hist:
        vs.append(V('info', 'תחזיות', 'על כל ההיסטוריה (בדיעבד, בלי ללמוד מהעתיד): ' + ', '.join(f"{H_HE.get(x.get('h'), x.get('h'))} {_pct(x.get('skill_vs_base'), 2)}" for x in hist[:3]) + ' מיומנות. כלומר כמעט כמו מטבע: התחזיות משמשות להסבר, לא להחלטה.'))
    sq = F.get('swq_history') or {}
    if sq:
        k = sorted(sq.keys())[0]; s = (sq[k] or {}).get('score') or {}
        vs.append(V('info', 'תחזיות', f"איכות תנודה (האם תנודה תגיע לפי 2.5 מגודלה): {s.get('verdict') or '—'} (מיומנות {_pct((sq[k] or {}).get('skill_vs_dir_only_pct'), 1)} מעל כיוון בלבד)."))
    now_ = [dict(h=c.get('h'), p_up=c.get('p_up'), low=c.get('low'), high=c.get('high'), target=c.get('target')) for c in (cur or []) if isinstance(c, dict)]
    return dict(rows=rows, current=now_, verdicts=vs, level=worst(vs))


# ---------------------------------------------------------------- data
def data_part(D, now=None):
    vs = []; streams = []
    rec = (D or {}).get('record') or {}
    if rec.get('error') or not rec.get('on'): vs.append(V('warn', 'הקלטה', 'ההקלטה לא פועלת: ' + str(rec.get('error') or 'כבויה בהגדרות')))
    for s in rec.get('streams') or []:
        if not s.get('enabled', True): continue
        age = s.get('last_age_s'); off = s.get('state') != 'מחובר' or (age is not None and age > STREAM_ALERT_MIN * 60)
        streams.append(dict(name=s.get('name'), label=s.get('label'), state=s.get('state'), age_s=age, reconnects=s.get('reconnects'), gaps=s.get('gaps'), gap_minutes=s.get('gap_minutes'), ok=not off))
        if off: vs.append(V('bad' if age is None or age > STREAM_ALERT_MIN * 60 else 'warn', 'הקלטה', f"{s.get('label')}: {s.get('state')}, הודעה אחרונה לפני {_n((age or 0) / 60, 1)} דקות." + (f" שגיאה: {s.get('error')}" if s.get('error') else '')))
    if rec.get('budget_gb') and rec.get('size_gb') is not None and rec['size_gb'] > .9 * rec['budget_gb']:
        vs.append(V('info', 'הקלטה', f"ההקלטה {_n(rec['size_gb'], 1)}GB מתוך {_n(rec['budget_gb'], 0)}GB; הימים הישנים יימחקו אוטומטית."))
    bad_src = [s for s in (D or {}).get('sources') or [] if s.get('state') == 'כשל']
    if bad_src: vs.append(V('warn', 'מקורות', f"{len(bad_src)} מקורות בכשל: " + ', '.join(f"{s['name']} ({str(s.get('err') or '')[:40]})" for s in bad_src[:6]) + '.', 'עמוד "נתונים"'))
    ver = (D or {}).get('verify') or {}; sm = ver.get('summary') or {}
    if not ver: vs.append(V('info', 'בדיקה', 'בדיקת הנתונים עוד לא רצה.'))
    else:
        if sm.get('fail'): vs.append(V('bad', 'בדיקה', f"בדיקת הנתונים: {sm['fail']} כשלים: " + ', '.join(l['name'] for l in ver.get('lines') or [] if l.get('ok') is False)[:300] + '.', 'עמוד "נתונים" ← בדיקה'))
        try:
            age_h = (now - dt.datetime.strptime(ver['t'], '%Y-%m-%d %H:%M:%S').replace(tzinfo=dt.timezone.utc)).total_seconds() / 3600 if now and ver.get('t') else None
        except (ValueError, KeyError): age_h = None
        if age_h is not None and age_h > VERIFY_STALE_H: vs.append(V('warn', 'בדיקה', f'בדיקת הנתונים האחרונה לפני {age_h:.0f} שעות.'))
        if not sm.get('fail'): vs.append(V('ok', 'בדיקה', f"בדיקת הנתונים: {sm.get('ok', 0)} תקין, {sm.get('not_checked', 0)} לא נבדקו (אין מפתח או לא רלוונטי)."))
    if streams and all(s['ok'] for s in streams): vs.append(V('ok', 'הקלטה', f"{len(streams)} זרמים מחוברים." + (f" חיבורים מחדש: {sum(s.get('reconnects') or 0 for s in streams)}." if any(s.get('reconnects') for s in streams) else '')))
    up = ((D or {}).get('macro') or {}).get('upcoming') or []
    return dict(streams=streams, failing_sources=[dict(name=s['name'], err=s.get('err')) for s in bad_src], verify=sm, verify_t=ver.get('t'), upcoming=up[:6],
                verdicts=vs, level=worst(vs))


# ---------------------------------------------------------------- research
def research_part(R):
    """R: research.json. Counts per round by verdict, the round 13 bottom line."""
    rounds = []
    for k in sorted((R or {}).keys(), key=lambda z: (len(z), z)):
        if not (k.startswith('round') and isinstance(R[k], list)): continue
        L = R[k]; f = sum(1 for x in L if any(w in str(x.get('status', '')) for w in ('נכשל', 'לא נתמך', 'לא אומץ', 'לא עבר', 'נדחה')))
        a = sum(1 for x in L if any(w in str(x.get('status', '')) for w in ('אומץ', 'עבר')) and not any(w in str(x.get('status', '')) for w in ('לא אומץ', 'לא עבר', 'נכשל')))
        rounds.append(dict(round=k.replace('round', ''), items=len(L), failed=f, adopted=a, facts=len(L) - f - a))
    tot = sum(r['items'] for r in rounds)
    bottom = None
    for x in (R or {}).get('round13') or []:
        if 'שורה תחתונה' in x.get('name', ''): bottom = x.get('result')
    vs = [V('info', 'מחקר', f"{tot} בדיקות ב-{len(rounds)} סבבים, כולן נקבעו מראש. " + (bottom or ''))]
    return dict(rounds=rounds, total=tot, bottom=bottom, verdicts=vs, level='info')


# ---------------------------------------------------------------- system
def system_part(s):
    vs = []; s = dict(s)
    if isinstance(s.get('mem_mb'), (tuple, list)): s['mem_mb'] = s['mem_mb'][0] if s['mem_mb'] else None     # tools.proc_mem_mb() gives (current, peak)
    if s.get('error'): vs.append(V('bad', 'מערכת', 'שגיאה במנוע: ' + str(s['error'])[:200]))
    if not s.get('telegram'): vs.append(V('info', 'מערכת', 'טלגרם לא מוגדר: הדוח היומי וההתראות לא יישלחו (עמוד "כלים").', 'עמוד "כלים" ← טלגרם'))
    if s.get('mem_mb') and s['mem_mb'] > MEM_WARN_MB: vs.append(V('warn', 'מערכת', f"המנוע משתמש ב-{s['mem_mb']:.0f}MB זיכרון (רגיל: 2.5–3.2GB, ועוד כ-1.2GB לכמה דקות בהרצה היומית)."))
    # 8.0: the computer's free memory, other bots, failed jobs with their cause, and why the real account is not trading
    if s.get('free_mb') is not None and s['free_mb'] < 900:
        vs.append(V('bad' if s['free_mb'] < 500 else 'warn', 'מערכת', f"נשארו {s['free_mb']:.0f}MB פנויים מתוך {_n(s.get('total_mb'), 0)}MB במחשב. עבודות כבדות נדחות; סגור תוכנות או בוטים אחרים.", 'מנהל המשימות ← ביצועים'))
    if s.get('free_mb') is None and s.get('mem_mb') is None: vs.append(V('warn', 'מערכת', 'הבוט לא הצליח למדוד זיכרון במחשב הזה.'))
    for o in s.get('others') or []:
        vs.append(V('bad', 'מערכת', f"פועל במחשב עוד בוט: גרסה {o.get('version')} מתיקייה {o.get('folder')} (פורט {o.get('port')}). שני בוטים מתחלקים בזיכרון, ועם מפתחות בשניהם יסחרו באותו חשבון.", f"סגור את החלון שלו, או הרץ UPGRADE.cmd"))
    for j in (s.get('jobs') or {}).values():
        if j.get('cause') and (j.get('last_fail') or '') > (j.get('last_ok') or ''): vs.append(V('warn', 'מערכת', f"{j.get('label')}: {j['cause']} ({j.get('last_fail')})."))
        elif j.get('postponed_why') and (j.get('last_postponed') or '') > (j.get('last_ok') or ''): vs.append(V('info', 'מערכת', f"{j.get('label')}: {j['postponed_why']} ({j.get('last_postponed')})."))
    for n in s.get('not_trading') or []:      # no keys or a halt needs you; a mode you turned off yourself is information
        vs.append(V('warn' if ('אין מפתחות' in str(n.get('why')) or 'עצירה' in str(n.get('why'))) else 'info', 'חשבון אמיתי', f"{n.get('label')}: {n.get('why')}", 'עמוד "חשבון אמיתי"'))
    if s.get('ws') and s['ws'] != 'מחובר': vs.append(V('warn', 'מערכת', f"חיבור המחיר: {s['ws']}."))
    if not vs: vs.append(V('ok', 'מערכת', f"המנוע רץ {_n(s.get('uptime_h'), 1)} שעות, {_n(s.get('mem_mb'), 0)}MB" + (f", {s['free_mb']:.0f}MB פנויים במחשב." if s.get('free_mb') is not None else '.')))
    return dict(s, verdicts=vs, level=worst(vs))


def build(inp, now=None):
    """inp: accounts (spot list), margins, paper, lab, forecasts, forecast_now, data, research, system, price, version."""
    now = now or dt.datetime.now(dt.timezone.utc)
    sc = dict(made=now.strftime('%Y-%m-%d %H:%M'), version=inp.get('version'), price=inp.get('price'),
              accounts=[spot_account(a) for a in inp.get('accounts') or []], margins=[margin_account(m) for m in inp.get('margins') or []],
              paper=paper_accounts(inp.get('paper')), lab=lab_part(inp.get('lab'), now), forecasts=forecast_part(inp.get('forecasts'), inp.get('forecast_now')),
              data=data_part(inp.get('data'), now), research=research_part(inp.get('research')), system=system_part(inp.get('system') or {}))
    allv = [v for a in sc['accounts'] + sc['margins'] + sc['paper'] for v in a['verdicts']]
    for k in ('lab', 'forecasts', 'data', 'research', 'system'): allv += sc[k]['verdicts']
    att = sorted([v for v in allv if v['level'] in ('warn', 'bad')], key=lambda v: -RANK[v['level']])
    sc['attention'] = att; sc['level'] = worst(allv)
    sc['headline'] = ('יש דברים שצריכים את תשומת לבך: ' + str(len(att))) if att else 'הכול תקין. אין מה לעשות היום.'
    sc['counts'] = {k: sum(1 for v in allv if v['level'] == k) for k in LEVELS}
    return sc


# ---------------------------------------------------------------- Telegram
def report_text(sc, extra=None):
    """The daily report as plain text (Telegram, no formatting). extra: price_24h_pct, v7 (target, value, bot_pct, hold_pct),
    twin_target, lab_changes (list of text), title."""
    e = extra or {}; L = []
    L.append(f"{e.get('title') or 'דוח יומי'} · {sc.get('made')} UTC · {str(sc.get('version') or '').replace('BTC_Bot_Live_', '').replace('.zip', '')}")
    L.append(f"מחיר: {_n(sc.get('price'), 0)}$" + (f" (24 שעות: {_pct(e.get('price_24h_pct'))})" if e.get('price_24h_pct') is not None else ''))
    v7 = e.get('v7') or {}
    if v7: L.append(f"V7: יעד ליבה {_n(v7.get('target'), 0)}%" + (f", חשבון הנייר {_n(v7.get('value'))}$ ({_pct(v7.get('bot_pct'))} מול החזקה {_pct(v7.get('hold_pct'))})" if v7.get('value') is not None else ''))
    L.append('')
    if sc.get('accounts') or sc.get('margins'):
        L.append('חשבונות:')
        for a in sc.get('accounts') or []:
            L.append(f"• {a.get('label') or a.get('name')} ({MODE_SHORT.get(a.get('mode'), a.get('mode') or '—')}): " + (f"{_n(a.get('equity'))}$, {_pct(a.get('pnl_pct'))}" if a.get('equity') is not None else 'אין יתרה') +
                     (f", פער מהתאום {_n(a.get('divergence_pct'), 1)}" if a.get('divergence_pct') is not None else '') + f" · {LEVEL_HE[a['level']]}")
        for m in sc.get('margins') or []:
            p = m.get('paper') or {}
            L.append(f"• {m.get('label') or m.get('name')} (מרג'ין, {STAGE_HE.get(m.get('stage'), m.get('stage'))})" + (f": נייר {_n(p.get('equity'))}$ {_pct(p.get('pnl_pct'))}" if p else '') + f" · {LEVEL_HE[m['level']]}")
        L.append('')
    lb = sc.get('lab') or {}
    L.append(f"מעבדה: {lb.get('n') or 0} כללים, מבחן קדימה בן {lb.get('live_days') or 0} ימים, {len(lb.get('eligible') or [])} מחכים לאישורך, {len(lb.get('approved') or [])} מאושרים.")
    for c in (e.get('lab_changes') or [])[:8]: L.append('  · ' + c)
    fc = sc.get('forecasts') or {}
    cur = fc.get('current') or []
    if cur: L.append('תחזית כיוון: ' + ', '.join(f"{H_HE.get(c['h'], c['h'])} עלייה {_n(c.get('p_up'), 0)}% (טווח {_n(c.get('low'), 0)}–{_n(c.get('high'), 0)})" for c in cur))
    sk = [r for r in fc.get('rows') or [] if r.get('n')]
    if sk: L.append('מיומנות 90 יום: ' + ', '.join(f"{H_HE.get(r['h'], r['h'])} {_pct(r.get('skill_pct'))} ({r['n']})" for r in sk))
    d = sc.get('data') or {}
    st = d.get('streams') or []
    L.append(f"נתונים: {sum(1 for s in st if s['ok'])}/{len(st)} זרמים מחוברים; " + (f"{len(d.get('failing_sources') or [])} מקורות בכשל; " if d.get('failing_sources') else 'כל המקורות תקינים; ') +
             f"בדיקה: {(d.get('verify') or {}).get('ok', 0)} תקין, {(d.get('verify') or {}).get('fail', 0)} כשל.")
    up = [u for u in d.get('upcoming') or [] if (u.get('in_hours') or 0) >= -2 and (u.get('in_hours') or 0) <= 72]
    if up: L.append('אירועים ב-72 השעות הקרובות: ' + ', '.join(f"{u.get('kind')} {u.get('t')} UTC" for u in up))
    else:
        nx = [u for u in d.get('upcoming') or [] if (u.get('in_hours') or 0) > 0][:2]
        if nx: L.append('האירועים הבאים: ' + ', '.join(f"{u.get('kind')} {u.get('t')} UTC" for u in nx))
    L.append('')
    for x in (e.get('security') or [])[:8]: L.append('🔐 ' + str(x)[:240])          # V0.11 S2D fix round: with enforce.slo off the security lines are here
    if e.get('security'): L.append('')
    att = sc.get('attention') or []
    if att:
        L.append(f"לתשומת לבך ({len(att)}):")
        for v in att[:10]: L.append(f"{'‼️' if v['level'] == 'bad' else '⚠️'} {v['area']}: {v['text']}" + (f" ← {v['action']}" if v.get('action') else ''))
    else: L.append('✅ הכול תקין. אין מה לעשות היום.')
    L.append(''); L.append('זה אינו ייעוץ השקעות')
    t = '\n'.join(L)
    if len(t) > REPORT_MAX: t = t[:REPORT_MAX - 40].rsplit('\n', 1)[0] + '\n…(קוצר)\nזה אינו ייעוץ השקעות'
    return t


def lab_changes(prev, rows):
    """prev: {rule id: status} from the last report; rows: lab_view()['rows']. Returns (texts, new map)."""
    now = {x['id']: x.get('status') for x in rows or []}; out = []
    if prev:
        for x in rows or []:
            a = prev.get(x['id']); b = x.get('status')
            if a is None: out.append(f"כלל חדש: {x['name']}")
            elif a != b: out.append(f"{x['name']}: {LAB_ST_HE.get(a, a)} ← {LAB_ST_HE.get(b, b)}")
        gone = [k for k in prev if k not in now]
        if gone: out.append(f'{len(gone)} כללים הוסרו')
    if len(out) > 8: out = out[:7] + [f'ועוד {len(out) - 7} שינויים בעמוד המעבדה']
    return out, now


class Reporter:
    """Daily report once a day at the configured UTC hour (and on demand); remembers what it last saw. State in state/report.json."""

    def __init__(self, home, hour=6):
        self.p = f'{home}/state/report.json'; self.hour = int(hour) % 24
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.p), exist_ok=True); tmp = self.p + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
            os.replace(tmp, self.p)
        except Exception: pass

    def due(self, now):
        return now.hour == self.hour and self.st.get('last_day') != now.strftime('%Y-%m-%d')

    def make(self, sc, extra, lab_rows, test=False):
        ch, mp = lab_changes(self.st.get('lab') or {}, lab_rows)
        e = dict(extra or {}, lab_changes=ch)
        if test: e['title'] = 'דוח בדיקה'
        t = report_text(sc, e)
        if not test: self.st['lab'] = mp
        return t

    def mark(self, now, text):
        self.st['last_day'] = now.strftime('%Y-%m-%d'); self.st['last_t'] = now.strftime('%Y-%m-%d %H:%M'); self.st['last_len'] = len(text); self.save()


class Alerts:
    """Data alerts: a recording stream silent more than 10 minutes, a failed verification line. One message when it starts, one when it
    clears; nothing repeated while it lasts. State in state/alerts.json."""

    def __init__(self, home):
        self.p = f'{home}/state/alerts.json'
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('open', {}); self.st.setdefault('log', [])

    def save(self):
        try:
            tmp = self.p + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
            os.replace(tmp, self.p)
        except Exception: pass

    def check(self, D, now=None):
        now = now or dt.datetime.now(dt.timezone.utc); cur = {}; lab_ = {}; pend = self.st.setdefault('pending', {}); ts = now.timestamp()
        for s in ((D or {}).get('record') or {}).get('streams') or []:
            if not s.get('enabled', True): continue
            k = 'stream:' + str(s.get('name')); age = s.get('last_age_s')
            if (age is not None and age > STREAM_ALERT_MIN * 60) or s.get('state') != 'מחובר':
                t0 = pend.setdefault(k, ts); mins = max((age or 0) / 60, (ts - t0) / 60)
                lab_[k] = str(s.get('label') or s.get('name'))
                if mins >= STREAM_ALERT_MIN:            # silent or not connected for 10 minutes: a reconnect that recovers sooner is not an alert
                    cur[k] = f"🔌 הקלטה: {s.get('label')} מנותק {mins:.0f} דקות ({s.get('state')})." + (f" {s.get('error')}" if s.get('error') else '')
                elif k in self.st['open']: cur[k] = self.st['open'][k]['text']
            else: pend.pop(k, None)
        ver = (D or {}).get('verify') or {}
        for l in ver.get('lines') or []:
            if l.get('ok') is False: lab_['verify:' + str(l.get('name'))] = str(l.get('name')); cur['verify:' + str(l.get('name'))] = f"🧪 בדיקת הנתונים נכשלה: {l.get('name')}: {str(l.get('detail') or '')[:160]}"
        msgs = []; o = self.st['open']; t = now.strftime('%Y-%m-%d %H:%M')
        for k, m in cur.items():
            if k not in o: o[k] = dict(since=t, text=m, label=lab_.get(k)); msgs.append(m)
        for k in list(o):
            if k not in cur:
                kind = 'הזרם חזר' if k.startswith('stream:') else 'הבדיקה עוברת שוב'
                msgs.append(f"✅ {kind}: {o[k].get('label') or k.split(':', 1)[1]} (מאז {o[k]['since']} UTC)."); del o[k]
        if msgs: self.st['log'] = (self.st['log'] + [dict(t=t, text=m) for m in msgs])[-200:]; self.save()
        return msgs

    def view(self):
        return dict(open=[dict(key=k, **v) for k, v in self.st['open'].items()], log=self.st['log'][-50:])


# ---------------------------------------------------------------- V0.02: the rating against the goal, computed by the bot itself
# The goal: real profit from automated BTC trading, with an edge that was measured. Eight areas, each 0..10 from a formula written
# here before any result (12.12.2026), from facts the bot holds. The total is their mean. Nothing in it is an opinion: where a fact is
# missing the area says so and scores low. "Profit" cannot rise without a t against V7 from at least 30 live days.
GOAL_AREAS = (('execution', 'ביצוע'), ('allocation', 'הקצאה'), ('data', 'נתונים'), ('research', 'מחקר'), ('prediction', 'חיזוי'),
              ('learning', 'החלטות ולמידה'), ('safety', 'בטיחות'), ('profit', 'רווח'))
REAL_AREAS = ('execution', 'allocation', 'prediction', 'learning', 'profit')      # V0.03: the headline
INFRA_AREAS = ('data', 'research', 'safety')


def goal_rating(x):
    """x (each key optional): churn (a churn warning is active), fee_measured (the maker fee checked against the balance), books_ok
    (the books match the exchange), equity, misallocated_usd (money in a real sleeve whose test does not hold today), core_too_small,
    store_ok (the full-history store verified), backup_full, record_days, registry_bad (tests whose files are bad), super_age_days,
    alive_sources (forecast sources the learner calls alive), fmap_calibrated (R24 holds), jobs_alive (all learning jobs alive),
    jobs_total, lessons_promoted, loop_candidates, tests_total, tests_failed, mut_n, mut_caught, live_days, t_vs_v7, ret_vs_v7_pts;
    V0.05: t_vs_v7 against the fair benchmark (profit_bench, default v7n), t_vs_v7_raw against V7 as it is, alive_magnitude."""
    g = lambda k, d=None: x.get(k, d); A = {}
    def area(k, parts, need):
        s = round(max(0., min(10., sum(p[1] for p in parts))), 1); A[k] = dict(score=s, parts=[dict(what=p[0], points=p[1]) for p in parts], raise_by=need if s < 8 else None)
    area('execution', [('אין קנייה-וביטול', 4. if not g('churn') else 0.), ('העמלה נמדדה מול היתרה', 3. if g('fee_measured') else 0.), ('הספרים מתאימים לבורסה', 3. if g('books_ok', True) else 0.)],
         'להתקין את התיקון לקציר, ולתת לבדיקת העמלה לאמת שני מילויים')
    eq = float(g('equity') or 0.); mis = float(g('misallocated_usd') or 0.)
    share = 1. - (min(mis, eq) / eq if eq > 0 else 0.)
    area('allocation', [('חלק ההון במסלולים שהמבחן שלהם מחזיק היום', 7. * share), ('הליבה של V7 יכולה לסחור', 3. if not g('core_too_small') else 0.)],
         'הכסף במסלולים שעברו מבחן: להעביר לצל מסלול שהמבחן שלו לא מחזיק (או להפעיל את הסמכות)')
    rd = int(g('record_days') or 0)
    area('data', [('המאגר המלא אומת', 4. if g('store_ok') else 0.), ('גיבוי מלא', 3. if g('backup_full') else 0.), ('הקלטות ספר הפקודות', min(3., rd * 3. / 14))],
         'לתת להקלטות להצטבר (14 ימים), ולוודא שהמאגר עבר אימות')
    sa = g('super_age_days')
    area('research', [('רישום מראש וכספת (קיימים בקוד)', 4.), ('המרשם בלי קבצים פגומים', 3. if not g('registry_bad') else 0.), ('מנוע העל רץ השבוע', 3. if sa is not None and sa <= 8 else 0.)],
         'להריץ את מנוע העל ולתקן מבחן שהקובץ שלו פגום')
    area('prediction', [('בסיס', 2.), ('מקורות חיים (מנבאים יותר טוב משיעור הבסיס)', min(6., 2. * int(g('alive_sources') or 0))), ('מפת העתיד מכוילת (R24)', 2. if g('fmap_calibrated') else 0.),
                        ('גודל התנועה: מקורות חיים (עד 2; גודל, לא כיוון)', min(2., 2. * int(g('alive_magnitude') or 0)))],
         'רק מקור שמוכיח בזמן אמת שהוא מנבא יותר טוב משיעור הבסיס מעלה את זה; קוד לא יכול לייצר אותו')
    jt = int(g('jobs_total') or 0)
    area('learning', [('משימות הלמידה חיות', 3. * (int(g('jobs_alive') or 0) / jt) if jt else 0.), ('לקחים שקודמו', min(3., 1.5 * int(g('lessons_promoted') or 0))),
                      ('מועמדים בלולאה', min(4., 4. * int(g('loop_candidates') or 0)))],
         'מועמד בלולאה (משפחה שמנצחת את V7 בזמן אמת) ולקחים שעוברים את הצל')
    tt = int(g('tests_total') or 0); mn = int(g('mut_n') or 0)
    area('safety', [('בדיקות עוברות', 6. * (1 - int(g('tests_failed') or 0) / tt) if tt else 0.), ('שבירות מכוונות נתפסו', 4. * int(g('mut_caught') or 0) / mn if mn else 0.)],
         'כל הבדיקות עוברות וכל שבירה נתפסת')
    ld = int(g('live_days') or 0); t = g('t_vs_v7'); tr = g('t_vs_v7_raw'); fb = g('profit_bench')
    # V0.05: t_vs_v7 is the fair one (V7 without the interest on idle cash the account cannot earn, unless profit.bench says otherwise);
    # V7 as it is is shown beside it with no points, so the interest is visible and does not decide
    vs = 'V7 ספוטי (בלי ריבית ובלי שורט)' if fb in (None, 'v7ns') else 'V7 בלי ריבית' if fb == 'v7n' else 'V7'      # V0.06: the spot benchmark
    raw_ = [] if tr is None or fb in ('v7',) else [(f'להשוואה: מול V7 כמו שהוא (עם ריבית על המזומן), t={float(tr):.2f}', 0.)]
    if ld < 30 or t is None: area('profit', [(f'פחות מ-30 ימים חיים או בלי t מול {vs}: לא הוכח', 2.)] + raw_, f'רווח מוכח: 30 ימים חיים לפחות ו-t חיובי מול {vs} (עכשיו {ld} ימים)')
    else: area('profit', [(f't מול {vs} על הימים החיים (קובע)', max(0., min(10., 5. + 2.5 * float(t))))] + raw_, f'יתרון מוכח מול {vs}')
    tot = round(sum(a['score'] for a in A.values()) / len(A), 1)
    # V0.03: the real rating is the five areas that ARE the trading (execution, allocation, prediction, learning and decisions, profit);
    # data, research and safety are infrastructure that code alone fills, shown apart and not averaged into the headline
    real = round(sum(A[k]['score'] for k in REAL_AREAS) / len(REAL_AREAS), 1); infra = round(sum(A[k]['score'] for k in INFRA_AREAS) / len(INFRA_AREAS), 1)
    low = sorted(((k, a['score']) for k, a in A.items() if k in REAL_AREAS), key=lambda z: z[1])[:3]
    he = dict(GOAL_AREAS)
    return dict(ok=True, real=real, infra=infra, total=tot, target=8., real_areas=list(REAL_AREAS), infra_areas=list(INFRA_AREAS),
                areas={k: dict(A[k], he=he[k], kind='real' if k in REAL_AREAS else 'infra') for k, _ in GOAL_AREAS}, order=[k for k, _ in GOAL_AREAS],
                lowest=[dict(key=k, he=he[k], score=s, raise_by=A[k]['raise_by']) for k, s in low],
                note='הדירוג האמיתי הוא ממוצע חמשת התחומים שהם המסחר עצמו; התשתית (נתונים, מחקר, בטיחות) מוצגת לחוד, כי קוד לבדו ממלא אותה. חיזוי, החלטות ורווח עולים רק מראיות בזמן אמת, ורק כשהימים נצברים ברצף.')
