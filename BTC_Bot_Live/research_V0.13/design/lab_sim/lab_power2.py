"""SYNTHETIC ONLY. Second and final power sketch for the shadow execution lab (V0.13 item 1 with item 2). No market file is read.
Changes against lab_power.py: the six policies of the design (now, w15, w60, today, inside_peg, r5), chunks with their own seeds, several bandwidths, the drift formula checked against a drift that is really added."""
import sys, json, time, math
import numpy as np
from numba import njit
sys.argv = sys.argv[:1] + ['x', '1'] if len(sys.argv) < 2 else sys.argv
src = open('lab_power.py').read().split('@njit(cache=True)\ndef order')[0]; exec(src.replace('(cache=True)', ''))          # the same world()

@njit
def order(m, hs, t0, side, wait, d, peg, step, dr):
    m0 = m[t0]
    if wait == 0: return side * (m[t0 + 1] - m0) + dr / H4 + hs[t0 + 1], 1, 1
    pl = t0; lim = m[t0] - side * hs[t0]; nrep = 0
    for i in range(t0 + 1, t0 + wait + 1):
        mi = m[i] + side * dr * (i - t0) / H4
        if side * (mi - (lim - side * d)) <= 0: return side * (lim - m0), 0, i - t0
        every = step if nrep < 6 else 4 * step
        if i - pl >= every:
            best = mi - side * hs[i]
            if side * (lim - best) < 0:
                lim = best + (side * hs[i] * (i - t0) / wait if peg and hs[i] > 1. else 0.); pl = i; nrep += 1
    e = t0 + wait + 1
    return side * (m[e] - m0) + dr + hs[e] if wait == H4 else side * (m[e] - m0) + dr * wait / H4 + hs[e], 1, wait

@njit
def run(m, hs, nd, d, waits, pegs, steps, dr):
    P = len(waits); C = np.empty((nd * 24, 2, P), np.float32); X = np.empty((nd * 24, 2, P), np.int8); T = np.empty((nd * 24, 2, P), np.int32); R = np.empty(nd * 24, np.float32)
    for h in range(nd * 24):
        t0 = h * 240 + 20; R[h] = m[t0 + H4] - m[t0]
        for s in range(2):
            for j in range(P): C[h, s, j], X[h, s, j], T[h, s, j] = order(m, hs, t0, 1. if s == 0 else -1., waits[j], d, pegs[j], steps[j], dr)
    return C, X, T, R

NM = ['now', 'w15', 'w60', 'today', 'inside_peg', 'r5']; W = np.array([0, 60, 240, 960, 960, 960]); P_ = np.array([0, 0, 0, 0, 1, 0]); ST = np.array([60, 60, 60, 60, 60, 20])
def nw_t(z, b):
    n = z.shape[-1]; mu = z.mean(-1); e = z - mu[..., None]; L = max(1, int(b * n)); v = (e * e).mean(-1)
    for k in range(1, L + 1): v = v + 2 * (1 - k / (L + 1)) * (e[..., k:] * e[..., :-k]).sum(-1) / n
    return mu / np.sqrt(np.maximum(v, 1e-12) / n), np.sqrt(np.maximum(v, 1e-12) / n)

ND, CH = 1820, 8; out = {}; T00 = time.time(); LOOKS = list(range(84, 365, 28))
for name, vol, d, seed in (('quiet-fast', .35, 2.5, 1), ('mid-fast', .55, 4., 2), ('mid-slow', .55, 8., 3), ('wild-slow', .90, 13., 4)):
    CC, XX, TT, RR, FF = [], [], [], [], []; drift = []
    for c in range(CH):
        m, hs, dv = world(ND, vol, 20270200 + 100 * seed + c, .45, .95); C, X, T, R = run(m, hs, ND, d, W, P_, ST, 0.); CC.append(C); XX.append(X); TT.append(T); RR.append(R)
        f = np.r_[0., dv[:ND - 1]] + .2 * np.random.default_rng(c).standard_normal(ND); FF.append(f)
        if c < 3: drift.append(run(m, hs, ND, d, W, P_, ST, 27.25)[0].astype(float).mean((0, 1)) - C.astype(float).mean((0, 1)))
    C, X, T, R, f = np.concatenate(CC), np.concatenate(XX), np.concatenate(TT), np.concatenate(RR), np.concatenate(FF); nd = ND * CH; sg = np.stack([R, -R], 1).astype(float); S2 = float((sg ** 2).mean())
    o = out[name] = dict(vol_ann=vol, d_bp=d, days=nd, sd_4h=round(float(R.std()), 1), policy={}, contrast={}); dr = np.mean(drift, 0)
    for j, p in enumerate(NM):
        c = C[:, :, j].astype(float); o['policy'][p] = dict(cost0=round(c.mean(), 2), sd_order=round(float(c.std()), 2), taker=round(float(X[:, :, j].mean()), 4), beta=round(float((c * sg).mean() / S2), 4), drift_formula=round(27.25 * float((c * sg).mean() / S2), 2), drift_direct=round(float(dr[j]), 2), median_min=float(np.median(T[:, :, j])) / 4)
    for fee in (0., 25.):
        for j in (0, 1, 2, 4, 5):
            dc = (C[:, :, j] - C[:, :, 3]).astype(float) + fee * (X[:, :, j].astype(float) - X[:, :, 3]); pair = dc.mean(1); day = pair.reshape(nd, 24).mean(1)
            z = day - day.mean(); ac = [round(float((z[k:] * z[:-k]).mean() / (z * z).mean()), 2) for k in (1, 7)]
            r = dict(mean=round(day.mean(), 2), sd_order=round(float(dc.std()), 2), sd_pair=round(float(pair.std()), 2), sd_day=round(float(day.std()), 2), sd_longrun=round(math.sqrt(day.reshape(-1, 28).mean(1).var(ddof=1) * 28), 2), acf1_7=ac)
            st = np.concatenate([np.arange(0, ND - 364, 14) + c * ND for c in range(CH)]); Z = np.stack([z[a:a + 364] for a in st])
            for b in (.1, .3):
                M = np.stack([np.stack(nw_t(Z[:, :L], b)) for L in LOOKS])                      # look x (t, se) x window
                t0 = np.where(True, M[:, 0], 0); worst = t0.min(0); q = r[f'b{b}'] = dict(crit_1s_025=round(float(np.quantile(-worst, .975)), 2), halfwidth90_84=round(float(np.median(M[0, 1]) * (1.70 if b == .1 else 2.6)), 2), halfwidth90_364=round(float(np.median(M[-1, 1]) * (1.70 if b == .1 else 2.6)), 2))
                for cr in ((3.8,) if b == .1 else (5.,)):
                    q['false'] = round(float((worst <= -cr).mean()), 3)
                    for dl in (1., 2., 5., 10.):
                        hit = np.full(Z.shape[0], 9999)
                        for i in range(len(LOOKS) - 1, -1, -1): hit[(Z[:, :LOOKS[i]].mean(1) - dl) / M[i, 1] <= -cr] = LOOKS[i]
                        q[f'win{int(dl)}'] = dict(p84=round(float((hit <= 84).mean()), 2), p168=round(float((hit <= 168).mean()), 2), p364=round(float((hit <= 364).mean()), 2))
                    same = np.full(Z.shape[0], 9999)
                    for i in range(len(LOOKS) - 1, -1, -1): same[np.abs(Z[:, :LOOKS[i]].mean(1)) + cr * M[i, 1] <= 2.] = LOOKS[i]
                    q['same2'] = dict(p84=round(float((same <= 84).mean()), 2), p168=round(float((same <= 168).mean()), 2), p364=round(float((same <= 364).mean()), 2))
            o['contrast'][f'{NM[j]}-today fee{fee:g}'] = r
    a, b = np.quantile(f, (1 / 3, 2 / 3)); o['item2'] = {}
    for fee in (0., 25.):
        dc = (C[:, :, 1] - C[:, :, 3]).astype(float) + fee * (X[:, :, 1].astype(float) - X[:, :, 3]); day = dc.mean(1).reshape(nd, 24).mean(1); hi, lo = day[f > b], day[f < a]
        o['item2'][f'fee{fee:g}'] = dict(top=round(hi.mean(), 2), bottom=round(lo.mean(), 2), sd_top=round(hi.std(), 2), sd_bottom=round(lo.std(), 2), naive_se_364=round(math.sqrt(hi.var() / 121 + lo.var() / 121), 2))
    o['secs'] = round(time.time() - T00, 1); print(name, o['secs'], flush=True); json.dump(out, open('out_full.json', 'w'), indent=1)
