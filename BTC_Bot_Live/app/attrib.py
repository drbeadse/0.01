"""V0.05: where the real account's money went against V7, day by day. The profit area asks whether the real account beats V7; this says
why it does or does not, in points, so a decision that costs money has a number on it.

For a day d (from the day before, p) with the account's value index (flows taken out: engine.real_index), V7's and V7-without-interest's
values (the loop's ledger) and the account's holdings at p's close (snapshot below):
  gap        = r_real - r_v7                                  (what the profit area measures, before the fair benchmark)
  interest   = r_v7 - r_v7n                                   V7's interest on idle cash, which a CEX.IO account does not earn
  exposure   = (x_real(p) - x_v7(p)) * r_btc                  holding a different share of bitcoin than V7 (the harvest's lots and cash,
                                                              a core that cannot follow because of the exchange minimum, a halt)
  costs      = the day's fees / the value at p                what the account paid (V7's own fees are inside r_v7)
  rest       = gap + interest - exposure + costs              timing inside the day, fills at other prices than V7's close, V7's own fees
so gap = -interest - short + exposure - costs + rest, exactly (V0.06: short = what V7's short added, from the spot benchmark v7ns). Shown in points of the account; nothing here places, sizes or cancels an order."""
import json, os, time
import numpy as np, pandas as pd

KEYS = ('gap', 'interest', 'short', 'exposure', 'costs', 'rest')
HE = dict(gap='החשבון מול V7', interest='הריבית ש-V7 מקבל על המזומן (החשבון לא)', short='השורט של V7 (חשבון ספוט לא יכול להחזיק אותו)', exposure='חשיפה שונה מ-V7 לביטקוין',
          costs='עמלות ששולמו', rest='השאר: עיתוי בתוך היום, מחירי מילוי, העמלות של V7')


def snapshot(path, day, equity, btc, price, hv_btc=0., hv_cash=0., v7_exposure=None, fees_usd=0., core_too_small=None, v7ns_exposure=None):
    """the account at the day's close, one row a day (written again the same day replaces it)"""
    if not equity or not price: return None
    row = dict(day=str(day)[:10], equity=round(float(equity), 6), btc=float(btc or 0.), price=float(price), hv_btc=float(hv_btc or 0.),
               hv_cash=round(float(hv_cash or 0.), 6), x_real=float(btc or 0.) * float(price) / float(equity),
               x_hv=float(hv_btc or 0.) * float(price) / float(equity), hv_share=(float(hv_btc or 0.) * float(price) + float(hv_cash or 0.)) / float(equity),
               x_v7=None if v7_exposure is None else float(v7_exposure), x_v7ns=None if v7ns_exposure is None else float(v7ns_exposure), fees_usd=float(fees_usd or 0.), core_too_small=core_too_small, t=round(time.time()))
    rows = [r for r in read(path) if r.get('day') != row['day']] + [row]; rows.sort(key=lambda r: r['day'])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        for r in rows[-1500:]: f.write(json.dumps(r) + '\n')
    os.replace(path + '.tmp', path); return row


def read(path):
    if not os.path.exists(path): return []
    out = []
    for L in open(path, encoding='utf-8'):
        try: out.append(json.loads(L))
        except Exception: pass
    return out


def _day_series(s):
    if s is None or not len(s): return pd.Series(dtype=float)
    s = pd.Series(s).astype(float); s.index = pd.to_datetime(s.index).strftime('%Y-%m-%d'); return s[~s.index.duplicated(keep='last')]


def build(snaps, real, v7, v7n, windows=(7, 30, None), v7ns=None):
    """snaps: snapshot rows; real, v7, v7n: daily values (index = day). Returns per-day rows and the sums over each window, in points.
    V0.06: v7ns (V7 with no interest and no short, the spot benchmark), when given: short = r_v7n - r_v7ns (what V7's short added, which a
    spot account cannot hold), and exposure is measured against the spot benchmark's share of bitcoin (x_v7ns). Without it, as in V0.05."""
    S = {r['day']: r for r in snaps or []}; R = _day_series(real); A = _day_series(v7); N = _day_series(v7n); NS = _day_series(v7ns)
    days = [d for d in R.index if d in A.index and d in N.index]; rows = []
    for p, d in zip(days[:-1], days[1:]):
        sp, sd = S.get(p), S.get(d)
        if not sp or not sd or sp.get('x_v7') is None: continue
        r_real = R[d] / R[p] - 1; r_v7 = A[d] / A[p] - 1; r_v7n = N[d] / N[p] - 1; r_btc = sd['price'] / sp['price'] - 1
        spot = len(NS) and p in NS.index and d in NS.index and sp.get('x_v7ns') is not None
        short = (r_v7n - (NS[d] / NS[p] - 1)) if spot else 0.
        gap = r_real - r_v7; interest = r_v7 - r_v7n; exposure = (sp['x_real'] - (sp['x_v7ns'] if spot else sp['x_v7'])) * r_btc
        costs = float(sd.get('fees_usd') or 0.) / float(sp['equity']); rest = gap + interest + short - exposure + costs
        rows.append(dict(day=d, gap=gap * 100, interest=interest * 100, short=short * 100, exposure=exposure * 100, costs=costs * 100, rest=rest * 100,
                         x_real=round(sp['x_real'] * 100, 1), x_v7=round(sp['x_v7'] * 100, 1), hv_share=round(sp.get('hv_share', 0.) * 100, 1),
                         r_btc=round(r_btc * 100, 3), core_too_small=sp.get('core_too_small')))
    out = dict(ok=bool(rows), days=len(rows), rows=[{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows[-60:]], windows={}, he=HE)
    for w in windows:
        part = rows[-w:] if w else rows
        if not part: continue
        tot = {k: round(sum(r[k] for r in part), 3) for k in KEYS}
        # the largest component that pulled the account behind V7 (interest and costs pull back when positive, exposure and rest when negative)
        pulls = dict(interest=-tot['interest'], short=-tot['short'], exposure=tot['exposure'], costs=-tot['costs'], rest=tot['rest'])
        worst = min(pulls, key=pulls.get)
        out['windows'][str(w or 'all')] = dict(days=len(part), **tot, worst=worst, worst_he=HE[worst], worst_pts=round(pulls[worst], 3),
                                               hv_share_avg=round(float(np.mean([r['hv_share'] for r in part])), 1),
                                               core_too_small_days=sum(1 for r in part if r.get('core_too_small')))
    out['note'] = ('פירוק ההפרש בין החשבון האמיתי ל-V7 בנקודות: ריבית, חשיפה שונה, עמלות, ושאר. הסכום שווה להפרש בדיוק. '
                   'להצגה ולהחלטות שלך ושל הסמכות; לא משנה שום פקודה.')
    return out


def named(view):
    """the view with the unit in every name (gap_pts, x_real_pct): for a reader outside this computer, where a number under a bare name such as 'gap' or 'costs'
    is taken for dollars and masked (privacy.py). Every one of them is a ratio of two amounts"""
    N = dict({k: k + '_pts' for k in KEYS}, x_real='x_real_pct', x_v7='x_v7_pct', hv_share='hv_share_pct', r_btc='r_btc_pct', hv_share_avg='hv_share_avg_pct'); go = lambda r: {N.get(k, k): v for k, v in r.items()}
    v = dict(view or {}); v.pop('he', None)
    return dict(v, **({'rows': [go(r) for r in v['rows']]} if v.get('rows') else {}), **({'windows': {w: go(x) for w, x in v['windows'].items()}} if v.get('windows') else {}))


def text(view, w='7'):
    """one line for the weekly report"""
    x = (view or {}).get('windows', {}).get(w)
    if not x: return None
    return (f"מול V7 ב-{x['days']} ימים: {x['gap']:+.2f} נקודות. ריבית של V7 {-x['interest']:+.2f}, שורט של V7 {-x.get('short', 0.):+.2f}, חשיפה שונה {x['exposure']:+.2f}, "
            f"עמלות {-x['costs']:+.2f}, שאר {x['rest']:+.2f}. הכי יקר: {x['worst_he']} ({x['worst_pts']:+.2f}).")
