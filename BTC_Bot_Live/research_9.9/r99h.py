# R62 (one model for all horizons, part A bands, part B path) and R63 (large harvest steps alone): PREREG_b part n, addendum 7.
import json, time, numpy as np, pandas as pd, d99 as D
from numba import njit
t0 = time.time(); out = {}
m = D.minutes('2016-12-01'); C = m.close.values.astype(float); H = m.high.values.astype(float); Lo = m.low.values.astype(float); ix = m.index
lr = np.diff(np.log(C), prepend=np.log(C[0])); lr[0] = 0.
sig = np.sqrt(pd.Series(lr * lr).ewm(halflife=1440, adjust=False).mean().values)        # known at t (uses returns up to t)
PER = {'cal': ('2016-12-01', '2018-01-01'), '2018-2021': ('2018-01-01', '2022-01-01'), '2022+': ('2022-01-01', '2026-11-09')}
def rng(a, b): return int(ix.searchsorted(pd.Timestamp(a, tz='UTC'))), int(ix.searchsorted(pd.Timestamp(b, tz='UTC')))
HZ = (1, 5, 15, 60, 240, 1440, 10080, 43200)
A = {}; ok_a = True
for h in HZ:
    s = max(1, h // 10); res = {}
    def zs(a, b):
        i0, i1 = rng(a, b); t = np.arange(i0, min(i1, len(C) - h), s); t = t[sig[t] > 0]
        # the horizon is h minutes of clock time: use the minute stamped t + h when it exists (gaps in the data shorten nothing)
        tgt = ix[t] + pd.Timedelta(minutes=h); j = ix.searchsorted(tgt); keep = (j < len(C)) & (ix[np.minimum(j, len(C) - 1)] == tgt)
        t, j = t[keep], j[keep]; return np.log(C[j] / C[t]) / (sig[t] * np.sqrt(h))
    zc = zs(*PER['cal']); q10, q90 = float(np.quantile(zc, .1)), float(np.quantile(zc, .9)); res['q10'] = round(q10, 4); res['q90'] = round(q90, 4); res['n_cal'] = int(len(zc))
    tol = 5 if h >= 10080 else 3
    for p in ('2018-2021', '2022+'):
        z = zs(*PER[p]); cov = float(((z >= q10) & (z <= q90)).mean() * 100); res[p] = dict(coverage=round(cov, 2), n=int(len(z)), below=round(float((z < q10).mean() * 100), 2), above=round(float((z > q90).mean() * 100), 2))
        res[p]['ok'] = bool(abs(cov - 80) <= tol); ok_a = ok_a and res[p]['ok']
    A[str(h)] = res; print('R62A', h, res, round(time.time() - t0), flush=True)
out['R62A'] = A; out['R62A_passed'] = ok_a

@njit(cache=False)
def first(H, Lo, C, sig, starts, h, up, dn):
    o = np.zeros((len(starts), 3))
    for k in range(len(starts)):
        t = starts[k]; sh = sig[t] * np.sqrt(h); U = C[t] * np.exp(up * sh); Dn = C[t] * np.exp(-dn * sh); done = False
        for i in range(t + 1, min(t + h + 1, len(C))):
            hu = H[i] >= U; hd = Lo[i] <= Dn
            if hu and hd: o[k, 0] = .5; o[k, 1] = .5; done = True; break
            if hu: o[k, 0] = 1.; done = True; break
            if hd: o[k, 1] = 1.; done = True; break
        if not done: o[k, 2] = 1.
    return o
PAIRS = ((.5, 1.), (1., 1.), (1., .5), (1., 2.), (2., 1.)); B = {}; ok_b = True
for h in (60, 240, 1440):
    s = max(1, h // 10); res = {}
    def shares(a, b, up, dn):
        i0, i1 = rng(a, b); st = np.arange(i0, min(i1, len(C) - h - 1), s); st = st[sig[st] > 0]; o = first(H, Lo, C, sig, st.astype(np.int64), h, up, dn)
        return (o.mean(axis=0) * 100)
    for up, dn in PAIRS:
        key = f'{up:g}/{dn:g}'; pc = shares(*PER['cal'], up, dn); row = dict(cal=[round(float(x), 2) for x in pc])
        for p in ('2018-2021', '2022+'):
            pp = shares(*PER[p], up, dn); d = np.abs(pp - pc); row[p] = [round(float(x), 2) for x in pp]; row[p + '_maxdiff'] = round(float(d.max()), 2)
            row[p + '_ok'] = bool(d.max() <= 4); ok_b = ok_b and row[p + '_ok']
        res[key] = row
    B[str(h)] = res; print('R62B', h, json.dumps(res), round(time.time() - t0), flush=True)
out['R62B'] = B; out['R62B_passed'] = ok_b
json.dump(out, open('r99h.json', 'w'), indent=1); print('R62 done', round(time.time() - t0), flush=True)

