#!/usr/bin/env python3
"""9.9.24: what a candle really did inside. Everything here is measured from the stored minutes (histstore) and nothing is assumed from
a candle's colour: the old code took "a green candle made its low first" as given, and that is false for a real share of candles.

  structure   one candle: which end came first (high, low, or '?' when both were printed in the same minute and no seconds were
              recorded for it), the three real legs open -> first end -> second end -> close, how far it went for and against from the
              open, wicks and body, when inside the candle each end was printed, the deepest fall and the largest rise inside it.
  path        the same candle as a list of turning points, with the largest counter-move inside every leg (and inside those, to any
              depth): no percentage is chosen, the candle's own largest swings are what is shown.
  decompose   a parent candle into its children, and chosen children into theirs: parent -> child -> grandchild. A child frame that
              nests is read as stored; one that does not (10 minutes in 15, 10 hours in a day, weeks in a month) is built from the
              parent's own open and marked nested = False. For every child: where it stands from the parent's open, whether it made
              the parent's high or low, whether it made a new high or low so far. The same path comes out of every layer.
  window      the one candle of ANY span of minutes [a, b), not only a calendar candle;  anchored: candles of any length from any start.
  compare     the candle of each of the 28 frames that holds one moment, as far as that moment: where the price stands in each, which
              end each has made first so far, and how many frames agree.
  seq_stats   given what the first k children of a parent did (only what is closed), what the rest of the parent did: the high and the
              low still to come, the close, how often the parent's high or low was already made. context_stats: a candle against the
              k candles before it. wick_stats: wicks, bodies, which end comes first and when, and what followed long wicks.
Counting only: nothing here places an order, and no number here is a target. The statistics are descriptions of the whole history;
what is used for a decision goes through measure.py (costs, a fit period and a hold-out) and learn28.py (walk-forward)."""
import glob, gzip, os, sys, time
import numpy as np
from numba import njit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tf28 as TF

Q = (1, 5, 10, 25, 50, 75, 90, 95, 99)
HE_FIRST = {'high': 'השיא נקבע ראשון', 'low': 'השפל נקבע ראשון', '?': 'לא ידוע: שניהם באותה דקה'}
MAX_KIDS = 400
F_ROW = ('o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')


def _iso(em): return None if em is None or em < 0 else str(np.datetime64(int(em), 'm')).replace('T', ' ')
def _p(a, b): return None if not (a and b) or a <= 0 else round((b / a - 1) * 100, 4)          # percent from a to b
def _r(x, d=4): return None if x is None or not np.isfinite(x) else round(float(x), d)


# ---------------------------------------------------------------- seconds, where they were recorded
def sec_order(rec_dir, em):
    """inside minute `em`: 'high' or 'low' = which was printed first, from the one-second trade bars of the recorder; None when that
    minute was not recorded or both fell in the same second. The only way the order inside one minute is ever known."""
    if not rec_dir: return None
    day = str(np.datetime64(int(em), 'm').astype('datetime64[D]')); f = os.path.join(rec_dir, 'bitstamp', f'{day}_trades1s.csv.gz')
    if not os.path.exists(f): return None
    try:
        import pandas as pd
        s = pd.read_csv(f, usecols=['t', 'h', 'l']); s = s[(s.t >= em * 60) & (s.t < em * 60 + 60)].dropna()
        if len(s) < 2: return None
        th = int(s.t.iloc[int(np.argmax(s.h.values))]); tl = int(s.t.iloc[int(np.argmin(s.l.values))])
        return None if th == tl else ('high' if th < tl else 'low')
    except Exception: return None


# ---------------------------------------------------------------- one candle
def structure(r, rec_dir=None):
    """r: one candle as a dict of numbers (o, h, l, c, n, t0, t1, ih, il, tie, lbh, hbl, dd_in, ru_in). Percentages are from the open
    unless a leg says otherwise. An empty candle (n = 0) says so and nothing else."""
    n = int(r.get('n') or 0); o, h, l, c = (float(r[k]) for k in ('o', 'h', 'l', 'c')); t0, t1 = int(r['t0']), int(r['t1'])
    out = dict(t0=t0, t1=t1, at=_iso(t0), until=_iso(t1), o=o, h=h, l=l, c=c, n=n, n_exp=int(r.get('n_exp') or t1 - t0), empty=n == 0)
    if n == 0 or not (o > 0 and l > 0): return out
    ih, il = int(r['ih']), int(r['il']); tie = bool(r['tie']) or ih == il; first = '?' if tie else ('high' if ih < il else 'low'); basis = 'דקות'
    if tie:
        s = sec_order(rec_dir, ih)
        if s: first = s; basis = 'שניות מוקלטות'
        elif h == l: first = 'high'; basis = 'נר שטוח'                           # no move at all: nothing to order
    span = max(1, t1 - t0)
    out.update(first=first, first_he=HE_FIRST[first], basis=basis, tie=tie, colour='up' if c > o else 'down' if c < o else 'flat', high_at=_iso(ih), low_at=_iso(il), ih=ih, il=il,
               high_pos=_r((ih - t0) / span, 4), low_pos=_r((il - t0) / span, 4), up=_p(o, h), down=_p(o, l), range=_p(l, h), body=_p(o, c),
               wick_up=_p(max(o, c), h), wick_down=_r((1 - l / min(o, c)) * 100), body_share=_r(abs(c - o) / (h - l), 4) if h > l else None, close_pos=_r((c - l) / (h - l), 4) if h > l else None,
               low_before_high=float(r['lbh']), high_before_low=float(r['hbl']), against_before_high=_p(o, float(r['lbh'])), for_before_low=_p(o, float(r['hbl'])),
               fall_inside=_r(float(r['dd_in']) * 100), rise_inside=_r(float(r['ru_in']) * 100), holes=int(out['n_exp'] - n))
    leg = lambda a, b, na, nb: dict(frm=na, to=nb, a=a, b=b, pct=_p(a, b))
    hi_first = [leg(o, h, 'פתיחה', 'שיא'), leg(h, l, 'שיא', 'שפל'), leg(l, c, 'שפל', 'סגירה')]; lo_first = [leg(o, l, 'פתיחה', 'שפל'), leg(l, h, 'שפל', 'שיא'), leg(h, c, 'שיא', 'סגירה')]
    if first == 'high': out['legs'] = hi_first
    elif first == 'low': out['legs'] = lo_first
    else: out.update(legs=None, legs_if_high_first=hi_first, legs_if_low_first=lo_first)
    return out


def row_of(store, tf, cid):
    """one candle of any of the 28 frames as a dict (the minute itself for 1m), or None"""
    tf = TF.name_of(tf)
    if tf != '1m': return store.one(tf, cid)
    em = int(cid); M = store.m1(em // 1440, em // 1440 + 1); i = np.flatnonzero(M['em'] == em)
    if not len(i): return None
    i = int(i[0]); R = TF.minute_rows(M['em'][i:i + 1], M['o'][i:i + 1], M['h'][i:i + 1], M['l'][i:i + 1], M['c'][i:i + 1], M['vs'][i:i + 1], M['flag'][i:i + 1]); return _one(R, 0)


def _one(R, i):
    d = {k: (int(R[k][i]) if np.asarray(R[k]).dtype.kind in 'iu' else float(R[k][i])) for k in R if k != 'done'}
    if 't1' in d: d.setdefault('n_exp', d['t1'] - d['t0'])
    return d


def _cat(parts):
    parts = [p for p in parts if p is not None and len(p['o'])]
    if not parts: return {k: np.empty(0, np.int64 if k in ('vs', 'n', 'n_trade', 'ih', 'il', 'tie', 't0', 't1') else np.float64) for k in F_ROW + ('t0', 't1')}
    return {k: np.concatenate([np.asarray(p[k]) for p in parts]) for k in F_ROW + ('t0', 't1')}


def minutes(store, a, b):
    """the stored minutes of [a, b) as candles of one minute"""
    if b <= a: return _cat([])
    M = store.m1(a // 1440, (b - 1) // 1440 + 1); m = (M['em'] >= a) & (M['em'] < b)
    return TF.minute_rows(M['em'][m], M['o'][m], M['h'][m], M['l'][m], M['c'][m], M['vs'][m], M['flag'][m])


def pieces(store, a, b, fine=False):
    """the fewest stored candles that cover exactly [a, b): whole days, whole hours around them, minutes at the two ends (fine=True:
    minutes only). Sorted by time; what any window, any anchored candle and any moment's "so far" candle is built from."""
    a, b = int(a), int(b)
    if b <= a: return _cat([])
    if fine or b - a <= 180: return _cat([minutes(store, a, b)])
    out = []; h_a = -(-a // 60) * 60; h_b = (b // 60) * 60
    if h_a >= h_b: return _cat([minutes(store, a, b)])
    out.append(minutes(store, a, h_a)); d_a = -(-h_a // 1440) * 1440; d_b = (h_b // 1440) * 1440
    if d_a >= d_b: out.append(store.bars('1h', h_a, h_b, limit=None))
    else: out += [store.bars('1h', h_a, d_a, limit=None) if d_a > h_a else None, store.bars('1d', d_a, d_b, limit=None), store.bars('1h', d_b, h_b, limit=None) if h_b > d_b else None]
    out.append(minutes(store, h_b, b)); return _cat(out)


def window(store, a, b):
    """the one candle of the span [a, b) (epoch minutes), whatever its length and wherever it starts; None when it holds no minute"""
    P = pieces(store, a, b); G = TF.group(P, np.zeros(len(P['o']), np.int64))
    if not len(G['o']): return None
    d = _one(G, 0); d.pop('k', None); d.update(t0=int(a), t1=int(b), n_exp=int(b - a)); return d


def _whole(G, pos, m, t0s, t1s):
    """rows G placed at positions pos among m windows; a window with no minute is a row with n = 0 (so the fourth child is the fourth)"""
    out = dict(cid=np.arange(m, dtype=np.int64), t0=np.asarray(t0s, np.int64), t1=np.asarray(t1s, np.int64)); out['n_exp'] = out['t1'] - out['t0']; pos = np.asarray(pos, np.int64)
    for f in ('o', 'h', 'l', 'c', 'lbh', 'hbl'): a = np.full(m, np.nan); a[pos] = G[f]; out[f] = a
    for f in ('dd_in', 'ru_in'): a = np.zeros(m); a[pos] = G[f]; out[f] = a
    for f in ('vs', 'n', 'n_trade'): a = np.zeros(m, np.int64); a[pos] = G[f]; out[f] = a
    for f in ('ih', 'il'): a = np.full(m, -1, np.int64); a[pos] = G[f]; out[f] = a
    a = np.zeros(m, np.int8); a[pos] = G['tie']; out['tie'] = a; return out


def anchored(store, t0, t1, n_min):
    """candles of n_min minutes that start at t0 (not at a calendar border) and end by t1: the last one may be shorter (partial).
    Built from the stored days or hours when they line up with the anchor and the length, else from the minutes."""
    t0, t1, n_min = int(t0), int(t1), int(n_min)
    if n_min % 1440 == 0 and t0 % 1440 == 0: P = store.bars('1d', t0, t1, limit=None)
    elif n_min % 60 == 0 and t0 % 60 == 0: P = store.bars('1h', t0, t1, limit=None)
    else: P = minutes(store, t0, t1)
    G = TF.group(P, (np.asarray(P['t0'], np.int64) - t0) // n_min); m = -(-(t1 - t0) // n_min); a = t0 + np.arange(m, dtype=np.int64) * n_min
    return _whole(G, G['k'], m, a, np.minimum(a + n_min, t1))


# ---------------------------------------------------------------- the real path
@njit(cache=True)
def _counter(h, l, ih, il, lo, hi, ts, te, down):
    """inside a leg that runs from time ts to time te (rows lo..hi), the largest move AGAINST it whose two ends are known to be in
    that order: both strictly after ts and before te, the second strictly after the first. A row gives the time of its own high and
    low only, so a turn that is neither is not seen at that grain (minutes see all but the order inside one minute).
    down leg: the largest rise, from the lowest low so far to a later high. Returns (row of its start, row of its end, size)."""
    bi = -1; bj = -1; best = 0.; k = -1
    for j in range(lo, hi + 1):
        if down:
            if k >= 0 and ih[j] > ts and ih[j] < te:
                v = h[j] / l[k] - 1.
                if v > best: best = v; bi = k; bj = j
            if il[j] > ts and il[j] < te:
                if ih[j] > il[j] and ih[j] < te:
                    v = h[j] / l[j] - 1.
                    if v > best: best = v; bi = j; bj = j
                if k < 0 or l[j] < l[k]: k = j
        else:
            if k >= 0 and il[j] > ts and il[j] < te:
                v = 1. - l[j] / h[k]
                if v > best: best = v; bi = k; bj = j
            if ih[j] > ts and ih[j] < te:
                if il[j] > ih[j] and il[j] < te:
                    v = 1. - l[j] / h[j]
                    if v > best: best = v; bi = j; bj = j
                if k < 0 or h[j] > h[k]: k = j
    return bi, bj, best


def _leg(R, ia, ib, ts, te, down, depth):
    """the turning points strictly inside one leg (down: it runs from a higher price to a lower one), to the depth asked for"""
    if depth <= 0 or ib < ia: return []
    i, j, v = _counter(R['h'], R['l'], R['ih'], R['il'], ia, ib, ts, te, down)
    if i < 0 or v <= 0: return []
    p1 = dict(t=int(R['il'][i] if down else R['ih'][i]), px=float(R['l'][i] if down else R['h'][i]), kind='low' if down else 'high'); p2 = dict(t=int(R['ih'][j] if down else R['il'][j]), px=float(R['h'][j] if down else R['l'][j]), kind='high' if down else 'low')
    return _leg(R, ia, i, ts, p1['t'], down, depth - 1) + [p1] + _leg(R, i, j, p1['t'], p2['t'], not down, depth - 1) + [p2] + _leg(R, j, ib, p2['t'], te, down, depth - 1)


def path_rows(R, row, depth=1, rec_dir=None):
    """the path of one candle, read from the finer candles R that make it up (its minutes; hours for a very long candle): the open,
    every turning point, the close. depth 0 = open, first end, second end, close; depth 1 adds the largest counter-move inside each of
    the three legs; depth 2 the largest inside each of those; and so on. No percentage is chosen anywhere: the candle's own largest
    swings are what is shown. When both ends were printed in the same minute the order is not known and no path is drawn."""
    s = structure(row, rec_dir); t0, t1 = int(row['t0']), int(row['t1']); pts = [dict(t=t0, px=float(row['o']), kind='open')]; close = dict(t=t1 - 1, px=float(row['c']), kind='close')
    if s.get('empty') or not len(R['o']): return dict(points=pts, legs=[], first=None, known=False, depth=depth)
    if s['first'] == '?': return dict(points=pts + [close], legs=[], first='?', known=False, depth=depth, ends=dict(high=float(row['h']), low=float(row['l']), at=_iso(int(row['ih']))), note=HE_FIRST['?'])
    live = np.asarray(R['ih']) >= 0; R = {k: np.ascontiguousarray(np.asarray(R[k])[live], np.float64 if k in ('h', 'l') else np.int64) for k in ('h', 'l', 'ih', 'il')}; last = len(R['h']) - 1
    th, tl = int(row['ih']), int(row['il']); a = int(np.argmax(R['ih'] == th)) if np.any(R['ih'] == th) else int(np.argmax(R['h'])); b = int(np.argmax(R['il'] == tl)) if np.any(R['il'] == tl) else int(np.argmin(R['l']))
    lo_first = s['first'] == 'low'; e1, e2, te1, te2 = (b, a, tl, th) if lo_first else (a, b, th, tl)
    E1 = dict(t=te1, px=float(row['l'] if lo_first else row['h']), kind='low' if lo_first else 'high'); E2 = dict(t=te2, px=float(row['h'] if lo_first else row['l']), kind='high' if lo_first else 'low')
    seq = _leg(R, 0, e1, t0 - 1, te1, lo_first, depth) + [E1] + _leg(R, e1, e2, te1, te2, not lo_first, depth) + [E2] + _leg(R, e2, last, te2, t1, lo_first, depth) + [close]
    for q in seq:
        if q['px'] == pts[-1]['px'] and q['kind'] != 'close' and pts[-1]['kind'] == 'open': pts[-1]['also'] = q['kind']; continue      # the open is itself the high (or the low)
        if q['px'] == pts[-1]['px'] and q['kind'] == 'close': pts[-1]['also'] = 'close'; pts[-1]['t_close'] = q['t']; continue          # it closed on its low (or high)
        pts.append(q)
    legs = [dict(frm=pts[i].get('also') if pts[i]['kind'] == 'open' and pts[i].get('also') in ('high', 'low') else pts[i]['kind'], to=pts[i + 1]['kind'], a=pts[i]['px'], b=pts[i + 1]['px'], pct=_p(pts[i]['px'], pts[i + 1]['px']),
                 t_a=_iso(pts[i]['t']), t_b=_iso(pts[i + 1]['t']), minutes=int(pts[i + 1]['t'] - pts[i]['t'])) for i in range(len(pts) - 1)]
    for q in pts: q['at'] = _iso(q['t'])
    return dict(points=pts, legs=legs, first=s['first'], known=True, depth=depth)


def fine_rows(store, tf, row):
    """the finer candles a candle's path is read from: its minutes; for a candle longer than 31 days its hours (said in the result)"""
    if int(row['t1']) - int(row['t0']) <= 44640: return minutes(store, int(row['t0']), int(row['t1'])), '1m'
    return store.bars('1h', int(row['t0']), int(row['t1']), limit=None), '1h'


def path(store, tf, cid, depth=1, rec_dir=None):
    tf = TF.name_of(tf); row = row_of(store, tf, cid)
    if row is None: return dict(ok=False, why='אין נר כזה במאגר')
    if tf == '1m': R = {k: np.array([row[k]]) for k in ('o', 'h', 'l', 'ih', 'il')}; return dict(ok=True, tf=tf, cid=int(cid), read_from='1m', **path_rows(R, row, 0, rec_dir))
    R, g = fine_rows(store, tf, row); return dict(ok=True, tf=tf, cid=int(cid), read_from=g, **path_rows(R, row, depth, rec_dir))


# ---------------------------------------------------------------- parent -> child -> grandchild
def kids(store, tf, row, child):
    """the children of one candle at the frame `child` (a name of the 28, or a number of minutes): (rows, nested)"""
    t0, t1 = int(row['t0']), int(row['t1'])
    if isinstance(child, (int, np.integer)): return anchored(store, t0, t1, int(child)), False
    child = TF.name_of(child)
    if tf is not None and TF.nests(tf, child):
        if child == '1m': R = minutes(store, t0, t1); a = np.arange(t0, t1, dtype=np.int64); W = _whole(R, np.asarray(R['t0'], np.int64) - t0, t1 - t0, a, a + 1); W['cid'] = a; return W, True
        return store.bars(child, t0, t1, limit=None), True
    return anchored(store, t0, t1, TF.LEN_MIN[child]), False


def sequence_code(K, row):
    """one mark per child: its direction (U up, D down, = flat) and what it did to the parent so far: h a new high, l a new low,
    H the parent's final high, L the parent's final low. The example of the 80,000 -> 60,000 hour reads  DHl Dl U DL."""
    out = []; hi = float(row['o']); lo = float(row['o'])
    for i in range(len(K['o'])):
        if int(K['n'][i]) == 0: out.append('-'); continue
        s = 'U' if K['c'][i] > K['o'][i] else 'D' if K['c'][i] < K['o'][i] else '='
        if K['h'][i] > hi: s += 'H' if K['t0'][i] <= row['ih'] < K['t1'][i] else 'h'; hi = float(K['h'][i])
        elif K['t0'][i] <= row['ih'] < K['t1'][i]: s += 'H'
        if K['l'][i] < lo: s += 'L' if K['t0'][i] <= row['il'] < K['t1'][i] else 'l'; lo = float(K['l'][i])
        elif K['t0'][i] <= row['il'] < K['t1'][i]: s += 'L'
        out.append(s)
    return out


def _pick(pick, K, row):
    if pick is None or pick == 'none': return []
    live = [i for i in range(len(K['o'])) if int(K['n'][i]) > 0]
    if not live: return []
    if isinstance(pick, (int, np.integer)): return [int(pick) - 1] if 1 <= int(pick) <= len(K['o']) else []          # people count from one: 4 = the fourth child
    if isinstance(pick, (list, tuple)): return [int(p) - 1 for p in pick if 1 <= int(p) <= len(K['o'])]
    if pick == 'range': return [max(live, key=lambda i: K['h'][i] / K['l'][i])]
    if pick == 'all': return live
    out = []                                                                    # 'extremes': the children that made the parent's high and low
    for t in sorted({int(row['ih']), int(row['il'])}):
        for i in live:
            if K['t0'][i] <= t < K['t1'][i] and i not in out: out.append(i)
    return out


def decompose(store, tf, cid=None, ladder=None, depth=3, pick='extremes', row=None, rec_dir=None, path_depth=1, _lvl=0):
    """The tree. ladder: the child frame of each level (names of the 28 or minutes; default tf28.ladder). pick: which children are
    opened further at each level: 'extremes' (those that made the parent's high and low), 'range' (the widest), 'all', a number
    (the fourth child = 4), a list of numbers, or a list with one such choice per level."""
    tf = TF.name_of(tf) if tf is not None else None; row = row if row is not None else row_of(store, tf, cid)
    if row is None: return dict(ok=False, why='אין נר כזה במאגר')
    ladder = list(ladder) if ladder is not None else list(TF.ladder(tf, max(1, depth))) if tf else []
    node = dict(ok=True, tf=tf, he=TF.HE.get(tf) if tf else f'{int(row["t1"] - row["t0"])} דקות', cid=None if cid is None else int(cid), s=structure(row, rec_dir))
    if tf != '1m' and not node['s'].get('empty'):
        R, g = fine_rows(store, tf, row); node['path'] = dict(read_from=g, **path_rows(R, row, path_depth, rec_dir))
    if depth <= 0 or _lvl >= len(ladder) or node['s'].get('empty'): return node
    child = ladder[_lvl]; K, nested = kids(store, tf, row, child); nk = len(K['o']); cname = child if isinstance(child, str) else None
    per_level = isinstance(pick, (list, tuple)) and len(pick) and isinstance(pick[0], (list, tuple, str, type(None))); here = (pick[_lvl] if _lvl < len(pick) else None) if per_level else pick
    chosen = _pick(here, K, row); code = sequence_code(K, row); o = float(row['o']); hi = o; lo = o; out = []
    for i in range(min(nk, MAX_KIDS)):
        k = _one(K, i); st = structure(k, rec_dir); live = k['n'] > 0
        c = dict(i=i + 1, cid=int(K['cid'][i]) if 'cid' in K else None, code=code[i], s=st, partial=bool(k['t1'] - k['t0'] < (TF.LEN_MIN[cname] if cname else int(child))) if not nested else False,
                 from_parent_open=dict(o=_p(o, k['o']), h=_p(o, k['h']), l=_p(o, k['l']), c=_p(o, k['c'])) if live else None,
                 made_high=bool(live and k['t0'] <= row['ih'] < k['t1']), made_low=bool(live and k['t0'] <= row['il'] < k['t1']), new_high=bool(live and k['h'] > hi), new_low=bool(live and k['l'] < lo), picked=i in chosen)
        if live: hi = max(hi, k['h']); lo = min(lo, k['l'])
        if i in chosen and live and _lvl + 1 < len(ladder) and depth > 1:
            c['sub'] = decompose(store, cname if nested or cname in TF.NAMES and _aligned(cname, k) else None, None if not nested else c['cid'], ladder, depth - 1, pick, row=k, rec_dir=rec_dir, path_depth=path_depth, _lvl=_lvl + 1)
        out.append(c)
    node.update(child=cname or f'{int(child)}m', child_he=TF.HE.get(cname) if cname else f'{int(child)} דקות', nested=nested, n_children=nk, truncated=nk > MAX_KIDS, code=' '.join(code[:MAX_KIDS]), children=out)
    return node


def _aligned(name, k):
    """an anchored child that happens to be a calendar candle of its frame (15 minutes anchored on the hour): its children may nest"""
    try: a, b = TF.bounds(name, TF.cid(np.array([k['t0']]), name)); return int(a[0]) == k['t0'] and int(b[0]) == k['t1']
    except Exception: return False


# ---------------------------------------------------------------- one moment in all 28 frames
def compare(store, t=None):
    """t: an epoch minute (default the last stored minute). For each frame, its candle as far as minute t (inclusive)."""
    last = store.last_min()
    if last is None: return dict(ok=False, why='אין דקות במאגר')
    t = int(last if t is None else min(int(t), last)); m = minutes(store, t, t + 1); px = float(m['c'][0]) if len(m['c']) else None; rows = []
    if px is None:
        w = window(store, t - 1440, t + 1); px = None if w is None else w['c']
    for name in TF.NAMES:
        t0, t1 = TF.bounds(name, TF.cid(np.array([t]), name)); t0, t1 = int(t0[0]), int(t1[0]); w = window(store, t0, t + 1)
        if w is None: rows.append(dict(tf=name, he=TF.HE[name], empty=True, t0=t0, t1=t1)); continue
        s = structure(dict(w, t1=t + 1)); rng = w['h'] - w['l']
        rows.append(dict(tf=name, he=TF.HE[name], t0=t0, t1=t1, at=_iso(t0), elapsed=_r((t + 1 - t0) / (t1 - t0), 4), o=w['o'], h=w['h'], l=w['l'], px=w['c'], from_open=_p(w['o'], w['c']), up=s['up'], down=s['down'],
                         pos=_r((w['c'] - w['l']) / rng, 4) if rng > 0 else None, first=s['first'], first_he=s['first_he'], high_at=s['high_at'], low_at=s['low_at'], from_high=_p(w['h'], w['c']), from_low=_p(w['l'], w['c']),
                         fall_inside=s['fall_inside'], rise_inside=s['rise_inside'], minutes=w['n']))
    live = [r for r in rows if not r.get('empty') and r['from_open'] is not None]
    up = sum(1 for r in live if r['from_open'] > 0); dn = sum(1 for r in live if r['from_open'] < 0); hf = sum(1 for r in live if r['first'] == 'high'); lf = sum(1 for r in live if r['first'] == 'low')
    return dict(ok=True, t=t, at=_iso(t), px=px, rows=rows, agree=dict(above_open=up, below_open=dn, flat=len(live) - up - dn, high_first=hf, low_first=lf, unknown=len(live) - hf - lf, of=len(live),
                                                                         note='כמה מ-28 הנרות הנוכחיים מעל הפתיחה שלהם וכמה מתחתיה, ובכמה מהם השיא נקבע לפני השפל. תיאור של הרגע, לא תחזית.'))


# ---------------------------------------------------------------- statistics over a whole frame
def _q(x, qs=Q):
    x = np.asarray(x, np.float64); x = x[np.isfinite(x)]
    if not len(x): return None
    v = np.percentile(x, qs); return dict(n=int(len(x)), mean=_r(x.mean() * 100), **{f'p{q}': _r(a * 100) for q, a in zip(qs, v)})


def arrays(R):
    """a frame's candles (n > 0) as the measured quantities, fractions not percent. first: 1 high first, -1 low first, 0 not known."""
    k = (np.asarray(R['n']) > 0) & (np.asarray(R['o']) > 0); o, h, l, c = (np.asarray(R[f], np.float64)[k] for f in ('o', 'h', 'l', 'c')); out = dict(keep=k, o=o, h=h, l=l, c=c, up=h / o - 1, down=l / o - 1, rng=h / l - 1, body=c / o - 1,
                                                                                                                                   wick_up=h / np.maximum(o, c) - 1, wick_down=1 - l / np.minimum(o, c))
    if 'ih' in R:
        ih, il = np.asarray(R['ih'])[k], np.asarray(R['il'])[k]; t0, t1 = np.asarray(R['t0'])[k], np.asarray(R['t1'])[k]; span = np.maximum(1, t1 - t0)
        out.update(first=np.where(ih < il, 1, np.where(il < ih, -1, 0)).astype(np.int8), high_pos=(ih - t0) / span, low_pos=(il - t0) / span, t0=t0, t1=t1, ih=ih, il=il)
        first = out['first']; e1 = np.where(first == 1, h, l); e2 = np.where(first == 1, l, h)
        out.update(leg1=np.where(first == 0, np.nan, e1 / o - 1), leg2=np.where(first == 0, np.nan, e2 / e1 - 1), leg3=np.where(first == 0, np.nan, c / e2 - 1))
    for f in ('lbh', 'hbl', 'dd_in', 'ru_in', 'n', 'n_exp'):
        if f in R: out[f] = np.asarray(R[f])[k]
    return out


def wick_stats(R, name=None):
    """wicks, bodies and the order of the ends over a whole frame, and what the next candle did after a long wick. 'long' = above the
    wick's own 80th percentile over the whole history: a description, so it is marked in_sample and is not used for a decision."""
    A = arrays(R); n = len(A['o'])
    if n < 3: return dict(ok=False, n=n, why='פחות מ-3 נרות')
    g = A['body'] > 0; r = A['body'] < 0; out = dict(ok=True, tf=name, n=n, green=int(g.sum()), red=int(r.sum()), flat=int(n - g.sum() - r.sum()), up=_q(A['up']), down=_q(A['down']), range=_q(A['rng']), body=_q(A['body']), wick_up=_q(A['wick_up']), wick_down=_q(A['wick_down']),
                                             with_holes=int((A['n'] < A['n_exp']).sum()) if 'n_exp' in A else None)
    if 'first' in A and name != '1m':
        f = A['first']; kn = f != 0; hf = f == 1; lf = f == -1
        out['first'] = dict(high_first=int(hf.sum()), low_first=int(lf.sum()), unknown=int((~kn).sum()), high_first_pct=_r(hf.sum() / max(1, kn.sum()) * 100, 2),
                            green_low_first_pct=_r((lf & g).sum() / max(1, (kn & g).sum()) * 100, 2), red_high_first_pct=_r((hf & r).sum() / max(1, (kn & r).sum()) * 100, 2),
                            colour_rule_right_pct=_r(((lf & g) | (hf & r)).sum() / max(1, (kn & (g | r)).sum()) * 100, 2), note='"נר ירוק עשה קודם את השפל, נר אדום קודם את השיא": באיזה שיעור מהנרות זה נכון באמת.')
        out['high_pos_hist'] = np.histogram(A['high_pos'][kn], bins=10, range=(0, 1))[0].tolist(); out['low_pos_hist'] = np.histogram(A['low_pos'][kn], bins=10, range=(0, 1))[0].tolist()
        out['legs'] = dict(leg1=_q(np.abs(A['leg1'])), leg2=_q(np.abs(A['leg2'])), leg3=_q(np.abs(A['leg3'])), note='גודל שלוש הרגליים האמיתיות: פתיחה→קצה ראשון, קצה ראשון→קצה שני, קצה שני→סגירה.')
        out['against_before_high'] = _q(A['lbh'] / A['o'] - 1); out['for_before_low'] = _q(A['hbl'] / A['o'] - 1); out['fall_inside'] = _q(A['dd_in']); out['rise_inside'] = _q(A['ru_in'])
        out['after_first'] = {}
        for lab, m in (('high_first', hf), ('low_first', lf)):                    # the next candle after a candle that made its high (low) first
            m2 = m[:-1]; nb = A['body'][1:][m2]; out['after_first'][lab] = dict(n=int(m2.sum()), next_up_pct=_r((nb > 0).mean() * 100, 2) if m2.any() else None, next_body_mean=_r(nb.mean() * 100) if m2.any() else None, next_up=_q(A['up'][1:][m2], (50, 90)), next_down=_q(A['down'][1:][m2], (10, 50)))
    out['after_wick'] = {}; base_up = float((A['body'][1:] > 0).mean())
    for lab, w in (('long_upper', A['wick_up']), ('long_lower', A['wick_down'])):
        thr = float(np.percentile(w, 80)); m = (w >= thr)[:-1] & (thr > 0); nb = A['body'][1:][m]
        if m.sum() < 30: out['after_wick'][lab] = dict(n=int(m.sum()), verdict='לא הוכרע'); continue
        p = float((nb > 0).mean()); se = (base_up * (1 - base_up) / len(nb)) ** .5; z = (p - base_up) / se if se > 0 else 0.
        out['after_wick'][lab] = dict(n=int(m.sum()), threshold=_r(thr * 100), next_up_pct=_r(p * 100, 2), base_up_pct=_r(base_up * 100, 2), z=_r(z, 2), next_body_mean=_r(nb.mean() * 100), next_body_median=_r(np.median(nb) * 100), in_sample=True)
    return out


def context_stats(R, k=5, name=None):
    """a candle against the k candles before it (all closed when it opens): did it close above their highest high, below their lowest
    low, or inside; was its range wider or narrower than their mean. Then what the NEXT candle did, for each case."""
    A = arrays(R); n = len(A['o'])
    if n < k + 40: return dict(ok=False, n=n, k=k, why='מעט מדי נרות')
    hh = np.lib.stride_tricks.sliding_window_view(A['h'], k).max(1); ll = np.lib.stride_tricks.sliding_window_view(A['l'], k).min(1); mr = np.lib.stride_tricks.sliding_window_view(A['rng'], k).mean(1)
    i = np.arange(k, n - 1); c = A['c'][i]; state = np.where(c > hh[i - k], 1, np.where(c < ll[i - k], -1, 0)); wide = A['rng'][i] > mr[i - k]; nxt = i + 1; out = dict(ok=True, tf=name, k=k, n=int(len(i)), cases={})
    base = float((A['body'][nxt] > 0).mean())
    for lab, m in (('closed_above_prev_highs', state == 1), ('closed_below_prev_lows', state == -1), ('inside', state == 0), ('wider_than_prev', wide), ('narrower_than_prev', ~wide)):
        if m.sum() < 30: out['cases'][lab] = dict(n=int(m.sum()), verdict='לא הוכרע'); continue
        b = A['body'][nxt][m]; p = float((b > 0).mean()); se = (base * (1 - base) / len(b)) ** .5
        out['cases'][lab] = dict(n=int(m.sum()), share_pct=_r(m.mean() * 100, 2), next_up_pct=_r(p * 100, 2), z=_r((p - base) / se, 2) if se > 0 else None, next_body_mean=_r(b.mean() * 100), next_up=_q(A['up'][nxt][m], (50, 75, 90)), next_down=_q(A['down'][nxt][m], (10, 25, 50)), next_range=_q(A['rng'][nxt][m], (50, 90)))
    out['base_up_pct'] = _r(base * 100, 2); return out


@njit(cache=True)
def _seq(st, en, pos, ok, k_seen, cn, co, ch, cl, cc, ct0, ct1, po, pc, pih, pil, pn):
    g = len(st); code = np.full(g, -1, np.int64); up = np.zeros(g); dn = np.zeros(g); rc = np.zeros(g); hm = np.zeros(g, np.int8); lm = np.zeros(g, np.int8); hc = np.full(g, -1, np.int64); lc = np.full(g, -1, np.int64)
    for q in range(g):
        if not ok[q]: continue
        a = st[q]; b = en[q]; p = pos[q]
        if pn[p] == 0: continue
        bad = False
        for i in range(a, a + k_seen):
            if cn[i] == 0: bad = True
        if bad: continue
        hi = po[p]; lo = po[p]; cd = 0
        for i in range(a, a + k_seen):                                         # one mark per closed child: direction + 3 * (a new high so far) + 6 * (a new low so far)
            s = 0 if cc[i] > co[i] else (1 if cc[i] < co[i] else 2)
            if ch[i] > hi: s += 3; hi = ch[i]
            if cl[i] < lo: s += 6; lo = cl[i]
            cd = cd * 12 + s
        ref = cc[a + k_seen - 1]; mx = -1.; mn = 1e300; some = False
        for i in range(a + k_seen, b):
            if cn[i] > 0:
                some = True
                if ch[i] > mx: mx = ch[i]
                if cl[i] < mn: mn = cl[i]
        if not some: continue
        code[q] = cd; up[q] = mx / ref - 1.; dn[q] = mn / ref - 1.; rc[q] = pc[p] / ref - 1.; ts = ct1[a + k_seen - 1]; hm[q] = 1 if pih[p] < ts else 0; lm[q] = 1 if pil[p] < ts else 0
        w = max(1, ct1[a] - ct0[a]); hc[q] = (pih[p] - ct0[a]) // w; lc[q] = (pil[p] - ct0[a]) // w
    return code, up, dn, rc, hm, lm, hc, lc


def _marks(code, k):
    out = []
    for _ in range(k): s = code % 12; code //= 12; out.append('UD='[s % 3] + ('h' if (s // 3) % 2 else '') + ('l' if s >= 6 else ''))
    return ' '.join(reversed(out))


def seq_stats(P, C, parent, child, k_seen=1, min_n=30, top=40):
    """P: the parent frame's candles, C: the child frame's (child nests in parent; both whole, empty candles as rows with n = 0). For
    every parent whose children are all there: the pattern of its first k_seen children (direction, and whether each made a new high
    or a new low so far) -> what the REST of the parent did, measured from the close of child k_seen: the highest price still to
    come, the lowest, the parent's close, and whether the parent's final high / low had already been printed.
    Only closed children enter the pattern: nothing later is looked at."""
    if not TF.nests(parent, child): return dict(ok=False, why=f'{child} לא מתקנן ב-{parent}: אין רצף בנים קבוע')
    if not len(C['t0']) or not len(P['cid']) or k_seen > 6: return dict(ok=False, why='אין נרות')
    ct0 = np.ascontiguousarray(C['t0'], np.int64); ct1 = np.ascontiguousarray(C['t1'], np.int64); pid = TF.cid(ct0, parent); st = np.r_[0, np.flatnonzero(pid[1:] != pid[:-1]) + 1]; en = np.r_[st[1:], len(pid)]; cnt = en - st
    pk = np.asarray(P['cid'], np.int64); pos = np.minimum(np.searchsorted(pk, pid[st]), len(pk) - 1); okp = pk[pos] == pid[st]
    fixed = not (TF.kind(parent) in ('month', 'year') and TF.kind(child) in ('min', 'day')); exp = (np.asarray(P['t1'])[pos] - np.asarray(P['t0'])[pos]) // np.maximum(1, ct1[st] - ct0[st])
    full = okp & (cnt > k_seen) & ((cnt == exp) if fixed else (ct0[st] == np.asarray(P['t0'])[pos]) & (ct1[en - 1] == np.asarray(P['t1'])[pos]))
    f = lambda x: np.ascontiguousarray(x, np.float64); i8 = lambda x: np.ascontiguousarray(x, np.int64)
    code, up, dn, rc, hm, lm, hc, lc = _seq(i8(st), i8(en), i8(pos), np.ascontiguousarray(full), int(k_seen), i8(C['n']), f(C['o']), f(C['h']), f(C['l']), f(C['c']), ct0, ct1, f(P['o']), f(P['c']), i8(P['ih']), i8(P['il']), i8(P['n']))
    v = code >= 0; used = int(v.sum())
    if not used: return dict(ok=False, why='אין הורים שלמים עם מספיק בנים')
    base = float((rc[v] > 0).mean()); u, inv, n_u = np.unique(code[v], return_inverse=True, return_counts=True); rows = []; U, D, RC, HM, LM = up[v], dn[v], rc[v], hm[v], lm[v]
    for j in np.argsort(-n_u)[:top]:
        n = int(n_u[j])
        if n < min_n: break
        m = inv == j; p = float((RC[m] > 0).mean()); se = (base * (1 - base) / n) ** .5
        rows.append(dict(pattern=_marks(int(u[j]), k_seen), n=n, share_pct=_r(n / used * 100, 2), rest_close_up_pct=_r(p * 100, 2), z=_r((p - base) / se, 2) if se > 0 else None, rest_close_mean=_r(RC[m].mean() * 100), rest_close_median=_r(np.median(RC[m]) * 100),
                         rest_high=_q(U[m], (25, 50, 75, 90)), rest_low=_q(D[m], (10, 25, 50, 75)), high_already_made_pct=_r(HM[m].mean() * 100, 2), low_already_made_pct=_r(LM[m].mean() * 100, 2)))
    mk = int(min(64, cnt[full].max())) if full.any() else 0
    return dict(ok=True, parent=parent, child=child, k_seen=k_seen, parents=used, patterns_seen=int(len(u)), patterns_shown=len(rows), base_rest_close_up_pct=_r(base * 100, 2), rows=rows,
                high_in_child=np.bincount(np.clip(hc[v], 0, mk - 1), minlength=mk).tolist() if mk else [], low_in_child=np.bincount(np.clip(lc[v], 0, mk - 1), minlength=mk).tolist() if mk else [], in_sample=True,
                marks='U עלה, D ירד, = ללא שינוי; h שיא חדש עד כה, l שפל חדש עד כה',
                note='תיאור של כל ההיסטוריה. z הוא מרחק שיעור העליות מהבסיס בסטיות תקן, בלי תיקון לריבוי דפוסים: מה שנכנס להחלטה עובר דרך learn28 בהליכה קדימה.')


def big_parent_children(parent):
    """the child frames a parent's sequences are counted on: the default ladder's first step, and the next when it is short"""
    lad = TF.ladder(parent, 2); return [c for c in lad if TF.LEN_MIN[parent] / TF.LEN_MIN[c] <= 62][:1] or list(lad[:1])


def build(store, out_dir=None, frames=None, log=None, ks=(3, 10)):
    """the statistics of every frame, written one small file per frame under state/candlex/ (safe names) and returned as a summary.
    Heavy (it reads every minute once): the engine runs it weekly, outside the money loop."""
    import atomicio
    log = log or (lambda *a: None); t0 = time.time(); summ = dict(at=int(time.time()), frames={}); sp = store.span(); span_min = (sp['day1'] - sp['day0'] + 1) * 1440 if sp['days'] else 0; cache = {}
    def fr(name):
        if name not in cache:
            cols = ('cid', 't0', 't1', 'o', 'h', 'l', 'c', 'n', 'n_exp') + (() if name == '1m' else ('ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')); cache[name] = store.frame(name, cols=cols)
        return cache[name]
    for name in (frames or TF.NAMES):
        _checkpoint()                                            # V0.11 F3 (FB-13)
        try:
            R = fr(name); n = int((R['n'] > 0).sum()); item = dict(tf=name, he=TF.HE[name], candles=n, n_eff_rolling=_r(TF.n_eff(span_min, name), 1), verdict=TF.sample_verdict(n), wick=wick_stats(R, name))
            item['context'] = {str(k): context_stats(R, k, name) for k in ks}; item['seq'] = {}
            for ch in ([] if name == '1m' else big_parent_children(name)):
                C = fr(ch); m = int(round(TF.LEN_MIN[name] / TF.LEN_MIN[ch]))
                for k in sorted({1, 2, max(1, m // 2), max(1, m - 1)}):
                    if k < m and k <= 6: item['seq'][f'{ch}:{k}'] = seq_stats(R, C, name, ch, k)
            if out_dir: os.makedirs(out_dir, exist_ok=True); atomicio.write_json(os.path.join(out_dir, f'{TF.SAFE[name]}.json'), item, fsync=False)
            w = item['wick']; summ['frames'][name] = dict(he=TF.HE[name], candles=n, verdict=item['verdict'], range_p50=(w.get('range') or {}).get('p50'), up_p50=(w.get('up') or {}).get('p50'), down_p50=(w.get('down') or {}).get('p50'),
                                                           high_first_pct=(w.get('first') or {}).get('high_first_pct'), colour_rule_right_pct=(w.get('first') or {}).get('colour_rule_right_pct'), unknown_order=(w.get('first') or {}).get('unknown'))
            log(f'candlex {name}: {n:,} נרות')
        except Exception as e: summ['frames'][name] = dict(error=f'{type(e).__name__}: {e}'[:200])
        later = set(); todo = list(frames or TF.NAMES); [later.update([x] + big_parent_children(x)) for x in todo[todo.index(name) + 1:] if x != '1m']
        for x in [x for x in cache if x not in later]: cache.pop(x, None)
    summ['secs'] = round(time.time() - t0, 1)
    if out_dir: atomicio.write_json(os.path.join(out_dir, 'summary.json'), summ, fsync=False)
    return summ


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint()
    except Exception: pass
