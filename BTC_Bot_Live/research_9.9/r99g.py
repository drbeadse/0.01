# R32 two floors and a profit splitter, R52c derivatives near bottoms (PREREG_b part n, addendum 5).
import json, time
import numpy as np, pandas as pd
import d99 as D
t0 = time.time(); out = {}
d7 = D.v7days(); C = d7.c.astype(float); TG = (pd.to_numeric(d7.target, errors='coerce').ffill().fillna(0.) / 100).clip(0, 1)
PER = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-15'))
COST = .003


def run(c, tg, mode, share=.5):
    """c: closes, tg: V7's target for each day (decided before the day, applied at its close as in the research engine). Returns daily
    value, BTC, USD. mode: base | f1 | f2. Starts at 500$ + 500$ of BTC."""
    p = c.values; t = tg.reindex(c.index).ffill().fillna(0.).values; n = len(p)
    btc = 500. / p[0]; usd = 500.; fb = btc; fu = 500.; V = np.empty(n); B = np.empty(n); U = np.empty(n); month = c.index.month
    for i in range(n):
        v = usd + btc * p[i]; want = t[i]
        if mode in ('f1', 'f2'):
            floor_v = fb * p[i] + fu
            if v <= floor_v: want = fb * p[i] / floor_v
            else: want = min(max(want, fb * p[i] / v), 1 - fu / v)
        tb = want * v / p[i]; d = tb - btc
        if abs(d) * p[i] > 1e-9:
            fee = abs(d) * p[i] * COST
            btc = tb; usd = v - tb * p[i] - fee
        V[i] = usd + btc * p[i]; B[i] = btc; U[i] = usd
        if mode == 'f2' and i + 1 < n and month[i + 1] != month[i]:
            ex = V[i] - (fb * p[i] + fu)
            if ex > 0: fb += ex * share / 2 / p[i]; fu += ex * share / 2
    return pd.DataFrame(dict(v=V, btc=B, usd=U), index=c.index)


def stats(df, c):
    v = df.v; basket = 500 + 500 * c / c.iloc[0]
    return dict(final=round(float(v.iloc[-1]), 1), dd=D.dd(v.values), days_above_line_pct=round(float((v > basket).mean() * 100), 1),
                btc_end=round(float(df.btc.iloc[-1]), 6), usd_end=round(float(df.usd.iloc[-1]), 1), btc_start=round(500 / float(c.iloc[0]), 6), basket_line=round(float(basket.iloc[-1]), 1))


res = {}
for per, a, b in PER:
    c = C[(C.index >= a) & (C.index < b)]; tg = TG.reindex(c.index)
    row = {}
    for k, mode, sh in (('base', 'base', .5), ('F1', 'f1', .5), ('F2', 'f2', .5), ('F2_q', 'f2', .25), ('F2_3q', 'f2', .75)):
        row[k] = stats(run(c, tg, mode, sh), c)
    res[per] = row
A, B = res['2018-2021'], res['2022+']
def ok(k): return bool(A[k]['final'] > A['base']['final'] and B[k]['final'] > B['base']['final'] and B[k]['dd'] >= B['base']['dd'] - 2 and A[k]['days_above_line_pct'] >= A['base']['days_above_line_pct'] and B[k]['days_above_line_pct'] >= B['base']['days_above_line_pct'])
both = {k: bool(A[k]['final'] > A['base']['final'] and B[k]['final'] > B['base']['final']) for k in ('F2_q', 'F2_3q')}
res['R32_passed'] = dict(F1=ok('F1'), F2=bool(ok('F2') and (both['F2_q'] or both['F2_3q'])))
out['R32'] = res
print('R32', json.dumps(res, ensure_ascii=False)[:1500], flush=True)

# ---- R52c
c = C[C.index >= '2022-09-01']
def zigzag_lows(x, z):
    lows = []; mode = 0; hi_i = lo_i = 0
    for i in range(1, len(x)):
        if mode >= 0:
            if x[i] > x[hi_i]: hi_i = i
            if x[i] <= x[hi_i] * (1 - z): mode = -1; lo_i = i
        if mode == -1:
            if x[i] < x[lo_i]: lo_i = i
            if x[i] >= x[lo_i] * (1 + z): lows.append(lo_i); mode = 1; hi_i = i
        if mode == 1 and x[i] > x[hi_i]: hi_i = i
    return lows
lw = zigzag_lows(c.values, .10); zone = np.zeros(len(c), bool)
for i in lw: zone[max(0, i - 2):i + 3] = True
Z = pd.Series(zone, index=c.index)
fu = D.funding_daily(); oi = D.cmd('btc_open_interest'); ll = D.cmd('btc_long_liquidations_usd')
def z90(s): return (s - s.rolling(90, min_periods=60).mean()) / s.rolling(90, min_periods=60).std()
F = pd.DataFrame(dict(funding_z=z90(fu), oi1_z=z90(oi.pct_change()), oi7_z=z90(oi.pct_change(7)), liq_long_z=z90(ll))).reindex(c.index).shift(1)
fwd10 = c.shift(-10) / c * (1 - COST) / (1 + COST) - 1
YRS = (2023, 2024, 2025); lows_y = {str(y): int(sum(1 for i in lw if c.index[i].year == y)) for y in YRS}
rows = {}
for f_ in F.columns:
    ref = F[f_][(F.index >= '2023-01-01') & (F.index < '2024-01-01')].dropna()
    if len(ref) < 100: rows[f_] = dict(note='too few days'); continue
    cuts = np.nanquantile(ref, [.2, .4, .6, .8]); q = pd.Series(np.where(F[f_].isna(), np.nan, np.digitize(F[f_].fillna(0), cuts)), index=F.index)
    for qq in range(5):
        ly = {}
        for y in YRS:
            if lows_y[str(y)] < 2: continue
            m = (F.index.year == y) & q.notna().values; base = Z[m].mean(); inq = Z[m & (q == qq).values]
            if base > 0 and len(inq) >= 10: ly[str(y)] = round(float(inq.mean() / base), 2)
        sig = len(ly) == 3 and min(ly.values()) >= 1.3
        r = dict(lifts=ly, signature=bool(sig), min=min(ly.values()) if ly else None)
        if sig: dm = (q == qq).values; r['fwd10_pct'] = round(float(fwd10[dm & (F.index >= '2023-01-01')].mean() * 100), 2); r['fwd10_all_pct'] = round(float(fwd10[F.index >= '2023-01-01'].mean() * 100), 2)
        rows[f'{f_}|{qq}'] = r
out['R52c'] = dict(lows=lows_y, zone_share_pct=round(float(Z[Z.index >= '2023-01-01'].mean() * 100), 2), rows=rows, passed=sorted(k for k, v in rows.items() if v.get('signature')),
                   best=sorted(((k, v.get('min')) for k, v in rows.items() if v.get('min') is not None), key=lambda kv: -kv[1])[:5], data_from={'funding': str(fu.index.min().date()), 'oi': str(oi.index.min().date()), 'liq': str(ll.index.min().date())})
print('R52c', json.dumps(out['R52c'], ensure_ascii=False)[:1500], round(time.time() - t0, 1), 's')
json.dump(out, open('r99g.json', 'w'), ensure_ascii=False, indent=1)

# ---- R32b (addendum 6): floors at 80% of the start (neighbours 70% and 90%)
def run_b(c, tg, frac, rising):
    p = c.values; t = tg.reindex(c.index).ffill().fillna(0.).values; n = len(p); btc = 500. / p[0]; usd = 500.; fb = frac * btc; fu = frac * 500.
    V = np.empty(n); Bb = np.empty(n); U = np.empty(n); month = c.index.month
    for i in range(n):
        v = usd + btc * p[i]; floor_v = fb * p[i] + fu
        want = fb * p[i] / floor_v if v <= floor_v else min(max(t[i], fb * p[i] / v), 1 - fu / v)
        tb = want * v / p[i]; d = tb - btc
        if abs(d) * p[i] > 1e-9: fee = abs(d) * p[i] * COST; btc = tb; usd = v - tb * p[i] - fee
        V[i] = usd + btc * p[i]; Bb[i] = btc; U[i] = usd
        if rising and i + 1 < n and month[i + 1] != month[i]:
            ex = V[i] - (fb * p[i] + fu)
            if ex > 0: fb += ex * .5 / 2 / p[i]; fu += ex * .5 / 2
    return pd.DataFrame(dict(v=V, btc=Bb, usd=U), index=c.index)
rb = {}
for per, a, b in PER:
    c2 = C[(C.index >= a) & (C.index < b)]; tg = TG.reindex(c2.index); row = dict(base=res[per]['base'])
    for fr in (.7, .8, .9):
        row[f'F1b_{int(fr * 100)}'] = stats(run_b(c2, tg, fr, False), c2); row[f'F2b_{int(fr * 100)}'] = stats(run_b(c2, tg, fr, True), c2)
    rb[per] = row
A, B = rb['2018-2021'], rb['2022+']
def okb(k): return bool(A[k]['final'] > A['base']['final'] and B[k]['final'] > B['base']['final'] and B[k]['dd'] >= B['base']['dd'] - 2 and A[k]['days_above_line_pct'] >= A['base']['days_above_line_pct'] and B[k]['days_above_line_pct'] >= B['base']['days_above_line_pct'])
def above(k): return bool(A[k]['final'] > A['base']['final'] and B[k]['final'] > B['base']['final'])
rb['R32b_passed'] = {f'{f}_80': bool(okb(f'{f}_80') and (above(f'{f}_70') or above(f'{f}_90'))) for f in ('F1b', 'F2b')}
J = json.load(open('r99g.json')); J['R32b'] = rb; json.dump(J, open('r99g.json', 'w'), ensure_ascii=False, indent=1)
print('R32b', json.dumps({p: {k: (v['final'], v['dd'], v['days_above_line_pct'], v['btc_end'], v['usd_end']) for k, v in rb[p].items()} for p in ('2018-2021', '2022+')}, ensure_ascii=False), rb['R32b_passed'])
