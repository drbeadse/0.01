"""9.9.1: the continuous path engine (board rec 31) and the gap rule (rec 33).

Rec 31: a window of ANY length (37 minutes, 9 days...) that starts at ANY minute, not a fixed candle: its high, low, range, where the price
sits inside it, the distance from its peak and from its trough, the deepest fall and the largest rise inside it, when the extremes
happened, and the jumps between minutes inside it. From the seconds recordings when the window is inside them (rolling, any start second).

Rec 33: the jump between one minute's close and the next minute's open is always part of the path. `path_points` walks a minute as
open -> low -> high -> close (a rising minute) or open -> high -> low -> close (a falling one) and then the jump to the next open, and
`gap_check` is the independent sanity check used by every path simulation here (tfsim.py): every resting level the price crossed,
inside a minute or across a jump, must have been filled; the count of "minutes outside the grid" must be 0, or the run is rejected.
"""
import glob, os
import numpy as np, pandas as pd

def _parse_len(s):
    """'37m', '9d', '4h', '2w', '90s' or a number of minutes -> (minutes, seconds)."""
    if isinstance(s, (int, float)): return float(s), None
    s = str(s).strip().lower(); u = s[-1]; v = float(s[:-1]) if u.isalpha() else float(s)
    if u == 's': return v / 60., v
    return v * {'m': 1, 'h': 60, 'd': 1440, 'w': 10080}.get(u, 1) if u.isalpha() else v, None

def window(m, length, start=None, end=None):
    """m: one-minute bars (open, high, low, close) with a UTC index. length: '37m', '9d', ... start: any minute (the window runs
    forward from it); without start, the window ends at `end` (default: the last minute)."""
    mins, _ = _parse_len(length); n = int(round(mins))
    if n < 1: return dict(ok=False, why='אורך החלון קצר מדקה: חלון של שניות נלקח מההקלטות (seconds_window)')
    if m is None or not len(m): return dict(ok=False, why='אין נרות דקה')
    ix = m.index
    if start:                                                            # '' or None = the window ends now
        T = pd.Timestamp(start); T = (T.tz_localize('UTC') if T.tzinfo is None else T.tz_convert('UTC')).floor('s'); i0 = int(ix.searchsorted(T)); w = m.iloc[i0:i0 + n]
    else:
        E = ix[-1] if end is None else pd.Timestamp(end); E = (E.tz_localize('UTC') if E.tzinfo is None else E).floor('s'); i1 = int(ix.searchsorted(E, side='right')); w = m.iloc[max(0, i1 - n):i1]
    if not len(w): return dict(ok=False, why='אין נרות בחלון הזה')
    o, h, l, c = (w[k].values.astype(float) for k in ('open', 'high', 'low', 'close'))
    hi, lo = float(h.max()), float(l.min()); ih, il = int(h.argmax()), int(l.argmin()); px = float(c[-1])
    peak = np.maximum.accumulate(h); dd = float((l / peak - 1).min() * 100); trough = np.minimum.accumulate(l); ru = float((h / trough - 1).max() * 100)
    jumps = np.abs(o[1:] / c[:-1] - 1) * 100 if len(c) > 1 else np.array([])
    return dict(ok=True, start=str(w.index[0])[:16], end=str(w.index[-1])[:16], minutes=int(len(w)), asked_minutes=n, complete=len(w) == n,
                open=round(float(o[0]), 2), close=round(px, 2), high=round(hi, 2), low=round(lo, 2), range_pct=round((hi / lo - 1) * 100, 3),
                ret_pct=round((px / o[0] - 1) * 100, 3), place_pct=round((px - lo) / (hi - lo) * 100, 1) if hi > lo else 50.,
                from_peak_pct=round((px / hi - 1) * 100, 3), from_trough_pct=round((px / lo - 1) * 100, 3), deepest_fall_pct=round(dd, 3), largest_rise_pct=round(ru, 3),
                high_at=str(w.index[ih])[:16], low_at=str(w.index[il])[:16], low_first=il < ih,
                jumps=dict(n_over_0_1=int((jumps > .1).sum()), max_pct=round(float(jumps.max()), 3) if len(jumps) else 0.),
                note='החלון מתחיל בכל דקה ובכל אורך. הקפיצה מהסגירה של דקה לפתיחה של הבאה נספרת בגבוה ובנמוך של המסלול.')

def seconds_window(rec_dir, seconds, start=None):
    """The same for a window of seconds, from the seconds recordings (data/record/bitstamp/*_trades1s.csv.gz), any start second."""
    fs = sorted(glob.glob(os.path.join(rec_dir or '', 'bitstamp', '*_trades1s.csv.gz')))
    if not fs: return dict(ok=False, why='אין עדיין הקלטות של שניות')
    try: s = pd.concat([pd.read_csv(f, usecols=['t', 'h', 'l', 'c']) for f in fs[-2:]]).dropna().sort_values('t').drop_duplicates('t')
    except Exception as e: return dict(ok=False, why=f'הקלטה לא נקראה: {type(e).__name__}')
    n = int(seconds); t0 = int(start) if start is not None else int(s.t.iloc[-1]) - n + 1; w = s[(s.t >= t0) & (s.t < t0 + n)]
    if not len(w): return dict(ok=False, why='אין שניות בחלון הזה')
    hi, lo, px = float(w.h.max()), float(w.l.min()), float(w.c.iloc[-1])
    return dict(ok=True, seconds=n, start=t0, n=int(len(w)), high=round(hi, 2), low=round(lo, 2), close=round(px, 2), range_pct=round((hi / lo - 1) * 100, 4),
                place_pct=round((px - lo) / (hi - lo) * 100, 1) if hi > lo else 50.)

def path_points(o, h, l, c):
    """The walk of rec 33: for each minute open -> (low, high or high, low) -> close, then the jump to the next minute's open."""
    pts = []
    for i in range(len(o)):
        a, b = (l[i], h[i]) if c[i] >= o[i] else (h[i], l[i]); pts += [o[i], a, b, c[i]]
    return np.asarray(pts, float)

def gap_check(level, side, kind, filled, o, h, l, c, slip_through=0.):
    """Independent check of a path simulation. Per minute i: the resting level active during minute i (nan = none), its side (+1 buy,
    -1 sell), its kind ('stop' or 'limit') and whether the simulation filled it in minute i. A level counts as crossed in minute i when the
    span from the previous close through minute i's range reaches it (the jump included), `slip_through` beyond it for a limit.
    Returns the number of crossed levels the simulation did not fill ("minutes outside the grid"), which must be 0."""
    level = np.asarray(level, float); side = np.asarray(side, float); filled = np.asarray(filled, bool); kind = np.asarray(kind)
    pc = np.concatenate([[o[0]], c[:-1]]); top = np.maximum(pc, h); bot = np.minimum(pc, l)
    up_stop = (side > 0) & (kind == 'stop'); dn_stop = (side < 0) & (kind == 'stop'); bl = (side > 0) & (kind == 'limit'); sl = (side < 0) & (kind == 'limit')
    act = np.isfinite(level)
    crossed = act & ((up_stop & (top >= level)) | (dn_stop & (bot <= level)) | (bl & (bot <= level * (1 - slip_through))) | (sl & (top >= level * (1 + slip_through))))
    return int((crossed & ~filled).sum())
