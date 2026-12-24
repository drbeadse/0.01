"""research_V0.12 batch CM: the compiled kernels, the data layer and the statistics that b_cm.py runs (PREREG.md section 8, 2.5, 2.7, 2.8).

The statistics are L2's own functions, imported: l2_c1_frames (candle_depths, cmq_losses, daily, forecast_family, event_family, episodes),
l2_c2_frames (ratio_family: the event-weighted estimate of CM-c), l2_c1_gates.Family (the conditions of the pass rules), l2_c2_gates.family_tests
(Holm, max-t, pooled). What L2 wrote for synthetic worlds and does not fit real minutes is wrapped here, and tests_b/test_cm.py shows that the
wrapper equals it where both apply:

  blocks       l2_c1_frames.hour_blocks with the minute's own open (in L2's worlds a minute opens at the close before it), hours or days
  events       l2_c1_frames.cmr_events with the minute's own open for the candle's open and for the entry price; entry lag 2 (L12) or 1 (reading)
  losses       l2_c1_frames.cmq_losses for origins once a day (the 1w readout); the hourly members use L2's function itself
  day_inputs   l2_c1_frames.daily_inputs from lib's sigma-hat and closes (engine closes, 2.2)

Time axis: days since 2013-01-01 (l2_c1_frames.D0), 1,440 minutes each, prices as natural logs; index AE = 2025-12-09 = the first S3 day."""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
from numba import njit
import lib, lib_stats as LS
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_frames as F, l2_c1_gates as G, l2_c2_frames as FR, l2_c2_gates as K

D0, AE, A3, A16, A17, A18, A22, NSC, ND = F.D0, F.AE, F.A3, F.A16, F.A17, F.A18, F.A22, F.NSC, F.ND
SCR = slice(A18, AE); MOVE = F.MOVE; Z_SCREEN = ('S1i', 'S2'); WIN = {'screen': SCR, 'S1i': slice(A18, A22), 'S2': slice(A22, AE), 'S3': slice(AE, A3)}
YEARS = range(2018, 2026); B_DRAWS = 5000; HALF_DEFAULT = 2.2                          # 2.6: the half-spread in bp where none is measured


# ------------------------------------------------------------------ minutes on the day axis
def minutes(day0, day1, src='bitstamp', splice=None, start=None):
    """log open, high, low, close and 'has a trade' of the days [day0, day1) (indices of the day axis) as arrays that start at day0. A missing minute gets the
    close before it and no trade. splice: arrays of the same shape whose values stand before the first minute of `src` (Binance: Bitstamp's burn-in),
    moved by a constant so that no jump enters; start: the first day read from `src`. Read year by year: the raw rows of the whole span would need 1 GB"""
    n = (day1 - day0) * 1440; a = {k: np.full(n, np.nan) for k in ('o', 'h', 'l', 'c')}; tr = np.zeros(n, bool); seen = 0; st = lib.store()
    for y in range(day0 if start is None else start, day1, 365):
        x = min(y + 365, day1); M = st.m1(D0 + y, D0 + x) if src == 'bitstamp' else st.alt(src, D0 + y, D0 + x); em = np.asarray(M['em'], np.int64)
        if not len(em): continue
        i = em - (D0 + day0) * 1440; seen += len(np.unique(i)); tr[i] = np.asarray(M['flag']) == 0 if 'flag' in M else np.asarray(M['vs']) > 0
        for k in a: a[k][i] = np.log(np.asarray(M[k], float))
    has = np.isfinite(a['c'])
    if not has.any(): return None
    f = int(np.argmax(has)); j = np.maximum.accumulate(np.where(has, np.arange(n), -1)); c = a['c'][np.maximum(j, f)]; hole = ~has
    for k in a: a[k][hole] = c[hole]
    if splice is not None: d = a['o'][f] - splice['lo'][f]; [np.copyto(a[k][:f], splice['l' + k][:f] + d) for k in a]; tr[:f] = splice['tr'][:f]
    return dict(lo=a['o'], lh=a['h'], ll=a['l'], lc=a['c'], tr=tr, first=f, missing=int(n - f - seen))

def on_axis(series, nd):
    """a daily series of lib (index = UTC days) as an array on the day axis; a day without a value takes the last one before it"""
    d = np.asarray(lib.epoch_day(series.index), np.int64) - D0; v = np.asarray(series, float); out = np.full(nd, np.nan); k = (d >= 0) & (d < nd); out[d[k]] = v[k]
    before = v[d < 0]; carry = before[-1] if len(before) else np.nan; j = np.maximum.accumulate(np.where(np.isfinite(out), np.arange(nd), -1)); return np.where(j >= 0, out[np.maximum(j, 0)], carry)

def t20(ldc):
    """T20 of day d: the sign of ln C(d-1) - ln C(d-21), closes up to the day before (L10); no difference counts as down, as in l2_c1_frames"""
    s = np.zeros(len(ldc), np.int64); s[21:] = np.where(ldc[20:-1] > ldc[:-21], 1, -1); return s

def t12(ldc):
    """T12 of day d: the sign of ln C(w-1) - ln C(w-13), w the Monday week of d, weekly close = the engine close of the week's Sunday; constant inside a week.
    Day 0 (2013-01-01) is a Tuesday"""
    d = np.arange(len(ldc)); m = d - (d + 1) % 7; s = np.zeros(len(ldc), np.int64); k = m >= 85; s[k] = np.where(ldc[m[k] - 1] > ldc[m[k] - 85], 1, -1); return s

def rv5_is_whole(x, last):
    """stop when lib's RV5 file ends before day `last` or holds an unfinished row. lib writes it without a temporary name, so a killed run can leave a cut one, and
    on_axis would carry the sigma-hat of its last day over the days that are missing"""
    d = np.asarray(lib.epoch_day(x.index), np.int64) - D0
    if not (len(d) and d[-1] >= last and (np.diff(d) == 1).all() and np.isfinite(x.to_numpy(float)).all()): raise RuntimeError(f"the file cache/{lib.rv_cache_name('rv5')} does not hold every day up to {np.datetime64(int(D0 + last), 'D')}: it is cut (a run killed while lib wrote it) or older than the store. Every start stops here until the file is removed; lib then builds it again")

def day_inputs(nd, key, kind='engine'):
    """for every day d of the axis: hv = sigma-hat^2 for d, known at the end of d - 1 (2.5: EWMA 0.94 until the first har5_cal_bc forecast), T20 and T12, from the
    daily closes `kind`. The loaders of lib end where S3 allows; days without inputs yet are NaN or 0"""
    c = lib.daily_close(kind); last = int(lib.epoch_day(c.index[-1:])[0]) - D0; rv5_is_whole(lib.rv5_daily(), min(last, nd - 2)); s, sw = lib.sigma_hat(c, lib.har_benchmark(1, 'rv5', True, key=key)); a = on_axis(s, nd); hv = np.full(nd, np.nan); hv[1:] = a[:-1] ** 2
    ldc = np.log(on_axis(c, nd)); hv[last + 2:] = np.nan; u, v = t20(ldc), t12(ldc); u[last + 2:] = 0; v[last + 2:] = 0; return dict(hv=hv, t20=u, t12=v, switch=str(sw.date()), last=last)


# ------------------------------------------------------------------ CMQ
@njit(cache=False)
def blocks(lo, lh, ll, size):
    """l2_c1_frames.hour_blocks with the minute's own open, for blocks of `size` minutes: high, low, the largest certain fall and rise inside (tf28's dd_in and
    ru_in in log units: a minute gives its open against its low and its high; merging uses the high or low printed before the minute)"""
    n = len(lo) // size; H = np.empty(n); L = np.empty(n); D = np.empty(n); U = np.empty(n)
    for i in range(n):
        h = -np.inf; l = np.inf; dd = 0.; ru = 0.
        for m in range(i * size, i * size + size):
            a = lo[m] - ll[m]; b = lh[m] - lo[m]
            if h - ll[m] > a: a = h - ll[m]
            if lh[m] - l > b: b = lh[m] - l
            if a > dd: dd = a
            if b > ru: ru = b
            if lh[m] > h: h = lh[m]
            if ll[m] < l: l = ll[m]
        H[i] = h; L[i] = l; D[i] = dd; U[i] = ru
    return H, L, D, U

@njit(cache=False)
def losses(dd, ru, sig, st, W_, per, a17, a18, every, taus):
    """l2_c1_frames.cmq_losses for origins that start `per` times a day (24: that function; 1: the 1w readout, one start a day), W_ origins long.
    While a state has no closed candle yet its conditional quantiles do not exist: the loss of cond is NaN there"""
    n = len(dd); q = len(taus); lc = np.full(n, np.nan); lb = np.full(n, np.nan); y1 = np.empty(n); y2 = np.empty(n)
    for i in range(n): z = sig[i // per]; y1[i] = dd[i] / z; y2[i] = ru[i] / z
    R_ = a18 * per; a = a17 * per; Q = np.empty((4, q))
    while R_ < n:
        hi = R_ - W_ + 1; up = np.empty(hi - a, np.bool_)                                    # origins whose candle closed by R_
        for i in range(a, hi): up[i - a] = st[i // per] > 0
        x1 = y1[a:hi]; x2 = y2[a:hi]
        for k, x in enumerate((np.sort(x1), np.sort(x1[up]), np.sort(x2), np.sort(x2[~up]))):
            if len(x): F._quant(x, len(x), taus, Q[k])
            else: Q[k] = np.nan
        for i in range(R_, min(R_ + every * per, n)):
            u = st[i // per] > 0; y = y1[i] if u else y2[i]; k = 0 if u else 2; s0 = 0.; s1 = 0.
            for t in range(q):
                e = y - Q[k, t]; s0 += taus[t] * e if e >= 0 else (taus[t] - 1.) * e
                e = y - Q[k + 1, t]; s1 += taus[t] * e if e >= 0 else (taus[t] - 1.) * e
            lb[i] = s0 / q; lc[i] = s1 / q
        R_ += every * per
    return lc, lb

def daily_starts(x, L):
    """l2_c1_frames.daily for one origin a day (L days long): the value per day and per phase (day mod L), NaN where the candle would cross a window's end"""
    v = np.full(ND, np.nan); m = min(ND, len(x)); v[:m] = x[:m]
    for a, b in F.WINDOWS.values(): v[b - L + 1:b] = np.nan
    return v, np.array([np.where(np.arange(ND) % L == k, v, np.nan) for k in range(L)])

def cmq_series(P, hv, st, hours, partial=False):
    """per member the daily differential blind - cond, the daily benchmark loss, both per phase, and the per-origin dispersion. hours: 4, 12, 24 (hourly starts) or 168
    (daily starts: the phase grid of 2.2 for a week). partial: allow days on which a state has no closed candle yet (T12); gap marks them"""
    sig = np.sqrt(hv); H = blocks(P['lo'], P['lh'], P['ll'], 60); out = []
    for h in hours:
        if h < 168:
            t = F.candle_depths(*H, h), sig * math.sqrt(h / 24.); a, b = losses(*t[0], t[1], st, h, 24, A17, A18, F.REFIT, F.TAUS) if partial else F.cmq_losses(*t[0], t[1], st, h, A17, A18, F.REFIT, F.TAUS); x = b - a; d, dp = F.daily(x, h, h); l, lp = F.daily(b, h, h)
        else:
            w = h // 24; a, b = losses(*F.candle_depths(*blocks(P['lo'], P['lh'], P['ll'], 1440), w), sig * math.sqrt(w), st, w, 1, A17, A18, F.REFIT, F.TAUS); x = b - a; d, dp = daily_starts(x, w); l, lp = daily_starts(b, w)
        per = 24 if h < 168 else 1; gap = np.zeros(ND, bool); gap[np.flatnonzero(np.isnan(a) & np.isfinite(b)) // per] = True; k = np.flatnonzero(np.isfinite(x)); k = k[(k >= A18 * per) & (k < AE * per)]; e = len(k) > 1
        out.append(dict(D=d, L=l, DP=dp, LP=lp, gap=gap, sd=float(x[k].std(ddof=1)) if e else math.nan, loss=float(b[k].mean()) if e else math.nan))                 # the dispersion of l2_c2_frames.forecast_stats: per-origin SD over the mean benchmark loss
    return out

def quantile_table(P, hv, st, h, end=AE):
    """the 19 quantiles of the counter-move's depth over sigma-hat_P per state from the candles of 2017-01-01..end that have closed: what `cond` would forecast next"""
    H = blocks(P['lo'], P['lh'], P['ll'], 60); dd, ru = F.candle_depths(*H, h); i = np.arange(A17 * 24, end * 24 - h + 1); z = np.sqrt(hv[i // 24] * h / 24.); up = st[i // 24] > 0
    a, b = dd[i][up] / z[up], ru[i][~up] / z[~up]; return [dict(tau=float(t), fall_inside_a_rise=float(x), rise_inside_a_fall=float(y)) for t, x, y in zip(F.TAUS, np.quantile(a, F.TAUS), np.quantile(b, F.TAUS))], len(a), len(b)


# ------------------------------------------------------------------ CMR
@njit(cache=False)
def events(lo, lh, ll, lc, sig, st, LM, step, a17, a18, nd, last, move, lag):
    """l2_c1_frames.cmr_events with the minute's own open: o = the open of the candle's first minute, entry = the open of minute tau + lag (2: the first minute that
    an order decided at tau + 1 can reach, L12; 1: the zero-latency reading). Per state of the candle's day (0 up, 1 down), day and phase the sums over the
    events of y less its control, of the same in basis points, of sigma_rem, and the counts; and per day of the candle's start the events without an entry
    inside their candle (drop) and those without a control yet (early: no candle of their state and decile has closed; they are left out too).
    The event's day is the UTC day of its decision (minute t0 + tau + 1); state, sigma-hat and control are those known at t0 (L10); the control is the
    expanding mean of the same quantity over all minutes of the same state and decile of elapsed time, over candles that started up to day d - 2, so
    that every one of them has closed; last[d]: the candles of a window's last day must close inside it"""
    np_ = LM // step; Y = np.zeros((2, nd, np_)); B = np.zeros((2, nd, np_)); G_ = np.zeros((2, nd, np_)); N = np.zeros((2, nd, np_)); drop = np.zeros((2, nd)); early = np.zeros((2, nd))
    cs = np.zeros((2, 10)); cn = np.zeros((2, 10)); ps = np.zeros((2, 10)); pn = np.zeros((2, 10)); ns = np.zeros((2, 10)); nn = np.zeros((2, 10))
    w = np.zeros(LM); dec = np.empty(LM, np.int64); n = len(lc); lu = math.log(1. + move); ld = math.log(1. - move)
    for m in range(LM):
        dec[m] = m * 10 // LM
        if m <= LM - 1 - lag: w[m] = 1. / math.sqrt((LM - m - lag) / 1440.)
    for d in range(a17, nd):
        up = st[d] > 0; s = 0 if up else 1; ns[:] = 0.; nn[:] = 0.; z = sig[d]
        for q in range(1440 // step):
            t0 = d * 1440 + q * step; t1 = t0 + LM
            if t1 > n: break
            e = lc[t1 - 1]
            for m in range(LM - lag): ns[s, dec[m]] += w[m] * (e - lo[t0 + m + lag]); nn[s, dec[m]] += 1.
            if d >= a18 and not (last[d] and t1 > (d + 1) * 1440):
                o = lo[t0]; tau = -1
                if up:
                    for m in range(LM):
                        if ll[t0 + m] <= o + ld: tau = m; break
                else:
                    for m in range(LM):
                        if lh[t0 + m] >= o + lu: tau = m; break
                if tau >= 0:
                    if tau > LM - 1 - lag: drop[s, d] += 1.
                    elif cn[s, dec[tau]] > 0.:
                        g = dec[tau]; r = e - lo[t0 + tau + lag]; y = w[tau] * r / z - cs[s, g] / cn[s, g]; sr = z / w[tau]; k = (q * step % LM) // step; e_ = (t0 + tau + 1) // 1440
                        Y[s, e_, k] += y; B[s, e_, k] += y * sr * 1e4; G_[s, e_, k] += sr; N[s, e_, k] += 1.
                    else: early[s, d] += 1.
        cs += ps; cn += pn; ps[:] = ns / z; pn[:] = nn
    return Y, B, G_, N, drop, early

FRAMES = {1: (60, 5), 4: (240, 60), 24: (1440, 60)}                                       # hours of the candle: (minutes, minutes between the phases of 2.2)

def cmr_events(P, hv, st, hours, lag=2, nd=ND):
    LM, step = FRAMES[hours]; return events(P['lo'], P['lh'], P['ll'], P['lc'], np.sqrt(hv), st, LM, step, A17, A18, nd, F.LAST[:nd], MOVE, lag)

def cmr_arm(ev, side):
    """one arm's day sums from `events` on the whole day axis: R-up (side 1) = the candles in a down state, F-down (-1) = those in an up state"""
    s = 1 if side > 0 else 0; full = lambda x: np.concatenate([x, np.zeros((ND - len(x), *x.shape[1:]))]); Y, B, G_, N, dr, ea = (full(x[s]) for x in ev); return dict(Y=Y.sum(1), K=N.sum(1), YP=Y.T.copy(), KP=N.T.copy(), B=B.sum(1), G=G_.sum(1), drop=dr, early=ea)


# ------------------------------------------------------------------ the within-candle shuffled-minute benchmark (2.5), CMD-Q1 and CMD-Q3
@njit(cache=False)
def candles(lo, lh, ll, lc, tr, hv, st, cum, ver, LM, step, a17, a18, ae, last, move, tt):
    """per candle (index (d - a17) x phases of a day + phase) of the screen span that closes inside its window: state (1 up, 2 down, 0 not used); hit: the
    counter-move event of CMD-Q1; fill, reach: CMD-Q3's resting buy at o(1 - x), placed at t0 and so live from minute t0 + 1 (L12), fills in the first
    minute with a trade whose low is below it by the trade-through tt (L4); reach: a later minute with a trade whose high is above fill x (1 + x) by tt
    (L5); p1, p3: the two-barrier benchmark of both (the first-passage probability of a driftless Brownian motion, sigma-hat x intraday profile)"""
    q = 1440 // step; n = (ae - a17) * q; use = np.zeros(n, np.uint8); hit = np.zeros(n, np.uint8); fill = np.zeros(n, np.uint8); reach = np.zeros(n, np.uint8); p1 = np.zeros(n); p3 = np.zeros(n)
    lu = math.log(1. + move); ld = math.log(1. - move); tl = math.log(1. - tt); th = math.log(1. + tt)
    for d in range(a18, ae):
        up = st[d] > 0
        for j in range(q):
            t0 = d * 1440 + j * step; t1 = t0 + LM
            if last[d] and t1 > (d + 1) * 1440: break
            i = (d - a17) * q + j; use[i] = 1 if up else 2; o = lo[t0]; e = j * step
            for m in range(LM):
                if (up and ll[t0 + m] <= o + ld) or (not up and lh[t0 + m] >= o + lu): hit[i] = 1; break
            v = hv[d] * (cum[ver[d], e + LM] - cum[ver[d], e]); p1[i] = math.erfc((-ld if up else lu) / math.sqrt(2. * v)); f = -1; b = o + ld
            for m in range(1, LM):
                if tr[t0 + m] and ll[t0 + m] <= b + tl: f = m; break
            if f >= 0:
                fill[i] = 1; v = hv[d] * (cum[ver[d], e + LM] - cum[ver[d], e + f + 1]); p3[i] = math.erfc((lu + th) / math.sqrt(2. * v)) if v > 0. else 0.
                for m in range(f + 1, LM):
                    if tr[t0 + m] and lh[t0 + m] >= b + lu + th: reach[i] = 1; break
    return use, hit, fill, reach, p1, p3

@njit(cache=False)
def _mix(x):
    x = (x ^ (x >> np.uint64(30))) * np.uint64(0xbf58476d1ce4e5b9); x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94d049bb133111eb); return x ^ (x >> np.uint64(31))

@njit(cache=False)
def shuffled(lo, lh, ll, lc, tr, sig, st, LM, step, a17, a18, ae, last, move, tt, seed, p0, p1, cmr):
    """the statistics of `candles` and, with cmr, of `events` (lag 2) on candles whose minutes are put in a random order (2.5; R50's lesson): permutations p0..p1
    of every candle. A minute moves as a whole (its gap from the close before it, its body, its reach above and below its open, 'has a trade'); the gap
    in front of the candle's first minute lies outside the candle and counts as 0, so the open-to-close move and the distribution of the minutes stay and only
    their order goes. The order of permutation p of a candle depends on (seed, p, t0) alone, so blocks of permutations can run apart. Returns per candle
    how many permutations hit, filled and reached; with cmr per permutation, state and window (S1i, S2) the sums of y less its control (the
    control of the same permutation) and the counts"""
    q = 1440 // step; n = (ae - a17) * q; hit = np.zeros(n, np.uint16); fill = np.zeros(n, np.uint16); reach = np.zeros(n, np.uint16); T = np.zeros((p1 - p0, 2, 2, 2)); np_ = p1 - p0
    cs = np.zeros((np_, 2, 10)); cn = np.zeros((2, 10)); ps = np.zeros((np_, 2, 10)); pn = np.zeros((2, 10)); ns = np.zeros((np_, 2, 10)); nn = np.zeros((2, 10)); acc = np.empty(10)
    lu = math.log(1. + move); ld = math.log(1. - move); tl = math.log(1. - tt); th = math.log(1. + tt); w = np.zeros(LM); dec = np.empty(LM, np.int64)
    a = np.empty(LM); b = np.empty(LM); u = np.empty(LM); v = np.empty(LM); k = np.empty(LM, np.int64); op = np.empty(LM); gold = np.uint64(0x9e3779b97f4a7c15); low32 = np.uint64(0xffffffff); s32 = np.uint64(32)
    for m in range(LM):
        dec[m] = m * 10 // LM
        if m <= LM - 3: w[m] = 1. / math.sqrt((LM - m - 2) / 1440.)
    for d in range(a17 if cmr else a18, ae):
        up = st[d] > 0; s = 0 if up else 1; z = sig[d]; ns[:] = 0.; nn[:] = 0.; win = 0 if d < A22 else 1
        for j in range(q):
            t0 = d * 1440 + j * step; t1 = t0 + LM; i = (d - a17) * q + j; ok = d >= a18 and not (last[d] and t1 > (d + 1) * 1440)
            if t1 > len(lc) or (not ok and not cmr): break
            for m in range(LM):
                h = t0 + m; a[m] = lo[h] - lc[h - 1] if m else 0.; b[m] = lc[h] - lo[h]; u[m] = lh[h] - lo[h]; v[m] = ll[h] - lo[h]
            e = lc[t1 - 1] - lo[t0]
            if cmr:
                for m in range(LM - 2): nn[s, dec[m]] += 1.
            for p in range(np_):
                r = _mix(np.uint64(seed) * gold + _mix(np.uint64(p0 + p) * gold + _mix(np.uint64(t0)))); x = 0.; tau = -1; f = -1; got = False; acc[:] = 0.
                for m in range(LM): k[m] = m
                for m in range(LM):
                    r += gold; g = m + np.int64(((_mix(r) >> s32) * np.uint64(LM - m)) >> s32); c = k[g]; k[g] = k[m]; k[m] = c                # the next minute of the random order
                    x += a[c]; op[m] = x
                    if cmr and m >= 2: acc[dec[m - 2]] += w[m - 2] * (e - x)
                    if ok:
                        if tau < 0 and ((up and x + v[c] <= ld) or (not up and x + u[c] >= lu)): tau = m
                        if f < 0:
                            if m > 0 and tr[t0 + c] and x + v[c] <= ld + tl: f = m
                        elif not got and tr[t0 + c] and x + u[c] >= ld + lu + th: got = True
                        if not cmr and tau >= 0 and got: break
                    x += b[c]
                if cmr:
                    for g in range(10): ns[p, s, g] += acc[g]
                if ok:
                    if tau >= 0: hit[i] += 1
                    if f >= 0: fill[i] += 1
                    if got: reach[i] += 1
                    if cmr and 0 <= tau <= LM - 3 and cn[s, dec[tau]] > 0.: T[p, s, win, 0] += w[tau] * (e - op[tau + 2]) / z - cs[p, s, dec[tau]] / cn[s, dec[tau]]; T[p, s, win, 1] += 1.
        cs += ps; cn += pn; ps[:] = ns / z; pn[:] = nn
    return hit, fill, reach, T

def profile(lc):
    """the intraday profile factor of 2.5's two-barrier benchmark as cumulative shares of a day's variance: cum[v, m] = the share of the minutes 0..m of two days,
    v = the refit (every 30 days from 2017-01-01, hourly RV5 means over the closed days from 2016-01-01, as l2_c1_frames.benchmark_nodes); ver[d] = d's refit"""
    nd = len(lc) // 1440; rv = W.hourly_rv5(lc - lc[0], nd); ver = np.maximum(np.arange(nd) - A17, 0) // F.REFIT; c = np.cumsum(rv[A16:], 0); sh = c[A17 - A16 - 1 + F.REFIT * np.arange(int(ver.max()) + 1)]; sh = sh / sh.sum(1, keepdims=True)
    return np.concatenate([np.zeros((len(sh), 1)), np.cumsum(np.repeat(np.concatenate([sh, sh], 1), 60, axis=1) / 60., 1)], 1), ver


# ------------------------------------------------------------------ statistics
def runs(st, ok=None):
    """{(window, state): episodes} and the mean episode length in days over the screen span (2.7 F7; a run is cut at a window's edge). ok: days left in the screen"""
    out = {}; ok = np.ones(len(st), bool) if ok is None else ok
    for w in Z_SCREEN:
        x = st[WIN[w]][ok[WIN[w]]]; b = np.r_[True, x[1:] != x[:-1]]; out.update({(w, n): int((b & (x == s)).sum()) for n, s in (('up', 1), ('down', -1))})
    x = st[SCR][ok[SCR]]; return out, len(x) / (1 + int((x[1:] != x[:-1]).sum()))

def fixed(x, scale=1.):
    """(mean / scale, its fixed-b standard error): Bartlett, b = 0.1 (2.8)"""
    x = np.asarray(x, float); return float(x.mean() / scale), math.sqrt(max(S.hac(x), 0.) / len(x)) / abs(scale)

def ratio(y, k):
    """the event-weighted mean of day sums over the days given and its fixed-b standard error from the influence series (y - t k) / mean(k), as l2_c2_frames.ratio_family"""
    if not k.sum() > 0: return math.nan, math.nan
    t = y.sum() / k.sum(); return float(t), fixed((y - t * k) / k.mean())[1]

def ci90(est, se): c = S.cv(.95) * se; return est - c, est + c

def masked(x, ok):
    """a daily series without the days that TF0 removed: NaN there, the others stretched about their mean by days / days left, so that l2_c1_frames.forecast_family
    (which fills a missing day with the mean) gives the mean and the standard error of the days left. Unchanged when no day is removed"""
    y = np.where(ok, x, np.nan)
    if ok[SCR].all(): return y
    s = y[SCR]; m = np.nanmean(s); f = len(s) / np.isfinite(s).sum(); y[SCR] = m + (s - m) * f; return y

def cmq_family(ser, floor, ok, seed):
    """l2_c1_frames.forecast_family on the members' daily series; window means from the unstretched series; draws x members resampled minus sample means of the
    differentials from one joint stationary bootstrap (2.7 F3)"""
    D = [masked(x['D'], ok) for x in ser]; L = [masked(x['L'], ok) for x in ser]; DP = [np.array([masked(p, ok) for p in x['DP']]) for x in ser]; LP = [np.array([masked(p, ok) for p in x['LP']]) for x in ser]
    g = np.random.default_rng(seed); r = F.forecast_family(D, L, DP, LP, floor, (float(g.random()), g.random(NSC), g.random(NSC)))
    for j, x in enumerate(ser):
        for i, k in enumerate(('D', 'L')): r['m'][j, i, 1:] = F._means(np.where(ok, x[k], np.nan))
    r['disp'] = np.array([[x['sd'], x['loss'], x['sd'] / x['loss']] for x in ser]); r['zk'] = draws([F._fill(x) for x in D], None, r['block'], seed) - r['m'][:, 0, 0]; r['series'] = np.array([F._fill(x) for x in D]).T; return r

def draws(Y, K_, block, seed):
    """B x members: the means of the series Y (or the ratios of the day sums Y / K_) over one joint sequence of day blocks (lib_stats.sb_indices)"""
    idx = LS.sb_indices(NSC, B_DRAWS, block, seed); return np.array([y[idx].mean(1) if K_ is None else y[idx].sum(1) / K_[j][idx].sum(1) for j, y in enumerate(Y)]).T

def cmr_family(arms, floor, ok, seed, s3=True):
    """l2_c2_frames.ratio_family (CM-c: every event counts once) on the four arms, without the days that TF0 removed, and the same draws"""
    z = lambda x: np.where(ok, x, 0.); q = lambda k: np.array([z(a[k]) for a in arms]); g = np.random.default_rng(seed); Y, N = q('Y'), q('K')
    r = FR.ratio_family(Y, N, [z(a['YP']) for a in arms], [z(a['KP']) for a in arms], q('B'), q('G'), floor, g, None); r['zk'] = draws([y[SCR] for y in Y], [n[SCR] for n in N], r['block'], seed) - r['m'][:, 0]
    r['series'] = np.array([(Y[j][SCR] - r['m'][j, 0] * N[j][SCR]) / N[j][SCR].mean() + r['m'][j, 0] for j in range(len(arms))]).T; return r

def cmr_daily(arms, floor, ok, seed):
    """the registered daily average (beside, CM-c): l2_c1_frames.event_family"""
    A, AP, B, G_, N = [], [], [], [], []; g = np.random.default_rng(seed)
    for a in arms:
        c = np.where(ok, a['K'], 0.)
        with np.errstate(invalid='ignore', divide='ignore'):
            for t, k in ((A, 'Y'), (B, 'B'), (G_, 'G')): t.append(np.where(c > 0, a[k] / c, np.nan))
            AP.append(np.where((a['KP'] > 0) & ok, a['YP'] / a['KP'], np.nan))
        N.append(c)
    return F.event_family(A, AP, B, G_, N, floor, (float(g.random()), g.random(NSC), g.random(NSC)))

def gate(fam, r, ep):
    """the parts of the pass rule beside the family test, from l2_c1_gates.Family on the one series (no centring, CM-b): (conditions, t = mean / fixed-b SE, the
    statistics with the claimed side positive), without the leading axis of worlds"""
    A = {f'{fam}_{k}': np.asarray(r[k], float)[None] for k in ('m', 'v', 'ph', 'C', 'z', 'block')}; A['CMQ_ep'] = np.array([[ep, 0.]]); A['cells'] = np.zeros(1, np.int64)
    if fam == 'CMR': A['CMR_x'] = np.asarray(r['x'], float)[None]
    f = G.Family(fam, A, np.zeros(1, np.int64), np.zeros(1, np.int64), centred=False); s = f.at(0.); c, t = f.conditions(s); return {k: v[0] for k, v in c.items()}, t[0], {k: v[0] for k, v in s.items() if isinstance(v, np.ndarray)}

def family_test(fam, r, s, members):
    """the family's tests on the joint bootstrap: T = mean / bootstrap SE against the centred resampled statistics (as l2_c2_gates.FramePower, whose family_tests
    gives the rejections). Holm decides (L2.C); max-t and the pooled statistic are printed beside"""
    m = list(members); side = F.CMR_SIDE if fam == 'CMR' else np.ones(len(s['sb'])); T = s['M'][:, 0] / s['sb']; Z = r['zk'] * side / s['sb']; V = s['V'][np.ix_(m, m)]; sb = s['sb'][m]; den = math.sqrt((V / np.outer(sb, sb)).sum())
    rej = K.family_tests(T[None], Z[None], np.array([den]), m); p = (1 + (Z >= T[None]).sum(0)) / (len(Z) + 1.); h = np.full(len(T), np.nan); h[m] = S.holm_rows(p[m][None])[0]
    x = Z[:, m].max(1); pm = (1 + (x[:, None] >= T[None]).sum(0)) / (len(x) + 1.); tp = float(T[m].sum() / den); pp = (1 + int((Z[:, m].sum(1) / den >= tp).sum())) / (len(Z) + 1.); spread = lambda a: np.isin(np.arange(len(T)), np.array(m)[a[0]])
    return dict(T=T, p=p, holm=h, holm_reject=spread(rej['holm']), maxt_p=pm, maxt_reject=spread(rej['maxt']), pooled_T=tp, pooled_p=pp, pooled_reject=bool(rej['pooled'][0, 0]), corr=V / np.outer(sb, sb))


if __name__ == '__main__': print(__doc__)
