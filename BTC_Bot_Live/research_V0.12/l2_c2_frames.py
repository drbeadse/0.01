"""L2.P, component C2 of batch L2 (PREREG-2 sections 3, 8, 9, 2.7): the frame families CMQ, CMR, TFR and TFB on one power world, as sufficient statistics from which
l2_c2_gates evaluates every planted effect. The forecasts, losses, events and tests are C1's compiled functions (l2_c1_frames, unchanged);
this module adds

  - each family's own worlds and seeds (2.8: CMQ and CMR no longer share a world), SR among them;
  - the second synthetic S3 segment: the arrays run over both, the window mean of each is stored (s3 = [sigma-bar 2.5%, 4.0%]);
  - KB warp-speed resamples per world instead of one, because a power cell has 400 worlds where a size study has 2,000: the pooled critical
    values would otherwise carry more noise than the power itself;
  - CMR's event-weighted estimate (the ratio of the day sums; the owner's session's reading (c) of D-V12-L2-18) beside the registered daily average;
  - the nuisances L2.P asks for: dispersion of the per-candle differential relative to the benchmark's loss and its design effect (CMQ, TFR,
    TFB), episode counts per state and window, the events' number, SD and design effect (CMR)."""
import math, os, sys, warnings

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_frames as F, l2_c2_worlds as P

KB = 8                                                                         # warp-speed resamples per world
ND2 = F.NDW + P.N33                                                            # 2013-01-01..2025-12-08 and the two S3 segments
LAST2 = np.isin(np.arange(ND2), [F.A18 - 1, F.A22 - 1, F.AE - 1, F.A3 - 1, ND2 - 1])     # the last day of every window: a CMR candle must close inside it
SCR = slice(F.A18, F.AE); NSC = F.NSC

def second(x, L):
    """the mean over the second S3 segment of the daily means of the per-origin values x (hourly starts since 2013-01-01), each origin counted only if its
    candle closes inside the segment (F.daily's rule for the first one)"""
    v = np.full(P.N3 * 24, np.nan); y = x[F.ND * 24:ND2 * 24]; v[:len(y)] = y; v[len(v) - L + 1:] = np.nan; v = v.reshape(P.N3, 24); ok = np.isfinite(v); c = ok.sum(1)
    if not c.any(): return math.nan
    return float((np.where(ok, v, 0.).sum(1)[c > 0] / c[c > 0]).mean())

def order(w, a, b):
    """(the value at sigma-bar 2.5%, at 4.0%) from those of the first and the second segment"""
    return (a, b) if P.s3_order(w)[0] == 0 else (b, a)

def draws(rng, block, k): return [S.sb_draw(float(rng.random()), rng.random(NSC), rng.random(NSC), block) for _ in range(k)]

def forecast_stats(xs, bs, hours, phases, floor, rng, w):
    """F.forecast_family's statistics of a family given the per-origin differentials xs and benchmark losses bs of its members, plus s3 (J x 2 x 2: the
    differential's and the loss's mean per S3 sigma-bar), zk (KB x 2J, resampled minus sample means), sd (J x 3: variances and covariance of
    the daily series), disp (J x 4: per-origin SD of the differential, mean benchmark loss, origins of one phase, their ratio)"""
    D, L, DP, LP, s3, sd, disp = [], [], [], [], [], [], []
    for x, b, h, p in zip(xs, bs, hours, phases):
        d, dp = F.daily(x, h, p); l, lp = F.daily(b, h, p); D.append(d); L.append(l); DP.append(dp); LP.append(lp); a3 = np.nanmean(d[F.AE:F.A3]), np.nanmean(l[F.AE:F.A3]); s3.append(np.array([order(w, a3[0], second(x, h)), order(w, a3[1], second(b, h))]))
        u, v = F._fill(d), F._fill(l); c = np.cov(u, v); sd.append([c[0, 0], c[0, 1], c[1, 1]]); q = x[F.A18 * 24:F.AE * 24]; q = q[np.isfinite(q)]; m = b[F.A18 * 24:F.AE * 24]; m = m[np.isfinite(m)].mean(); disp.append([q.std(ddof=1), m, NSC * 24 / h, q.std(ddof=1) / m])
    r = F.forecast_family(D, L, DP, LP, floor, (float(rng.random()), rng.random(NSC), rng.random(NSC))); A = np.array([F._fill(x) for x in D] + [F._fill(x) for x in L]); m = A.mean(1)
    zk = np.array([r['z']] + [A[:, i].mean(1) - m for i in draws(rng, r['block'], KB - 1)]); return dict(r, s3=np.array(s3), zk=zk, sd=np.array(sd), disp=np.array(disp))

# ------------------------------------------------------------------ CMQ
def cmq(lc, lh, ll, hv, st, rng, w):
    ep, ml = F.episodes(st); sig = np.sqrt(hv); H = F.hour_blocks(lc, lh, ll); xs, bs = [], []
    for h in F.CMQ_L: dd, ru = F.candle_depths(*H, h); a, b = F.cmq_losses(dd, ru, sig * math.sqrt(h / 24.), st, h, F.A17, F.A18, F.REFIT, F.TAUS); xs.append(b - a); bs.append(b)
    return dict({f'CMQ_{k}': np.asarray(v, float) for k, v in forecast_stats(xs, bs, F.CMQ_L, F.CMQ_L, max(10., 2. * ml), rng, w).items()}, CMQ_ep=np.array([ep, ml], float), CMQ_epc=episode_counts(st))

def episode_counts(st):
    """episodes per state (up, down) in S1i and S2 (a run is cut at a window's edge)"""
    out = []
    for w in ('S1i', 'S2'): x = st[slice(*F.WINDOWS[w])]; b = np.r_[True, x[1:] != x[:-1]]; out += [int((b & (x == s)).sum()) for s in (1, -1)]
    return np.array(out, float)

# ------------------------------------------------------------------ CMR
@njit(cache=False)
def event_sd(lc, lh, ll, sig, st, LM, step, a18, ae, last, move):
    """per state (0 up, 1 down): sum of y, of y^2 and the number of the events of the screen span, y = ln(P_end / P_{tau+2}) / sigma_rem before the
    control (which moves slowly and adds next to nothing to an event's SD); the event rule is F.cmr_events'"""
    o_ = np.zeros((2, 3)); n = len(lc); lu = math.log(1. + move); ld = math.log(1. - move)
    for d in range(a18, ae):
        up = st[d] > 0; s = 0 if up else 1
        for q in range(1440 // step):
            t0 = d * 1440 + q * step; t1 = t0 + LM
            if t1 > n or (last[d] and t1 > (d + 1) * 1440): break
            o = lc[t0 - 1]; tau = -1
            for m in range(LM):
                if (up and ll[t0 + m] <= o + ld) or (not up and lh[t0 + m] >= o + lu): tau = m; break
            if 0 <= tau <= LM - 3: y = (lc[t1 - 1] - lc[t0 + tau + 1]) / math.sqrt((LM - tau - 2) / 1440.) / sig[d]; o_[s, 0] += y; o_[s, 1] += y * y; o_[s, 2] += 1.
    return o_

def ratio_family(Y, K, YP, KP, B, G, floor, rng, s3):
    """the event-weighted estimate: every event counts once. Y, K, B, G (J x days): the day sums of y less its control, of the events, of the basis points and of
    sigma_rem; YP, KP per member (phases x days). The mean is the ratio of the sums, its variance that of the influence (Y - theta K) / mean(K) on
    the same days and blocks; the fields are F.event_family's"""
    J = len(Y); m = np.empty((J, 5)); v = np.empty(J); ph = np.full((J, 24, 2), np.nan); x = np.empty((J, 3)); U = []
    def infl(y, k): t = y.sum() / k.sum(); return t, (y - t * k) / k.mean()
    def mean(y, k): return y.sum() / k.sum() if k.sum() > 0 else math.nan
    for j in range(J):
        y, k = Y[j][SCR], K[j][SCR]; t, q = infl(y, k); U.append(q); m[j] = [t] + [mean(Y[j][slice(*F.WINDOWS[a])], K[j][slice(*F.WINDOWS[a])]) for a in F.WINDOWS]; v[j] = S.hac(q) / NSC; x[j] = B[j][SCR].sum() / k.sum(), G[j][SCR].sum() / k.sum(), k.mean()
        for p in range(len(YP[j])): t, q = infl(YP[j][p][SCR], KP[j][p][SCR]); ph[j, p] = t, S.hac(q) / NSC
    U = np.array(U); block = S.block_len(U.mean(0), floor); f = lambda q: S.sb_var(q, block); C = np.array([[(f(U[i] + U[k]) - f(U[i] - U[k])) / 4. for k in range(J)] for i in range(J)])
    zk = np.array([[Y[j][SCR][i].sum() / K[j][SCR][i].sum() - m[j, 0] for j in range(J)] for i in draws(rng, block, KB)]); return dict(m=m, v=v, ph=ph, C=C, z=zk[0], zk=zk, block=block, x=x, s3=s3)

def cmr(lc, lh, ll, hv, st, rng, w):
    """the registered daily average (CMR_*) and the event-weighted estimate (CME_*) of the four arms"""
    ep, ml = F.episodes(st); floor = max(10., 2. * ml); sig = np.sqrt(hv); R = {h: F.cmr_events(lc, lh, ll, sig, st, h * 60, 5 if h == 1 else 60, F.A17, F.A18, ND2, LAST2, F.MOVE) for h in F.CMR_L}; Q = {h: event_sd(lc, lh, ll, sig, st, h * 60, 5 if h == 1 else 60, F.A18, F.AE, LAST2, F.MOVE) for h in F.CMR_L}
    A, AP, B, G, K, YS, YP, KP, BS, GS, s3, e3, drop, ev = ([] for _ in range(14)); sg = [slice(F.AE, F.A3), slice(F.A3, ND2)]
    for h, side in F.CMR_ARMS:
        s = 1 if side > 0 else 0; Y, Bp, Sr, N, dr = (x[s] for x in R[h]); m = N > 0; c = N.sum(1)
        with np.errstate(invalid='ignore', divide='ignore'):
            q = [np.where(c > 0, z.sum(1) / c, np.nan) for z in (Y, Bp, Sr)]; A.append(q[0]); B.append(q[1]); G.append(q[2]); K.append(c); AP.append(np.where(m, Y / N, np.nan).T)
        YS.append(Y.sum(1)); YP.append(Y.T); KP.append(N.T); BS.append(Bp.sum(1)); GS.append(Sr.sum(1)); drop.append(dr[SCR].sum())
        with warnings.catch_warnings(): warnings.simplefilter('ignore', RuntimeWarning); s3.append(order(w, *[np.nanmean(q[0][x]) for x in sg])); e3.append(order(w, *[Y[x].sum() / N[x].sum() if N[x].sum() else math.nan for x in sg]))
        z = Q[h][s]; ev.append([z[2], math.sqrt(max(z[1] / z[2] - (z[0] / z[2]) ** 2, 0.)), float((c[SCR] > 0).mean())])
    r = F.event_family(A, AP, B, G, K, floor, (float(rng.random()), rng.random(NSC), rng.random(NSC))); a = np.array([x[SCR] for x in A]); zk = np.array([r['z']] + [np.nanmean(a[:, i], 1) - r['m'][:, 0] for i in draws(rng, r['block'], KB - 1)])
    sd = np.array([np.nanvar(x, ddof=1) for x in a]); e = ratio_family(YS, K, YP, KP, BS, GS, floor, rng, np.array(e3)); out = {f'CMR_{k}': np.asarray(v, float) for k, v in dict(r, s3=np.array(s3), zk=zk, sd=sd, disp=np.array(ev)).items()}
    out.update({f'CME_{k}': np.asarray(v, float) for k, v in e.items()}); out.update(CMR_drop=np.array(drop, float), CMQ_ep=np.array([ep, ml], float), CMQ_epc=episode_counts(st)); return out

# ------------------------------------------------------------------ TFB
def tfb(hc, rng, w):
    xs, bs = [], []; cd = np.empty((2, 2, 5))
    for j, h in enumerate(F.TFB_L):
        r, p, miss = F.tfb_scores(hc, h); xs.append(1.01 * r - p); bs.append(1.01 * r)
        for i, k in enumerate(('S1i', 'S2')): cd[j, i] = F.tfb_conditions(miss, h, k)
    return dict({f'TFB_{k}': np.asarray(v, float) for k, v in forecast_stats(xs, bs, F.TFB_L, F.TFB_L, 10., rng, w).items()}, TFB_cond=cd)

# ------------------------------------------------------------------ TFR
def tfr(qa, qm, qb, rng, w, name='TFR'):
    """benchmark (a) less the arm in QLIKE on the five first candles, from the per-origin losses of benchmark (a), the arm and the members' own base forecasts (origins
    from 2017-01-01); condition (b)'s statistics as F.tfr_stats"""
    pad = np.full(F.A17 * 24, np.nan); c = lambda x: np.r_[pad, x]; r = forecast_stats([c(qa[:, j] - qm[:, j]) for j in range(5)], [c(qa[:, j]) for j in range(5)], F.TFR_L, (24,) * 5, 10., rng, w); cb = np.empty((5, 6)); hv = lambda x: S.hac(x) / NSC
    for j, h in enumerate(F.TFR_L): u = F._fill(F.daily(c(qm[:, j] - qb[:, j]), h, 1)[0]); q = F._fill(F.daily(c(qm[:, j]), h, 1)[0]); cb[j] = [u.mean(), q.mean(), F._fill(F.daily(c(qb[:, j]), h, 1)[0]).mean(), *F._quad(hv, u, q)]
    return dict({f'{name}_{k}': np.asarray(v, float) for k, v in r.items()}, **{f'{name}_b': cb})

def tfr_pw(lc, rng, w):
    rvh = W.hourly_rv5(lc, ND2); hv, _ = F.daily_inputs(rvh, lc[1439::1440]); o, cs, Y = F.hier_targets(rvh); bench = F.benchmark_nodes(rvh, hv, o); rec, bas, neg = F.reconcile(F.har_base(cs, o, bench, Y), len(o)); y = Y[:, F.FIRST]
    return dict(tfr(F.qlike(y, bench[:, F.FIRST]), F.qlike(y, rec), F.qlike(y, bas), rng, w), TFR_neg=np.array([neg], float))

def tfr_hw(w, noise_sd):
    """HW: the null (the arm = the coherent optimal forecasts) and the noise construction at delta* (the arm's loss = the optimal forecasts' less MinT's gain over
    the noisy base forecasts), as F.hw_family_world, on C2's seeds"""
    rvh, H0, H1 = P.hw_path(w, F.NDW); hv, _ = F.daily_inputs(rvh, None); o, cs, Y = F.hier_targets(rvh); bench = F.benchmark_nodes(rvh, hv, o); opt = F.hw_optimal(H0, H1, o) * 1e4; y = Y[:, F.FIRST]; qa = F.qlike(y, bench[:, F.FIRST]); q0 = F.qlike(y, opt[:, F.FIRST]); out = tfr(qa, q0, q0, P.rng('TFR', P.W_HW, P.BOOT, 0, w), w)
    z = np.concatenate([P.member_rng('TFR', j, P.W_HW, P.HWV, 0, w).standard_normal((len(o), 24 // L)) for j, L in enumerate(F.TFR_L)], 1); rec, bas, neg = F.reconcile(F.noise_base(opt * np.exp(noise_sd * z - noise_sd ** 2 / 2.), Y), len(o)); gain = F.qlike(y, bas) - F.qlike(y, rec)
    out.update(tfr(qa, q0 - gain, q0, P.rng('TFR', P.W_HW, P.BOOT, 0, w), w, 'TFN')); out['TFN_neg'] = np.array([neg], float); return out

# ------------------------------------------------------------------ one world
def world(fam, wtype, cell, w, noise_sd=None):
    """one power world of a family: PW (cells 0-11), W0 and SR (cell 0), HW (TFR)"""
    if wtype == P.W_SR and fam not in ('CMQ', 'CMR'): raise ValueError('SR is never used for TFR or TFB (L2.P)')
    if wtype == P.W_HW: return tfr_hw(w, noise_sd)
    lc, lh, ll, tr = P.minute_path(fam, wtype, cell, w, F.NDW); rng = P.rng(fam, wtype, P.BOOT, cell, w); del tr
    if fam == 'TFB': return tfb(np.r_[0., lc[59::60]], rng, w)
    if fam == 'TFR': return tfr_pw(lc, rng, w)
    rvh = W.hourly_rv5(lc, ND2); hv, st = F.daily_inputs(rvh, lc[1439::1440]); return (cmq if fam == 'CMQ' else cmr)(lc, lh, ll, hv, st, rng, w)
