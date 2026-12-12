#!/usr/bin/env python3
"""7.7: numerical kernels of the live lab. Each kernel walks minute bars and keeps its whole memory in a small state array, so the
same code runs once over the history (from 2016) and then continues forward a few minutes at a time from the saved state.
No kernel looks at a bar after the one it decides on. Prices are Bitstamp 1-minute closes, highs and lows; tm = minutes since 1970.

Target kernels write the wanted exposure (fraction of the account in bitcoin, negative = short on paper) for every minute.
Kernels with their own fill price (grid, harvest, breakout) also write the price and the fee type of that minute's fill.
execute() turns targets into cash and bitcoin, with fees, a waiting limit order for the maker variants, borrowing cost for
shorts and leverage, and records the account at every day end in dollars and in bitcoin."""
import math
import numpy as np
from numba import njit

NAN = np.nan


@njit(cache=True, nogil=True)
def k_follow(c, X, Y, gate, gmode, side, st, tgt):
    """Filter-rule follower on closes. Long (side 1): flat until the price is X above the lowest close since the last exit, then long
    until it is Y below the highest close since the entry. Short (side -1) mirrors it. X, Y, gate: arrays of length n, or length 1 (constant).
    gate 0 with gmode 0 = forced flat; gmode 1 = only new entries are blocked. st = [mode, ext, inited, entries]."""
    n = len(c); nX = len(X); nY = len(Y); nG = len(gate)
    mode = st[0]; ext = st[1]; ini = st[2]; ent = st[3]
    for i in range(n):
        p = c[i]
        if not (p > 0):
            tgt[i] = mode * side; continue
        x = X[i] if nX > 1 else X[0]; y = Y[i] if nY > 1 else Y[0]; g = gate[i] if nG > 1 else gate[0]
        if ini == 0.:
            ext = p; ini = 1.
        if mode == 0.:
            if side > 0:
                if p < ext: ext = p
                if x > 0 and p >= ext * (1. + x) and g > 0:
                    mode = 1.; ext = p; ent += 1.
            else:
                if p > ext: ext = p
                if x > 0 and p <= ext * (1. - x) and g > 0:
                    mode = 1.; ext = p; ent += 1.
        else:
            if side > 0:
                if p > ext: ext = p
                if p <= ext * (1. - y): mode = 0.; ext = p
            else:
                if p < ext: ext = p
                if p >= ext * (1. + y): mode = 0.; ext = p
            if gmode == 0 and g == 0: mode = 0.; ext = p
        tgt[i] = mode * side
    st[0] = mode; st[1] = ext; st[2] = ini; st[3] = ent


@njit(cache=True, nogil=True)
def k_grid(tm, c, h, l, anchor, step, L, st, tgt, fpx, fty):
    """Grid: L buy levels under a reference price, step apart; each filled level is sold one step above its buy (both limit orders,
    maker fee). The reference moves to the day's anchor only at the start of a day with nothing held. Exposure = held levels / L.
    st = [ref, units, day, held_1..held_16]."""
    n = len(c)
    for i in range(n):
        d = tm[i] // 1440
        if st[2] != d:
            st[2] = d
            if st[1] == 0. and anchor[i] > 0: st[0] = anchor[i]
        if st[0] == 0. and anchor[i] > 0: st[0] = anchor[i]
        tgt[i] = NAN; fpx[i] = 0.; fty[i] = 0
        if st[0] <= 0: continue
        ref = st[0]; sb = 0.; nb = 0; ss = 0.; ns = 0
        for k in range(1, int(L) + 1):
            bp = ref * (1. - k * step)
            if st[2 + k] == 0.:
                if l[i] <= bp:
                    st[2 + k] = 1.; sb += bp; nb += 1
            else:
                sp = bp * (1. + step)
                if h[i] >= sp:
                    st[2 + k] = 0.; ss += sp; ns += 1
        if nb + ns > 0:
            st[1] += nb - ns; tgt[i] = st[1] / L; fty[i] = 1
            fpx[i] = (sb + ss) / (nb + ns)


@njit(cache=True, nogil=True)
def k_candle(tm, c, h, l, tf, k, R, mode, st, tgt, fpx, fty):
    """Trades inside one candle of tf minutes, out by the candle's last minute.
    mode 0 harvest: limit buy k*R under the open, limit sell k*R over it (maker), else sold at the close (taker).
    mode 1 breakout: stop buy k*R over the open (taker), sold at the candle close (taker).
    mode 2 first quarter: after a quarter of the candle, buy if up more than k*R (taker), sold at the close (taker).
    R = typical candle range (fraction), known before the candle. st = [open, R, pos, done, candle, prev_close]."""
    n = len(c)
    for i in range(n):
        cid = tm[i] // tf; tgt[i] = NAN; fpx[i] = 0.; fty[i] = 0
        if st[4] != cid:
            st[4] = cid; st[0] = st[5] if st[5] > 0 else c[i]; st[1] = R[i]; st[3] = 0.
        O = st[0]; r = st[1]; last = (tm[i] + 1) % tf == 0
        if O > 0 and r > 0 and st[3] == 0.:
            if mode == 0:
                if st[2] == 0. and l[i] <= O * (1. - k * r):
                    st[2] = 1.; tgt[i] = 1.; fpx[i] = O * (1. - k * r); fty[i] = 1
                elif st[2] == 1. and h[i] >= O * (1. + k * r):
                    st[2] = 0.; st[3] = 1.; tgt[i] = 0.; fpx[i] = O * (1. + k * r); fty[i] = 1
            elif mode == 1:
                if st[2] == 0. and h[i] >= O * (1. + k * r):
                    st[2] = 1.; st[3] = 1.; tgt[i] = 1.; fpx[i] = max(O * (1. + k * r), l[i]); fty[i] = 2
            else:
                if st[2] == 0. and tm[i] % tf == tf // 4 and c[i] >= O * (1. + k * r):
                    st[2] = 1.; st[3] = 1.; tgt[i] = 1.; fpx[i] = c[i]; fty[i] = 2
        if last and st[2] == 1.:
            st[2] = 0.; st[3] = 1.; tgt[i] = 0.; fpx[i] = c[i]; fty[i] = 2
        st[5] = c[i]


@njit(cache=True, nogil=True)
def k_panic(tm, c, h, d, w, hold, st, tgt):
    """Buy after the close falls d below the highest high of the last w hours (hour buckets), hold `hold` minutes, then w hours of rest.
    st = [hour, hour_max, pos, exit_at, rest_until, ring_pos, ring_0..ring_23]."""
    n = len(c); W = int(w)
    for i in range(n):
        hr = tm[i] // 60
        if st[0] != hr:
            if st[0] > 0:
                rp = int(st[5]); st[6 + rp] = st[1]; st[5] = (rp + 1) % 24
            st[0] = hr; st[1] = 0.
        if h[i] > st[1]: st[1] = h[i]
        mx = st[1]
        for j in range(1, W + 1):
            v = st[6 + (int(st[5]) - j) % 24]
            if v > mx: mx = v
        if st[2] == 1.:
            if tm[i] >= st[3]: st[2] = 0.; st[4] = tm[i] + 60 * W
        elif tm[i] >= st[4] and mx > 0 and c[i] <= mx * (1. - d):
            st[2] = 1.; st[3] = tm[i] + hold
        tgt[i] = st[2]


@njit(cache=True, nogil=True)
def k_event_drift(tm, c, ev, sig30, kk, direction, hold, st, tgt):
    """30 minutes after a macro release, buy if the move since the release is beyond k*sigma (direction 1: a rise; -1: a fall), hold.
    ev: release times in minutes, sorted. sig30: 30-minute sigma (fraction) per minute. st = [next_ev_index, p_at_event, pos, exit_at]."""
    n = len(c); ne = len(ev)
    for i in range(n):
        t = tm[i]
        j = int(st[0])
        while j < ne and ev[j] + 30 < t: j += 1                      # skip events already past their decision minute
        st[0] = j
        if j < ne and t == ev[j]: st[1] = c[i]
        if j < ne and t == ev[j] + 30 and st[1] > 0 and st[2] == 0.:
            mv = c[i] / st[1] - 1.
            if (direction > 0 and mv >= kk * sig30[i]) or (direction < 0 and mv <= -kk * sig30[i]):
                st[2] = 1.; st[3] = t + hold
            st[1] = 0.
        if st[2] == 1. and t >= st[3]: st[2] = 0.
        tgt[i] = st[2]


@njit(cache=True, nogil=True)
def k_dipbuy(tm, c, hi30, d, st, tgt):
    """Accumulation: add a quarter of the account each time the close is d below the 30-day high, at most once a week; never sells.
    st = [level, last_buy_minute]."""
    for i in range(len(c)):
        if st[0] < 1. and hi30[i] > 0 and c[i] <= hi30[i] * (1. - d) and tm[i] - st[1] >= 7 * 1440:
            st[0] = min(1., st[0] + .25); st[1] = tm[i]
        tgt[i] = st[0]


@njit(cache=True, nogil=True)
def k_dca(tm, st, tgt):
    """Weekly purchase of 1/52 of the starting cash (each Monday 00:00 UTC) until fully in bitcoin. st = [level, last_week]."""
    for i in range(len(tm)):
        wk = (tm[i] // 1440 + 3) // 7                                 # 1970-01-01 was a Thursday; weeks start Monday
        if wk != st[1] and st[0] < 1.:
            if st[1] > 0: st[0] = min(1., st[0] + 1. / 52.)
            st[1] = wk
        tgt[i] = st[0]


@njit(cache=True, nogil=True)
def k_hyst(x, lo, hi, st, tgt):
    """Long below lo, flat above hi, unchanged in between (x is a slow daily value per minute). st = [pos]."""
    for i in range(len(x)):
        v = x[i]
        if v == v:
            if st[0] == 0. and v < lo: st[0] = 1.
            elif st[0] == 1. and v > hi: st[0] = 0.
        tgt[i] = st[0]


@njit(cache=True, nogil=True)
def execute(tm, c, h, l, tgt, fpx, fty, fee_t, fee_m, mk_off, mk_T, borrow_day, st, out_day, out_usd, out_btc, out_x, out_tr):
    """Cash and bitcoin from target exposures. st = [cash, btc, pend_q, pend_px, pend_deadline, last_target, day, prev_close,
    trades, fees, turnover, expo_minutes, minutes, n_out, peak, maxdd, inited, ruined].
    A target change with its own fill (fty 1 maker / 2 taker) fills at fpx. Otherwise: mk_T == 0 -> taker at the close;
    mk_T > 0 -> a limit order mk_off better than the close, filled when the price touches it (maker), else taker after mk_T minutes.
    borrow_day: daily cost on the borrowed part (shorts, and exposure above 1). Day-end values go to out_* (n_out = count)."""
    n = len(c)
    for i in range(n):
        p = c[i]
        if not (p > 0): continue
        if st[17] == 0. and st[16] == 1. and st[0] + st[1] * p < .001:         # ruined: 99.9% lost; everything closed, no more trading
            st[0] = max(0., st[0] + st[1] * p); st[1] = 0.; st[2] = 0.; st[17] = 1.
        if st[16] == 0.:
            st[0] = 1.; st[1] = 0.; st[16] = 1.; st[7] = p; st[6] = tm[i] // 1440; st[14] = 1.
        d = tm[i] // 1440
        if d != st[6]:
            pc = st[7]; eq = st[0] + st[1] * pc
            bor = 0.
            if st[1] < 0: bor = -st[1] * pc
            elif eq > 0 and st[1] * pc > eq: bor = st[1] * pc - eq
            if bor > 0 and borrow_day > 0:
                st[0] -= bor * borrow_day * (d - st[6]); eq = st[0] + st[1] * pc
            k = int(st[13])
            if k < len(out_day):
                out_day[k] = st[6]; out_usd[k] = eq; out_btc[k] = eq / pc if pc > 0 else 0.; out_x[k] = st[1] * pc / eq if eq > 0 else 0.; out_tr[k] = st[8]; st[13] = k + 1
            st[6] = d
        if st[17] == 1.:
            st[7] = p; st[12] += 1.; continue
        # a waiting limit order
        if st[2] != 0.:
            q = st[2]; done = False; px = 0.; fee = 0.
            if q > 0 and l[i] <= st[3]: px = st[3]; fee = fee_m; done = True
            elif q < 0 and h[i] >= st[3]: px = st[3]; fee = fee_m; done = True
            elif tm[i] >= st[4]: px = p; fee = fee_t; done = True
            if done:
                st[0] -= q * px + abs(q) * px * fee; st[1] += q; st[8] += 1; st[9] += abs(q) * px * fee; st[10] += abs(q) * px; st[2] = 0.
        t = tgt[i]
        if t == t and t != st[5]:
            st[5] = t
            if fty[i] > 0:
                px = fpx[i]; fee = fee_m if fty[i] == 1 else fee_t
                eqx = st[0] + st[1] * px; want = t * eqx / px; q = want - st[1]
                if q > 0: q = q / (1. + fee * (1. if t <= 1. else 0.))
                if abs(q) * px > 1e-9:
                    st[0] -= q * px + abs(q) * px * fee; st[1] += q; st[8] += 1; st[9] += abs(q) * px * fee; st[10] += abs(q) * px
            else:
                st[2] = 0.
                eqx = st[0] + st[1] * p; want = t * eqx / p; q = want - st[1]
                if abs(q) * p > 1e-9:
                    if mk_T <= 0:
                        if q > 0 and t <= 1.: q = q / (1. + fee_t)
                        st[0] -= q * p + abs(q) * p * fee_t; st[1] += q; st[8] += 1; st[9] += abs(q) * p * fee_t; st[10] += abs(q) * p
                    else:
                        if q > 0 and t <= 1.: q = q / (1. + fee_m)
                        st[2] = q; st[3] = p * (1. - mk_off) if q > 0 else p * (1. + mk_off); st[4] = tm[i] + mk_T
        eq = st[0] + st[1] * p
        if eq > st[14]: st[14] = eq
        if st[14] > 0 and 1. - eq / st[14] > st[15]: st[15] = 1. - eq / st[14]
        if eq > 0: st[11] += abs(st[1] * p / eq)
        st[12] += 1.; st[7] = p


def new_exec_state():
    return np.zeros(18)


def day_buffers(n_days):
    return np.zeros(n_days, np.int64), np.zeros(n_days), np.zeros(n_days), np.zeros(n_days), np.zeros(n_days)


@njit(cache=True, nogil=True)
def follow_trades(c, X, Y, side):
    """Entries and exits of the plain follower (for the false-start classifier's labels)."""
    n = len(c); ei = np.empty(n // 10 + 10, np.int64); xi = np.empty(n // 10 + 10, np.int64); k = 0; mode = 0; ext = c[0]
    for i in range(n):
        p = c[i]
        if mode == 0:
            if (side > 0 and p < ext) or (side < 0 and p > ext): ext = p
            if (side > 0 and p >= ext * (1. + X)) or (side < 0 and p <= ext * (1. - X)):
                mode = 1; ext = p
                if k < len(ei): ei[k] = i; xi[k] = -1
        else:
            if (side > 0 and p > ext) or (side < 0 and p < ext): ext = p
            if (side > 0 and p <= ext * (1. - Y)) or (side < 0 and p >= ext * (1. + Y)):
                mode = 0; ext = p
                if k < len(ei): xi[k] = i; k += 1
    return ei[:k], xi[:k]


@njit(cache=True, nogil=True)
def k_zigzag(tm, c, th, st, o_ct, o_pt, o_pp, o_ty):
    """Swings of at least th on closes. A turning point is confirmed when the price has moved th away from it; then the next leg
    starts. Writes, per confirmation: o_ct = minute of confirmation, o_pt/o_pp = minute and price of the turning point,
    o_ty = -1 trough (an up-leg starts) or +1 peak (a down-leg starts). st = [dir, lo, lo_t, hi, hi_t, inited, n].
    dir 0 = not yet known (both extremes tracked), 1 = in an up-leg (hi is its running peak), -1 = in a down-leg (lo its trough)."""
    n = len(c); k = int(st[6]); m = len(o_ct)
    for i in range(n):
        p = c[i]
        if not (p > 0): continue
        if st[5] == 0.:
            st[1] = p; st[2] = tm[i]; st[3] = p; st[4] = tm[i]; st[5] = 1.; continue
        d = st[0]
        if d >= 0 and p > st[3]: st[3] = p; st[4] = tm[i]
        if d <= 0 and p < st[1]: st[1] = p; st[2] = tm[i]
        if d <= 0 and p >= st[1] * (1. + th):
            if k < m: o_ct[k] = tm[i]; o_pt[k] = st[2]; o_pp[k] = st[1]; o_ty[k] = -1
            k += 1; st[0] = 1.; st[3] = p; st[4] = tm[i]
        elif d >= 0 and p <= st[3] * (1. - th):
            if k < m: o_ct[k] = tm[i]; o_pt[k] = st[4]; o_pp[k] = st[3]; o_ty[k] = 1
            k += 1; st[0] = -1.; st[1] = p; st[2] = tm[i]
    st[6] = k


@njit(cache=True, nogil=True)
def k_twap(tm, tw, minutes, steps, st, tgt):
    """Moves to each new daily target in equal steps over `minutes` (taker each). st = [from, to, start, last_out]."""
    for i in range(len(tw)):
        if tw[i] != st[1]:
            st[0] = st[3]; st[1] = tw[i]; st[2] = tm[i]
        fr = min(1., (math.floor((tm[i] - st[2]) / (minutes / steps)) + 1.) / steps)
        st[3] = st[0] + (st[1] - st[0]) * fr; tgt[i] = st[3]


@njit(cache=True, nogil=True)
def boot_wins(lc, lt, n, block, seed):
    """Stationary block bootstrap: share of resampled paths (geometric blocks, mean length `block`) where sum(lc) > sum(lt)."""
    np.random.seed(seed); T = len(lc); wins = 0; p = 1. / block
    for _ in range(n):
        sc = 0.; sb = 0.; i = 0
        while i < T:
            s = np.random.randint(0, T); L = 1
            while np.random.random() > p and L < T - i: L += 1
            for j in range(L):
                k = (s + j) % T; sc += lc[k]; sb += lt[k]
            i += L
        if sc > sb: wins += 1
    return wins / n
