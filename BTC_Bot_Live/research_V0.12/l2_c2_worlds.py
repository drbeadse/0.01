"""L2.P, component C2 of batch L2 (PREREG-2 section 3): the worlds of the power table. They are C1's worlds (l2_c1_worlds, imported and not changed) with
three differences:

  seeds   2.8's table gives L2.P no item number of its own: "arm indices a = the arm's position in its batch", "one seed per family test". So
          every arm draws its own worlds from 20261222 + 1000 b + a + 100 x world type: HV (b = 5) HV1 1, HV2-buy 2, HV2-soft 3, MV1 4; CM (6) CMQ 1,
          CMR 3; TF (7) TFR 1, TFB 6 (HW's forecast noise: the member's own index and world type 9); FW (9) TWF 3. One stream serves every
          planted effect of an arm's grid (common random numbers).
  S3      every power world ends with TWO synthetic S3 segments of 365 days, one after the other: PW paths at mu 0 with the 1.5 : 1 profile, one at
          sigma-bar 2.5% and one at 4.0% ("both computed, the lower power binding"). The first one alternates with the world's parity. Both
          belong to the same world, so the two powers share the screen span and each cell needs its minimum number of worlds once.
  SR      the sign-randomized world: |r| of the Bitstamp minutes of 2014-01-01..2025-12-08 and whether each minute traded (sr_build(), the
          one place that reads them; the loader refuses later rows), each with an independent fair sign. A minute's high and low are the larger
          and the smaller of its open and its close; a minute without a trade carries the price and fills nothing. The table |r| stays under
          cache/ (never out/). The days before 2014 (the volatility's burn-in) are a PW path; nothing is scored there.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit
import l2_c1_worlds as W

W_PW, W_SR, W_W0, W_HW = 1, 2, 3, 4                                            # 2.8's world types
TYPES = {W_PW: 'PW', W_SR: 'SR', W_W0: 'W0', W_HW: 'HW'}
SEED_ARM = {'HV1': (5, 1), 'HV2-buy': (5, 2), 'HV2-soft': (5, 3), 'MV1': (5, 4), 'CMQ': (6, 1), 'CMR': (6, 3), 'TFR': (7, 1), 'TFB': (7, 6), 'TWF': (9, 3)}      # (batch b, arm index a); a family draws from its first member's index
MAIN, GATE, BOOT, S3LO, S3HI, PREP, HWV, PERM = 0, 1, 2, 3, 4, 5, 6, 7               # spawn keys: (purpose, cell, world)
N3 = W.N3; N33 = 2 * N3; COS = W.profile('cos1.5'); FLAT = W.profile('flat')

def idx(arm, member=0):
    """the arm argument of l2_c1_worlds.table_seed (its batch is 1) that gives 2.8's seed of batch b and arm a"""
    b, a = SEED_ARM[arm]; return 1000 * (b - W.BATCH) + a + member

def seed(arm, wtype, member=0): return W.table_seed(idx(arm, member), wtype)
def words(arm, wtype, *key): return W.words_of(idx(arm), wtype, *key)
def rng(arm, wtype, *key): return W.rng_of(idx(arm), wtype, *key)
def member_rng(arm, member, wtype, *key): return W.rng_of(idx(arm, member), wtype + 5, *key)

def s3_order(w): return (0, 1) if w % 2 == 0 else (1, 0)                          # which sigma-bar index comes first

# ------------------------------------------------------------------ the sign-randomized real absolute returns
SR_DIR = os.path.join(HERE, 'cache', 'c2'); SR_ABS = os.path.join(SR_DIR, 'sr_abs.npy'); SR_TR = os.path.join(SR_DIR, 'sr_traded.npy'); SR_INFO = os.path.join(SR_DIR, 'sr.json')
NSR = W.DEND - W.D2014                                                       # days 2014-01-01..2025-12-08

def sr_abs(close, traded):
    """|log return| of every minute against the last observed price (the first minute: 0; a minute without a trade: 0, the next traded minute shows the
    whole move). close: the store's minute closes (a minute without a trade repeats the last price)"""
    c = np.asarray(close, float); t = np.asarray(traded, bool); p = np.where(t, np.log(c), np.nan); i = np.where(t, np.arange(len(c)), -1); i = np.maximum.accumulate(i); last = np.where(i >= 0, p[np.maximum(i, 0)], np.nan)
    a = np.abs(np.diff(np.r_[np.nan, last])); a[~t] = 0.; a[~np.isfinite(a)] = 0.; return a

def sr_build(folder=SR_DIR):
    """read the minutes of 2014-01-01..2025-12-08 through the snapshot's read-only store (lib.minutes: the S3 guard refuses any later row) and
    keep |r| and the traded flag. Prints counts only"""
    import lib
    if lib.s3_batch() is not None: raise RuntimeError('S3 is open in this process')
    m = lib.minutes('2014-01-01', '2025-12-09'); em = np.asarray(lib.epoch_min(m.index)); n = NSR * 1440
    if len(m) != n or int(em[0]) != W.D2014 * 1440 or int(em[-1]) != W.DEND * 1440 - 1 or not (np.diff(em) == 1).all(): raise RuntimeError('the minutes of 2014-01-01..2025-12-08 are not complete')
    tr = m['volume'].to_numpy() > 0.; a = sr_abs(m['close'].to_numpy(), tr)
    if not (np.isfinite(a).all() and (a >= 0).all()): raise RuntimeError('|r| is not finite')
    os.makedirs(folder, exist_ok=True)
    for p, x in ((SR_ABS, a), (SR_TR, tr)):
        q = os.path.join(folder, os.path.basename(p))
        with open(q + '.tmp', 'wb') as f: np.save(f, x)
        os.replace(q + '.tmp', q)
    info = dict(first_day='2014-01-01', last_day='2025-12-08', minutes=int(n), traded=int(tr.sum()), what='absolute minute log returns against the last observed price, and the traded flags; no sign, no price, no S3 minute')
    with open(os.path.join(folder, 'sr.json'), 'w', encoding='utf-8') as f: json.dump(info, f)
    return info

_SR = {}
def sr_load(folder=SR_DIR):
    if folder not in _SR:
        a = np.load(os.path.join(folder, 'sr_abs.npy'), mmap_mode='r'); t = np.load(os.path.join(folder, 'sr_traded.npy'), mmap_mode='r')
        if a.shape != (NSR * 1440,) or t.shape != a.shape or a.dtype != np.float64 or t.dtype != np.bool_: raise RuntimeError('cache/c2/sr_*.npy is not the table of 2014-01-01..2025-12-08')
        _SR[folder] = (np.asarray(a), np.asarray(t))
    return _SR[folder]

@njit(cache=False)
def sr_signs(words, n):
    """n fair signs (+1, -1): the 64 bits of every word of the stream, lowest first"""
    s = words.copy(); out = np.empty(n, np.int8); w = np.uint64(0)
    for i in range(n):
        if i % 64 == 0: w = W._next(s)
        out[i] = 1 if w & np.uint64(1) else -1; w >>= np.uint64(1)
    return out

@njit(cache=False)
def sr_bars(words, a, tr, nd, H, L, C, ok, b, p0):
    """5-minute bars of the sign-randomized path from bar b on, starting at the log price p0 (C = 100 exp p); the same bar rule as W.pw_bars"""
    s = words.copy(); w = np.uint64(0); p = p0; i = 0
    for q in range(nd * 288):
        hi = p; lo = p; t = False
        for m in range(5):
            if i % 64 == 0: w = W._next(s)
            up = (w & np.uint64(1)) != 0; w >>= np.uint64(1)
            if tr[i]:
                p += a[i] if up else -a[i]; t = True
                if p > hi: hi = p
                if p < lo: lo = p
            i += 1
        H[b] = 100. * math.exp(hi); L[b] = 100. * math.exp(lo); C[b] = 100. * math.exp(p); ok[b] = t; b += 1
    return p

@njit(cache=False)
def sr_minutes(words, a, tr, i0, p, lc, lh, ll, ok):
    """the same path as minutes in log prices, written from index i0 on; returns the last observed log price"""
    s = words.copy(); w = np.uint64(0)
    for i in range(len(a)):
        if i % 64 == 0: w = W._next(s)
        up = (w & np.uint64(1)) != 0; w >>= np.uint64(1); k = i0 + i; o = p
        if tr[i]: p += a[i] if up else -a[i]
        lc[k] = p; lh[k] = p if p > o else o; ll[k] = o if p > o else p; ok[k] = tr[i]
    return p

# ------------------------------------------------------------------ harvest paths (5-minute bars)
def join(parts):
    """bars (H, L, C, ok) one after the other; every part starts at the price 100 and is scaled to the last close of the part before it"""
    H, L, C, K = [], [], [], []; f = 1.
    for h, l, c, k in parts: H.append(h * f); L.append(l * f); C.append(c * f); K.append(k); f = C[-1][-1] / 100.
    return np.concatenate(H), np.concatenate(L), np.concatenate(C), np.concatenate(K)

def harvest_path(arm, wtype, cell, w, pre, nmain, sr=None, sr_offset=0):
    """(H, L, C, ok, daily closes): `pre` burn-in days, nmain days of the world and its two S3 segments"""
    ps = [W.pw_bars(words(arm, wtype, k, cell, w), N3, W.SIGMAS[i], 0., COS, W.NOTRADE)[:4] for i, k in enumerate((S3LO, S3HI))]; ps = [ps[i] for i in s3_order(w)]
    if wtype == W_PW: c = W.CELLS[cell]; main = [W.pw_bars(words(arm, wtype, MAIN, cell, w), pre + nmain, c['sigma'], c['mu'], W.profile(c['profile']), W.NOTRADE)[:4]]
    elif wtype == W_SR:
        a, t = sr if sr is not None else sr_load(); a = a[sr_offset * 1440:(sr_offset + nmain) * 1440]; t = t[sr_offset * 1440:(sr_offset + nmain) * 1440]; n = nmain * 288; h, l, c, k = np.empty(n), np.empty(n), np.empty(n), np.empty(n, np.bool_)
        sr_bars(words(arm, wtype, MAIN, cell, w), a, t, nmain, h, l, c, k, 0, 0.); main = [W.pw_bars(words(arm, wtype, PREP, cell, w), pre, W.SIGMAS[1], 0., FLAT, W.NOTRADE)[:4], (h, l, c, k)]
    else: raise ValueError('the harvest arms run on PW and SR only')
    H, L, C, ok = join(main + ps); return H, L, C, ok, C[287::288].copy()

# ------------------------------------------------------------------ frame paths (minutes, log prices, from 2013-01-01)
@njit(cache=False)
def _pw_into(words, nd, sbar, mu, prof, notrade, i, lc, lh, ll, tr):
    """nd PW days written in place from minute i on, continuing at the last observed price: W.minute_world's own steps"""
    s = words.copy(); p = lc[i - 1] if i else 0.; W._pw_minutes(s, W._ln_sigma(s, nd, math.log(sbar), .98, .08), mu, prof, notrade, i, p, p, lc, lh, ll, tr)

def minute_path(fam, wtype, cell, w, nmain, sr=None, nfill=None):
    """(close, high, low, traded) of 2013-01-01..2025-12-08 (nmain days) and the two S3 segments, in log prices"""
    n = (nmain + N33) * 1440; lc, lh, ll = np.empty(n), np.empty(n), np.empty(n); tr = np.ones(n, np.bool_); g = lambda k: words(fam, wtype, k, cell, w)
    if wtype == W_PW: c = W.CELLS[cell]; _pw_into(g(MAIN), nmain, c['sigma'], c['mu'], W.profile(c['profile']), W.NOTRADE, 0, lc, lh, ll, tr)
    elif wtype == W_W0:
        k = nmain * 1440; a = W.minute_world(g(MAIN), nmain, 1, 0., 0., W.w0_profile(), W.NOTRADE, 0, .025, COS)
        for x, y in zip((lc, lh, ll, tr), a): x[:k] = y
    elif wtype == W_SR:
        nfill = W.D2014 - W.D2013 if nfill is None else nfill; a, t = sr if sr is not None else sr_load(); m = (nmain - nfill) * 1440
        _pw_into(g(PREP), nfill, W.SIGMAS[1], 0., FLAT, W.NOTRADE, 0, lc, lh, ll, tr); sr_minutes(g(MAIN), a[:m], t[:m], nfill * 1440, lc[nfill * 1440 - 1], lc, lh, ll, tr)
    else: raise ValueError('HW has no minute path')
    i = nmain * 1440
    for q in s3_order(w): _pw_into(g((S3LO, S3HI)[q]), N3, W.SIGMAS[q], 0., COS, W.NOTRADE, i, lc, lh, ll, tr); i += N3 * 1440
    return lc, lh, ll, tr

# ------------------------------------------------------------------ HW with its two S3 segments
def hw_s3(wd, nd3, sbar3, prof3):
    """(hourly RV5, H0, H1) of one S3 segment of an HW world: W.hw_world's own S3 lines (a PW path with its optimal forecasts)"""
    s3 = W._pw_rv5(wd, nd3, sbar3, prof3); sh3 = prof3 ** 2 / 24.; lb = math.log(sbar3); prev = np.r_[lb, s3[1][:-1]]; E3 = np.exp(2 * (lb + .98 * (prev - lb)) + 2 * .08 ** 2); E3[0] = math.exp(2 * lb + 2 * .08 ** 2 / (1 - .98 ** 2))
    return s3[0], E3[:, None] * sh3, np.exp(2 * s3[1])[:, None] * sh3

def hw_path(w, nmain):
    """hourly RV5 and the optimal hourly forecasts of one HW world (the day's profile alternates: flat in worlds 0, 1, cosine in worlds 2, 3 of
    every four, as in C1) with both S3 segments"""
    p = COS if w % 4 >= 2 else FLAT; o = s3_order(w); g = lambda q: words('TFR', W_HW, (S3LO, S3HI)[q], 0, w)
    a = W.hw_world(rng('TFR', W_HW, MAIN, 0, w), g(o[0]), nmain, p, N3, W.SIGMAS[o[0]], COS); b = hw_s3(g(o[1]), N3, W.SIGMAS[o[1]], COS)
    return tuple(np.concatenate([x, y]) for x, y in zip(a, b))


if __name__ == '__main__': print(__doc__)
