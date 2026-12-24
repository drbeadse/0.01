"""research_V0.12: synthetic minute stores for the dry runs of the batches (PREREG.md 2.13, L2.P). The price paths are L2's own worlds
(l2_c1_worlds.minute_world: PW and W0, with a driftless PW segment from 2025-12-09 on for S3); this file only turns them into the minute
arrays of the bot's store (prices in cents, a volume, the flag of a minute without a trade), adds best bid and ask minutes that follow them,
and writes both into a store file in the bot's own format (the snapshot's histstore). Nothing here reads a market series.

  M = minutes('W0', words, day0, day1)                 {em, o, h, l, c, vs, flag} for the days [day0, day1) (store day numbers)
  bid, ask = quotes(M, rng, day0)                      minute OHLC of the best bid and ask; lag, gap and stale stretches on request
  store(folder, M, {'cex_bid': bid, 'cex_ask': ask})   folder/btc.sqlite, which v12_run opens as lib.store() in a dry run"""
import sys; sys.dont_write_bytecode = True
import os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import lib
import l2_c1_worlds as W

DAY0, MIN0 = lib._day('2011-08-18'), 12 * 60 + 37            # the span of the bot's store (2.1): 2011-08-18 12:37 .. 2026-12-09 04:43
DAY1, MIN1 = lib._day('2026-12-09'), 4 * 60 + 43
CEX0 = lib._day('2024-09-30')

def words(seed, *key): return np.random.SeedSequence(int(seed), spawn_key=tuple(int(k) for k in key)).generate_state(4, np.uint64)

def minutes(world, wd, day0, day1, sigma=.03, mu=0., notrade=W.NOTRADE, start=20000., tick=.01, cut_ends=False):
    """a PW or W0 path as the store's minute arrays. The days from 2025-12-09 on are a PW path without drift (L2.P). cut_ends: begin and end
    inside a day at the minutes where the bot's store does. In W0 every minute trades; notrade is PW's share of minutes without a trade.
    tick: the price step; a coarse one keeps a store of the real length small on disk"""
    nd3 = max(0, day1 - max(day0, lib.S3_DAY)); nd = day1 - day0 - nd3
    if nd < 1: raise ValueError('a world starts before 2025-12-09')
    if world == 'PW': a = W.minute_world(wd, nd, 0, sigma, mu, W.profile('cos1.5'), notrade, nd3, sigma, W.profile('cos1.5'))
    elif world == 'W0': a = W.minute_world(wd, nd, 1, 0., 0., W.w0_profile(), notrade, nd3, sigma, W.profile('cos1.5'))
    else: raise ValueError(f'no minute path for the world {world!r}')
    c, h, l = (np.maximum(np.round(start * np.exp(x) / tick), 1.) * tick for x in a[:3]); c, h, l = (np.round(x, 2) for x in (c, h, l)); tr = np.asarray(a[3]); o = np.r_[start, c[:-1]]
    h = np.maximum(h, np.maximum(o, c)); l = np.minimum(l, np.minimum(o, c)); n = len(c); em = day0 * 1440 + np.arange(n, dtype=np.int64)
    vs = np.random.default_rng(np.random.SeedSequence([int(x) for x in wd])).integers(1, 60, n) * 10 ** 7; vs[~tr] = 0
    M = dict(em=em, o=o, h=h, l=l, c=c, vs=vs.astype(np.int64), flag=(~tr).astype(np.uint8))
    if cut_ends: k = (em >= day0 * 1440 + MIN0) & (em <= (day1 - 1) * 1440 + MIN1); M = {f: v[k] for f, v in M.items()}
    return M

def quotes(M, rng, day0=CEX0, gap_bp=.3, half_bp=.5, lag=0, stale=(), drop_day=None):
    """best bid and ask minutes that follow the traded minutes from day0 on: a gap that changes every hour (SD gap_bp), half a spread of
    half_bp, `lag` minutes late. stale: [(first offset, minutes)] during which neither side changes. drop_day: a day without quotes"""
    i = np.flatnonzero(M['em'] >= day0 * 1440); j = np.maximum(i - lag, 0); em = M['em'][i]; hr = (em - em[0]) // 60; g = 1. + gap_bp * 1e-4 * rng.standard_normal(int(hr[-1]) + 1)[hr]; out = []
    for s in (-1., 1.):
        A = {f: np.round(M[f][j] * g * (1. + s * half_bp * 1e-4), 2) for f in 'ohlc'}
        for a, n in stale:
            for f in 'ohlc': A[f][a:a + n] = A['c'][a - 1]
        A['h'] = np.maximum(A['h'], np.maximum(A['o'], A['c'])); A['l'] = np.minimum(A['l'], np.minimum(A['o'], A['c'])); A['em'] = em
        if drop_day is not None: k = em // 1440 != drop_day; A = {f: v[k] for f, v in A.items()}
        out.append(A)
    return out[0], out[1]

def store(folder, M, alt=None, derive=True):
    """write a store file in the bot's format; returns its path. In yearly parts, so that the write-ahead log stays small"""
    H = lib.snap('histstore'); p = os.path.join(folder, 'btc.sqlite'); os.makedirs(folder, exist_ok=True)
    if not lib.is_fixture(folder): raise RuntimeError(f'a synthetic store lies under {lib.S3_FIXTURE_DIR}')
    for q in (p, p + '-wal', p + '-shm'):
        if os.path.exists(q): os.remove(q)
    S = H.Store(p); em = M['em']; k = np.r_[np.arange(0, len(em), 365 * 1440), len(em)]
    for a, b in zip(k[:-1], k[1:]): S.ingest(em[a:b], *(M[f][a:b] for f in 'ohlc'), M['vs'][a:b], 'synthetic', flag=M['flag'][a:b], sat=True)
    for src, A in (alt or {}).items(): S.ingest_alt(src, A['em'], A['o'], A['h'], A['l'], A['c'])
    if derive: S.derive(full=True)
    S.close(); return p


if __name__ == '__main__': print(__doc__)
