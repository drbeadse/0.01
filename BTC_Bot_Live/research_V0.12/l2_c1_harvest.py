"""L2.C, component C1 of batch L2 (PREREG-2 section 3, 'Matched-twin size' and 'Zero-skill mean'; section 7's shared construction): the
harvest ladders on parametric worlds.

ladders() is lib_engine.harvest_port_kernel's arithmetic (rest memory: rest = True; the frozen same-bar reading: rest = False) for the
conventions that L2.P fixes in PW (unlimited volume except on bars without a trade, the meta_gate open, k, m, widen = 1, 2, 1), run for many
ladders on one path. It skips the bars on which nothing can happen: with no trade on a bar the arm's own return equals both twins', so the
matched differences are zero there exactly. tests_l2/test_c1.py compares it with harvest_port_kernel lot for lot.

What differs from the lib kernel, on purpose: the exchange minimum is a value per day (the real previous day's close by the `cexmin`
rule; the simulated price has no relation to it), and the output is per day: r (the sleeve's return), x (r - e_{d-1} r_BTC,d, the daily
match) and xb (r minus the return of the twin that holds the arm's BTC share at the close of the previous 5-minute bar, compounded over the
day's bars).

Costs (2.6 `cex0`, section 7 element 11; owner's session, 2026-12-23): 0% fee and 2 bp a side, paid by every ladder on the notional of
every fill, maker fills included, at every fill rule and size: `fee` = COST per ladder, on top of the taker branch's half-spread. A
comparator that is itself a ladder (HV2's 'gated', MV1's stage 0) pays the same. HV1's and HV2's daily matched twin is the registered
return formula e_{d-1} r_BTC,d (section 7; lib.sleeve_returns): it has no fill and pays nothing; what it would pay if its daily
rebalancing trades were charged is stored per ladder (the turnover, third column of `lots`) and printed as a reading. The cost-free
ladders at the primary fill rule run beside ('p05_cost_free'), for their zero-skill mean only. The target floor stays 0.3%: it is
2 x fee + 0.3% at the 0% fee, and slippage is no fee (batch HV must pass floor=.003 with fee_m=2e-4 to lib_engine.harvest_port, whose
default would add twice the slippage).

The lot count N (owner's session on the second check of C1, 2026-12-23): two rules, named in every table as n_rule.
  'value'  section 7, element 9, the construction of batch HV and the primary one everywhere: N = min(20, floor(the sleeve's own value /
           (minimum x 1.02))), at every order. The simulated price has no relation to the real minimum, so N wanders with the path; on a day with
           N = 0 no lot can be placed, and the day stays in the mean (as in batch HV); the share of such days is stored per ladder.
  'price'  beside it, for HV1 and HV2 at 85 and 250 USD and the primary fill rule: L2.C's text, 'N per day taken from the window's daily closes
           by the `cexmin` lot rule (price levels only, as HV2's merge rule does)': the lot arithmetic of the starting sleeve (42.5 or 125 USD) at
           the day's minimum, price_lots(). N and 'soft''s share of a full lot are functions of the day's price level alone, the lot is
           W / N of the simulated sleeve, and no order is compared with the minimum a second time (D-V12-L2-20). Fill rule
           'p05_n_by_price'; same worlds, same random numbers, same cost.

The imposed gate (D-V12-L2-18): closed share 0.10, 0.25, 0.50 and mean closed episode 14 or 60 days, a two-state Markov chain in days from
the stationary law; 'gated' places no new buy on a closed day, 'soft' a quarter lot raised to the minimum x 1.02 and never above the full lot
(hvgate.size_for with t between -1.96 and 2.4), 'buy' ignores the gate and is HV1's sleeve."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit
import l2_c1_worlds as W
from l2_c1_stats import hac
from lib_stats import DUST, VAR_MIN                                              # L2-11 (D-D5-3, D-D5-4): the zero and the zero-variance conventions

HALF = 2.2e-4                                                                # section 7 element 6: the half-spread of 2.6, paid by the taker branch
COST = 2e-4                                                                  # 2.6 and section 7 element 11: 0% fee + 2 bp a side, on every fill
NMAX = 20

@njit(inline='always')
def _level(anchor, last_ent, nl, v):
    s0 = v if v > .01 else .01                                                # k = 1, widen = 1
    return (anchor if nl == 0 else last_ent) * (1. - (s0 if s0 < .6 else .6))

def ladders(H, L, C, ok, day0, nd, vol, mn, share, budget, eps, floor, nfix, rest, fee, half, R, X, XB, E, NL, TR):
    """the ladders of one path (_ladders): nfix is one value per ladder, or one per ladder and day (N by price)"""
    nfix = np.asarray(nfix, np.int64); nfix = np.repeat(nfix[:, None], nd, 1) if nfix.ndim == 1 else np.ascontiguousarray(nfix)
    if nfix.shape != (len(budget), nd): raise ValueError(f'nfix has the shape {nfix.shape}, not (ladders, days)')
    return _ladders(H, L, C, ok, day0, nd, vol, mn, share, budget, eps, floor, nfix, rest, fee, half, R, X, XB, E, NL, TR)

@njit(cache=False)
def _ladders(H, L, C, ok, day0, nd, vol, mn, share, budget, eps, floor, nfix, rest, fee, half, R, X, XB, E, NL, TR):
    """nd days of 288 bars from bar day0 x 288 on; vol[d], mn[d]: the 30-day SD and the minimum in USD in force on day d (both known at the
    previous close); per ladder j: share[g_j-th row, d] (1 full lot, 0.25 soft, 0 none) given as share[j, d], budget, eps, floor, nfix[j, d]
    (0: N by the lot rule; else the day's N with no minimum), rest, fee (paid on the notional of every fill, maker and taker). Writes per ladder and day: R return, X the daily match, XB the 5-minute
    match, E the BTC share at the close, NL open lots at the close, TR trades. The order for bar t is made at the close of bar t - 1 (rest) with
    day(t)'s vol, share and minimum."""
    J = len(budget)
    qty = np.zeros((J, NMAX + 1)); ent = np.zeros((J, NMAX + 1)); tp = np.zeros((J, NMAX + 1)); nl = np.zeros(J, np.int64); cash = budget.copy()
    b0 = day0 * 288; anchor = np.full(J, C[b0]); okind = np.zeros(J, np.int64); RL = np.zeros(J); Z = np.zeros(J); ON = np.zeros(J, np.int64)
    pv = budget.copy(); pe = np.zeros(J); pc = np.nan
    for d in range(nd):
        t0 = b0 + d * 288; t1 = t0 + 288; v = vol[d]; vok = v == v
        dh = 0.; dl = np.inf; dcm = np.inf; dcx = 0.
        for t in range(t0, t1):
            if ok[t]:
                if H[t] > dh: dh = H[t]
                if L[t] < dl: dl = L[t]
            if C[t] < dcm: dcm = C[t]
            if C[t] > dcx: dcx = C[t]
        cl = C[t1 - 1]
        for j in range(J):
            n = nl[j]; ca = cash[j]; e1 = 1. - eps[j]; e2 = 1. + eps[j]; fl = floor[j]; fe = fee[j]; sh = share[j, d]; nf = nfix[j, d]; m = mn[d] if nf == 0 else 0.
            q = 0.; tpm = np.inf
            for i in range(n):
                q += qty[j, i]
                if tp[j, i] < tpm: tpm = tp[j, i]
            g = 1.; ntr = 0; t = t0; an = anchor[j]; an0 = an; kind = okind[j]; res = RL[j]
            # thr: while the price stays inside (sell above hs, buy below lb, flat anchor an, validity bound cv) nothing changes
            while t < t1:
                first = t == t0
                # ---- the order for bar t, made at the close of bar t - 1 (rest), or the bounds of bar t (same-bar)
                cp = C[t - 1] if t > b0 else np.nan
                valid = False; cv = 0.; cvu = np.inf
                if rest[j]:
                    if t > b0 and vok and sh > 0.:
                        w = ca + q * cp; N = nf if nf > 0 else min(NMAX, int(w / (m * 1.02)))
                        if n < N and ca > 1e-9:
                            lv = _level(an, ent[j, n - 1] if n else 0., n, v); full = min(ca, w / N); amt = full * sh
                            if sh < 1. and m > 0. and amt < m * 1.02: amt = min(full, m * 1.02)
                            if amt > 1e-9 and amt >= m:
                                valid = True
                                if kind == 1 and abs(res / lv - 1.) <= .005: pass
                                elif lv >= cp * (1. + half): kind = 2; res = lv
                                else: kind = 1; res = lv
                                Z[j] = amt; ON[j] = N
                    if not valid: kind = 0
                    lb = res * e1 if kind == 1 else -1.
                else:
                    if vok and sh > 0.:                                     # same-bar: the level of bar t includes bar t's close when flat
                        valid = True; kind = 1; lb = _level(an, ent[j, n - 1] if n else 0., n, v) * e1
                    else: kind = 0; lb = -1.
                if nf == 0 and n < NMAX and vok and sh > 0. and n > 0:   # the lot rule: n < N needs a value of (n + 1) lots
                    x = ((n + 1) * m * 1.02 - ca) / q
                    if valid and rest[j]: cv = x
                    elif not valid: cvu = x
                hs = tpm * e2 if n else np.inf; au = an if n == 0 else np.inf
                # ---- the next bar on which anything can happen
                if kind != 2:
                    if first and (dh <= hs) and (dl >= lb) and dcx <= au and dcm >= cv and dcx < cvu:
                        t = t1; break
                    while t < t1:
                        if (ok[t] and (H[t] > hs or L[t] < lb)) or C[t] > au: break
                        if C[t] < cv or C[t] >= cvu: break
                        t += 1
                    if t >= t1: break
                    if rest[j] and valid and t > b0:                        # size and N at the close of bar t - 1 (the level is unchanged)
                        w = ca + q * C[t - 1]; N = nf if nf > 0 else min(NMAX, int(w / (m * 1.02))); full = min(ca, w / N); amt = full * sh
                        if sh < 1. and m > 0. and amt < m * 1.02: amt = min(full, m * 1.02)
                        Z[j] = amt; ON[j] = N
                # ---- bar t in full
                cp = C[t - 1] if t > b0 else C[t]; q0 = q; ca0 = ca; traded = False
                if n and ok[t] and H[t] > hs:
                    i = 0
                    while i < n:
                        if H[t] > tp[j, i] * e2:
                            ca += qty[j, i] * tp[j, i] * (1. - fe); traded = True
                            for k in range(i, n - 1): qty[j, k] = qty[j, k + 1]; ent[j, k] = ent[j, k + 1]; tp[j, k] = tp[j, k + 1]
                            n -= 1; continue
                        i += 1
                    q = 0.
                    for i in range(n): q += qty[j, i]
                if n == 0 and C[t] > an: an = C[t]
                if ok[t]:
                    if rest[j]:
                        if kind > 0 and n < ON[j] and ca > 1e-9:
                            fill = False; px = res
                            if kind == 2: fill = True; px = cp * (1. + half)
                            elif L[t] < res * e1: fill = True
                            if fill:
                                target = min(Z[j], ca)
                                if target >= m:
                                    qq = target / (px * (1. + fe)); qty[j, n] = qq; ent[j, n] = px; tp[j, n] = res * (1. + max(2. * v, fl)); n += 1; ca -= target; q += qq; kind = 0; traded = True
                    elif vok and sh > 0.:
                        w = ca + q * C[t]; N = nf if nf > 0 else min(NMAX, int(w / (m * 1.02)))
                        if n < N and ca > 1e-9:
                            lv = _level(an, ent[j, n - 1] if n else 0., n, v)
                            if L[t] < lv * e1:
                                full = min(ca, w / N); target = full * sh
                                if sh < 1. and m > 0. and target < m * 1.02: target = min(full, m * 1.02)
                                if target >= m:
                                    qq = target / (lv * (1. + fe)); qty[j, n] = qq; ent[j, n] = lv; tp[j, n] = lv * (1. + max(2. * v, fl)); n += 1; ca -= target; q += qq; traded = True
                if traded:
                    ntr += 1; tpm = np.inf
                    for i in range(n):
                        if tp[j, i] < tpm: tpm = tp[j, i]
                    if n == 0: q = 0.
                    w0 = ca0 + q0 * cp; g *= (1. + q0 * cp / w0 * (C[t] / cp - 1.)) / ((ca + q * C[t]) / w0)
                t += 1
            val = ca + q * cl; NL[j, d] = n; TR[j, d] = ntr
            if d == 0: R[j, 0] = np.nan; X[j, 0] = np.nan; XB[j, 0] = np.nan
            else:
                a = val / pv[j]; R[j, d] = a - 1.
                if ntr == 0: X[j, d] = 0.; XB[j, d] = 0.
                else:
                    x = a - 1. - pe[j] * (cl / pc - 1.); X[j, d] = x if abs(x) >= 1e-12 else 0.
                    x = a * (1. - g); XB[j, d] = x if abs(x) >= 1e-12 else 0.
            E[j, d] = q * cl / val; pe[j] = E[j, d]; pv[j] = val; nl[j] = n; cash[j] = ca; anchor[j] = an; okind[j] = kind; RL[j] = res
        pc = cl
    return cash, nl, qty, ent, tp

def vol30(dc):
    """vol[d] in force on day d: the SD (n - 1) of the last 30 daily log returns at the close of day d - 1 (NaN before 30 returns exist)"""
    r = np.diff(np.log(dc)); out = np.full(len(dc), np.nan)
    if len(r) >= 30: out[31:] = np.lib.stride_tricks.sliding_window_view(r, 30)[:-1].std(1, ddof=1)
    return out

GATES = tuple((s, m) for s in (.10, .25, .50) for m in (14, 60))              # L2.P's grid: closed share, mean closed episode in days

def gate_states(rng, nd):
    """closed[g, d] for the six imposed states: Markov chains in days with P(open | closed) = 1 / m and P(closed | open) = s / (1 - s) / m; the
    chains of one world share their uniforms (common random numbers across the grid)"""
    u = rng.random(nd); out = np.zeros((len(GATES), nd), bool)
    for g, (s, m) in enumerate(GATES):
        a = s / (1. - s) / m; b = 1. / m; c = u[0] < s; out[g, 0] = c
        for d in range(1, nd): c = (u[d] >= b) if c else (u[d] < a); out[g, d] = c
    return out

# ------------------------------------------------------------------ the ladders of one world
FILLS = (('p05', .0005, True, COST), ('p10', .0010, True, COST), ('p15', .0015, True, COST), ('bp1', .0001, True, COST), ('same_bar', .0005, False, COST),   # section 7 element 4: the four fill rules and the frozen same-bar reading, at the primary cost
         ('p05_cost_free', .0005, True, 0.),                                   # a reading: the primary fill rule without the 2 bp a side (name, trade-through, rest memory, cost a side)
         ('p05_n_by_price', .0005, True, COST))                                # the primary fill rule with N by price alone (n_rule 'price'), 85 and 250 USD only
F_PRICE = 6
SIZES = (1000, 85, 250)                                                       # model accounts; the sleeve is C / 2
FIXED_N = (1, 2, 4, 8, 14, 20)                                                 # the zero-skill TE by lot count
KINDS = ('hv1', 'hv2_buy', 'hv2_soft', 'mv1')
MATTER = 2e-5                                                                 # a day 'matters' when the difference is at least one cent on the 500 USD sleeve that decides (owner's session, second check of C1)
STATS = ('mean', 'se', 'sd', 'days_S1i', 'days_S2', 'days_that_matter_S1i', 'days_that_matter_S2'); LOTS = ('open_lots', 'trades_per_day', 'twin_turnover', 'share_days_N0')      # the columns of world()'s two tables
PRE = 31                                                                       # days before 2014-01-01, for the first 30-day SD

def rules(f):
    """(the fill rule's name, the lot-count rule) of a row of FILLS"""
    return ('p05', 'price') if f == F_PRICE else (FILLS[f][0], 'value')

def plan(driftless):
    """(ladder rows, statistic rows). A ladder: (fill index, size, role, gate index), role 'open', 'gated', 'soft', 'floor05' or 'N<k>'. A
    statistic: (name, fill, size, gate, match, ladder a, ladder b): hv1 = X_a (or XB_a); hv2 = X_a - X_b; mv1 = R_a - R_b. Driftless cells: every fill
    rule at every size; drift cells: the primary one, for the critical values. In both N by price at 85 and 250 USD"""
    lad = []; st = []
    for f, s in [(f, s) for f in range(F_PRICE) for s in SIZES if driftless or f == 0] + [(F_PRICE, s) for s in SIZES[1:]]:
        o = len(lad); lad.append((f, s, 'open', -1))
        for mt in ('day', 'bar'): st.append(('hv1', f, s, -1, mt, o, -1))
        for g in range(len(GATES)):
            a = len(lad); lad += [(f, s, 'gated', g), (f, s, 'soft', g)]
            for mt in ('day', 'bar'): st += [('hv2_buy', f, s, g, mt, o, a), ('hv2_soft', f, s, g, mt, a + 1, a)]
        if s == 1000 and driftless: lad.append((f, s, 'floor05', -1)); st.append(('mv1', f, s, -1, 'raw', len(lad) - 1, o))
    if driftless:
        for N in FIXED_N: lad.append((0, 1000, f'N{N}', -1)); st.append((f'te_N{N}', 0, 1000, -1, 'day', len(lad) - 1, -1))
    return lad, st

def price_lots(size, mn):
    """per day the lot arithmetic of the starting sleeve (size / 2) at the day's minimum, a function of the price level alone (review-power RI; the
    arithmetic of HV2's merge rule): (N, 'soft''s lot as a share of the full lot: a quarter, raised to the minimum x 1.02, never above the full lot)"""
    v = size / 2.; mn = np.asarray(mn, float); N = W.n_lots(v, mn); full = v / np.maximum(N, 1); return N, np.minimum(full, np.maximum(.25 * full, mn * 1.02)) / full

def setup(lad, nd, closed, mnd=None):
    """the kernel's inputs per ladder; mnd: the minimum in force on each of the nd days (needed for N by price). A day with N = 0 by price has a buy
    share of 0: no new lot"""
    J = len(lad); share = np.ones((J, nd)); budget = np.empty(J); eps = np.empty(J); fee = np.empty(J); floor = np.full(J, .003); nfix = np.zeros((J, nd), np.int64); rest = np.empty(J, np.bool_)
    for j, (f, s, role, g) in enumerate(lad):
        budget[j] = s / 2.; eps[j] = FILLS[f][1]; rest[j] = FILLS[f][2]; fee[j] = FILLS[f][3]; soft = .25
        if role == 'floor05': floor[j] = .005
        if role[0] == 'N': nfix[j] = int(role[1:])
        if f == F_PRICE: N, q = price_lots(s, mnd); nfix[j] = np.maximum(N, 1); soft = q[PRE:]
        if g >= 0: share[j, PRE:] = np.where(closed[g], soft if role == 'soft' else 0., 1.)
        if f == F_PRICE: share[j, N == 0] = 0.
    return share, budget, eps, floor, nfix, rest, fee

def days_without_a_lot(lad, budget, R, mnd, a):
    """per ladder, the share of the days a.. on which the lot rule gives N = 0 at the day's first decision (the close before, the day's minimum), so that
    the day is 'not applicable' for that size (section 7, element 9); such days stay in every mean. 0 for a ladder with a fixed N"""
    V = budget[:, None] * np.cumprod(1. + np.where(np.isfinite(R), R, 0.), 1); out = np.zeros(len(lad))
    for j, (f, s, role, g) in enumerate(lad):
        if role[0] != 'N': out[j] = float((price_lots(s, mnd[a:])[0] == 0).mean()) if f == F_PRICE else float((V[j, a - 1:-1] / (mnd[a:] * 1.02) < 1.).mean())
    return out

def twin_turnover(E, dc):
    """per ladder and day d >= 1, the notional (as a share of its value) that the daily matched twin trades at the close of d when it moves from its
    drifted share e_{d-1} (1 + r) / (1 + e_{d-1} r) to the arm's e_d: zero on a day on which the arm did not trade"""
    r = dc[1:] / dc[:-1] - 1.; a = E[:, :-1]; t = np.abs(E[:, 1:] - a * (1. + r) / (1. + a * r)); t[t < 1e-12] = 0.; return np.c_[np.zeros(len(E)), t]

def world(cell, w, mn, scored=None):
    """one null world of a PW cell: per statistic over S1i + S2 the columns STATS (mean, HAC standard error, SD, days that differ from zero in S1i and
    in S2, days on which the difference is at least MATTER in S1i and in S2), per ladder the columns LOTS (average open lots, trades and daily
    twin turnover, share of days with N = 0) and the closed days per gate state. Dust is zero and a variance at or below VAR_MIN is no variance
    (standard error 0, no test)."""
    c = W.CELLS[cell]; nd = PRE + len(mn); H, L, C, ok, dc, _ = W.pw_bars(W.words_of(W.A_TWIN, W.W_PW, 0, cell, w), nd, c['sigma'], c['mu'], W.profile(c['profile']), W.NOTRADE)
    lad, st = plan(cell in W.DRIFTLESS); closed = gate_states(W.rng_of(W.A_TWIN, W.W_PW, 1, cell, w), len(mn)); mnd = np.r_[np.full(PRE, mn[0]), mn]; share, budget, eps, floor, nfix, rest, fee = setup(lad, nd, closed, mnd)
    J = len(lad); R, X, XB, E = (np.empty((J, nd)) for _ in range(4)); NL = np.empty((J, nd), np.int64); TR = np.empty((J, nd), np.int64)
    ladders(H, L, C, ok, 0, nd, vol30(dc), mnd, share, budget, eps, floor, nfix, rest, fee, HALF, R, X, XB, E, NL, TR)
    a = nd - (scored or W.NS); out = np.empty((len(st), len(STATS))); n1 = min(W.N1, nd - a)
    for i, (k, f, s, g, mt, p, q) in enumerate(st):
        Y = R if mt == 'raw' else (X if mt == 'day' else XB); y = np.array(Y[p, a:]) if q < 0 else Y[p, a:] - Y[q, a:]; y[np.abs(y) < DUST] = 0.; big = np.abs(y) >= MATTER
        v = hac(y); out[i] = y.mean(), math.sqrt(v / len(y)) if v > VAR_MIN else 0., y.std(ddof=1), np.count_nonzero(y[:n1]), np.count_nonzero(y[n1:]), np.count_nonzero(big[:n1]), np.count_nonzero(big[n1:])
    return out, np.c_[NL[:, a:].mean(1), TR[:, a:].mean(1), twin_turnover(E, dc)[:, a:].mean(1), days_without_a_lot(lad, budget, R, mnd, a)], np.c_[closed[:, -(nd - a):][:, :n1].sum(1), closed[:, -(nd - a):][:, n1:].sum(1)]
