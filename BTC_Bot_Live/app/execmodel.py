#!/usr/bin/env python3
"""9.9.22: what an order really costs, from the bot's own recordings of the order book (data/record/<exchange>/DAY_book10s.csv.gz).
For each exchange and order size: the cost of taking the market against the middle price, in basis points (half the spread, plus
walking the first five levels; past them, the depth inside 0.1% / 0.5% / 1%). By hour of the day as well.
A model of the recorded days only. No keys, no orders."""
import gzip, os, time
import numpy as np, pandas as pd

SIZES = (10., 100., 1000., 10000.)


def _walk(px, q, usd, mid, side):
    """cost in bp of taking `usd` through the levels (px, q); None when the five levels are not enough"""
    left = usd / mid; paid = 0.
    for p, a in zip(px, q):
        if not (np.isfinite(p) and np.isfinite(a)) or a <= 0: continue
        t = min(left, a); paid += t * p; left -= t
        if left <= 1e-12: avg = paid / (usd / mid); return side * (avg / mid - 1) * 1e4
    return None


def cost_rows(df, sizes=SIZES):
    out = {s: [] for s in sizes}; hrs = []
    A = [f'a{i}' for i in range(1, 6)]; AQ = [f'aq{i}' for i in range(1, 6)]; B = [f'b{i}' for i in range(1, 6)]; BQ = [f'bq{i}' for i in range(1, 6)]
    if not all(c in df for c in A + AQ + B + BQ + ['bid', 'ask']): return out, hrs
    for r in df.itertuples(index=False):
        bid, ask = float(r.bid), float(r.ask)
        if not (bid > 0 and ask > bid): continue
        mid = (bid + ask) / 2; hrs.append(int(r.t) % 86400 // 3600)
        for s in sizes:
            c1 = _walk([getattr(r, c) for c in A], [getattr(r, c) for c in AQ], s, mid, 1.); c2 = _walk([getattr(r, c) for c in B], [getattr(r, c) for c in BQ], s, mid, -1.)
            if c1 is None or c2 is None:                       # past the five levels: the recorded depth says inside which band the order ends
                btc = s / mid; band = next((bp for bp, col in ((10., 'ask_d10'), (50., 'ask_d50'), (100., 'ask_d100')) if col in df and float(getattr(r, col)) >= btc), None)
                out[s].append(band if band is not None else np.nan)
            else: out[s].append((c1 + c2) / 2)
    return out, hrs


def build(home, days=14, sizes=SIZES, max_rows=40000):
    base = f'{home}/data/record'; res = []
    for ex in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        d = f'{base}/{ex}'; fs = sorted(f for f in os.listdir(d) if f.endswith('_book10s.csv.gz'))[-days:]
        if not fs: continue
        parts = []
        for f in fs:
            try: parts.append(pd.read_csv(f'{d}/{f}', on_bad_lines='skip'))
            except Exception: continue
        if not parts: continue
        df = pd.concat(parts); df = df.iloc[::max(1, len(df) // max_rows)]
        C, hrs = cost_rows(df, sizes); hrs = np.asarray(hrs); row = dict(exchange=ex, days=len(fs), rows=int(len(hrs)), spread_bp=round(float(np.nanmedian(df['spread_bp'])), 2) if 'spread_bp' in df else None, sizes=[])
        for s in sizes:
            x = np.asarray(C[s], float)
            if not len(x): continue
            byh = {h: float(np.nanmedian(x[hrs == h])) for h in range(24) if (hrs == h).sum() >= 20}
            row['sizes'].append(dict(usd=s, median_bp=round(float(np.nanmedian(x)), 2), p90_bp=round(float(np.nanpercentile(x, 90)), 2), too_deep_pct=round(float(np.isnan(x).mean()) * 100, 1),
                                     best_hour=min(byh, key=byh.get) if byh else None, worst_hour=max(byh, key=byh.get) if byh else None))
        res.append(row)
    return dict(ok=bool(res), at=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), exchanges=res,
                note='העלות היא של פקודת שוק מול אמצע המחיר, בנקודות בסיס (0.01%), בימים שהוקלטו בלבד. עמלת הבורסה לא כלולה.' if res else 'אין הקלטות של ספר הפקודות (data/record)')
