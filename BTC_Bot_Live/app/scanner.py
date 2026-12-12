"""9.9: the swing scanner from the second to the year (board rec 1) and the signature library on live data (rec 2).
Every swing on every time frame that was larger than the round-trip cost is listed with what came before it (the same features as R52:
last candle's move, 5-candle move, 5 against 30-candle volatility, place in the 20-candle range, weekday). Seconds come from the CEX.IO
second recordings when they exist. The signature table counts, on this computer's own daily data, how much more often a day in each
feature quintile was in a low zone (R52b: a 10% pivot low on closes, and the 2 days around it) than an ordinary day. R52b found that a
sharp 5-day fall came near bottoms 1.66x or more in every year 2018-2025, but buying then earned no more over 10 days than any day:
a location, not a signal. (R52, before it, marked a "low" on most days and is not used.) Nothing here trades."""
import gzip, glob, json, os
import numpy as np, pandas as pd
import steps as ST

COST_RT = .006; KEEP = 30


def features(c, h, l, k):
    """Features known at the open of candle k (from candles before it)."""
    if k < 31: return None
    r = np.diff(np.log(c[k - 31:k])); hi = h[k - 20:k].max(); lo = l[k - 20:k].min()
    return dict(r1=round(float(c[k - 1] / c[k - 2] - 1) * 100, 3), r5=round(float(c[k - 1] / c[k - 6] - 1) * 100, 3),
                vr=round(float(np.std(r[-5:]) / (np.std(r) or 1e-12)), 3), pos=round(float((c[k - 1] - lo) / (hi - lo)) if hi > lo else .5, 3))


def swings(cd, name, z=None):
    """Legs of the zigzag at the time frame's threshold that were larger than the round trip, newest first."""
    O, H, L, C = (cd[x].values.astype(float) for x in ('open', 'high', 'low', 'close')); w = ST.walk(O, H, L, C, z or ST.MED.get(name, .01)); piv = w['pivots']; out = []
    for a, b in zip(piv[:-1], piv[1:]):
        size = b[1] / a[1] - 1
        if abs(size) < COST_RT: continue
        out.append(dict(tf=name, kind='עלייה' if size > 0 else 'ירידה', start=str(cd.index[a[2]])[:16], end=str(cd.index[b[2]])[:16], size_pct=round(size * 100, 2),
                        candles=int(b[2] - a[2]), before=features(C, H, L, a[2]), net_if_caught_pct=round((abs(size) - COST_RT) * 100, 2)))
    return out[::-1], piv


def seconds(rec_dir, ex='cex', days=1):
    files = sorted(glob.glob(os.path.join(rec_dir or '', ex, '*_trades1s.csv.gz')))[-days:]; parts = []
    for p in files:
        try:
            with gzip.open(p, 'rt') as f: d = pd.read_csv(f)
            d['t'] = pd.to_datetime(d['t'].astype(int), unit='s', utc=True); parts.append(d.set_index('t')[['o', 'h', 'l', 'c']].rename(columns=dict(o='open', h='high', l='low', c='close')))
        except Exception: continue
    return pd.concat(parts).sort_index() if parts else None


def close_lows(c, z=.10):
    """R52b's lows: pivot lows of the zigzag on CLOSES at z (a fall of z from the last high, then a rise of z from the low confirms it)."""
    lows = []; mode = 0; hi_i = lo_i = 0
    for i in range(1, len(c)):
        if mode >= 0:
            if c[i] > c[hi_i]: hi_i = i
            if c[i] <= c[hi_i] * (1 - z): mode = -1; lo_i = i
        if mode == -1:
            if c[i] < c[lo_i]: lo_i = i
            if c[i] >= c[lo_i] * (1 + z): lows.append(lo_i); mode = 1; hi_i = i
        if mode == 1 and c[i] > c[hi_i]: hi_i = i
    return lows


def lift_table(cd, piv=None, z=.10):
    """For each feature quintile (cut points from the first half of the data): days in a low zone (R52b: a 10% pivot low on closes and
    the 2 days before and after it) against the base rate. 9.9: until R52b the lows were the candle-path pivots at the median move, which
    fall on most days, so the table said nothing about bottoms."""
    O, H, L, C = (cd[x].values.astype(float) for x in ('open', 'high', 'low', 'close')); n = len(C); lows = np.zeros(n, bool)
    for k in close_lows(C, z): lows[max(0, k - 2):k + 3] = True
    F = [features(C, H, L, k) for k in range(n)]; idx = [k for k in range(n) if F[k]]
    if len(idx) < 300: return None
    half = idx[:len(idx) // 2]; base = lows[idx].mean(); out = {}
    for f in ('r1', 'r5', 'vr', 'pos'):
        cuts = np.quantile([F[k][f] for k in half], [.2, .4, .6, .8]); q = {k: int(np.digitize(F[k][f], cuts)) for k in idx}
        for qq in range(5):
            ks = [k for k in idx if q[k] == qq]
            if len(ks) > 20: out[f'{f}|{qq}'] = dict(n=len(ks), lift=round(float(lows[ks].mean() / base), 2) if base > 0 else None)
    return dict(base_pct=round(float(base) * 100, 2), rows=out, lows=int(len(close_lows(C, z))), z_pct=int(z * 100))


def view(m, rec_dir=None):
    if m is None or len(m) < 2000: return dict(ok=False, why='אין מספיק נתוני דקה')
    x = m.iloc[-800 * 1440:]; tfs = []; allsw = []
    for name, N in ST.TF:
        cd = ST.candles(x, name, N).iloc[-ST.LIVE_CANDLES:]
        if len(cd) < 40: tfs.append(dict(tf=name, he=ST.NAME[name], n=0, why=f'{len(cd)} נרות')); continue
        sw, piv = swings(cd, name); yrs = max((cd.index[-1] - cd.index[0]).days / 365.25, 1 / 365)
        row = dict(tf=name, he=ST.NAME[name], n=len(sw), per_year=round(len(sw) / yrs, 1), median_pct=round(float(np.median([abs(s['size_pct']) for s in sw])), 2) if sw else None,
                   since=str(cd.index[0])[:16], recent=sw[:5])
        if name == '1d': row['lift'] = lift_table(cd, piv)
        tfs.append(row); allsw += sw[:KEEP]
    s = seconds(rec_dir) if rec_dir else None
    if s is not None and len(s) > 600:
        sw, _ = swings(s, '1s', z=.002); tfs.insert(0, dict(tf='1s', he='שנייה (הקלטות)', n=len(sw), recent=sw[:5], since=str(s.index[0])[:16]))
    else: tfs.insert(0, dict(tf='1s', he='שנייה (הקלטות)', n=0, why='אין עדיין יום הקלטה של CEX.IO'))
    return dict(ok=True, rows=tfs, cost_rt_pct=COST_RT * 100, research='R52b: ליד שפל של 10% (ושל 20%) ירידה חדה ב-5 ימים מופיעה פי 1.66 ומעלה בכל שנה 2018-2025, אבל 10 ימים אחרי היא לא הרוויחה יותר מכל יום (1.32% מול 1.32%). תיאור, לא קנייה.')


def digest(v):
    if not v or not v.get('ok'): return None
    return {r['tf']: dict(n=r.get('n'), per_year=r.get('per_year'), median_pct=r.get('median_pct')) for r in v['rows']}
