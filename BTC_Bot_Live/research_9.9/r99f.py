# R52b (PREREG_b part n, addendum 4): signatures before bottoms, with lows from the zigzag on CLOSES at 10% (neighbour 20%), low zone = pivot +-2 days.
import json, time, sys
import numpy as np, pandas as pd
import d99 as D
t0 = time.time()
d7 = D.v7days(); cs = d7.c.astype(float); hs = d7.h.astype(float); ls = d7.l.astype(float)
cs = cs[cs.index >= '2016-01-01']; hs = hs.reindex(cs.index); ls = ls.reindex(cs.index)


def zigzag_lows(c, z):
    """Pivot lows of the close-to-close zigzag at z: a low is confirmed by a rise of z from it, after a fall of z from the last high."""
    x = c.values; lows = []; highs = []; mode = 0; hi_i = lo_i = 0
    for i in range(1, len(x)):
        if mode >= 0:                                          # looking for a high (or undecided)
            if x[i] > x[hi_i]: hi_i = i
            if x[i] <= x[hi_i] * (1 - z): highs.append(hi_i); mode = -1; lo_i = i
        if mode == -1:
            if x[i] < x[lo_i]: lo_i = i
            if x[i] >= x[lo_i] * (1 + z): lows.append(lo_i); mode = 1; hi_i = i
        if mode == 1 and x[i] > x[hi_i]: hi_i = i
    return lows, highs


rr = cs.pct_change()
F = pd.DataFrame(dict(r1=rr.shift(1), r5=cs.pct_change(5).shift(1), vr=(rr.rolling(5).std() / rr.rolling(30).std()).shift(1),
                      pos=((cs - ls.rolling(20).min()) / (hs.rolling(20).max() - ls.rolling(20).min())).shift(1),
                      dow=pd.Series(cs.index.dayofweek, index=cs.index).astype(float)), index=cs.index)
fwd10 = cs.shift(-10) / cs * (1 - .003) / (1 + .003) - 1
YEARS = range(2018, 2026)
out = dict(lows={}, lifts={}, signatures={}, passed=[])
zones = {}
for z in (.10, .20):
    lw, hg = zigzag_lows(cs, z); zone = np.zeros(len(cs), bool)
    for i in lw: zone[max(0, i - 2):i + 3] = True
    zones[z] = pd.Series(zone, index=cs.index)
    out['lows'][f'{int(z * 100)}%'] = {str(y): int(sum(1 for i in lw if cs.index[i].year == y)) for y in range(2016, 2027)}
res = {}
for f_ in F.columns:
    ref = F[f_][(F.index >= '2016-01-01') & (F.index < '2018-01-01')].dropna()
    if f_ == 'dow': q = F[f_]
    else: cuts = np.nanquantile(ref, [.2, .4, .6, .8]); q = pd.Series(np.where(F[f_].isna(), np.nan, np.digitize(F[f_].fillna(0), cuts)), index=F.index)
    for qq in sorted(set(q.dropna().astype(int))):
        key = f'{f_}|{qq}'; row = {}
        for z in (.10, .20):
            Z = zones[z]; ly = {}
            for y in YEARS:
                m = (F.index.year == y) & q.notna().values
                nlows = out['lows'][f'{int(z * 100)}%'][str(y)]
                if nlows < 2: continue
                base = Z[m].mean(); inq = Z[m & (q == qq).values]
                if base > 0 and len(inq) >= 10: ly[str(y)] = round(float(inq.mean() / base), 2)
            row[f'{int(z * 100)}%'] = ly
        sig = all(len(row[k]) >= 3 and min(row[k].values()) >= 1.3 for k in ('10%', '20%'))
        res[key] = dict(lifts=row, signature=bool(sig), min10=min(row['10%'].values()) if row['10%'] else None, min20=min(row['20%'].values()) if row['20%'] else None)
        if sig:
            dm = (q == qq).values
            res[key]['fwd10_pct'] = round(float(fwd10[dm].mean() * 100), 2); res[key]['fwd10_all_pct'] = round(float(fwd10.mean() * 100), 2)
out['lifts'] = res; out['signatures'] = {k: v for k, v in res.items() if v['signature']}; out['passed'] = sorted(out['signatures'])
best = sorted(res.items(), key=lambda kv: -(min(kv[1]['min10'] or 0, kv[1]['min20'] or 0)))[:5]
out['best'] = [(k, v['min10'], v['min20']) for k, v in best]; out['n_tested'] = len(res)
out['zone_share_pct'] = {k: round(float(v.mean() * 100), 2) for k, v in ((f'{int(z * 100)}%', zones[z]) for z in zones)}
json.dump(dict(R52b=out), open('r99f.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(dict(lows=out['lows'], zone_share=out['zone_share_pct'], passed=out['passed'], best=out['best'], n=out['n_tested']), ensure_ascii=False), round(time.time() - t0, 1), 's')
# ---- report only (written after the result above, not part of the gate): the zone = the 2 days BEFORE the low and the low day only
pre = {}
for z in (.10, .20):
    lw, _ = zigzag_lows(cs, z); zn = np.zeros(len(cs), bool)
    for i in lw: zn[max(0, i - 2):i + 1] = True
    pre[z] = pd.Series(zn, index=cs.index)
rep = {}
for key in ('r1|0', 'r5|0', 'pos|0'):
    f_, qq = key.split('|'); qq = int(qq); ref = F[f_][(F.index >= '2016-01-01') & (F.index < '2018-01-01')].dropna(); cuts = np.nanquantile(ref, [.2, .4, .6, .8])
    q = pd.Series(np.where(F[f_].isna(), np.nan, np.digitize(F[f_].fillna(0), cuts)), index=F.index); row = {}
    for z in (.10, .20):
        ly = {}
        for y in YEARS:
            m = (F.index.year == y) & q.notna().values
            if out['lows'][f'{int(z * 100)}%'][str(y)] < 2: continue
            base = pre[z][m].mean(); inq = pre[z][m & (q == qq).values]
            if base > 0 and len(inq) >= 10: ly[str(y)] = round(float(inq.mean() / base), 2)
        row[f'{int(z * 100)}%'] = ly
    rep[key] = dict(lifts=row, min10=min(row['10%'].values()), min20=min(row['20%'].values()))
J = json.load(open('r99f.json')); J['R52b']['report_before_only'] = dict(note='report only, written after the result: the zone = the 2 days before the low and the low day', rows=rep)
json.dump(J, open('r99f.json', 'w'), ensure_ascii=False, indent=1); print('report before-only', json.dumps({k: (v['min10'], v['min20']) for k, v in rep.items()}))
