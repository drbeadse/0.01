"""9.3: the error engine. The bot already looks for what is right; this module looks for what was wrong, how wrong, and why.

Five kinds of error, each measured only from outcomes that are already known:
  1. forecasts   every graded forecast of the prediction ledger (direction 1/7/30 days, touch levels of the 1-day and 4-hour windows,
                 the account's 30-day band) and the future map's 7-day band: Brier score split into its parts (reliability = how far the
                 stated chances are from what happened, resolution = how well the chances separate rises from falls, uncertainty),
                 the bias, the confident misses, and the cause in plain words;
  2. where       in which market state the errors are larger than the rest of the time (volatility third, 100-day trend, weekday,
                 days around a Fed decision), tested group by group with a correction for testing many groups (Benjamini-Hochberg);
  3. trades      every closed lot of the paper V7 ledger and of the real accounts' journals: entry, exit, net after fees, how far it went
                 against and for the trade, what the price did after the exit, and the cause of each loss (direction, cost, gave back),
                 plus early entries and early exits;
  4. execution   the assumptions of the research against what is seen live: the fee actually paid, the fill rule (the fill audit), and
                 the order of the high and the low inside a minute (from the second-by-second recordings);
  5. research    why each failed test failed (the cause written in the registry), counted by cause.

What it may change: only the 1-day direction forecast, by the correction that passed its pre-registered test (R41, C2: pull the forecast
toward the base rate in the market states where it erred), and only while its own record keeps beating the raw forecast over the last
90 graded days. Everything else is shown, given to the AI brain, and turned into research ideas that wait in a queue (never run by
themselves). Nothing here places, changes or cancels an order."""
import glob, gzip, hashlib, io, json, math, os, time
import numpy as np, pandas as pd

CAUSES = {
    'overconfident': ('בטוח מדי', 'הסיכויים שנאמרו קיצוניים יותר ממה שקרה: מה שנאמר כ-70% התגשם פחות.', 'לכווץ לכיוון שיעור הבסיס, או לא לסמוך על הכיוון'),
    'underconfident': ('זהיר מדי', 'הסיכויים שנאמרו מתונים יותר ממה שקרה.', 'אפשר להרחיב, אבל רק אחרי מבחן'),
    'bias_up': ('נוטה לעלייה', 'בממוצע נאמר "יעלה" יותר ממה שקרה.', 'לבדוק את שיעור הבסיס שהתחזית נשענת עליו'),
    'bias_down': ('נוטה לירידה', 'בממוצע נאמר "ירד" יותר ממה שקרה.', 'לבדוק את שיעור הבסיס שהתחזית נשענת עליו'),
    'no_resolution': ('לא מבחין', 'הסיכויים כמעט לא מפרידים בין ימים שעלו לימים שירדו.', 'להתייחס אליה כשיעור בסיס, לא כאות'),
    'band_narrow': ('טווח צר מדי', 'המציאות יצאה מהטווח יותר ממה שנאמר.', 'להרחיב; ברמות היום והשעות התיקון האדפטיבי כבר פועל'),
    'band_wide': ('טווח רחב מדי', 'המציאות יצאה מהטווח פחות ממה שנאמר.', 'אפשר לצמצם, אחרי מבחן'),
    'side_low': ('הצד התחתון קרוב מדי', 'הרמות למטה נגעו יותר מהסיכוי שנאמר (או המחיר נטה לרדת מתחת לטווח).', 'להזיז את הרמות למטה או לבדוק נטייה'),
    'side_high': ('הצד העליון קרוב מדי', 'הרמות למעלה נגעו יותר מהסיכוי שנאמר (או המחיר נטה לעלות מעל הטווח).', 'להזיז את הרמות למעלה או לבדוק נטייה'),
    'context': ('טעות מרוכזת במצב מסוים', 'במצב הזה הטעות גדולה מבשאר הזמן, במובהק אחרי תיקון לריבוי בדיקות.', 'פחות אמון במצב הזה; רעיון למבחן נכנס לתור'),
    'direction': ('כיוון שגוי', 'המחיר לא הלך לטובת העסקה אפילו כדי לכסות את העלות.', 'זה המחיר של כניסה בלי יתרון כיוון; נמדד, לא מתוקן'),
    'cost': ('העלות אכלה את הרווח', 'לפני עמלות העסקה הרוויחה, אחרי עמלות הפסידה.', 'מרחק גדול יותר מהעלות בין כניסה ליציאה'),
    'gave_back': ('החזיר רווח', 'העסקה הייתה ברווח שמכסה את העלות ואז נסגרה בהפסד.', 'נעילת רווח נבדקה (R8) ולא עברה; נמדד'),
    'early_exit': ('יצא מוקדם', 'בתוך 7 ימים אחרי היציאה המחיר המשיך לפחות פי 2 מהרווח שנלקח, ו-3% לפחות.', 'לא בהכרח טעות: נמדד כדי לראות כמה זה עולה'),
    'early_entry': ('נכנס מוקדם', 'אחרי הכניסה המחיר הלך נגד העסקה 3% ומעלה לפני שנסגרה.', 'כניסה במדרגות; נמדד'),
    'fee_gap': ('עמלה שונה מההנחה', 'העמלה ששולמה בפועל שונה מזו שהמחקר הניח.', 'לעדכן את העמלה בהגדרות ולהריץ את המבחנים מחדש'),
    'fee_unknown': ('העמלה בפועל לא ידועה', 'הבורסה לא דיווחה עמלה על המילויים (0 בכל אחד), אז אי אפשר לדעת אם שולם 0.25% או פחות. המחקר ממשיך להניח 0.25%.', 'לפתוח באתר CEX.IO את היסטוריית העסקאות ולבדוק את העמלה של מילוי אחד'),
    'fill_assumption': ('הנחת המילוי', 'מילויים שהמחקר ספר לא אושרו בעסקאות האמיתיות.', 'להחמיר את כלל המילוי במחקר'),
    'order_assumption': ('הסדר בתוך הדקה', 'ההנחה על מה קרה קודם בדקה (הגבוה או הנמוך) לא נכונה מספיק פעמים.', 'מחקר של טווחים קצרים לא אמין עד שיתוקן'),
    'r_cost': ('היתרון קטן מהעמלה', 'יש תנועה, אבל אחרי 0.25% לכל צד לא נשאר רווח.', 'רק עם עמלה נמוכה יותר או צעד גדול יותר'),
    'r_no_edge': ('אין יתרון', 'הניבוי או הכלל לא טובים מהבסיס.', 'לא בשימוש; לא לנסות שוב בלי רעיון חדש'),
    'r_regime': ('עבד רק בתקופה אחת', 'עבר בתקופה אחת ונכשל בשנייה.', 'כנראה תלוי במצב השוק; לא לסמוך'),
    'r_risk': ('רווח יותר, סיכון גדול מדי', 'השווי גבוה יותר אבל הירידה המרבית גרועה מהשער.', 'גרסה קטנה יותר (כמו R6b)'),
    'r_worse': ('גרוע מהבסיס', 'הפסיד לליבה או להחזקה.', 'לא בשימוש'),
    'r_calib': ('לא מכויל', 'הטווח או הסיכוי שהמודל אמר לא התאימו למה שקרה בתקופות המבחן.', 'להשאיר את המודלים שעברו; למדוד אותו לידם ולשקלל לפי הציון החי'),
    'r_luck': ('אולי מזל', 'עבר במקרה אחד, והשכנים שלו (פרמטר קרוב) נכשלו.', 'לנייר בלבד, ומבחן קדימה'),
    'r_redundant': ('לא מוסיף לליבה', 'נע יחד עם הליבה וחלש ממנה, אז שילוב מקטין את התוצאה.', 'לא לשלב'),
    'r_bug': ('באג שנמצא', 'הרצה ראשונה הייתה שגויה; התיקון נרשם לפני ההרצה השנייה.', 'בדיקה אוטומטית שתופסת את זה'),
    'r_chase': ('תיקון שרודף אחרי העבר הקרוב', 'תיקון לפי הטעויות האחרונות החמיר את התחזית בתקופה הבאה.', 'תיקון רק כשהוא עובר מבחן, וממשיך להיבדק'),
}
VOL = {0: 'תנודתיות נמוכה', 1: 'תנודתיות בינונית', 2: 'תנודתיות גבוהה'}
DAYS_HE = ['שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת', 'ראשון']
MIN_N = 30


def _naive(ix):
    ix = pd.DatetimeIndex(ix)
    return ix.tz_localize(None) if ix.tz is not None else ix


def cause(code):
    t = CAUSES.get(code, (code, '', ''))
    return dict(code=code, title=t[0], why=t[1], todo=t[2])


# ---------- 1. forecasts
def decompose(p, y, bins=10):
    """Brier score and its parts (Murphy 1973): brier ~= reliability - resolution + uncertainty."""
    p = np.asarray(p, float); y = np.asarray(y, float); n = len(p)
    if n == 0: return None
    k = np.clip((p * bins).astype(int), 0, bins - 1); ob = y.mean(); rel = res = 0.; tab = []
    for b in range(bins):
        s = k == b
        if not s.any(): continue
        pk, ok, nk = p[s].mean(), y[s].mean(), int(s.sum()); rel += nk * (pk - ok) ** 2; res += nk * (ok - ob) ** 2
        tab.append(dict(said=round(pk * 100, 1), seen=round(ok * 100, 1), n=nk))
    slope = None
    if n >= 20 and p.std() > 1e-6: slope = float(np.polyfit(p, y, 1)[0])
    return dict(n=n, brier=round(float(((p - y) ** 2).mean()), 5), reliability=round(rel / n, 5), resolution=round(res / n, 5), uncertainty=round(ob * (1 - ob), 5),
                mean_said=round(float(p.mean()) * 100, 1), seen=round(ob * 100, 1), slope=None if slope is None else round(slope, 2), bins=tab)


def dir_causes(dc, h):
    """Causes for a direction forecast from its decomposition. Daily forecasts of h days overlap, so the effective sample is n / h."""
    out = []
    if not dc or dc['n'] < MIN_N: return out
    ne = max(dc['n'] / max(h, 1), 1.); ob = dc['seen'] / 100; se = math.sqrt(max(ob * (1 - ob), 1e-6) / ne) * 100; bias = dc['mean_said'] - dc['seen']
    if bias > 2 * se: out.append(dict(cause('bias_up'), size=f'נאמר {dc["mean_said"]:.1f}% בממוצע, עלה {dc["seen"]:.1f}%'))
    if bias < -2 * se: out.append(dict(cause('bias_down'), size=f'נאמר {dc["mean_said"]:.1f}% בממוצע, עלה {dc["seen"]:.1f}%'))
    if dc['slope'] is not None and ne >= 60:
        if dc['slope'] < .5 and dc['reliability'] > .0005: out.append(dict(cause('overconfident'), size=f'שיפוע {dc["slope"]:.2f} (1 = מכויל)'))
        elif dc['slope'] > 1.6 and dc['reliability'] > .0005: out.append(dict(cause('underconfident'), size=f'שיפוע {dc["slope"]:.2f} (1 = מכויל)'))
    if ne >= 60 and dc['resolution'] < .0005: out.append(dict(cause('no_resolution'), size=f'הפרדה {dc["resolution"]:.5f} מתוך אי-ודאות {dc["uncertainty"]:.4f}'))
    return out


def forecast_errors(pred):
    """pred: the prediction ledger (predlog). Returns per kind the error record and its causes."""
    out = dict(dir=[], dir_c2=[], range=[], mc=[])
    if pred is None or not len(pred): return out
    g = pred.dropna(subset=['outcome']).copy()
    if not len(g): return out
    rule = g['rule'].astype(str).where(g['rule'].notna(), '') if 'rule' in g else pd.Series('', index=g.index)
    for key, sub in (('dir', g[(g.kind == 'dir') & (rule != 'c2')]), ('dir_c2', g[(g.kind == 'dir') & (rule == 'c2')])):
        for h, x in sub.groupby('h'):
            dc = decompose(x.p.values, x.outcome.values); y = x.outcome.values; p = x.p.values
            miss = x[((p >= .6) & (y == 0)) | ((p <= .4) & (y == 1))].tail(10)
            out[key].append(dict(h=int(h), **dc, causes=dir_causes(dc, int(h)), confident_misses=[dict(made=str(r.made), p=round(float(r.p) * 100, 1), rose=bool(r.outcome)) for r in miss.itertuples()],
                                 verdict='מוקדם מדי' if dc['n'] < MIN_N else ('יש טעויות עם סיבה' if dir_causes(dc, int(h)) else 'בלי טעות שיטתית שנמצאה')))
    for (rl, st), x in g[g.kind == 'range'].groupby(['rule', 'set']):
        rows = []; cz = []
        for (side, pr), y in x.groupby(['side', 'prob']):
            ob = float(y.outcome.mean()) * 100; n = len(y); se = math.sqrt(pr * (100 - pr) / max(n, 1)); gap = ob - pr
            rows.append(dict(side=side, prob=int(pr), n=n, seen=round(ob, 1), gap=round(gap, 1), sig=bool(n >= MIN_N and abs(gap) > 2 * se)))
        lo = [r for r in rows if r['side'] == 'low' and r['sig']]; hi = [r for r in rows if r['side'] == 'high' and r['sig']]
        if lo and np.mean([r['gap'] for r in lo]) > 0: cz.append(dict(cause('side_low'), size=f'בממוצע ‎+{np.mean([r["gap"] for r in lo]):.1f} נקודות מעל הסיכוי שנאמר'))
        if hi and np.mean([r['gap'] for r in hi]) > 0: cz.append(dict(cause('side_high'), size=f'בממוצע ‎+{np.mean([r["gap"] for r in hi]):.1f} נקודות מעל הסיכוי שנאמר'))
        allg = [r['gap'] for r in rows if r['sig']]
        if allg and np.mean(allg) < -2 and not cz: cz.append(dict(cause('band_wide'), size=f'בממוצע {np.mean(allg):.1f} נקודות מתחת לסיכוי שנאמר'))
        out['range'].append(dict(rule=rl, set=st, windows=int(x.made.nunique()), mean_abs_gap=round(float(np.mean([abs(r['gap']) for r in rows])), 2) if rows else None, levels=rows, causes=cz,
                                 verdict='מוקדם מדי' if x.made.nunique() < MIN_N else ('יש טעויות עם סיבה' if cz else 'בלי טעות שיטתית שנמצאה')))
    for h, x in g[g.kind == 'mc'].groupby('h'):
        c = float(x.outcome.mean()) * 100; b = float(x.prob.iloc[-1]); n = len(x); ne = max(n / max(int(h), 1), 1.); se = math.sqrt(b * (100 - b) / ne); cz = []
        above = float((x.y > x.p).mean()) * 100 if 'y' in x and x.y.notna().any() else None
        if ne >= 10 and c < b - 2 * se: cz.append(dict(cause('band_narrow'), size=f'בתוך הטווח {c:.1f}% מול {b:.0f}%'))
        if ne >= 10 and c > b + 2 * se: cz.append(dict(cause('band_wide'), size=f'בתוך הטווח {c:.1f}% מול {b:.0f}%'))
        if above is not None and ne >= 10 and abs(above - 50) > 2 * 50 / math.sqrt(ne): cz.append(dict(cause('side_high' if above > 50 else 'side_low'), size=f'מעל האמצע {above:.1f}% (היעד 50%)'))
        out['mc'].append(dict(h=int(h), n=n, coverage=round(c, 1), band=b, above_mid=None if above is None else round(above, 1), causes=cz, verdict='מוקדם מדי' if ne < 10 else ('יש טעויות עם סיבה' if cz else 'בלי טעות שיטתית שנמצאה')))
    return out


def fmap_errors(track):
    """The future map's 7-day 10%-90% band against the price that happened."""
    T = [x for x in (track or []) if x.get('real') is not None]
    if not T: return dict(n=0, verdict='אין עדיין ימים שנבדקו')
    n = len(T); ins = sum(1 for x in T if x['lo'] <= x['real'] <= x['hi']); bel = sum(1 for x in T if x['real'] < x['lo']); abv = n - ins - bel; ne = max(n / 7, 1.); se = math.sqrt(.8 * .2 / ne) * 100; cz = []
    if ne >= 8:
        if ins / n * 100 < 80 - 2 * se: cz.append(dict(cause('band_narrow'), size=f'בתוך הטווח {ins / n * 100:.1f}% מול 80%'))
        if ins / n * 100 > 80 + 2 * se: cz.append(dict(cause('band_wide'), size=f'בתוך הטווח {ins / n * 100:.1f}% מול 80%'))
        if bel - abv > 2 * math.sqrt(max(bel + abv, 1)): cz.append(dict(cause('side_low'), size=f'מתחת {bel}, מעל {abv}'))
        if abv - bel > 2 * math.sqrt(max(bel + abv, 1)): cz.append(dict(cause('side_high'), size=f'מעל {abv}, מתחת {bel}'))
    return dict(n=n, inside_pct=round(ins / n * 100, 1), below_pct=round(bel / n * 100, 1), above_pct=round(abv / n * 100, 1), causes=cz,
                verdict='מוקדם מדי' if ne < 8 else ('יש טעויות עם סיבה' if cz else 'בלי טעות שיטתית שנמצאה'))


# ---------- 2. where the errors cluster
def day_context(close, events=()):
    """The market state of each day, from the past only: volatility third (thresholds from the previous 730 days), 100-day trend,
    weekday, and a Fed decision within a day."""
    c = close.copy(); c.index = _naive(c.index); r = np.log(c).diff(); vol = r.rolling(20).std()
    q1 = vol.rolling(730, min_periods=200).quantile(1 / 3); q2 = vol.rolling(730, min_periods=200).quantile(2 / 3)
    vt = pd.Series(np.where(vol <= q1, 0, np.where(vol <= q2, 1, 2)), index=c.index).where(q1.notna())
    tr = (c > c.shift(100)).astype(float).where(c.shift(100).notna())
    ev = pd.Series(False, index=c.index)
    for e in events or ():
        try: d = pd.Timestamp(e).normalize(); ev |= (c.index >= d - pd.Timedelta(days=1)) & (c.index <= d + pd.Timedelta(days=1))
        except Exception: pass
    return pd.DataFrame(dict(vol=vt, trend=tr, wd=c.index.dayofweek, event=ev), index=c.index)


def _bh(ps, q=.1):
    """Benjamini-Hochberg: which of the p-values are discoveries at false-discovery rate q."""
    if not ps: return []
    o = np.argsort(ps); m = len(ps); ok = np.zeros(m, bool); kmax = -1
    for r, i in enumerate(o, 1):
        if ps[i] <= q * r / m: kmax = r
    if kmax > 0: ok[o[:kmax]] = True
    return ok.tolist()


def _label(dim, v):
    if dim == 'vol': return VOL.get(int(v), str(v))
    if dim == 'trend': return 'מגמה של 100 יום למעלה' if v == 1 else 'מגמה של 100 יום למטה'
    if dim == 'wd': return 'יום ' + DAYS_HE[int(v)]
    if dim == 'event': return 'סביב החלטת ריבית' if v else 'בלי החלטת ריבית'
    return f'{dim}={v}'


def where_wrong(rows, ctx, what, overlap=1):
    """rows: DataFrame with 'day' and 'err' (bigger = worse). For each market state with enough cases: mean error there against the rest,
    a two-sample t on the effective sample (n / overlap), and Benjamini-Hochberg over all the states tested."""
    if rows is None or not len(rows) or ctx is None: return []
    d = rows.copy(); d['day'] = _naive(pd.to_datetime(d['day'])).normalize(); d = d.join(ctx, on='day', how='inner')
    tests = []
    for dim in ('vol', 'trend', 'wd', 'event'):
        for v, x in d.groupby(dim):
            if v != v: continue
            rest = d[(d[dim] != v) & d[dim].notna()]
            n1, n2 = len(x) / overlap, len(rest) / overlap
            if n1 < MIN_N or n2 < MIN_N: continue
            m1, m2 = float(x.err.mean()), float(rest.err.mean()); s = math.sqrt(x.err.var(ddof=1) / n1 + rest.err.var(ddof=1) / n2)
            if not s > 0: continue
            t = (m1 - m2) / s; p = 1 - 0.5 * (1 + math.erf(t / math.sqrt(2)))        # one-sided: worse here than elsewhere
            tests.append(dict(what=what, dim=dim, value=v if not isinstance(v, (np.integer, np.floating)) else float(v), state=_label(dim, v), n=int(len(x)), err_here=round(m1, 5), err_rest=round(m2, 5),
                              worse_pct=round((m1 / m2 - 1) * 100, 1) if m2 > 0 else None, t=round(t, 2), p=round(p, 4)))
    ok = _bh([x['p'] for x in tests])
    for x, k in zip(tests, ok): x['significant'] = bool(k and x['t'] > 0)
    return sorted(tests, key=lambda x: -x['t'])


def where_all(pred, close, events=()):
    if pred is None or not len(pred) or close is None or not len(close): return []
    ctx = day_context(close, events); g = pred.dropna(subset=['outcome']); out = []
    rule = g['rule'].astype(str).where(g['rule'].notna(), '') if 'rule' in g else pd.Series('', index=g.index)
    for h, x in g[(g.kind == 'dir') & (rule != 'c2')].groupby('h'):
        out += where_wrong(pd.DataFrame(dict(day=x.made.values, err=((x.p - x.outcome) ** 2).values)), ctx, f'כיוון ל-{int(h)} ימים', overlap=int(h))
    for rl, x in g[(g.kind == 'range') & (g.set == 'aci')].groupby('rule'):
        out += where_wrong(pd.DataFrame(dict(day=pd.to_datetime(x.made).dt.normalize().values, err=(x.outcome - x.prob / 100).abs().values)), ctx, f'רמות {rl}', overlap=1)
    return sorted(out, key=lambda x: (not x['significant'], -x['t']))


# ---------- the correction that passed (R41, C2) for the 1-day direction forecast
def shrink_series(df, ctx, h=1, refit=30, min_ctx=100, min_all=300):
    """df: p (forecast), y (outcome), b (base rate), by day; ctx: context code 0..5 (volatility third x 2 + trend) by day.
    Walk-forward: every `refit` days the pull factor toward the base rate is set again from the outcomes known by then (made at least h
    days before), per context with min_ctx cases, else from all. Returns the corrected forecast and the factor used each day."""
    p = df.p.values; y = df.y.values; bb = df.b.values; cv = ctx.reindex(df.index).values; out = p.copy(); lam_used = np.full(len(p), 1.); lam = {}; lam_g = 1.; last = -10 ** 9
    for i in range(len(df)):
        if i - last >= refit:
            j1 = i - h; m = ~np.isnan(y[:max(j1, 0)])
            if m.sum() >= min_all:
                dp = (p[:j1] - bb[:j1])[m]; dy = (y[:j1] - bb[:j1])[m]; lam_g = float(np.clip((dp * dy).sum() / max((dp * dp).sum(), 1e-12), 0, 1)); cc = cv[:j1][m]; lam = {}
                for c in range(6):
                    s = cc == c
                    if s.sum() >= min_ctx: lam[c] = float(np.clip((dp[s] * dy[s]).sum() / max((dp[s] * dp[s]).sum(), 1e-12), 0, 1))
            last = i
        c = cv[i]; l_ = lam.get(int(c), lam_g) if c == c else lam_g; out[i] = bb[i] + l_ * (p[i] - bb[i]); lam_used[i] = l_
    return out, lam_used, lam, lam_g


def shrink_1d(close, oos, core, research_passed=True, frame_fn=None):
    """The live R41-C2 correction of the 1-day combined forecast, with its own record. Active only if the research passed and, over the
    last 90 graded days, the corrected forecast had a lower Brier score than the raw one."""
    if frame_fn is None:
        import selfcorr as SCR; frame_fn = SCR.frame
    c = close.copy(); c.index = _naive(c.index); r = frame_fn(c, oos or {}, core, 1)
    if r is None: return dict(ok=False, why='פחות מ-300 ימים')
    X, Y, w = r; df = pd.DataFrame(dict(p=X['משולב'].values, y=Y.values, b=X['שיעור בסיס'].values), index=X.index)
    cx = day_context(c); code = (cx.vol * 2 + cx.trend).where(cx.vol.notna() & cx.trend.notna())
    pc, lu, lam, lam_g = shrink_series(df, code, 1)
    def rec(sel):
        y = df.y.values[sel]; m = ~np.isnan(y)
        if m.sum() < 30: return None
        a = df.p.values[sel][m]; b = pc[sel][m]; yy = y[m]; ba = df.b.values[sel][m]
        return dict(n=int(m.sum()), brier_raw=round(float(((a - yy) ** 2).mean()), 5), brier_c2=round(float(((b - yy) ** 2).mean()), 5),
                    skill_raw_pct=round((1 - float(((a - yy) ** 2).mean()) / float(((ba - yy) ** 2).mean())) * 100, 2), skill_c2_pct=round((1 - float(((b - yy) ** 2).mean()) / float(((ba - yy) ** 2).mean())) * 100, 2))
    known = ~np.isnan(df.y.values); idx_known = np.flatnonzero(known)
    last90 = np.zeros(len(df), bool); last90[idx_known[-90:]] = True
    last365 = np.zeros(len(df), bool); last365[idx_known[-365:]] = True
    since22 = df.index >= pd.Timestamp('2022-01-01')
    R = dict(last90=rec(last90), last365=rec(last365), since2022=rec(since22))
    live_ok = bool(R['last90'] and R['last90']['brier_c2'] < R['last90']['brier_raw'])
    ctx_now = code.reindex(df.index).iloc[-1]
    return dict(ok=True, day=str(df.index[-1].date()), p_raw=round(float(df.p.iloc[-1]) * 100, 1), p_c2=round(float(pc[-1]) * 100, 1), base=round(float(df.b.iloc[-1]) * 100, 1),
                factor_now=round(float(lu[-1]), 3), context_now=None if ctx_now != ctx_now else f'{VOL[int(ctx_now) // 2]}, {"מגמה למעלה" if int(ctx_now) % 2 else "מגמה למטה"}',
                factors={f'{VOL[k // 2]}, {"מגמה למעלה" if k % 2 else "מגמה למטה"}': round(v, 3) for k, v in sorted(lam.items())}, factor_all=round(lam_g, 3), record=R,
                research_passed=bool(research_passed), active=bool(research_passed and live_ok),
                status='פעיל: התיקון מוצג כתחזית של יום' if research_passed and live_ok else ('בצל: ב-90 הימים האחרונים התיקון לא היה טוב מהתחזית הגולמית' if research_passed else 'בצל: המבחן לא עבר'))


# ---------- 3. trades
def _ts(v):
    s = pd.Series(v)
    if pd.api.types.is_numeric_dtype(s):
        x = s.astype(float); unit = 'ms' if x.dropna().gt(1e12).any() else 's'; return pd.to_datetime(x, unit=unit, utc=True)
    return pd.to_datetime(s, utc=True, errors='coerce')


def round_trips(led, fee, short_tracks=('SHORT',)):
    """led: rows with time, track, side (BUY/SELL), price, btc. FIFO per track. Long tracks: a buy opens, a sell closes; short tracks the
    other way. Returns one row per closed part: entry and exit time and price, quantity, net return after fees on both sides."""
    if led is None or not len(led): return pd.DataFrame()
    d = led.copy(); d['time'] = _ts(d['time']); d = d.dropna(subset=['time']).sort_values('time', kind='mergesort'); out = []
    for tr, x in d.groupby('track', sort=False):
        short = str(tr).upper() in short_tracks; q = []
        for r in x.itertuples():
            side = str(r.side).upper(); qty = float(r.btc); px = float(r.price)
            if not (qty > 0 and px > 0): continue
            opening = (side == 'SELL') if short else (side == 'BUY')
            if opening: q.append([r.time, px, qty]); continue
            left = qty
            while left > 1e-12 and q:
                t0, p0, q0 = q[0]; k = min(left, q0)
                g = (p0 / px - 1) if short else (px / p0 - 1)
                out.append(dict(track=str(tr), short=short, t0=t0, p0=p0, t1=r.time, p1=px, qty=k, gross=g, net=g - 2 * fee, usd=k * p0))
                q[0][2] -= k; left -= k
                if q[0][2] <= 1e-12: q.pop(0)
    return pd.DataFrame(out)


def trade_errors(led, bars, fee, label):
    """Closed lots with their excursions and the cause of each loss. bars: 5-minute bars (index = bar end, UTC)."""
    rt = round_trips(led, fee)
    if not len(rt): return dict(label=label, n=0, verdict='אין עדיין מנות שנסגרו')
    bt = bars.index.tz_convert('UTC') if bars.index.tz is not None else bars.index.tz_localize('UTC'); tv = pd.DatetimeIndex(bt).as_unit('ns').asi8; hi = bars.high.values; lo = bars.low.values; rows = []
    for r in rt.itertuples():
        a, b = np.searchsorted(tv, pd.Timestamp(r.t0).as_unit('ns').value, 'right'), np.searchsorted(tv, pd.Timestamp(r.t1).as_unit('ns').value, 'right')
        c_ = np.searchsorted(tv, (pd.Timestamp(r.t1) + pd.Timedelta(days=7)).as_unit('ns').value, 'right')
        if b > a: mx, mn = float(hi[a:b].max()), float(lo[a:b].min())
        else: mx = mn = r.p0
        after_hi = float(hi[b:c_].max()) if c_ > b else r.p1; after_lo = float(lo[b:c_].min()) if c_ > b else r.p1
        if r.short: mfe, mae, run = r.p0 / mn - 1, r.p0 / mx - 1, r.p1 / after_lo - 1
        else: mfe, mae, run = mx / r.p0 - 1, mn / r.p0 - 1, after_hi / r.p1 - 1
        tags = []
        if r.net <= 0:
            tags.append('cost' if r.gross > 0 else ('gave_back' if mfe >= 2 * fee + .005 else 'direction'))
        elif run >= max(2 * r.gross, .03) and c_ > b: tags.append('early_exit')
        if mae <= -.03: tags.append('early_entry')
        rows.append(dict(track=r.track, t0=str(r.t0)[:16], p0=round(r.p0, 1), t1=str(r.t1)[:16], p1=round(r.p1, 1), usd=round(r.usd, 2), net_pct=round(r.net * 100, 2), net_usd=round(r.net * r.usd, 2),
                         mfe_pct=round(mfe * 100, 2), mae_pct=round(mae * 100, 2), after_pct=round(run * 100, 2), days=round((pd.Timestamp(r.t1) - pd.Timestamp(r.t0)).total_seconds() / 86400, 1), tags=tags))
    R = pd.DataFrame(rows); by = []
    for code in ('direction', 'cost', 'gave_back', 'early_entry', 'early_exit'):
        s = R.tags.apply(lambda t: code in t)
        if s.any(): by.append(dict(cause(code), n=int(s.sum()), share_pct=round(float(s.mean()) * 100, 1), usd=round(float(R.net_usd[s].sum()), 2), mean_net_pct=round(float(R.net_pct[s].mean()), 2)))
    lose = R[R.net_pct <= 0]
    return dict(label=label, n=int(len(R)), wins=int((R.net_pct > 0).sum()), losses=int(len(lose)), net_usd=round(float(R.net_usd.sum()), 2), mean_net_pct=round(float(R.net_pct.mean()), 3),
                by_cause=sorted(by, key=lambda x: x['usd']), worst=R.sort_values('net_usd').head(10).to_dict('records'), last=R.tail(10).iloc[::-1].to_dict('records'),
                verdict=f'{len(lose)} מתוך {len(R)} מנות הפסידו' if len(R) else '')


def journal_rows(jr):
    """A real account's journal (t, kind, sleeve, side, qty, price, usd, fee) into ledger rows for round_trips, and the fee paid."""
    if jr is None or not len(jr): return None, None
    d = jr.copy(); d = d[d['side'].astype(str).str.upper().isin(['BUY', 'SELL'])] if 'side' in d else d.iloc[0:0]
    if not len(d): return None, None
    led = pd.DataFrame(dict(time=d['t'].values, track=d['sleeve'].fillna('core').astype(str).values if 'sleeve' in d else 'core', side=d['side'].astype(str).str.upper().values,
                            price=pd.to_numeric(d['price'], errors='coerce').values, btc=pd.to_numeric(d['qty'], errors='coerce').values))
    usd = pd.to_numeric(d.get('usd'), errors='coerce'); fe = pd.to_numeric(d.get('fee'), errors='coerce')
    paid = float(fe.sum() / usd.sum()) if usd is not None and fe is not None and usd.sum() > 0 and fe.notna().any() else None
    # 9.9.4: every fill with fee 0 means the exchange did not report a fee (seen on CEX.IO limit fills, while the account's rate read 0.25%),
    # not that none was paid: 9.9.3 headlined 'paid 0.000% vs 0.250%'. Reported as unknown, with the number of fills
    if paid == 0. and len(d):
        return led, dict(unreported=int(len(d)))
    return led, paid


# ---------- 4. execution and the research's assumptions
def order_check(rec_dir, days=7, min_range=.0005):
    """From the second-by-second trade bars of the recordings: inside each minute (and each 5 minutes), did the low come before the high?
    The research assumes: low first when the bar closed up, high first otherwise. Counts bars whose range is at least min_range."""
    fs = sorted(glob.glob(os.path.join(rec_dir or '', 'bitstamp', '*_trades1s.csv.gz')))[-days:]
    if not fs: return dict(n_days=0, verdict='אין עדיין הקלטות של שניות')
    parts = []
    for f in fs:
        try: parts.append(pd.read_csv(f, usecols=['t', 'o', 'h', 'l', 'c']))
        except Exception: continue
    if not parts: return dict(n_days=0, verdict='קובצי ההקלטה לא נקראו')
    s = pd.concat(parts).dropna().sort_values('t'); s = s[~s.t.duplicated(keep='last')]; out = dict(n_days=len(fs))
    for name, sec in (('1m', 60), ('5m', 300)):
        k = (s.t // sec).values; g = pd.DataFrame(dict(k=k, t=s.t.values, o=s.o.values, h=s.h.values, l=s.l.values, c=s.c.values))
        agg = g.groupby('k').agg(o=('o', 'first'), c=('c', 'last'), h=('h', 'max'), l=('l', 'min'), n=('t', 'size'))
        ih = g.loc[g.groupby('k').h.idxmax(), ['k', 't']].set_index('k').t; il = g.loc[g.groupby('k').l.idxmin(), ['k', 't']].set_index('k').t
        agg['th'] = ih; agg['tl'] = il; a = agg[(agg.h / agg.l - 1 >= min_range) & (agg.th != agg.tl)]
        if not len(a): out[name] = dict(n=0); continue
        real_low_first = a.tl < a.th; assumed_low_first = a.c >= a.o; right = float((real_low_first == assumed_low_first).mean()) * 100
        out[name] = dict(n=int(len(a)), right_pct=round(right, 1), up_bars_low_first_pct=round(float(real_low_first[a.c >= a.o].mean()) * 100, 1) if (a.c >= a.o).any() else None,
                         down_bars_high_first_pct=round(float((~real_low_first)[a.c < a.o].mean()) * 100, 1) if (a.c < a.o).any() else None)
    r1 = (out.get('1m') or {}).get('right_pct'); out['causes'] = [dict(cause('order_assumption'), size=f'ההנחה נכונה ב-{r1:.1f}% מהדקות')] if r1 is not None and r1 < 75 else []
    out['verdict'] = 'אוסף (פחות מ-7 ימים)' if len(fs) < 7 else (('ההנחה נכונה ברוב הדקות' if r1 is not None and r1 >= 75 else 'ההנחה לא מספיק נכונה: מחקר של דקות ושניות לא אמין') if r1 is not None else 'אין מספיק דקות')
    return out


def execution_errors(fee_assumed, paid=None, fill=None, order=None):
    unrep = paid.get('unreported') if isinstance(paid, dict) else None
    if unrep is not None: paid = None
    out = dict(fee_assumed_pct=round(fee_assumed * 100, 3), fee_paid_pct=None if paid is None else round(paid * 100, 3), fee_unreported_fills=unrep, causes=[])
    if unrep: out['causes'].append(dict(cause('fee_unknown'), size=f'{unrep} מילויים בלי עמלה מהבורסה; ההנחה {fee_assumed * 100:.3f}%'))
    if paid is not None and abs(paid - fee_assumed) > .0002: out['causes'].append(dict(cause('fee_gap'), size=f'שולם {paid * 100:.3f}% מול {fee_assumed * 100:.3f}%'))
    f = fill or {}; out['fill'] = {k: f.get(k) for k in ('filled', 'agree_pct', 'bar_only', 'tick_only', 'expired', 'need', 'verdict', 'spread_bp', 'assumed_bp', 'cost', 'samples') if k in f} if f else None
    try:
        if (f.get('filled') or 0) >= 30 and f.get('agree_pct') is not None and f['agree_pct'] < 80:
            out['causes'].append(dict(cause('fill_assumption'), size=f'{f["agree_pct"]}% מ-{f["filled"]} מילויים על נרות אושרו בעסקאות'))
        c1 = (f.get('cost') or {}).get('1000'); ab = f.get('assumed_bp')
        if c1 is not None and ab is not None and c1 > ab * 1.5 and (f.get('samples') or 0) >= 30:
            out['causes'].append(dict(cause('fill_assumption'), size=f'פקודת שוק של 1,000$ עולה {c1} bp מול {ab} bp בהנחה'))
    except Exception: pass
    out['order'] = order; out['causes'] += (order or {}).get('causes') or []
    return out


# ---------- 5. research
def research_errors(tests):
    by = {}; rows = []
    for t in tests or []:
        if t.get('passed') is not False: continue
        c = t.get('cause') or 'r_no_edge'; by.setdefault(c, []).append(t['id'])
        rows.append(dict(id=t['id'], name=t.get('name'), cause=cause(c), why=t.get('why') or t.get('result')))
    return dict(failed=len(rows), by_cause=sorted([dict(cause(c), n=len(v), ids=v) for c, v in by.items()], key=lambda x: -x['n']), rows=rows)


# ---------- ideas: errors become research questions that wait in a queue
# 9.9.3 (audit v2 N8): the research factory's template for each kind of idea, so the idea reaches the factory as data (template and
# parameters on its grid) instead of by words in its title. None = a question the factory's daily rules cannot answer (it stays here).
IDEA_TEMPLATES = dict(
    vol_state=dict(template='volcap', params=dict(target=.6, n=100), evidence=.4),     # errors concentrated in high volatility: size by volatility
    dir_7=dict(template='weekly', params=dict(band=.059), evidence=.4),                # the 7-day direction does not separate: the weekly momentum rule
    dir_30=dict(template='trend', params=dict(n=100), evidence=.3),                    # the 30-day direction: the 100-day trend rule as the base rate
    cost=dict(template='breakout', params=dict(n=100, m=40), evidence=.4))             # cost eats the lots: a slower rule with a wider channel


def ideas(view, prev=None):
    prev = {x['id']: x for x in (prev or [])}; out = []; today = time.strftime('%Y-%m-%d')
    def add(title, why, gate, kind=None):
        i = hashlib.sha1(title.encode('utf-8')).hexdigest()[:10]; o = prev.get(i) or dict(id=i, first_seen=today, status='ממתין')
        o.update(title=title, why=why, gate=gate, last_seen=today)
        T = IDEA_TEMPLATES.get(kind) if kind else None
        if T: o.update(template=T['template'], params=dict(T['params']), evidence=T['evidence'], kind=kind)
        out.append(o)
    for x in (view.get('where') if isinstance(view.get('where'), list) else []):      # 9.9.8: a failed section is a dict, not a list
        if x.get('significant'): add(f'{x["what"]}: פחות אמון ב{x["state"]}', f'הטעות שם גדולה ב-{x["worse_pct"]}% (t {x["t"]}, n {x["n"]})',
                                     'מבחן שנכתב מראש: כיווץ או הרחבה רק במצב הזה, Brier או פער כיול טובים יותר בשתי התקופות',
                                     'vol_state' if 'תנודתיות גבוהה' in str(x.get('state') or '') else None)
    for x in ((view.get('forecasts') or {}).get('dir') or []):
        for c in x.get('causes') or []:
            if c['code'] in ('no_resolution', 'overconfident'): add(f'כיוון ל-{x["h"]} ימים: {c["title"]}', c.get('size') or '', 'מבחן שנכתב מראש: כיווץ לשיעור הבסיס בשתי התקופות',
                                                                     {7: 'dir_7', 30: 'dir_30'}.get(int(x.get('h') or 0)))
    for k, t in (view.get('trades') or {}).items():
        for c in t.get('by_cause') or []:
            if c['code'] == 'cost' and c['share_pct'] >= 30: add(f'{t["label"]}: העלות אוכלת {c["share_pct"]}% מהמנות', f'{c["n"]} מנות, {c["usd"]}$', 'מבחן שנכתב מראש: מרחק גדול יותר בין כניסה ליציאה', 'cost')
    o = ((view.get('execution') or {}).get('order') or {})
    if (o.get('1m') or {}).get('right_pct') is not None and o['1m']['right_pct'] < 75: add('להריץ מחדש את מחקרי הדקה עם הסדר האמיתי', f'ההנחה נכונה ב-{o["1m"]["right_pct"]}% מהדקות', 'R33 ו-R38 על ההקלטות')
    return out


def headline(v):
    """The few things a person should read first, in plain words."""
    h = []
    for x in ((v.get('forecasts') or {}).get('dir') or []):
        for c in x.get('causes') or []: h.append(f'כיוון ל-{x["h"]} ימים: {c["title"]} ({c.get("size")})')
    for x in ((v.get('forecasts') or {}).get('range') or []):
        for c in x.get('causes') or []: h.append(f'רמות {x["rule"]} ({x["set"]}): {c["title"]} ({c.get("size")})')
    for x in ((v.get('forecasts') or {}).get('mc') or []):
        for c in x.get('causes') or []: h.append(f'טווח החשבון ל-{x["h"]} ימים: {c["title"]} ({c.get("size")})')
    for c in ((v.get('fmap') or {}).get('causes') or []): h.append(f'מפת העתיד ל-7 ימים: {c["title"]} ({c.get("size")})')
    for x in (v.get('where') if isinstance(v.get('where'), list) else [])[:5]:
        if x.get('significant'): h.append(f'{x["what"]}: הטעות גדולה ב-{x["worse_pct"]}% ב{x["state"]}')
    for k, t in (v.get('trades') or {}).items():
        if t.get('by_cause'): c = t['by_cause'][0]; h.append(f'{t["label"]}: הסיבה הגדולה להפסד היא "{c["title"]}" ({c["n"]} מנות, {c["usd"]}$)')
    for c in ((v.get('execution') or {}).get('causes') or []): h.append(f'ביצוע: {c["title"]} ({c.get("size")})')
    s = v.get('shrink') or {}
    if s.get('ok'): h.append(f'תחזית יום: {s["p_raw"]}% גולמי, {s["p_c2"]}% אחרי התיקון מהטעויות. {s["status"]}')
    return h or ['לא נמצאה טעות שיטתית עם מספיק נתונים. כל תחזית שנבדקת נכנסת לכאן.']


# ---------- assemble
def build(home, pred=None, close=None, bars=None, ledgers=None, journals=None, fill=None, fmap=None, tests=None, rec_dir=None, shrink=None, fee=.0025, events=(), fee_verified=None):
    t0 = time.time(); v = dict(made=time.strftime('%Y-%m-%d %H:%M'), version='9.3')
    for k, fn in (('forecasts', lambda: forecast_errors(pred)), ('fmap', lambda: fmap_errors(fmap)), ('where', lambda: where_all(pred, close, events)), ('research', lambda: research_errors(tests))):
        try: v[k] = fn()
        except Exception as e: v[k] = dict(error=f'{type(e).__name__}: {e}'[:200])
    v['trades'] = {}; paid = None
    for name, led in (ledgers or {}).items():
        try: v['trades'][name] = trade_errors(led, bars, fee, f'נייר {name}') if led is not None and bars is not None else dict(label=f'נייר {name}', n=0, verdict='אין יומן')
        except Exception as e: v['trades'][name] = dict(label=f'נייר {name}', n=0, error=f'{type(e).__name__}: {e}'[:200])
    for name, jr in (journals or {}).items():
        try:
            led, paid_ = journal_rows(jr); paid = paid_ if paid_ is not None else paid
            v['trades'][f'real_{name}'] = trade_errors(led, bars, paid_ if isinstance(paid_, float) and paid_ else fee, f'אמיתי {name}') if led is not None and bars is not None else dict(label=f'אמיתי {name}', n=0, verdict='אין עדיין עסקאות')
        except Exception as e: v['trades'][f'real_{name}'] = dict(label=f'אמיתי {name}', n=0, error=f'{type(e).__name__}: {e}'[:200])
    # V0.02: a fee of 0 that the account's balance confirmed (livebot.fee_measured) is a fee paid of 0%, not an unreported one
    if isinstance(paid, dict) and fee_verified and fee_verified.get('maker_measured'): paid = float(fee_verified.get('maker') or 0.)
    try: v['execution'] = execution_errors(fee, paid, fill, order_check(rec_dir) if rec_dir else None)
    except Exception as e: v['execution'] = dict(error=f'{type(e).__name__}: {e}'[:200])
    v['shrink'] = shrink or dict(ok=False, why='עוד לא חושב היום')
    prev = None
    try: prev = (json.load(open(f'{home}/state/errors.json', encoding='utf-8')) or {}).get('ideas')
    except Exception: pass
    v['ideas'] = ideas(v, prev); v['headline'] = headline(v); v['causes'] = {k: dict(zip(('title', 'why', 'todo'), t)) for k, t in CAUSES.items()}; v['sec'] = round(time.time() - t0, 2)
    try:
        os.makedirs(f'{home}/state', exist_ok=True); tmp = f'{home}/state/errors.json.tmp'; json.dump(v, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(tmp, f'{home}/state/errors.json')
    except Exception: pass
    return v


def view(home):
    try: return json.load(open(f'{home}/state/errors.json', encoding='utf-8'))
    except Exception: return dict(made=None, headline=['מנוע הטעויות עוד לא רץ. הוא רץ פעם ביום, אחרי שהתחזיות נבדקות.'], forecasts={}, where=[], trades={}, ideas=[], causes={k: dict(zip(('title', 'why', 'todo'), t)) for k, t in CAUSES.items()})


def digest(v):
    """A short version for the AI brain."""
    v = v or {}; s = v.get('shrink') or {}
    return dict(made=v.get('made'), headline=(v.get('headline') or [])[:8], where=[{k: x.get(k) for k in ('what', 'state', 'worse_pct', 't', 'n')} for x in (v.get('where') or []) if x.get('significant')][:6],
                trades={k: dict(n=t.get('n'), losses=t.get('losses'), by_cause=[(c['title'], c['n'], c['usd']) for c in (t.get('by_cause') or [])][:4]) for k, t in (v.get('trades') or {}).items()},
                research_causes=[(c['title'], c['n']) for c in ((v.get('research') or {}).get('by_cause') or [])],
                day_forecast=dict(raw=s.get('p_raw'), corrected=s.get('p_c2'), active=s.get('active'), status=s.get('status')) if s.get('ok') else None,
                ideas=[x['title'] for x in (v.get('ideas') or [])][:6])
