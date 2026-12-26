"""L2.C, component C1 of batch L2 (PREREG-2 sections 3, 8, 9 and 2.7): the frame families CMQ, CMR, TFR and TFB computed on one parametric
world, and the sufficient statistics from which l2_c1_gates.py evaluates every gate at every planted effect.

A forecast family's planted daily differential at relative improvement g is d' = (1 - g)(d - mu) + g L, L the benchmark's loss and mu the
cell's null-world mean (L2.P: centred first, then a multiplicative improvement of the arm's loss); it is linear in the pair (d, L), so the
means and the covariances of (d, L), and one warp-speed resample of the pair, give every statistic at every g after all worlds have run.
CMR's plant is a shift of y. Construction readings are listed in D-V12-L2-18 of L2_OWNER_SESSION.md."""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, scipy.stats as sst
from numba import njit
import l2_c1_worlds as W, l2_c1_stats as S

D0 = W.D2013; NDW = W.DEND - D0; ND = NDW + W.N3                              # the frame worlds: 2013-01-01..2025-12-08 and the S3 segment
A17, A18, A22, AE, A3 = W.D2017 - D0, W.D2018 - D0, W.D2022 - D0, NDW, ND      # day offsets of the window bounds
A16, A14 = W.D2016 - D0, W.D2014 - D0
WINDOWS = dict(S1i=(A18, A22), S2=(A22, AE), S3=(AE, A3), S1e=(A14, A18)); NSC = AE - A18
LAST = np.isin(np.arange(ND), [b - 1 for _, b in WINDOWS.values()])
REFIT = 30                                                                   # 2.7 L3: monthly, label-closed
TAUS = np.arange(1, 20) / 20.
CMQ_L = (4, 12); CMR_L = (1, 4); TFR_L = (1, 2, 4, 12, 24); TFB_L = (2, 12)
CMR_ARMS = ((1, 1), (1, -1), (4, 1), (4, -1))                                    # (hours, +1 R-up in a down state / -1 F-down in an up state); 2.8's order of the arms
CMR_SIDE = np.array([-1., 1., -1., 1.])                                      # the predicted sign: R-up negative, F-down positive
MOVE = .005

# ------------------------------------------------------------------ sigma-hat and states
@njit(cache=False)
def _har(rv, a16, every, min_train):
    """har5_cal_bc on a daily RV5 series (variance per day): the forecast variance for day t + 1 made at the end of day t (index t), as
    lib._har_benchmark: ln vol on ln rv, ln of the 5- and 22-day mean vol, weekend and Monday, least squares on rows [0, i - 1), refit every
    `every` rows from row `min_train`, Duan factor mean exp(2 e). dow0 is fixed by the calendar (day a16 = 2016-01-01, a Friday)."""
    n = len(rv); N = n - a16; X = np.ones((N, 6)); y = np.full(N, np.nan); v = np.sqrt(rv); out = np.full(n, np.nan)
    for i in range(N):
        t = a16 + i; s5 = 0.; s22 = 0.
        for k in range(22):
            if k < 5: s5 += v[t - k]
            s22 += v[t - k]
        w = (4 + i) % 7; X[i, 1] = math.log(v[t]); X[i, 2] = math.log(s5 / 5.); X[i, 3] = math.log(s22 / 22.); X[i, 4] = 1. if (w + 1) % 7 >= 5 else 0.; X[i, 5] = 1. if w == 6 else 0.
        if t + 1 < n: y[i] = math.log(v[t + 1])
    i = min_train
    while i < N:
        m = i - 1; A = X[:m]; b = np.linalg.solve(A.T @ A, A.T @ y[:m]); s = 0.
        for q in range(m):
            e = y[q]
            for c in range(6): e -= X[q, c] * b[c]
            s += math.exp(2. * e)
        s /= m
        for q in range(i, min(i + every, N)):
            p = 0.
            for c in range(6): p += X[q, c] * b[c]
            out[a16 + q] = math.exp(2. * p) * s
        i += every
    return out

def daily_inputs(rvh, ldc):
    """hv[d]: the HAR sigma-hat^2 (2.5: EWMA 0.94 of the daily closes before the first har5_cal_bc forecast) for day d from the engine close
    of day d - 1; st[d]: T20 for day d, sign of ln C(d - 1) - ln C(d - 21). rvh = hourly RV5 (days x 24), ldc = ln daily closes (None: HW)."""
    n = len(rvh); h = _har(rvh.sum(1), A16, 90, 730); hv = np.full(n, np.nan); hv[1:] = h[:-1]
    if ldc is None: r2 = rvh.sum(1)                                            # HW has no price path: its EWMA runs on the day's RV5
    else: r2 = np.r_[np.nan, np.diff(ldc) ** 2]
    e = _ewma(r2); m = ~np.isfinite(hv); hv[m] = np.r_[np.nan, e[:-1]][m]; st = np.zeros(n, np.int64)
    if ldc is not None: st[21:] = np.where(ldc[20:-1] > ldc[:-21], 1, -1)
    return hv, st

@njit(cache=False)
def _ewma(r2):
    v = np.full(len(r2), np.nan); s = np.nan
    for i in range(len(r2)):
        if r2[i] == r2[i]: s = r2[i] if s != s else .94 * s + .06 * r2[i]
        v[i] = s
    return v

def episodes(st):
    """(fewest episodes of a state in S1i and S2, mean episode length over the screen span) of the day states"""
    lo = 1 << 30
    for w in ('S1i', 'S2'):
        x = st[slice(*WINDOWS[w])]; b = np.r_[True, x[1:] != x[:-1]]
        for s in (1, -1): lo = min(lo, int((b & (x == s)).sum()))
    x = st[A18:AE]; return lo, len(x) / (1 + int((x[1:] != x[:-1]).sum()))

# ------------------------------------------------------------------ hourly blocks of the minute path
@njit(cache=False)
def hour_blocks(lc, lh, ll):
    """per hour: high, low, the largest fall from a price already printed and the largest rise (log units), tf28's dd_in and ru_in merged from
    the minute rows (a minute contributes its open against its low and its high; merging uses the high or low before the minute)"""
    n = len(lc) // 60; H = np.empty(n); L = np.empty(n); D = np.empty(n); U = np.empty(n)
    for i in range(n):
        h = -np.inf; l = np.inf; dd = 0.; ru = 0.
        for m in range(i * 60, i * 60 + 60):
            o = lc[m - 1] if m else 0.
            a = o - ll[m]; b = lh[m] - o
            if h - ll[m] > a: a = h - ll[m]
            if lh[m] - l > b: b = lh[m] - l
            if a > dd: dd = a
            if b > ru: ru = b
            if lh[m] > h: h = lh[m]
            if ll[m] < l: l = ll[m]
        H[i] = h; L[i] = l; D[i] = dd; U[i] = ru
    return H, L, D, U

@njit(cache=False)
def candle_depths(H, L, D, U, W_):
    """dd_in and ru_in (simple returns) of the candle of W_ hours that starts at each hour"""
    n = len(H) - W_ + 1; dd = np.empty(n); ru = np.empty(n)
    for i in range(n):
        h = H[i]; l = L[i]; a = D[i]; b = U[i]
        for k in range(i + 1, i + W_):
            a = max(a, D[k], h - L[k]); b = max(b, U[k], H[k] - l); h = max(h, H[k]); l = min(l, L[k])
        dd[i] = 1. - math.exp(-a); ru[i] = math.exp(b) - 1.
    return dd, ru

# ------------------------------------------------------------------ CMQ
@njit(cache=False)
def _merge(a, na, new):
    """merge the sorted `new` into the sorted a[:na] in place"""
    i = na - 1; j = len(new) - 1; k = na + len(new) - 1
    while j >= 0:
        if i >= 0 and a[i] > new[j]: a[k] = a[i]; i -= 1
        else: a[k] = new[j]; j -= 1
        k -= 1
    return na + len(new)

@njit(cache=False)
def _quant(a, n, taus, out):
    for q in range(len(taus)):
        x = taus[q] * (n - 1); k = int(math.floor(x)); f = x - k; out[q] = a[k] if k + 1 >= n else a[k] + f * (a[k + 1] - a[k])

@njit(cache=False)
def cmq_losses(dd, ru, sig, st, W_, a17, a18, every, taus):
    """per hourly start from day a18: the mean pinball loss over the 19 quantiles of cond and of blind for the target of the day's state (dd_in
    if up, ru_in if down, over sigma-hat_P); expanding quantiles from day a17, refit every 30 days, label-closed"""
    n = len(dd); q = len(taus); lc = np.full(n, np.nan); lb = np.full(n, np.nan); y1 = np.empty(n); y2 = np.empty(n)
    for i in range(n): z = sig[i // 24]; y1[i] = dd[i] / z; y2[i] = ru[i] / z
    P = np.empty((4, n)); m = np.zeros(4, np.int64); Q = np.empty((4, q)); done = a17 * 24; R = a18 * 24
    while R < n:
        hi = R - W_ + 1                                                       # origins whose candle closed by R
        up = np.empty(hi - done, np.bool_)
        for i in range(done, hi): up[i - done] = st[i // 24] > 0
        a = y1[done:hi]; b = y2[done:hi]
        m[0] = _merge(P[0], m[0], np.sort(a)); m[1] = _merge(P[1], m[1], np.sort(a[up])); m[2] = _merge(P[2], m[2], np.sort(b)); m[3] = _merge(P[3], m[3], np.sort(b[~up])); done = hi
        for k in range(4): _quant(P[k], m[k], taus, Q[k])
        for i in range(R, min(R + every * 24, n)):
            u = st[i // 24] > 0; y = y1[i] if u else y2[i]; k = 0 if u else 2; s0 = 0.; s1 = 0.
            for t in range(q):
                e = y - Q[k, t]; s0 += taus[t] * e if e >= 0 else (taus[t] - 1.) * e
                e = y - Q[k + 1, t]; s1 += taus[t] * e if e >= 0 else (taus[t] - 1.) * e
            lb[i] = s0 / q; lc[i] = s1 / q
        R += every * 24
    return lc, lb

# ------------------------------------------------------------------ CMR
@njit(cache=False)
def cmr_events(lc, lh, ll, sig, st, LM, step, a17, a18, nd, last, move):
    """one child frame of LM minutes, candles starting every `step` minutes: per state of the candle (0 up, 1 down), day and phase the sums over
    the events of y less its control, of the same in basis points and of sigma_rem, the counts (Y, B, G, K: 2 x nd x phases), and the events
    dropped (tau + 2 > t1 - 1; 2 x nd, on the day the candle starts).
    The day of an event is the UTC day of its decision (2.7 F3; owner's session, 2026-12-23), not the day on which its candle starts: the move is
    confirmed in minute tau and the order is decided at the open of minute tau + 1 (it executes from tau + 2, L12), so the day is that of
    minute t0 + tau + 1. The state, sigma-hat and the control stay those known at the candle's t0 (2.7 L10), on the day d it starts; that is why the
    sums are kept per state: day d + 1 can hold events of a candle that started under d's state.
    The control: the expanding mean of the same quantity over all minutes of the candles of the same state and decile of elapsed time, over
    the candles that started on the days up to d - 2 (every candle of day d - 1 that crosses midnight is still open at d 00:00). last[d]: the last
    day of a window, whose candles must close inside it (the horizon rule), so an event never leaves its window."""
    np_ = LM // step; Y = np.zeros((2, nd, np_)); B = np.zeros((2, nd, np_)); G = np.zeros((2, nd, np_)); K = np.zeros((2, nd, np_)); drop = np.zeros((2, nd))
    cs = np.zeros((2, 10)); cn = np.zeros((2, 10)); ps = np.zeros((2, 10)); pn = np.zeros((2, 10)); ns = np.zeros((2, 10)); nn = np.zeros((2, 10))
    w = np.zeros(LM); dec = np.empty(LM, np.int64); n = len(lc); lu = math.log(1. + move); ld = math.log(1. - move)
    for m in range(LM):
        dec[m] = m * 10 // LM
        if m <= LM - 3: w[m] = 1. / math.sqrt((LM - m - 2) / 1440.)
    for d in range(a17, nd):
        up = st[d] > 0; s = 0 if up else 1
        ns[:] = 0.; nn[:] = 0.; z = sig[d]
        for q in range(1440 // step):
            t0 = d * 1440 + q * step; t1 = t0 + LM
            if t1 > n: break
            e = lc[t1 - 1]
            for m in range(LM - 2): ns[s, dec[m]] += w[m] * (e - lc[t0 + m + 1]); nn[s, dec[m]] += 1.
            if d >= a18 and not (last[d] and t1 > (d + 1) * 1440):
                o = lc[t0 - 1]; tau = -1
                if up:
                    for m in range(LM):
                        if ll[t0 + m] <= o + ld: tau = m; break
                else:
                    for m in range(LM):
                        if lh[t0 + m] >= o + lu: tau = m; break
                if tau >= 0:
                    if tau > LM - 3: drop[s, d] += 1.
                    elif cn[s, dec[tau]] > 0.:                                  # a control exists once a day of the state has closed
                        g = dec[tau]; r = e - lc[t0 + tau + 1]; y = w[tau] * r / z - cs[s, g] / cn[s, g]; sr = z / w[tau]; k = (q * step % LM) // step; e_ = (t0 + tau + 1) // 1440
                        Y[s, e_, k] += y; B[s, e_, k] += y * sr * 1e4; G[s, e_, k] += sr; K[s, e_, k] += 1.
        cs += ps; cn += pn; ps[:] = ns / z; pn[:] = nn                          # day d - 1 becomes usable for day d + 1
    return Y, B, G, K, drop

# ------------------------------------------------------------------ TFB: B7.5's conformal PID against R53 (V0.11 b7_forecasts, unchanged)
@njit(cache=False)
def _fw_add(tree, i, d):
    n = len(tree) - 1
    while i <= n:
        tree[i] += d; i += i & (-i)

@njit(cache=False)
def _fw_kth(tree, k, top):
    n = len(tree) - 1; idx = 0; step = top
    while step > 0:
        if idx + step <= n and tree[idx + step] < k:
            idx += step; k -= tree[idx]
        step //= 2
    return idx

@njit(cache=False)
def _fw_q(tree, srt, m, p, top):
    pos = p * (m - 1); lo = int(math.floor(pos)); fr = pos - lo
    v0 = srt[_fw_kth(tree, lo + 1, top)]
    if fr == 0. or lo + 2 > m: return v0
    v1 = srt[_fw_kth(tree, lo + 2, top)]
    return v0 + fr * (v1 - v0)

@njit(cache=False)
def r53_bands(rank, srt, end, J, win, min_n):
    """q10, q50, q90 of the samples with end in (J - win, J] (b7_forecasts._r53_static without its tercile band)"""
    n = len(rank); tree = np.zeros(n + 1, np.int64); top = 1
    while top * 2 <= n: top *= 2
    out = np.full((len(J), 3), np.nan); p = 0; q = 0; m = 0
    for c in range(len(J)):
        while p < n and end[p] <= J[c]: _fw_add(tree, rank[p] + 1, 1); m += 1; p += 1
        while q < p and end[q] <= J[c] - win: _fw_add(tree, rank[q] + 1, -1); m -= 1; q += 1
        if m >= min_n:
            out[c, 0] = _fw_q(tree, srt, m, .1, top); out[c, 1] = _fw_q(tree, srt, m, .5, top); out[c, 2] = _fw_q(tree, srt, m, .9, top)
    return out

@njit(cache=False)
def pid(J, zJ, cJ, q0, sigJ, wkJ, h_steps, alpha, eta, KI, Csat, every, min_pairs):
    """b7_forecasts._pid with its scorecaster: conformal PID on the score s = |z - c|, feedback after h_steps hours"""
    nJ = len(J); q = np.full(nJ, np.nan); miss = np.zeros(nJ, np.int8); s = np.abs(zJ - cJ); XtX = np.zeros((6, 6)); Xty = np.zeros(6); beta = np.zeros(6)
    active = False; npairs = 0; qt = q0; E = 0.; nup = 0; integ = 0.; nxt = 0; m1 = 0.; m2 = 0.; m3 = 0.; X = np.zeros((nJ, 6)); lim = math.pi / 2 * .999
    for c in range(nJ):
        while nxt < c and J[nxt] + h_steps <= J[c]:
            if np.isfinite(q[nxt]):
                err = float(miss[nxt]); qt += eta * (err - alpha); E += err - alpha; nup += 1
                arg = min(max(E * math.log(nup + 1.) / (Csat * (nup + 1.)), -lim), lim); integ = KI * math.tan(arg); m3 = m2; m2 = m1; m1 = err
                if np.isfinite(s[nxt]):
                    x = X[nxt]
                    for i in range(6):
                        Xty[i] += x[i] * s[nxt]
                        for j in range(6): XtX[i, j] += x[i] * x[j]
                    npairs += 1
                    if npairs >= min_pairs and (npairs % every == 0 or not active):
                        beta = np.linalg.solve(XtX + 1e-8 * np.eye(6), Xty)
                        if not active:
                            a = 0.
                            for i in range(6): a += XtX[0, i] * beta[i]
                            qt -= a / npairs; active = True
            nxt += 1
        X[c, 0] = 1.; X[c, 1] = 100. * sigJ[c]; X[c, 2] = m1; X[c, 3] = m2; X[c, 4] = m3; X[c, 5] = wkJ[c]
        if not np.isfinite(zJ[c]) or not np.isfinite(cJ[c]): continue
        sh = 0.
        if active:
            for i in range(6): sh += X[c, i] * beta[i]
        qq = max(qt + integ + sh, 0.); q[c] = qq; miss[c] = 1 if s[c] > qq else 0
    return q, miss

@njit(cache=False)
def _sg(r):
    m = 0.
    for i in range(500): m += r[i]
    m /= 500.; s2 = 0.
    for i in range(500): s2 += (r[i] - m) ** 2
    s2 /= 500.; sg = np.empty(len(r))
    for i in range(len(r)): s2 = .94 * s2 + .06 * r[i] * r[i]; sg[i] = math.sqrt(s2)
    return sg

def tfb_scores(hc, L):
    """one TFB member on the hourly closes hc (ln price at each hour boundary, index = hours since 2013-01-01 00:00): per origin the 80% interval
    scores of R53 and of the PID band (log-return units), the PID's miss, NaN where a band is undefined (run_b75_band's arithmetic)"""
    r = np.r_[0., np.diff(hc)]; N = len(r); sg = _sg(r); cs = np.r_[0., np.cumsum(r)]; fut = np.full(N, np.nan); fut[:N - L] = cs[L + 1:N + 1] - cs[1:N - L + 1]; z = fut / (sg * math.sqrt(L))
    vals = z[:N - L]; end = np.arange(N - L) + L + 2; order = np.argsort(vals, kind='stable'); rank = np.empty(len(vals), np.int64); rank[order] = np.arange(len(vals)); srt = vals[order]
    J = np.arange(24 * 120, N); b = r53_bands(rank, srt, end, J, 24 * 365, 2000); Tn = len(J); KI = 10.; Csat = 2 / math.pi * (math.ceil(math.log(Tn) * KI) - 1 / math.log(Tn))
    eta = .005 / (2 * sst.norm.pdf(sst.norm.ppf(.9))); f = int(np.flatnonzero(np.isfinite(b[:, 0]))[0]); wk = (((J // 24) + 1) % 7 >= 5).astype(float)      # 2013-01-01 is a Tuesday (weekday 1)
    q, miss = pid(J, z[J], b[:, 1], float((b[f, 2] - b[f, 0]) / 2), sg[J], wk, L, .2, eta, KI, Csat, 24, 1000)
    s = sg[J] * math.sqrt(L); y = z[J]; out = np.full((3, N), np.nan)
    def isc(lo, hi): return s * ((hi - lo) + 2 / .2 * (np.maximum(lo - y, 0.) + np.maximum(y - hi, 0.)))
    out[0, J] = isc(b[:, 0], b[:, 2]); out[1, J] = isc(b[:, 1] - q, b[:, 1] + q); out[2, J] = np.where(np.isfinite(y) & np.isfinite(q), miss, np.nan)
    return out

def tfb_conditions(miss, L, w):
    """B7.5's conditions on the pooled-phase sequence of one window: P(miss after miss), its 90% upper bound, the LR_ind p from the Markov counts
    summed over the phase chains, the coverage and its fixed-b standard error (b7_forecasts.b75_pooled)"""
    a, b = WINDOWS[w]; h = np.arange(a * 24, b * 24 - L + 1); m = miss[h]; ph = h % L; c = np.zeros(4)
    for k in range(L):
        x = m[ph == k].astype(int); p, q = x[:-1], x[1:]; c += np.bincount(2 * p + q, minlength=4)
    n00, n01, n10, n11 = c; p01 = n01 / max(n00 + n01, 1); p11 = n11 / max(n10 + n11, 1); p1 = (n01 + n11) / max(c.sum(), 1)
    def ll(n0, n1, q): return (n0 * math.log(1 - q) if n0 and q < 1 else 0.) + (n1 * math.log(q) if n1 and q > 0 else 0.)
    lr = -2 * (ll(n00 + n10, n01 + n11, p1) - ll(n00, n01, p01) - ll(n10, n11, p11)); n1 = n11 + n10; cov = 1. - m
    return p11, float(sst.beta.ppf(.95, n11 + 1, n10)) if n1 else math.nan, float(1 - sst.chi2.cdf(lr, 1)), float(cov.mean()), math.sqrt(max(S.hac(cov), 0.) / len(cov))

# ------------------------------------------------------------------ TFR: temporal hierarchies with MinT
NODES = tuple((L, k) for L in TFR_L for k in range(1, 24 // L + 1)); FIRST = np.array([NODES.index((L, 1)) for L in TFR_L])
SMAT = np.array([[1. if (k - 1) * L <= h < k * L else 0. for h in range(24)] for L, k in NODES])      # 45 nodes x the 24 hours after the origin

def qlike(rv, f): x = rv / f; return x - np.log(x) - 1.

@njit(cache=False)
def _normal(F, XH, LY, a, b, XX, XY):
    """add rows a..b to the normal equations of the K nodes of one frame: regressors 1, ln last, ln mean 5, ln mean 22 (shared) and x_h(k)"""
    K = XH.shape[1]
    for i in range(a, b):
        for k in range(K):
            y = LY[i, k]; h = XH[i, k]
            for p in range(4):
                fp = F[i, p]; XY[k, p] += fp * y; XX[k, p, 4] += fp * h
                for q in range(p, 4): XX[k, p, q] += fp * F[i, q]
            XY[k, 4] += h * y; XX[k, 4, 4] += h * h

def shrink(R, V, n):
    """the shrinkage covariance of base residuals towards its diagonal (Schaefer and Strimmer 2005, as in temporal-hierarchy MinT) from R = E'E and
    V = (E^2)'(E^2) of n residual rows: (W, lambda)"""
    sd = np.sqrt(np.diag(R) / n); s2 = np.outer(sd, sd); C = R / n / s2; v = (V / s2 ** 2 - n * C * C) / (n * (n - 1.)); o = ~np.eye(len(R), dtype=bool)
    lam = min(max(float(v[o].sum() / (C[o] ** 2).sum()), 0.), 1.); C = C * (1 - lam); np.fill_diagonal(C, 1.); return C * s2, lam

def mint_rows(Wc):
    """the rows of S (S' W^-1 S)^-1 S' W^-1 of the five members' first candles"""
    A = np.linalg.solve(Wc, SMAT); return SMAT[FIRST] @ np.linalg.solve(SMAT.T @ A, A.T)

def hier_targets(rvh):
    """(origins i0.., Y): every origin from 2017-01-01 whose day ahead is in the data, the RV5 of the 45 nodes), RV5 in units of (1%)^2"""
    rv = rvh.ravel() * 1e4; cs = np.r_[0., np.cumsum(rv)]; o = np.arange(A17 * 24, len(rv) - 23)
    return o, cs, np.column_stack([cs[o + k * L] - cs[o + (k - 1) * L] for L, k in NODES])

def benchmark_nodes(rvh, hv, o):
    """benchmark (a) for every node: hv x the intraday profile share of the hours covered, the profile the mean RV5 by hour over the closed days
    from 2016-01-01, refit every 30 days (expanding, label-closed)"""
    d = o // 24; ver = (d - A17) // REFIT; nv = int(ver.max()) + 1; c = np.cumsum(rvh[A16:], 0); sh = c[A17 - A16 - 1 + REFIT * np.arange(nv)]; sh = sh / sh.sum(1, keepdims=True)
    cc = np.cumsum(np.c_[np.zeros(nv), sh, sh], 1); h = o % 24                     # cumulative profile over two days, one row per version
    return np.column_stack([cc[ver, h + k * L] - cc[ver, h + (k - 1) * L] for L, k in NODES]) * hv[d][:, None] * 1e4

def reconcile(fit, n_o):
    """walk-forward MinT on origins 0..n_o (origin 0 = 2017-01-01 00:00): at each refit row R (every 30 days from 2018-01-01) fit(n, R, m) returns the base
    forecasts of rows R..m from fits on rows 0..n (every hierarchy closed by R) and the second and fourth moments of those rows' residuals.
    Returns (reconciled, base) of the five first candles and the count of non-positive reconciled values replaced by the base forecast."""
    rec = np.full((n_o, 5), np.nan); bas = np.full((n_o, 5), np.nan); neg = 0; R = (A18 - A17) * 24
    while R < n_o:
        n = R - 23; m = min(R + REFIT * 24, n_o); f, A, B = fit(n, R, m); M = mint_rows(shrink(A, B, n)[0]); b = f[:, FIRST]; r = f @ M.T; bad = r <= 0
        neg += int(bad.sum()); rec[R:m] = np.where(bad, b, r); bas[R:m] = b; R = m
    return rec, bas, neg

BLOCK = 2048

def har_base(cs, o, bench, Y):
    """the base log-HARs: ln RV of a node on 1, ln RV of the frame's last candle, ln of the means of its last 5 and 22, ln of benchmark (a) for the
    node; one regression per node over the 24 offsets pooled, expanding from 2017-01-01, Duan factor mean(RV / exp(fit)). Fits and forecasts in
    double precision; the in-sample pass (residual moments, Duan factor) in single precision with double accumulators"""
    XH = np.log(bench); LY = np.log(Y); N, Q = Y.shape; Fs = [np.column_stack([np.ones(N), np.log(cs[o] - cs[o - L]), np.log((cs[o] - cs[o - 5 * L]) / 5.), np.log((cs[o] - cs[o - 22 * L]) / 22.)]) for L in TFR_L]
    cols = []; j = 0
    for L in TFR_L: cols.append(slice(j, j + 24 // L)); j += 24 // L
    XX = np.zeros((Q, 5, 5)); XY = np.zeros((Q, 5)); X = np.concatenate(Fs, 1); X4 = X.astype(np.float32); H4 = XH.astype(np.float32); Y4 = Y.astype(np.float32); P4 = np.empty_like(Y4); up = np.triu(np.ones((5, 5)), 1).T; state = dict(n=0)
    G = [(F, np.ascontiguousarray(XH[:, c]), np.ascontiguousarray(LY[:, c]), c) for F, c in zip(Fs, cols)]; buf = np.empty((BLOCK, Q), np.float32); e2 = np.empty((BLOCK, Q), np.float32)
    def fit(n, R, m):
        B = np.zeros((X.shape[1], Q))
        for g, (F, xh, ly, c) in enumerate(G):
            _normal(F, xh, ly, state['n'], n, XX[c], XY[c]); b = np.linalg.solve(XX[c] + up * XX[c].transpose(0, 2, 1), XY[c][:, :, None])[:, :, 0]; B[4 * g:4 * g + 4, c] = b[:, :4].T
            if g == 0: bh = np.empty(Q)
            bh[c] = b[:, 4]
        state['n'] = n; B4 = B.astype(np.float32); h4 = bh.astype(np.float32); sm = np.zeros(Q); A = np.zeros((Q, Q)); V = np.zeros((Q, Q))
        for i in range(0, n, BLOCK):
            k = min(i + BLOCK, n); q = P4[i:k]; t = buf[:k - i]; np.matmul(X4[i:k], B4, out=q); np.multiply(H4[i:k], h4, out=t); q += t; np.exp(q, out=q); np.divide(Y4[i:k], q, out=t); sm += t.sum(0)
        sm /= n; s4 = sm.astype(np.float32)
        for i in range(0, n, BLOCK):
            k = min(i + BLOCK, n); t = buf[:k - i]; u = e2[:k - i]; np.multiply(P4[i:k], s4, out=t); np.subtract(Y4[i:k], t, out=t); A += t.T @ t; np.multiply(t, t, out=u); V += u.T @ u
        return np.exp(X[R:m] @ B + XH[R:m] * bh) * sm, A, V
    return fit

def noise_base(f, Y):
    """HW's power construction (L2.P): the base forecasts f (the coherent optimal ones times independent lognormal noise per node) are fixed, so the
    residual moments accumulate"""
    st = dict(n=0, A=np.zeros((45, 45)), V=np.zeros((45, 45)))
    def fit(n, R, m):
        E = Y[st['n']:n] - f[st['n']:n]; st['A'] = st['A'] + E.T @ E; E = E * E; st['V'] = st['V'] + E.T @ E; st['n'] = n; return f[R:m], st['A'], st['V']
    return fit

def hw_optimal(H0, H1, o):
    """the hourly optimal forecasts of the 24 hours after every origin, summed to the nodes: the hours of a day already begun with that day's variance
    known, the hours of the next day (or of a day that starts at the origin) with its cascade expectation"""
    a = np.concatenate([H0, H0[-1:]]).ravel(); b = H1.ravel(); d = o // 24; h = o % 24; ca = np.r_[0., np.cumsum(a)]; cb = np.r_[0., np.cumsum(b)]; end = (d + 1) * 24; out = np.empty((len(o), len(NODES)))
    for j, (L, k) in enumerate(NODES):
        s = o + (k - 1) * L; e = s + L; x = ca[e] - ca[s]; m = np.minimum(e, end); y = np.where(m > s, cb[np.maximum(m, s)] - cb[s], 0.) + np.where(e > end, ca[e] - ca[np.maximum(s, end)], 0.); out[:, j] = np.where(h == 0, x, y)
    return out

# ------------------------------------------------------------------ daily series and their sufficient statistics
def daily(x, L, P, hours=None):
    """per-origin values at hourly starts x[i] (i = hours since 2013-01-01) -> (daily mean (ND), daily mean per phase (P, ND)), each origin counted in a
    window only if its candle closes inside it (the horizon rule)"""
    n = ND * 24; v = np.full(n, np.nan); m = min(n, len(x)); v[:m] = x[:m]
    for a, b in WINDOWS.values(): v[b * 24 - L + 1:b * 24] = np.nan
    v = v.reshape(ND, 24)
    with np.errstate(invalid='ignore'):
        ok = np.isfinite(v); c = ok.sum(1); d = np.where(c > 0, np.where(ok, v, 0.).sum(1) / np.maximum(c, 1), np.nan); q = np.full((P, ND), np.nan)
        for k in range(P): s = v[:, k::P]; g = ok[:, k::P]; c = g.sum(1); q[k] = np.where(c > 0, np.where(g, s, 0.).sum(1) / np.maximum(c, 1), np.nan)
    return d, q

def _fill(x):
    """a screen series of a forecast member: the last day of a window can lack a phase (its candle would cross the window's end); it takes the
    series' mean, so it adds nothing to the numerator"""
    y = x[A18:AE]; m = ~np.isfinite(y)
    return np.where(m, y[~m].mean(), y) if m.any() else y

def _quad(f, a, b):
    """f is a quadratic form (a variance): (f(a), its bilinear form at (a, b), f(b)); each series scaled to unit size first"""
    sa = np.abs(a).mean() or 1.; sb = np.abs(b).mean() or 1.; a = a / sa; b = b / sb; return f(a) * sa * sa, (f(a + b) - f(a - b)) / 4. * sa * sb, f(b) * sb * sb

def _means(x): return [np.nanmean(x[slice(*WINDOWS[w])]) if np.isfinite(x[slice(*WINDOWS[w])]).any() else np.nan for w in WINDOWS]

def forecast_family(D, L, DP, LP, floor, u):
    """sufficient statistics of a forecast family: D, L (J x ND) daily differentials and benchmark losses, DP, LP per member (P_j x ND); u = the uniforms
    of the warp-speed resample. m (J x 2 x 5): screen mean and the window means; v (J x 3): fixed-b variances of the screen means (dd, dL, LL); ph
    (J x 24 x 5): per phase mean d, mean L and the three variances; C (2J x 2J): the bootstrap covariance of the means; z (2J): resampled minus
    sample means; block"""
    J = len(D); Ds = np.array([_fill(x) for x in D]); Ls = np.array([_fill(x) for x in L]); n = Ds.shape[1]; block = S.block_len(Ds.mean(0), floor); hv = lambda x: S.hac(x) / n
    m = np.array([[[Ds[j].mean(), *_means(D[j])], [Ls[j].mean(), *_means(L[j])]] for j in range(J)]); v = np.array([_quad(hv, Ds[j], Ls[j]) for j in range(J)]); ph = np.full((J, 24, 5), np.nan)
    for j in range(J):
        for k in range(len(DP[j])): a, b = _fill(DP[j][k]), _fill(LP[j][k]); ph[j, k] = [a.mean(), b.mean(), *_quad(hv, a, b)]
    A = np.concatenate([Ds, Ls]); sc = np.abs(A).mean(1); A = A / sc[:, None]; f = lambda x: S.sb_var(x, block); dg = [f(x) for x in A]; C = np.empty((2 * J, 2 * J))
    for i in range(2 * J):
        for k in range(i, 2 * J): C[i, k] = C[k, i] = (dg[i] if i == k else (f(A[i] + A[k]) - f(A[i] - A[k])) / 4.) * sc[i] * sc[k]
    idx = S.sb_draw(u[0], u[1], u[2], block); z = (A[:, idx].mean(1) - A.mean(1)) * sc
    return dict(m=m, v=v, ph=ph, C=C, z=z, block=block)

def event_family(A, AP, B, G, K, floor, u):
    """CMR: A (J x ND) daily means of y less its control (NaN on days without an event), AP per phase, B basis points, G sigma_rem, K events per day. The mean
    over event days; its variance from the ratio's influence series I (a - mean) / mean(I)"""
    J = len(A); U = []; m = np.empty((J, 5)); v = np.empty(J); ph = np.full((J, 24, 2), np.nan); x = np.empty((J, 3)); n = NSC
    def infl(a): i = np.isfinite(a); t = a[i].mean(); return t, np.where(i, a - t, 0.) / i.mean()
    for j in range(J):
        a = A[j][A18:AE]; t, q = infl(a); U.append(q); m[j] = [t, *_means(A[j])]; v[j] = S.hac(q) / n; x[j] = np.nanmean(B[j][A18:AE]), np.nanmean(G[j][A18:AE]), np.nanmean(np.where(np.isfinite(a), K[j][A18:AE], np.nan))
        for k in range(len(AP[j])): t, q = infl(AP[j][k][A18:AE]); ph[j, k] = t, S.hac(q) / n
    U = np.array(U); block = S.block_len(U.mean(0), floor); f = lambda y: S.sb_var(y, block); C = np.array([[(f(U[i] + U[k]) - f(U[i] - U[k])) / 4. for k in range(J)] for i in range(J)])
    idx = S.sb_draw(u[0], u[1], u[2], block); z = np.array([np.nanmean(A[j][A18:AE][idx]) for j in range(J)]) - m[:, 0]
    return dict(m=m, v=v, ph=ph, C=C, z=z, block=block, x=x, ev=np.array([np.nansum(k[A18:AE]) for k in K]))

FAMILIES = ('CMQ', 'CMR', 'TFR', 'TFB')
def warp_u(fam, wtype, cell, w):
    g = W.rng_of(W.A_FRAMES, wtype, 1 + FAMILIES.index(fam), cell, w); return float(g.random()), g.random(NSC), g.random(NSC)

# ------------------------------------------------------------------ one world
def _flat(fam, r): return {f'{fam}_{k}': np.asarray(v, float) for k, v in r.items()}

def cm_families(lc, lh, ll, hv, st, wtype, cell, w):
    out = {}; ep, ml = episodes(st); floor = max(10., 2. * ml); sig = np.sqrt(hv); H = hour_blocks(lc, lh, ll); D = []; L = []; DP = []; LP = []
    for h in CMQ_L:
        dd, ru = candle_depths(*H, h); a, b = cmq_losses(dd, ru, sig * math.sqrt(h / 24.), st, h, A17, A18, REFIT, TAUS); d, dp = daily(b - a, h, h); l, lp = daily(b, h, h); D.append(d); L.append(l); DP.append(dp); LP.append(lp)
    out.update(_flat('CMQ', forecast_family(D, L, DP, LP, floor, warp_u('CMQ', wtype, cell, w)))); out['CMQ_ep'] = np.array([ep, ml], float); R = {}
    for h in CMR_L: R[h] = cmr_events(lc, lh, ll, sig, st, h * 60, 5 if h == 1 else 60, A17, A18, ND, LAST, MOVE)
    A = []; AP = []; B = []; G = []; K = []; drop = []; ev = []
    for h, side in CMR_ARMS:
        s = 1 if side > 0 else 0; Y, Bp, Sr, N, dr = (x[s] for x in R[h]); m = N > 0       # R-up: the candles that started in a down state; F-down: in an up state
        with np.errstate(invalid='ignore', divide='ignore'):
            c = np.where(m, N, 0.).sum(1); q = [np.where(c > 0, np.where(m, z, 0.).sum(1) / c, np.nan) for z in (Y, Bp, Sr)]
            A.append(q[0]); B.append(q[1]); G.append(q[2]); K.append(c); AP.append(np.where(m, Y / N, np.nan).T); drop.append(dr[A18:AE].sum()); ev.append(Y[A18:AE].sum() / N[A18:AE].sum())
    out.update(_flat('CMR', event_family(A, AP, B, G, K, floor, warp_u('CMR', wtype, cell, w)))); out['CMR_drop'] = np.array(drop, float); out['CMR_mev'] = np.array(ev, float); return out

def tfb_family(hc, wtype, cell, w):
    D = []; L = []; DP = []; LP = []; cd = np.empty((2, 2, 5))
    for j, h in enumerate(TFB_L):
        r, p, miss = tfb_scores(hc, h); d, dp = daily(1.01 * r - p, h, h); l, lp = daily(1.01 * r, h, h); D.append(d); L.append(l); DP.append(dp); LP.append(lp)
        for i, k in enumerate(('S1i', 'S2')): cd[j, i] = tfb_conditions(miss, h, k)
    out = _flat('TFB', forecast_family(D, L, DP, LP, 10., warp_u('TFB', wtype, cell, w))); out['TFB_cond'] = cd; return out

def tfr_stats(Y, bench, arm, base, wtype, cell, w, extra=None):
    """benchmark (a) less the arm in QLIKE on the five first candles; base = the members' own base forecasts (condition (b))"""
    D = []; L = []; DP = []; LP = []; cb = np.empty((5, 6)); hv = lambda x: S.hac(x) / NSC; pad = np.full(A17 * 24, np.nan)
    for j, h in enumerate(TFR_L):
        y = Y[:, FIRST[j]]; qa = qlike(y, bench[:, FIRST[j]]); qm = qlike(y, arm[:, j]); qb = qlike(y, base[:, j]); d, dp = daily(np.r_[pad, qa - qm], h, 24); l, lp = daily(np.r_[pad, qa], h, 24); D.append(d); L.append(l); DP.append(dp); LP.append(lp)
        u = _fill(daily(np.r_[pad, qm - qb], h, 1)[0]); q = _fill(daily(np.r_[pad, qm], h, 1)[0]); cb[j] = [u.mean(), q.mean(), _fill(daily(np.r_[pad, qb], h, 1)[0]).mean(), *_quad(hv, u, q)]
    out = _flat('TFR', forecast_family(D, L, DP, LP, 10., warp_u('TFR', wtype, cell, w))); out['TFR_b'] = cb; return out

def hw_noise_sd(worlds=12, per=360, target=.045):
    """the SD of HW's log forecast noise at which the oracle reconciliation gain is delta* (L2.P): the oracle weights every node by the true variance of
    its noise at that origin (proportional to the squared forecast), the gain is sum over the five members of QLIKE(noisy base) less QLIKE(oracle), over the
    sum of QLIKE(noisy base). Calibration worlds with their own spawn key; bisection on common noise draws. Returns (sd, the gain there, origins)"""
    f = []; y = []; z = []
    for w in range(worlds):
        rvh, H0, H1 = W.hw_world(W.rng_of(W.A_FRAMES, W.W_HW, 8, 0, w), W.words_of(W.A_FRAMES, W.W_HW, 8, 1, w), NDW, W.profile('cos1.5' if w % 4 >= 2 else 'flat'), W.N3, W.SIGMAS[w % 2], W.profile('cos1.5')); o, cs, Y = hier_targets(rvh)
        ix = np.linspace((A18 - A17) * 24, (AE - A17) * 24 - 25, per).astype(int); ix = ix - ix % 24 + np.arange(per) % 24; f.append(hw_optimal(H0, H1, o)[ix] * 1e4); y.append(Y[ix]); z.append(W.rng_of(W.A_FRAMES, W.W_HW + 5, 8, w).standard_normal((per, len(NODES))))
    f = np.concatenate(f); y = np.concatenate(y)[:, FIRST]; z = np.concatenate(z); X = SMAT.T[None] / f[:, None, :] ** 2; M = SMAT[FIRST] @ np.linalg.solve(X @ SMAT, X)
    def gain(s):
        b = f * np.exp(s * z - s * s / 2.); r = np.einsum('ijk,ik->ij', M, b); qb = qlike(y, b[:, FIRST]).mean(0).sum(); return (qb - qlike(y, r).mean(0).sum()) / qb
    lo, hi = 0., .5
    for _ in range(40):
        m = (lo + hi) / 2.
        if gain(m) < target: lo = m
        else: hi = m
    return (lo + hi) / 2., gain((lo + hi) / 2.), len(f)

def minute_family_world(wtype, cell, w, tfr=True, tfb=True, cm=True):
    """one null world of PW (cell 0-11) or W0 (cell 0): CMQ, CMR, TFB and, on PW, TFR"""
    s3 = W.SIGMAS[w % 2]; p3 = W.profile('cos1.5')                               # the S3 segment: sigma-bar 2.5% in even worlds, 4.0% in odd ones
    if wtype == W.W_PW: c = W.CELLS[cell]; a = (0, c['sigma'], c['mu'], W.profile(c['profile']), W.NOTRADE)
    else: a = (1, 0., 0., W.w0_profile(), W.NOTRADE)
    lc, lh, ll, tr = W.minute_world(W.words_of(W.A_FRAMES, wtype, 0, cell, w), NDW, *a, W.N3, s3, p3); rvh = W.hourly_rv5(lc, ND); hv, st = daily_inputs(rvh, lc[1439::1440]); out = {}
    if cm: out.update(cm_families(lc, lh, ll, hv, st, wtype, cell, w))
    if tfb: out.update(tfb_family(np.r_[0., lc[59::60]], wtype, cell, w))
    del lc, lh, ll, tr
    if tfr and wtype == W.W_PW:
        o, cs, Y = hier_targets(rvh); bench = benchmark_nodes(rvh, hv, o); rec, bas, neg = reconcile(har_base(cs, o, bench, Y), len(o)); out.update(tfr_stats(Y, bench, rec, bas, wtype, cell, w)); out['TFR_neg'] = np.array([neg], float)
    return out

def hw_family_world(w, noise_sd=None):
    """one HW world for TFR: the null (the arm = the coherent optimal forecasts, which every MinT leaves unchanged) and, with noise_sd, the noise
    construction: q = the daily gain of MinT over the noisy base, whose sufficient statistics are those of the null differential plus the gain"""
    rvh, H0, H1 = W.hw_world(W.rng_of(W.A_FRAMES, W.W_HW, 0, 0, w), W.words_of(W.A_FRAMES, W.W_HW, 9, 0, w), NDW, W.profile('cos1.5' if w % 4 >= 2 else 'flat'), W.N3, W.SIGMAS[w % 2], W.profile('cos1.5'))
    hv, _ = daily_inputs(rvh, None); o, cs, Y = hier_targets(rvh); bench = benchmark_nodes(rvh, hv, o); opt = hw_optimal(H0, H1, o) * 1e4; out = tfr_stats(Y, bench, opt[:, FIRST], opt[:, FIRST], W.W_HW, 0, w)
    if noise_sd:
        g = [W.rng_of(W.A_FRAMES, W.W_HW + 5, j, w) for j in range(5)]; z = np.concatenate([g[j].standard_normal((len(o), 24 // L)) for j, L in enumerate(TFR_L)], 1)   # member-level draws: world type + 5
        rec, bas, neg = reconcile(noise_base(opt * np.exp(noise_sd * z - noise_sd ** 2 / 2.), Y), len(o)); q0 = qlike(Y[:, FIRST], opt[:, FIRST]); gain = qlike(Y[:, FIRST], bas) - qlike(Y[:, FIRST], rec)
        out.update({k.replace('TFR_', 'TFN_'): v for k, v in tfr_gain_stats(Y, bench, q0 - gain, q0, w).items()}); out['TFN_neg'] = np.array([neg], float)
    return out

def tfr_gain_stats(Y, bench, qarm, qbase, w):
    """tfr_stats with the arm's and the base's per-origin QLIKE given (HW's noise construction: the arm's loss is the optimal forecast's less MinT's
    gain over the noisy base, so the centred null differential plus the gain is the planted differential, and the arm less its base is minus the gain)"""
    D = []; L = []; DP = []; LP = []; cb = np.empty((5, 6)); hv = lambda x: S.hac(x) / NSC; pad = np.full(A17 * 24, np.nan)
    for j, h in enumerate(TFR_L):
        qa = qlike(Y[:, FIRST[j]], bench[:, FIRST[j]]); d, dp = daily(np.r_[pad, qa - qarm[:, j]], h, 24); l, lp = daily(np.r_[pad, qa], h, 24); D.append(d); L.append(l); DP.append(dp); LP.append(lp)
        u = _fill(daily(np.r_[pad, qarm[:, j] - qbase[:, j]], h, 1)[0]); q = _fill(daily(np.r_[pad, qarm[:, j]], h, 1)[0]); cb[j] = [u.mean(), q.mean(), _fill(daily(np.r_[pad, qbase[:, j]], h, 1)[0]).mean(), *_quad(hv, u, q)]
    out = _flat('TFR', forecast_family(D, L, DP, LP, 10., warp_u('TFR', W.W_HW, 0, w))); out['TFR_b'] = cb; return out
