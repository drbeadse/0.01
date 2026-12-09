"""9.9.24: the one registry of the 28 time frames, and the one way a candle is built.

  NAMES     1m 5m 10m 15m 30m | 1h 2h 3h 4h 6h 10h 12h | 1d 2d 3d | 1w 2w 3w | 1M 2M 4M 6M | 1Y 2Y 3Y 4Y 6Y 8Y   (UTC)
  cid       the candle of a frame that holds a minute. Minute multiples count from the epoch (10 hours and 3 hours too), days count
            from the epoch, weeks start on Monday, months and years are the calendar's: 2M = Jan-Feb, 4M = Jan-Apr, 6M = half a year,
            8Y = 2024-2031. For tfengine's nine frames the candles are tfengine's candles (tests/test_v9924a_tf28.py).
  resample  minutes -> candles with nothing averaged and nothing rounded: open = first, high = max, low = min, close = last, the volume
            is an integer sum (satoshis). Beside them, what the price did INSIDE the candle, measured and never assumed from its colour:
              ih, il   the first minute that printed the high and the low;   tie = both in one minute (their order is then not known)
              lbh      the lowest price from the candle's open until the high was printed (the minute of the high included)
              hbl      the highest price from the candle's open until the low was printed (the minute of the low included)
              dd_in    the deepest fall inside the candle from a price it had already printed (a minute's own high is not counted
                       against its own low: the order inside one minute is not known, so this is the part that is certain)
              ru_in    the largest rise inside the candle from a price it had already printed, the same way
  merge     the same candle from candles of a frame that nests in it. resample(minutes, P) == merge(resample(minutes, C), P) on every
            field, bit for bit, for every pair where C nests in P: that equality is the proof that no frame lost anything.
  rolling   windows of a frame's length that start at every child candle (no calendar border), for the statistics of the long frames,
            whose calendar candles are few; n_eff says how many windows that do not overlap the history really holds.
1m and 1M differ only by the case of one letter: SQL uses CODE (a number) and files and URLs use SAFE (m1, mo1, y1), never the name.
Nothing here reads a file, opens a socket or decides anything about money."""
import numpy as np
from numba import njit

NAMES = ('1m', '5m', '10m', '15m', '30m', '1h', '2h', '3h', '4h', '6h', '10h', '12h', '1d', '2d', '3d', '1w', '2w', '3w', '1M', '2M', '4M', '6M', '1Y', '2Y', '3Y', '4Y', '6Y', '8Y')
HE = {'1m': 'דקה', '5m': '5 דקות', '10m': '10 דקות', '15m': '15 דקות', '30m': '30 דקות', '1h': 'שעה', '2h': 'שעתיים', '3h': '3 שעות', '4h': '4 שעות', '6h': '6 שעות',
      '10h': '10 שעות', '12h': '12 שעות', '1d': 'יום', '2d': 'יומיים', '3d': '3 ימים', '1w': 'שבוע', '2w': 'שבועיים', '3w': '3 שבועות', '1M': 'חודש', '2M': 'חודשיים',
      '4M': '4 חודשים', '6M': '6 חודשים', '1Y': 'שנה', '2Y': 'שנתיים', '3Y': '3 שנים', '4Y': '4 שנים', '6Y': '6 שנים', '8Y': '8 שנים'}
_K = dict([(n, ('min', int(n[:-1]) * (60 if n[-1] == 'h' else 1))) for n in NAMES[:12]] + [(n, ('day', int(n[:-1]))) for n in NAMES[12:15]] +
          [(n, ('week', int(n[:-1]))) for n in NAMES[15:18]] + [(n, ('month', int(n[:-1]))) for n in NAMES[18:22]] + [(n, ('year', int(n[:-1]))) for n in NAMES[22:]])
CODE = {n: i for i, n in enumerate(NAMES)}                                   # the key in SQL
SAFE = {n: {'m': 'm', 'h': 'h', 'd': 'd', 'w': 'w', 'M': 'mo', 'Y': 'y'}[n[-1]] + n[:-1] for n in NAMES}     # files and URLs: 1m -> m1, 1M -> mo1, 1Y -> y1
UNSAFE = {v: k for k, v in SAFE.items()}
ALIAS = {'1mo': '1M', '1y': '1Y'}                                            # tfengine's names for the month and the year
GROUPS = (('דקות', NAMES[:5]), ('שעות', NAMES[5:12]), ('ימים', NAMES[12:15]), ('שבועות', NAMES[15:18]), ('חודשים', NAMES[18:22]), ('שנים', NAMES[22:]))
_UNIT = dict(min=1, day=1440, week=10080, month=43830, year=525960)            # nominal minutes (a month = 30.44 days, a year = 365.25 days)
LEN_MIN = {n: _K[n][1] * _UNIT[_K[n][0]] for n in NAMES}                     # nominal length, for ordering, rolling windows and n_eff
FIELDS = ('o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'ih', 'il', 'lbh', 'hbl', 'dd_in', 'ru_in')
assert len(NAMES) == 28 and len({v.lower() for v in SAFE.values()}) == 28


def name_of(x):
    """a frame from any of its spellings: its name, tfengine's alias, its safe id or its code. None when it is not a frame."""
    if isinstance(x, (int, np.integer)) and not isinstance(x, bool): return NAMES[int(x)] if 0 <= int(x) < 28 else None
    x = str(x).strip()
    if x in _K: return x
    if x in ALIAS: return ALIAS[x]
    return UNSAFE.get(x) or UNSAFE.get(x.lower())


def kind(name): return _K[name][0]


def _ym(em):
    m = (np.asarray(em, np.int64) * 60).astype('datetime64[s]').astype('datetime64[M]').astype(np.int64)        # months since 1970-01
    return 1970 + m // 12, m % 12 + 1


def cid(em, name):
    """em: epoch MINUTES (UTC) of the open of each one-minute candle. The id of the candle of `name` that holds it."""
    k, N = _K[name]; em = np.asarray(em, np.int64)
    if k == 'min': return em // N
    if k == 'day': return (em // 1440) // N
    if k == 'week': return ((em // 1440 + 3) // 7) // N                      # 1970-01-01 was a Thursday: +3 makes the week start on Monday
    y, mo = _ym(em)
    if k == 'month': return y * 12 + mo if N == 1 else (y * 12 + mo - 1) // N    # N == 1 is tfengine's id; the others start in January
    return y // N


def bounds(name, k):
    """the exact inverse of cid: the open minute and the end minute (exclusive) of candle id k"""
    kd, N = _K[name]; k = np.asarray(k, np.int64)
    if kd == 'min': return k * N, (k + 1) * N
    if kd == 'day': return k * N * 1440, (k + 1) * N * 1440
    if kd == 'week': return (k * N * 7 - 3) * 1440, ((k + 1) * N * 7 - 3) * 1440
    m0 = (k - 1 if N == 1 else k * N) if kd == 'month' else k * N * 12; step = N if kd == 'month' else N * 12
    f = lambda m: (m - 1970 * 12).astype('datetime64[M]').astype('datetime64[m]').astype(np.int64)
    return f(m0), f(m0 + step)


def nests(parent, child):
    """True when every candle of `child` lies inside exactly one candle of `parent`"""
    if parent == child: return False
    (kp, n_p), (kc, n_c) = _K[parent], _K[child]
    if kp == kc: return n_p > n_c and n_p % n_c == 0                         # 10 minutes do not nest in 15, 4 months do not nest in 6
    if LEN_MIN[child] >= LEN_MIN[parent]: return False
    if kc == 'min': return 1440 % n_c == 0                                   # 10 hours do not nest in a day (or in anything above it)
    if kc == 'day': return n_c == 1 or (kp == 'week' and (7 * n_p) % n_c == 0 and 3 % n_c == 0)   # days count from the epoch (a Thursday): only 3 days in 3 weeks line up
    return kc == 'month' and kp == 'year' and 12 % n_c == 0                  # weeks cross month and year borders


def children(parent):
    """the frames that nest in `parent`, the coarsest first"""
    return tuple(sorted((c for c in NAMES if nests(parent, c)), key=lambda c: -LEN_MIN[c]))


def parents(child):
    return tuple(p for p in NAMES if nests(p, child))


def ladder(parent, steps=3):
    """a default way down from a frame: each step is the coarsest frame that nests in the one above and is at most a third of it
    (1h -> 15m -> 5m -> 1m; 1d -> 6h -> 2h -> 30m; 1Y -> 4M -> 1M -> 1w is not possible, weeks do not nest: 1Y -> 4M -> 1M -> 1d)"""
    out = []; cur = parent
    for _ in range(steps):
        ch = [c for c in children(cur) if LEN_MIN[c] * 3 <= LEN_MIN[cur] + 1] or list(children(cur))
        if not ch: break
        cur = ch[0]; out.append(cur)
    return tuple(out)


@njit(cache=True)
def _agg(k, o, h, l, c, vs, n, nt, ih, il, lbh, hbl, dd, ru):
    """rows sorted by time, k = the parent id of each row; a row with n == 0 is an empty candle and is skipped.
    One pass; the same rules whether the rows are minutes or candles, which is what makes merge == resample."""
    m = len(k); g = 0; last = np.int64(-(2 ** 62)); seen = False
    for i in range(m):
        if n[i] > 0 and (not seen or k[i] != last): g += 1; last = k[i]; seen = True
    K = np.empty(g, np.int64); O = np.empty(g); H = np.empty(g); L = np.empty(g); C = np.empty(g); V = np.zeros(g, np.int64); N = np.zeros(g, np.int64); NT = np.zeros(g, np.int64)
    IH = np.empty(g, np.int64); IL = np.empty(g, np.int64); LB = np.empty(g); HB = np.empty(g); DD = np.empty(g); RU = np.empty(g)
    j = -1; seen = False; last = np.int64(-(2 ** 62))
    for i in range(m):
        if n[i] <= 0: continue
        if not seen or k[i] != last:
            j += 1; last = k[i]; seen = True
            K[j] = k[i]; O[j] = o[i]; H[j] = h[i]; L[j] = l[i]; IH[j] = ih[i]; IL[j] = il[i]; LB[j] = lbh[i]; HB[j] = hbl[i]; DD[j] = dd[i]; RU[j] = ru[i]
        else:
            d = 1. - l[i] / H[j]                                             # this row's low against the highest price before this row
            if d > DD[j]: DD[j] = d
            if dd[i] > DD[j]: DD[j] = dd[i]
            r = h[i] / L[j] - 1.                                             # this row's high against the lowest price before this row
            if r > RU[j]: RU[j] = r
            if ru[i] > RU[j]: RU[j] = ru[i]
            ph = H[j]; pl = L[j]
            if h[i] > ph: H[j] = h[i]; IH[j] = ih[i]; LB[j] = min(pl, lbh[i])    # strictly higher: the FIRST print of the high is kept
            if l[i] < pl: L[j] = l[i]; IL[j] = il[i]; HB[j] = max(ph, hbl[i])
        C[j] = c[i]; V[j] += vs[i]; N[j] += n[i]; NT[j] += nt[i]
    return K, O, H, L, C, V, N, NT, IH, IL, LB, HB, DD, RU


def _pack(name, r):
    K, O, H, L, C, V, N, NT, IH, IL, LB, HB, DD, RU = r; t0, t1 = bounds(name, K)
    return dict(cid=K, t0=t0, t1=t1, o=O, h=H, l=L, c=C, vs=V, n=N, n_trade=NT, n_exp=t1 - t0, ih=IH, il=IL, tie=(IH == IL).astype(np.int8), lbh=LB, hbl=HB, dd_in=DD, ru_in=RU)


def _f(x): return np.ascontiguousarray(x, np.float64)
def _i(x): return np.ascontiguousarray(x, np.int64)


def minute_rows(em, o, h, l, c, vs, flag=None):
    """the minutes as candles of one minute: the same fields a candle has. Inside one minute the order of the high and the low is not
    known, so ih == il (a tie), lbh is the minute's own low, hbl its own high, and the certain fall and rise are from its open."""
    em = _i(em); o, h, l, c = _f(o), _f(h), _f(l), _f(c); nt = np.ones(len(em), np.int64) if flag is None else (np.asarray(flag) == 0).astype(np.int64)
    return dict(cid=em, t0=em, t1=em + 1, o=o, h=h, l=l, c=c, vs=_i(vs), n=np.ones(len(em), np.int64), n_trade=nt, n_exp=np.ones(len(em), np.int64),
                ih=em, il=em, tie=np.ones(len(em), np.int8), lbh=l.copy(), hbl=h.copy(), dd_in=1. - l / o, ru_in=h / o - 1.)


def resample(em, o, h, l, c, vs, name, flag=None):
    """one-minute candles (sorted, epoch minutes) -> the candles of `name`. flag: 0 = a minute with trades (counted in n_trade)."""
    if name == '1m': return minute_rows(em, o, h, l, c, vs, flag)
    return merge(minute_rows(em, o, h, l, c, vs, flag), name)


def merge(rows, name):
    """candles (or minutes) of a frame that nests in `name` -> the candles of `name`. Empty candles (n == 0) are skipped."""
    if not len(rows['t0']): return _pack(name, tuple(np.empty(0, np.int64 if i in (0, 5, 6, 7, 8, 9) else np.float64) for i in range(14)))
    return _pack(name, _agg(_i(cid(rows['t0'], name)), _f(rows['o']), _f(rows['h']), _f(rows['l']), _f(rows['c']), _i(rows['vs']), _i(rows['n']), _i(rows['n_trade']),
                            _i(rows['ih']), _i(rows['il']), _f(rows['lbh']), _f(rows['hbl']), _f(rows['dd_in']), _f(rows['ru_in'])))


def group(rows, k):
    """candles (or minutes), sorted by time, grouped by any key k that does not decrease (a window that is not a calendar candle,
    candles anchored to a parent's open, one candle for a whole span): the same rules, the same fields, without ids and borders."""
    if not len(rows['o']): z = np.empty(0); zi = np.empty(0, np.int64); return dict(k=zi, o=z, h=z, l=z, c=z, vs=zi, n=zi, n_trade=zi, ih=zi, il=zi, tie=np.empty(0, np.int8), lbh=z, hbl=z, dd_in=z, ru_in=z)
    K, O, H, L, C, V, N, NT, IH, IL, LB, HB, DD, RU = _agg(_i(k), _f(rows['o']), _f(rows['h']), _f(rows['l']), _f(rows['c']), _i(rows['vs']), _i(rows['n']), _i(rows['n_trade']), _i(rows['ih']), _i(rows['il']),
                                                             _f(rows['lbh']), _f(rows['hbl']), _f(rows['dd_in']), _f(rows['ru_in']))
    return dict(k=K, o=O, h=H, l=L, c=C, vs=V, n=N, n_trade=NT, ih=IH, il=IL, tie=(IH == IL).astype(np.int8), lbh=LB, hbl=HB, dd_in=DD, ru_in=RU)


def fill_empty(rows, name, prev_close=None, k_from=None, k_to=None):
    """a candle with no minute at all is kept as a row: n = 0, the four prices = the close before it, volume 0, ih = il = -1.
    Then every frame holds every candle between its first and its last, and a hole in the source can be counted, not guessed.
    k_from: also fill from this candle id (only when prev_close, the close before it, is known). k_to: fill until this id (inclusive)."""
    K = rows['cid']; lo = int(K[0]) if len(K) else None; hi = int(K[-1]) if len(K) else None
    if k_from is not None and prev_close is not None: lo = int(k_from) if lo is None else min(lo, int(k_from))
    if k_to is not None and lo is not None: hi = int(k_to) if hi is None else max(hi, int(k_to))
    if lo is None or hi is None or hi < lo or hi - lo + 1 == len(K): return rows
    full = np.arange(lo, hi + 1, dtype=np.int64); pos = (K - lo).astype(np.int64); has = np.zeros(len(full), bool); has[pos] = True
    src = np.maximum.accumulate(np.where(has, np.arange(len(full)), -1))     # the last real candle at or before each id (-1 = none yet)
    cl = np.full(len(full), np.nan); cl[pos] = rows['c']; pc = np.where(src >= 0, cl[np.maximum(src, 0)], np.nan if prev_close is None else float(prev_close))
    t0, t1 = bounds(name, full); out = dict(cid=full, t0=t0, t1=t1, n_exp=t1 - t0)
    for f in ('o', 'h', 'l', 'c', 'lbh', 'hbl'): a = pc.copy(); a[pos] = rows[f]; out[f] = a
    for f in ('dd_in', 'ru_in'): a = np.zeros(len(full)); a[pos] = rows[f]; out[f] = a
    for f in ('vs', 'n', 'n_trade'): a = np.zeros(len(full), np.int64); a[pos] = rows[f]; out[f] = a
    for f in ('ih', 'il'): a = np.full(len(full), -1, np.int64); a[pos] = rows[f]; out[f] = a
    a = np.zeros(len(full), np.int8); a[pos] = rows['tie']; out['tie'] = a
    return out


@njit(cache=True)
def _roll(o, h, l, c, n, ih, il, lbh, hbl, dd, ru, w, step):
    m = len(o); g = max(0, (m - w) // step + 1)
    O = np.empty(g); H = np.empty(g); L = np.empty(g); C = np.empty(g); IH = np.empty(g, np.int64); IL = np.empty(g, np.int64); LB = np.empty(g); HB = np.empty(g); DD = np.empty(g); RU = np.empty(g)
    A = np.empty(g, np.int64); NN = np.zeros(g, np.int64)
    for j in range(g):
        a = j * step; A[j] = a; first = True
        for i in range(a, a + w):
            if n[i] <= 0: continue
            NN[j] += n[i]
            if first:
                first = False; O[j] = o[i]; H[j] = h[i]; L[j] = l[i]; IH[j] = ih[i]; IL[j] = il[i]; LB[j] = lbh[i]; HB[j] = hbl[i]; DD[j] = dd[i]; RU[j] = ru[i]
            else:
                d = 1. - l[i] / H[j]
                if d > DD[j]: DD[j] = d
                if dd[i] > DD[j]: DD[j] = dd[i]
                r = h[i] / L[j] - 1.
                if r > RU[j]: RU[j] = r
                if ru[i] > RU[j]: RU[j] = ru[i]
                ph = H[j]; pl = L[j]
                if h[i] > ph: H[j] = h[i]; IH[j] = ih[i]; LB[j] = min(pl, lbh[i])
                if l[i] < pl: L[j] = l[i]; IL[j] = il[i]; HB[j] = max(ph, hbl[i])
            C[j] = c[i]
        if first: O[j] = np.nan; H[j] = np.nan; L[j] = np.nan; C[j] = np.nan; IH[j] = -1; IL[j] = -1; LB[j] = np.nan; HB[j] = np.nan; DD[j] = 0.; RU[j] = 0.
    return A, NN, O, H, L, C, IH, IL, LB, HB, DD, RU


def rolling(rows, width, step=1):
    """windows of `width` consecutive candles of `rows`, one starting every `step` candles: the same fields as a candle, built by the
    same rules. rows must hold every candle (fill_empty). Windows with no minute at all come back with nan prices and n == 0."""
    width = int(width); step = max(1, int(step))
    if len(rows['t0']) < width or width < 1: return dict(t0=np.empty(0, np.int64), t1=np.empty(0, np.int64), n=np.empty(0, np.int64), o=np.empty(0), h=np.empty(0), l=np.empty(0), c=np.empty(0),
                                                           ih=np.empty(0, np.int64), il=np.empty(0, np.int64), tie=np.empty(0, np.int8), lbh=np.empty(0), hbl=np.empty(0), dd_in=np.empty(0), ru_in=np.empty(0))
    A, NN, O, H, L, C, IH, IL, LB, HB, DD, RU = _roll(_f(rows['o']), _f(rows['h']), _f(rows['l']), _f(rows['c']), _i(rows['n']), _i(rows['ih']), _i(rows['il']), _f(rows['lbh']), _f(rows['hbl']),
                                                      _f(rows['dd_in']), _f(rows['ru_in']), width, step)
    t0 = np.asarray(rows['t0'], np.int64)[A]; t1 = np.asarray(rows['t1'], np.int64)[A + width - 1]
    return dict(t0=t0, t1=t1, n=NN, o=O, h=H, l=L, c=C, ih=IH, il=IL, tie=((IH == IL) & (IH >= 0)).astype(np.int8), lbh=LB, hbl=HB, dd_in=DD, ru_in=RU)


def n_eff(span_min, name):
    """how many windows of the frame's length that do not overlap fit in the history: the honest sample size of a rolling statistic"""
    return float(span_min) / LEN_MIN[name] if span_min and span_min > 0 else 0.


def sample_verdict(n):
    """what a sample of n independent candles or windows may be used for (written before any result: research_9.9.24/PREREG.md)"""
    return 'נמדד' if n >= 30 else 'מדווח בלבד' if n >= 10 else 'לא הוכרע'


def table():
    """the registry as rows, for the pages and the export"""
    return [dict(name=n, he=HE[n], code=CODE[n], safe=SAFE[n], kind=_K[n][0], units=_K[n][1], minutes=LEN_MIN[n], children=list(children(n)), ladder=list(ladder(n)),
                 group=next(g for g, ns in GROUPS if n in ns)) for n in NAMES]
