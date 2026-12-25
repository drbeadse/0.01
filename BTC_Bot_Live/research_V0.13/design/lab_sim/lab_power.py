"""SYNTHETIC ONLY. Power sketch for the shadow execution lab (item 1 of V0.13). No market file is read: every constant below is typed in from a committed result file or is a round number.
World: 15-second steps; log mid = random walk without drift; volatility = daily AR(1) of log vol x an intraday AR(1) x Student-t(5) steps; half-spread 0.01 or 4.0 bp (share of wide 0.23, so the
mean is 0.92 and the p90 4.0: RESULTS_B5.md l.262). A resting buy at p fills at p when the mid falls to p - d or lower ('d' = how far the price must pass; it stands for the queue, the
slow quote and the fill rule together). d is set per world so that the static join limit has about the fill share and the median time of B5.3 (l.162, l.170).
Policies: A at once; B, C, D rest at the best price (re-priced every 15 min unless still best, every 60 min after 6 times) and cross after 15 min, 1 h, 4 h; E like D, moving to the middle of a wide spread."""
import sys, json, time, math
import numpy as np
from numba import njit
S15 = 5760; H4 = 960

@njit(cache=True)
def world(nd, vol_ann, seed, sdv, phi):
    np.random.seed(seed); n = nd * S15; m = np.empty(n + H4 + 2, np.float32); hs = np.empty(n + H4 + 2, np.float32); dv = np.empty(nd + 1, np.float32)
    s0 = vol_ann / math.sqrt(365. * S15) * 1e4; x = 0.; y = 0.; p = 0.; w = 0
    a = 0.5 ** (1. / 240.); se = math.sqrt(1 - a * a) * .5                 # intraday: half-life 1 h, SD of the log 0.5
    for d in range(nd + 1):
        x = phi * x + math.sqrt(1 - phi * phi) * sdv * np.random.normal(); dv[d] = x
        for k in range(S15):
            i = d * S15 + k
            if i >= n + H4 + 2: break
            y = a * y + se * np.random.normal()
            g = np.random.normal() / math.sqrt(np.random.chisquare(5.) / 5.) * math.sqrt(3. / 5.)
            p += s0 * math.exp(x - sdv * sdv + y - .25) * g
            if w == 1:
                if np.random.random() < 1. / 480.: w = 0
            elif np.random.random() < .23 / .77 / 480.: w = 1
            m[i] = p; hs[i] = 4. if w else .01
    return m, hs, dv

@njit(cache=True)
def order(m, hs, t0, side, wait, d, peg):
    """cost in bp against the mid at t0, 1 if it crossed at the end, steps until done"""
    m0 = m[t0]
    if wait == 0: return side * (m[t0 + 1] - m0) + hs[t0 + 1], 1, 1
    pl = t0; lim = m[t0] - side * hs[t0]; nrep = 0
    for i in range(t0 + 1, t0 + wait + 1):
        if side * (m[i] - (lim - side * d)) <= 0: return side * (lim - m0), 0, i - t0
        every = 60 if nrep < 6 else 240
        if i - pl >= every:
            best = m[i] - side * hs[i]
            if side * (lim - best) < 0:
                lim = best + (side * hs[i] * (i - t0) / wait if peg and hs[i] > 1. else 0.); pl = i; nrep += 1
    e = t0 + wait + 1
    return side * (m[e] - m0) + hs[e], 1, wait

@njit(cache=True)
def run(m, hs, nd, d, waits, pegs):
    P = len(waits); C = np.empty((nd * 24, 2, P), np.float32); X = np.empty((nd * 24, 2, P), np.int8); T = np.empty((nd * 24, 2, P), np.int32); R = np.empty(nd * 24, np.float32); F = np.empty((nd * 24, 2), np.int32)
    for h in range(nd * 24):
        t0 = h * 240 + 20; R[h] = m[t0 + H4] - m[t0]
        for s in range(2):
            side = 1. if s == 0 else -1.
            for j in range(P): C[h, s, j], X[h, s, j], T[h, s, j] = order(m, hs, t0, side, waits[j], d, pegs[j])
            lim = m[t0] - side * hs[t0]; F[h, s] = 99999                 # the static join limit, for the calibration against B5.3
            for i in range(t0 + 1, t0 + H4 + 1):
                if side * (m[i] - (lim - side * d)) <= 0: F[h, s] = i - t0; break
    return C, X, T, R, F

NAMES = 'ABCDE'; WAITS = np.array([0, 60, 240, 960, 960]); PEGS = np.array([0, 0, 0, 0, 1])
def nw_t(z, b=.1):
    """fixed-b Bartlett t of the mean along the last axis (b = 0.1)"""
    n = z.shape[-1]; mu = z.mean(-1); e = z - mu[..., None]; L = max(1, int(b * n)); v = (e * e).mean(-1)
    for k in range(1, L + 1): v = v + 2 * (1 - k / (L + 1)) * (e[..., k:] * e[..., :-k]).sum(-1) / n
    return mu / np.sqrt(np.maximum(v, 1e-12) / n)

def main(nd=12000):
    out = {}
    for name, vol, d, seed in (('quiet-fast', .35, 2.5, 1), ('mid-fast', .55, 4., 2), ('mid-slow', .55, 8., 3), ('wild-slow', .90, 13., 4)):
        t = time.time(); m, hs, dv = world(nd, vol, 20270100 + seed, .45, .95); C, X, T, R, F = run(m, hs, nd, d, WAITS, PEGS); del m, hs
        o = out[name] = dict(vol_ann=vol, d_bp=d, days=nd, sd_4h=float(R.std()), static_join=dict(median_min=float(np.median(F)) / 4, **{f'fill_{q}': round(float((F <= q * 4).mean()), 3) for q in (5, 15, 60, 240)}))
        sg = np.stack([R, -R], 1); S2 = float((sg ** 2).mean())
        o['policy'] = {}
        for j, p in enumerate(NAMES):
            c = C[:, :, j].astype(float); o['policy'][p] = dict(cost0=round(c.mean(), 2), taker=round(float(X[:, :, j].mean()), 4), beta=round(float((c * sg).mean() / S2), 4), median_min=float(np.median(T[:, :, j])) / 4)
        o['single_side_sd_A_minus_D'] = round(float((C[:, :, 0] - C[:, :, 3]).std()), 1)
        o['contrast'] = {}
        for fee in (0., 25.):
            for j in (0, 1, 2, 4):
                dc = (C[:, :, j] - C[:, :, 3]).astype(float) + fee * (X[:, :, j].astype(float) - X[:, :, 3])
                w = 1 + 27.25 * sg / S2; pair = (dc * w).mean(1); day = pair.reshape(nd, 24).mean(1)
                q = day.reshape(-1, 28).mean(1); lr = float(q.var(ddof=1) * 28)      # long-run variance per day from 28-day means
                r = dict(mean=round(day.mean(), 2), sd_one_side=round(float(dc.std()), 2), sd_pair=round(float(pair.std()), 2), sd_day=round(float(day.std()), 2), sd_day_longrun=round(math.sqrt(lr), 2), zero_drift=round(float(dc.mean()), 2))
                # power of the full rule: looks at 56, 84, ..., 364 days, |t| >= 3.8 (fixed-b 0.1); an effect of delta is added to the centred daily series
                z = day - day.mean(); st = np.arange(0, nd - 364, 29); Z = np.stack([z[a:a + 364] for a in st]); looks = list(range(56, 365, 28)); r['months'] = {}
                for dl in (0., 2., 5., 10.):
                    hit = np.full(len(st), 999)
                    for L in looks[::-1]: tt = nw_t(Z[:, :L] - dl); hit[(tt <= -3.8)] = L
                    r['months'][int(dl)] = dict(p84=round(float((hit <= 84).mean()), 3), p168=round(float((hit <= 168).mean()), 3), p364=round(float((hit <= 364).mean()), 3), day80=None if (hit <= 364).mean() < .8 else int(np.quantile(hit, .8, method='higher')))
                # 'the same': two-sided 95% interval inside +-2 bp at a look
                same = np.full(len(st), 999)
                for L in looks[::-1]:
                    x = Z[:, :L]; mu = x.mean(1); se = np.abs(mu / nw_t(x)); same[(np.abs(mu) + 2.26 * se <= 2.)] = L
                r['same_2bp'] = dict(p84=round(float((same <= 84).mean()), 3), p168=round(float((same <= 168).mean()), 3), p364=round(float((same <= 364).mean()), 3))
                o['contrast'][f'{NAMES[j]}-D fee{fee:g}'] = r
        # item 2: the top third of days by a forecast (yesterday's state plus noise) against the bottom third, contrast C-D at 25 bp
        rg = np.random.default_rng(9); f = np.r_[0., dv[:nd - 1]] + .2 * rg.standard_normal(nd); a, b = np.quantile(f, (1 / 3, 2 / 3))
        dc = (C[:, :, 2] - C[:, :, 3]).astype(float) + 25. * (X[:, :, 2].astype(float) - X[:, :, 3]); day = (dc * (1 + 27.25 * sg / S2)).mean(1).reshape(nd, 24).mean(1)
        hi, lo = day[f > b], day[f < a]; o['item2'] = dict(top=round(hi.mean(), 2), bottom=round(lo.mean(), 2), sd_top=round(hi.std(), 2), sd_bottom=round(lo.std(), 2), se_364=round(math.sqrt(hi.var() / 121 + lo.var() / 121), 2), se_728=round(math.sqrt(hi.var() / 243 + lo.var() / 243), 2))
        o['secs'] = round(time.time() - t, 1); print(name, json.dumps(o, indent=None), flush=True)
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
main(int(sys.argv[2]) if len(sys.argv) > 2 else 12000)
