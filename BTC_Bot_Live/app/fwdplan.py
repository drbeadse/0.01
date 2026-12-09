"""8.2: the plan forward. For the account as it is now: the price levels of the coming day with their measured touch probabilities, every
resting order of the harvest ladder (the next buys below and the sells of open lots above, with sizes and the chance they are reached today),
and what the account would be worth after moves of -20% .. +20% (the ladder buying and selling on the way, the core unchanged until its
next daily decision). Plus the protection options that were tested, with their measured price. Facts and calculations only: nothing here
sends an order."""
import math
import numpy as np, pandas as pd
import harvest as HV

PROBS = (.8, .7, .5, .3, .2, .1)
MOVES = (-20, -10, -5, -3, -1, 0, 1, 3, 5, 10, 20)
# measured on history (research_8.1 and research_8.2), V7 core in spot, from 2022 (final value from 1000 and max drawdown)
PROTECTION = [
    dict(name='החשבון כמו היום (ליבת V7 בספוט)', final=3197.9, dd=-30.6, verdict='המדד', note='מה שהחשבון האמיתי מריץ'),
    dict(name='חיתוך חשיפה לחצי בירידה של 20% מהשיא (R7)', final=3073.8, dd=-25.9, verdict='לא עבר', note='חוסך 4.7 נקודות ירידה, עולה 4% מהרווח; ב-2016-2021 עלה 34%'),
    dict(name='יציאה מלאה בירידה של 20% מהשיא (R7)', final=2949.5, dd=-25.2, verdict='לא עבר', note='חוסך 5.4 נקודות, עולה 8%; ב-2016-2021 עלה 61%'),
    dict(name='חיתוך לחצי בירידה של 10% (R7)', final=2777.0, dd=-27.7, verdict='לא עבר', note='עולה 13% ומקטין ירידה ב-2.9 נקודות'),
    dict(name='ליבה שמרנית, יעד תנודתיות 40% (V8)', final=2619., dd=-26.9, verdict='לא עבר כתחליף (R1)', note='אפשר לבחור אותה בדף החשבון'),
    dict(name='שורט במרג\'ין בחלון של V7, גודל מלא (R6)', final=3500.6, dd=-34.6, verdict='לא עבר (ירידה גרועה ב-4 נקודות)', note='מוסיף 9.5% מ-2022'),
    dict(name='שורט במרג\'ין בחצי גודל (R6b, 9.2)', final=3370.8, dd=-32.6, verdict='עבר', note='היחיד שעבר: ‎+5.4% מ-2022 ו-‎+6.1% ב-2016-2021, ירידה גרועה ב-2 נקודות. כסף אמיתי רק אחרי גילוי הפעולות והמשפט של המרג\'ין'),
    dict(name='איזון מחדש בפסים של 2.5% עד 10% (R22, 9.2)', final=3280.7, dd=-30.4, verdict='לא עבר', note='לא הוסיף מ-2022 (ב-2016-2021 הוסיף 16%)'),
    dict(name='מכירה כשהמחיר יורד מתחת לרמת 20% (R2)', final=None, dd=None, verdict='לא עבר', note='כל 4 הגרסאות הפסידו'),
    dict(name='מימוש חלקי בקצה העליון של הטווח (R9)', final=2485.3, dd=-31.9, verdict='לא עבר', note='הגרסה הכי טובה עלתה 5.4% בשנה'),
]


def calibrate(d, start='2016-01-01', end='2022-01-01', dow=None):
    """k for each probability: the day's low (and high) in units of the trailing 30-day volatility, from history before the judged years.
    dow (9.2, test R25): only days of these weekdays (0 = Monday), for multipliers by the type of day."""
    sig = np.log(d.close).diff().rolling(30, min_periods=20).std().shift(1)
    zl = (np.log(d.low / d.open) / sig); zh = (np.log(d.high / d.open) / sig)
    m = (d.index >= pd.Timestamp(start, tz=d.index.tz)) & (d.index < pd.Timestamp(end, tz=d.index.tz))
    if dow is not None: m = m & np.isin(d.index.dayofweek, list(dow))
    zl = zl[m].dropna(); zh = zh[m].dropna()
    if len(zl) < 200: zl = (np.log(d.low / d.open) / sig).dropna(); zh = (np.log(d.high / d.open) / sig).dropna()
    return dict(lo={p: float(-np.quantile(zl, p)) for p in PROBS}, hi={p: float(np.quantile(zh, 1 - p)) for p in PROBS},
                zl=np.sort(-zl.values), zh=np.sort(zh.values), sigma=float(sig.iloc[-1]) if len(sig) else None)


GROUPS = (('weekend', (5, 6)), ('weekday', (0, 1, 2, 3, 4)))
def group_of(ts): return 'weekend' if pd.Timestamp(ts).dayofweek >= 5 else 'weekday'


def rolling_k(d, window=730):
    """9.2 (test R25b): for every day and every chance, the multiplier from the `window` days before that day that are of the same type
    (Saturday-Sunday, or Monday-Friday). Returns two arrays (days x chances): low side and high side; NaN where there is too little history."""
    sig = np.log(d.close).diff().rolling(30, min_periods=20).std().shift(1); zl = (np.log(d.low / d.open) / sig).values; zh = (np.log(d.high / d.open) / sig).values
    we = d.index.dayofweek.values >= 5; n = len(d); lo = np.full((n, len(PROBS)), np.nan); hi = np.full((n, len(PROBS)), np.nan)
    for i in range(n):
        j0 = max(0, i - window); m = (we[j0:i] == we[i]) & np.isfinite(zl[j0:i]) & np.isfinite(zh[j0:i])
        if m.sum() < 100: continue
        lo[i] = [-np.quantile(zl[j0:i][m], p) for p in PROBS]; hi[i] = [np.quantile(zh[j0:i][m], 1 - p) for p in PROBS]
    return lo, hi


def calibrate_day(d, day, window=730):
    """The calibration for `day` (the day being planned, after the last completed bar of d): the previous `window` days of its own type."""
    sig = np.log(d.close).diff().rolling(30, min_periods=20).std().shift(1); zl = (np.log(d.low / d.open) / sig); zh = (np.log(d.high / d.open) / sig)
    g = group_of(day); we = d.index.dayofweek >= 5; m = (we == (g == 'weekend')) & (d.index >= d.index[-1] - pd.Timedelta(days=window - 1)) & np.isfinite(zl.values) & np.isfinite(zh.values)
    if m.sum() < 100: return None
    zl = zl[m]; zh = zh[m]
    return dict(lo={p: float(-np.quantile(zl, p)) for p in PROBS}, hi={p: float(np.quantile(zh, 1 - p)) for p in PROBS}, zl=np.sort(-zl.values), zh=np.sort(zh.values),
                sigma=float(sig.iloc[-1]) if len(sig) else None, group=g, days=int(m.sum()), window=window)


def touch_prob(cal, dist_sigma, up):
    """Probability that today's range reaches a level dist_sigma volatility units away (from the calibration sample)."""
    z = cal['zh'] if up else cal['zl']
    if not len(z): return None
    return float(1 - np.searchsorted(z, dist_sigma) / len(z))


def levels(cal, open_px, sigma):
    out = []
    for p in PROBS:
        out.append(dict(prob=p, down=round(open_px * math.exp(-cal['lo'][p] * sigma), 1), up=round(open_px * math.exp(cal['hi'][p] * sigma), 1)))
    return out


def ladder_orders(state, vol, params, px, open_px, sigma, cal, min_usd=12.5, depth=8):
    """The harvest ladder's resting orders: the next `depth` buys below (each one as it would be after the ones before fill) and the sells."""
    if not state: return dict(buys=[], sells=[])
    L = HV.Ladder(state=state); sells = []
    for lot in L.lots:
        d_ = math.log(lot['tp'] / open_px) / sigma if sigma else None
        sells.append(dict(lot=lot['id'], price=round(lot['tp'], 1), btc=round(lot['q'], 8), usd=round(lot['q'] * lot['tp'], 2), entry=round(lot['ent'], 1),
                          gain_pct=round((lot['tp'] * (1 - L.fee) / (lot['ent'] * (1 + L.fee)) - 1) * 100, 2), dist_pct=round((lot['tp'] / px - 1) * 100, 2),
                          p_today=None if d_ is None else round(touch_prob(cal, d_, True) * 100, 1)))
    buys = []; L.mark(px); N = L.n_allowed(px, min_usd)
    for i in range(depth):
        lv = L.level(vol, params['k'], params['widen'])
        if lv is None or len(L.lots) >= N or L.cash < 10: break
        amt = L.buy_size(lv, N)
        if amt < 10: break
        d_ = math.log(open_px / lv) / sigma if sigma else None
        lot = L.open_lot('plan', lv, amt, vol, params['m'])
        buys.append(dict(n=i + 1, price=round(lv, 1), usd=round(amt, 2), target=round(lot['tp'], 1), dist_pct=round((lv / px - 1) * 100, 2),
                         p_today=None if d_ is None else round(touch_prob(cal, d_, False) * 100, 1)))
    return dict(buys=buys, sells=sells)


def scenarios(px, usd, btc, hv_state=None, vol=None, params=None, short_btc=0., short_entry=None, moves=MOVES, min_usd=12.5):
    """Value of the account after a straight move to each price. The harvest ladder buys every level it passes on the way down and sells every
    lot whose target it passes on the way up; the core does not change until its next daily decision; a margin short gains as the price falls."""
    out = []; v0 = usd + btc * px + (short_btc * ((short_entry or px) - px))
    for mv in moves:
        p1 = px * (1 + mv / 100.); u, b = float(usd), float(btc); hb = hs = 0
        if hv_state and params and vol:
            L = HV.Ladder(state=hv_state); L.mark(px); N = L.n_allowed(px, min_usd); hv_cash0 = L.cash; hv_btc0 = sum(l['q'] for l in L.lots)
            if mv < 0:
                for _ in range(40):
                    lv = L.level(vol, params['k'], params['widen'])
                    if lv is None or lv < p1 or len(L.lots) >= N or L.cash < 10: break
                    amt = L.buy_size(lv, N)
                    if amt < 10: break
                    L.open_lot('s', lv, amt, vol, params['m']); hb += 1
            elif mv > 0:
                for lot in list(L.lots):
                    if lot['tp'] <= p1: L.close_lot(lot, 's', lot['tp']); hs += 1
            u += L.cash - hv_cash0; b += sum(l['q'] for l in L.lots) - hv_btc0
        sv = short_btc * ((short_entry or px) - p1)
        v1 = u + b * p1 + sv
        out.append(dict(move_pct=mv, price=round(p1, 1), value=round(v1, 2), change=round(v1 - v0, 2), change_pct=round((v1 / v0 - 1) * 100, 2) if v0 else None,
                        hold_pct=mv, harvest_buys=hb, harvest_sells=hs, btc_after=round(b, 8)))
    return dict(start_value=round(v0, 2), rows=out, note='מהלך ישר למחיר. בפועל המחיר זז הלוך וחזור, והקציר יכול לקנות ולמכור כמה פעמים בדרך.')


def plan(d, px, account, hv=None, core=None):
    """Everything for the page. d: daily bars (open, high, low, close; UTC). account: dict(usd, btc). hv: dict(state, vol, params, min_usd).
    core: dict(target, decision_day, mode)."""
    cal = calibrate(d); open_px = float(d.close.iloc[-1]) if len(d) else px; day = (d.index[-1] + pd.Timedelta(days=1)) if len(d) else None; by_day = None
    # 9.2 (R25b passed): the multipliers come from the previous 730 days of the planned day's own type (weekend or weekday), and the volatility
    # includes the last completed day. The single 2016-2021 multiplier was 12 points off on weekends and 5 on weekdays from 2022.
    try:
        cd = calibrate_day(d, day) if day is not None else None
        if cd: cal = cd; by_day = dict(group=cd['group'], days=cd['days'], window=cd['window']); cal['sigma'] = float(np.log(d.close).diff().rolling(30, min_periods=20).std().iloc[-1])
    except Exception: by_day = None
    sigma = cal['sigma']
    lv = levels(cal, open_px, sigma) if sigma else []
    lad = ladder_orders(hv['state'], hv['vol'], hv['params'], px, open_px, sigma, cal, hv.get('min_usd', 12.5)) if hv and hv.get('state') else dict(buys=[], sells=[])
    real_hv = bool(hv and hv.get('real'))                 # a shadow ladder's paper money is not in the account: it is left out of the scenarios
    sc = scenarios(px, account.get('usd', 0.), account.get('btc', 0.), hv.get('state') if real_hv else None, hv.get('vol') if real_hv else None,
                   hv.get('params') if real_hv else None, min_usd=(hv or {}).get('min_usd', 12.5))
    if hv and not real_hv: sc['note'] += ' קציר הטווח בצל, ולכן הוא לא בתרחישים של החשבון.'
    return dict(px=px, open=open_px, sigma_pct=None if sigma is None else round(sigma * 100, 2), levels=lv, ladder=lad, scenarios=sc, core=core, protection=PROTECTION,
                by_day=by_day, day=None if day is None else str(day)[:10],
                notes=[('הסיכויים: באיזו תדירות טווח היום הגיע לרמה ב-730 הימים האחרונים מאותו סוג יום (' + ('שבת וראשון' if by_day['group'] == 'weekend' else 'שני עד שישי') + '), ביחידות של התנודתיות של 30 הימים שלפני. '
                        'נבדק מראש (R25b): מ-2022 הפער בין הסיכוי המוצהר למה שקרה הוא 0.3 נקודות בימי חול ו-2.6 בסופי שבוע, מול 5.2 ו-11.8 עם מכפיל אחד לכל הימים.') if by_day else
                       'הסיכויים: באיזו תדירות טווח היום הגיע לרמה, ב-2016 עד 2021, ביחידות של התנודתיות של 30 הימים שלפני (אין מספיק היסטוריה לחישוב לפי סוג היום).',
                       'הכיוון לא ניתן לניבוי (פגיעה של 50% עד 54%), לכן התוכנית מתכננת לשני הכיוונים במקום לנחש.'])
