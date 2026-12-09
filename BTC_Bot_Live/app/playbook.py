"""9.9: the playbook by market state (board recs 14 and 30, the map's "market regime: trend, range, panic, euphoria, and when it changes").
The state is not one label: it is a chance for each of six states (volatility third over the last 365 days x the close above or below its
100-day mean), from soft memberships, so a day near a border shows both. For every state: what each family earned on average in that
state (months 2016-2026, research_9.9/playbook_table.json), how often it beat V7, what each family does in it, and what this bot really did
in it (exposure, orders and fills by state, from its own records). A state with fewer than 12 months is marked as untested.
R55 (9.9) tested choosing the family by this table each month: it lost to V7 in both periods, so this is a description, not a rule."""
import json, math, os, csv
import numpy as np, pandas as pd

VOL_HE = {0: 'רגוע', 1: 'בינוני', 2: 'סוער'}; TR_HE = {'up': 'מגמה עולה', 'down': 'מגמה יורדת'}
FAM_HE = dict(v7_core='ליבת V7', v7_half_short='V7 עם שורט בחצי', harvest='קציר טווח', band10='V7 עם פס 10%', zz10='כלל 10% אחרי אישור', hold='החזקה', cash='מזומן')
DOES = dict(v7_core='היעד היומי של V7: 0, 25, 50, 75 או 100% בביטקוין', v7_half_short='כמו V7, ועוד שורט בחצי מהשורט של V7 (מרג\'ין)', harvest='סולם קניות מתחת למחיר ויעד מכירה לכל מנה',
            band10='כמו V7, ומאזן רק כשהמשקל זז 10 נקודות', zz10='קונה אחרי עלייה של 10% מהשפל, מוכר אחרי ירידה של 10% מהשיא', hold='מחזיק ביטקוין', cash='מחזיק דולרים')


NOTE_HE = 'R55: לבחור משפחה לפי הטבלה בכל חודש הפסיד ל-V7 בשתי התקופות (3,775 מול 6,642 ב-2018-2021; 2,176 מול 3,335 מ-2022). זה תיאור, לא כלל.'
SOURCE_HE = 'research_9.9/families9x.pkl (r99b), חודשים 2016-2026; המצב בתחילת החודש: שליש התנודתיות של 365 הימים × הסגירה מול ממוצע 100 הימים'


def state_probs(close):
    """Chance of each of the 6 states for the day after the last close (soft memberships, from data up to that close)."""
    c = close.astype(float)
    if len(c) < 400: return None
    vol = np.log(c).diff().rolling(30).std(); hist = vol.iloc[-365:].dropna()
    if len(hist) < 200: return None
    q1, q2 = np.quantile(hist, [1 / 3, 2 / 3]); v = float(vol.iloc[-1]); w = max((q2 - q1) / 4, 1e-6)
    s = lambda x: 1 / (1 + math.exp(-x))
    p_hi = s((v - q2) / w); p_lo = 1 - s((v - q1) / w); p_mid = max(0., 1 - p_hi - p_lo); tot = p_hi + p_lo + p_mid; pv = [p_lo / tot, p_mid / tot, p_hi / tot]
    ma = float(c.rolling(100).mean().iloc[-1]); d = float(c.iloc[-1]) / ma - 1; p_up = s(d / .03)
    out = {}
    for i in range(3):
        out[f'{i}|up'] = round(pv[i] * p_up, 3); out[f'{i}|down'] = round(pv[i] * (1 - p_up), 3)
    return dict(probs=out, top=max(out, key=out.get), vol_pct=round(v * 100, 2), q=(round(q1 * 100, 2), round(q2 * 100, 2)), dist_ma_pct=round(d * 100, 2))


def state_of(close_upto):
    sp = state_probs(close_upto); return sp['top'] if sp else None


def label(k):
    v, t = k.split('|'); return f'{VOL_HE[int(v)]}, {TR_HE[t]}'


def table(home):
    try: return json.load(open(os.path.join(home, 'research_9.9', 'playbook_table.json'), encoding='utf-8'))
    except Exception: return None


def what_i_did(home, close, journal_path=None, exposure=None):
    """By state: days, mean exposure (from the daily exposure series if given), orders and fills from the live journal."""
    c = close.astype(float); st = {}
    if len(c) < 500: return st
    vol = np.log(c).diff().rolling(30).std(); q1 = vol.rolling(365).quantile(1 / 3); q2 = vol.rolling(365).quantile(2 / 3); up = c > c.rolling(100).mean()
    key = pd.Series([None if not np.isfinite(q1.iloc[i]) else f"{0 if vol.iloc[i] < q1.iloc[i] else 1 if vol.iloc[i] < q2.iloc[i] else 2}|{'up' if up.iloc[i] else 'down'}" for i in range(len(c))], index=c.index).shift(1)
    if exposure is not None:
        e = exposure.reindex(c.index).dropna(); kk = key.reindex(e.index)
        for k, g in e.groupby(kk): st.setdefault(k, {})['days'] = int(len(g)); st[k]['exposure_pct'] = round(float(g.mean()), 1)
    jp = journal_path or os.path.join(home, 'state', 'live', 'journal.csv')
    if os.path.exists(jp):
        try:
            with open(jp, encoding='utf-8') as f:
                for r in csv.DictReader(f):
                    t = pd.Timestamp(r['t'][:10], tz='UTC'); k = key.get(t)
                    if k is None or (isinstance(k, float) and k != k): continue
                    s = st.setdefault(k, {}); kind = r.get('kind')
                    if kind in ('place', 'fill'): s[kind + 's'] = s.get(kind + 's', 0) + 1
                    if kind == 'fill': s['fill_usd'] = round(s.get('fill_usd', 0.) + abs(float(r.get('usd') or 0)), 2)
        except Exception: pass
    return st


def view(home, close, exposure=None):
    sp = state_probs(close); tb = table(home); did = what_i_did(home, close, exposure=exposure); rows = []
    for k in ('0|up', '1|up', '2|up', '0|down', '1|down', '2|down'):
        t = ((tb or {}).get('table') or {}).get(k) or {}
        rows.append(dict(key=k, label=label(k), prob=(sp or {}).get('probs', {}).get(k), months=t.get('months'), tested=bool(t.get('months', 0) >= 12),
                         best=FAM_HE.get(t.get('best')), mean_pct={FAM_HE.get(f, f): v for f, v in (t.get('mean_pct') or {}).items()},
                         beat_v7_pct={FAM_HE.get(f, f): v for f, v in (t.get('win_v7_pct') or {}).items()}, did=did.get(k)))
    try: tr = transitions(close)
    except Exception: tr = None
    return dict(ok=sp is not None, now=sp, now_label=label(sp['top']) if sp else None, rows=rows, transitions=tr, does={FAM_HE[k]: v for k, v in DOES.items()}, note=NOTE_HE if tb else None, source=SOURCE_HE if tb else None, exposure_of='ליבת V7 בספר הנייר' if exposure is not None else None)


def day_states(close):
    """The state of every day from data up to the day before (as what_i_did): volatility third of the last 365 days x above the 100-day mean."""
    c = close.astype(float); vol = np.log(c).diff().rolling(30).std(); q1 = vol.rolling(365).quantile(1 / 3); q2 = vol.rolling(365).quantile(2 / 3); up = c > c.rolling(100).mean()
    k = [None if not np.isfinite(q1.iloc[i]) else f"{0 if vol.iloc[i] < q1.iloc[i] else 1 if vol.iloc[i] < q2.iloc[i] else 2}|{'up' if up.iloc[i] else 'down'}" for i in range(len(c))]
    return pd.Series(k, index=c.index).shift(1).dropna()


def transitions(close, min_run=1):
    """9.9.1 (the map's "market regime ... and when it changes"): from every day's state since the history starts, the chance that the
    next day is in each state (a transition matrix), how long a stay in each state lasts (median and mean days), how long the current stay
    has lasted, and the chance it ends within 7 and within 30 days, from the past stays of that state that had already lasted as long."""
    s = day_states(close)
    if len(s) < 400: return None
    keys = ('0|up', '1|up', '2|up', '0|down', '1|down', '2|down'); a = s.values; M = {k: {j: 0 for j in keys} for k in keys}
    for x, y in zip(a[:-1], a[1:]):
        if x in M and y in M[x]: M[x][y] += 1
    mat = {k: {j: round(v / max(1, sum(M[k].values())) * 100, 1) for j, v in M[k].items()} for k in keys}
    runs = {k: [] for k in keys}; cur_k, cur_n = a[0], 0
    for x in a:
        if x == cur_k: cur_n += 1
        else: runs.setdefault(cur_k, []).append(cur_n); cur_k, cur_n = x, 1
    now_k, now_n = cur_k, cur_n
    def ends_within(k, done, w):
        r = [x for x in runs.get(k, []) if x >= done]
        return round(sum(1 for x in r if x < done + w) / len(r) * 100, 1) if r else None
    stay = {k: dict(stays=len(v), median_days=float(np.median(v)) if v else None, mean_days=round(float(np.mean(v)), 1) if v else None) for k, v in runs.items() if k in keys}
    last_change = None
    for i in range(len(a) - 1, 0, -1):
        if a[i] != a[i - 1]: last_change = dict(day=str(s.index[i].date()), from_=label(a[i - 1]), to=label(a[i])); break
    return dict(matrix={label(k): {label(j): v for j, v in r.items()} for k, r in mat.items()}, stay={label(k): v for k, v in stay.items()},
                now=label(now_k), now_days=int(now_n), ends_7d_pct=ends_within(now_k, now_n, 7), ends_30d_pct=ends_within(now_k, now_n, 30), last_change=last_change,
                days=int(len(s)), note='מכל הימים מאז תחילת ההיסטוריה: כמה פעמים המצב של מחר שונה, כמה זמן נמשכת שהייה בכל מצב, ומה קרה לשהיות קודמות שכבר נמשכו כמו השהייה הנוכחית. תיאור, לא מבחן.')


def digest(v):
    if not v or not v.get('ok'): return None
    return dict(state=v['now_label'], probs={r['label']: r['prob'] for r in v['rows']}, best_by_history={r['label']: r['best'] for r in v['rows'] if r['tested']}, rule='R55: לבחור לפי הטבלה הפסיד ל-V7')
