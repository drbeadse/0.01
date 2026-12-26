"""SYNTHETIC ONLY. Two small extras for the design: (1) the cost of an ADDED drift of the shape of B5.4 (0.98 bp at 5 min, 3.55 at 15, 2.55 at 60, 27.25 at 240; upper 95% curve 4.72, 10.63, 13.24, 53.00) for each policy;
(2) the days until a verdict when the daily SD is larger than the synthetic one (r5 against today scaled), by the same rule (looks each 28 days from 84, t with bandwidth 0.3 over 5)."""
import re, json, math, time
import numpy as np
src = open('lab_power2.py').read().split("ND, CH = 1820, 8")[0].replace("side * dr * (i - t0) / H4", "side * dr * curve(i - t0)").replace("+ dr / H4 +", "+ dr * curve(1) +").replace("+ dr * wait / H4 +", "+ dr * curve(wait) +")
src = src.replace("@njit\ndef order", "@njit\ndef curve(k):\n    x = (0., 20., 60., 240., 960., 1e9); y = CV\n    for a in range(5):\n        if k <= x[a + 1]: return y[a] + (y[a + 1] - y[a]) * (k - x[a]) / (x[a + 1] - x[a])\n    return y[5]\n\n@njit\ndef order")
t0 = time.time(); out = {}
for nm, cv in (('centre', (0., .98, 3.55, 2.55, 27.25, 27.25)), ('low', (0., -3.08, -3.74, -7.81, 2.42, 2.42)), ('high', (0., 4.72, 10.63, 13.24, 53., 53.))):
    g = {'CV': cv}; exec(src, g); out[nm] = {}
    for name, vol, d, seed in (('quiet-fast', .35, 2.5, 1), ('mid-fast', .55, 4., 2), ('mid-slow', .55, 8., 3), ('wild-slow', .90, 13., 4)):
        m, hs, dv = g['world'](910, vol, 20270900 + seed, .45, .95); A = g['run'](m, hs, 910, d, g['W'], g['P_'], g['ST'], 0.)[0].astype(float).mean((0, 1)); B = g['run'](m, hs, 910, d, g['W'], g['P_'], g['ST'], 1.)[0].astype(float).mean((0, 1))
        out[nm][name] = {p: round(float(x), 2) for p, x in zip(g['NM'], B - A)}
    print(nm, out[nm], round(time.time() - t0), flush=True)
nw = g['nw_t']; rg = np.random.default_rng(5); Z = rg.standard_t(6, (4000, 364)) / math.sqrt(1.5); LOOKS = range(84, 365, 28); M = {L: nw(Z[:, :L], .3) for L in LOOKS}; out['days'] = {}
print('false', float((np.stack([M[L][0] for L in LOOKS]).min(0) <= -5).mean()))
for sd in (2., 3., 5., 8., 12.):
    r = {}
    for dl in (2., 5., 10.):
        hit = np.full(4000, 999)
        for L in list(LOOKS)[::-1]: hit[(Z[:, :L].mean(1) - dl / sd) / M[L][1] <= -5] = L
        q = np.quantile(hit, .8, method='higher'); r[int(dl)] = dict(day80=None if q > 364 else int(q), p364=round(float((hit <= 364).mean()), 2))
    same = np.full(4000, 999)
    for L in list(LOOKS)[::-1]: same[np.abs(Z[:, :L].mean(1)) + 5 * M[L][1] <= 2. / sd] = L
    q = np.quantile(same, .8, method='higher'); r['same'] = dict(day80=None if q > 364 else int(q), p364=round(float((same <= 364).mean()), 2)); out['days'][sd] = r; print(sd, r)
json.dump(out, open('out_extra.json', 'w'), indent=1); print(round(time.time() - t0))
