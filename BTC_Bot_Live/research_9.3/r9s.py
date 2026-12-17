import sys, json, math, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/v24'); sys.path.insert(0, '/home/claude/research/pkg/v92/BTC_Bot_Live/app')
import pathlib9 as P, harvest as HV, loop as LP
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']; h = P.hourly(m); del m
idx = h.index; O, H, L, C = (h[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close'))
d = h.close.resample('1D').last().dropna(); vold = np.log(d).diff().rolling(30).std().shift(1).reindex(idx, method='ffill').values
def dd(v): v = np.asarray(v); return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
def ladder(a, b, k, mm, cash):
    i0, i1 = np.searchsorted(idx, pd.Timestamp(a, tz='UTC')), np.searchsorted(idx, pd.Timestamp(b, tz='UTC')); Ld = HV.Ladder(cash=cash, fee=.003); vals, days = [], []
    for i in range(i0, i1):
        if vold[i] == vold[i]: Ld.step_bar(str(idx[i]), H[i], L[i], C[i], 1., float(vold[i]), True, k, mm, 1.)
        if idx[i].hour == 23: vals.append(Ld.value(C[i])); days.append(idx[i].floor('D'))
    return pd.Series(vals, index=days), len(Ld.closed)
def yb(s1, s0, years):
    return sum(1 for y in years if (s1.index.year == y).sum() > 5 and s1[s1.index.year == y].iloc[-1] / s1[s1.index.year == y].iloc[0] > s0[s0.index.year == y].iloc[-1] / s0[s0.index.year == y].iloc[0])
res = {}; S = {}
for per, a, b in (('2022+', '2022-01-01', '2026-11-09'), ('2018-2021', '2018-01-01', '2022-01-01'), ('2016+', '2016-01-01', '2026-11-09')):
    one, n1 = ladder(a, b, 1., 2., 1000.); parts = {nm: ladder(a, b, k, mm, 1000 / 3) for nm, (k, mm) in (('small', (.5, 1.)), ('medium', (1., 2.)), ('large', (2., 4.)))}
    three = sum(p[0] for p in parts.values()); S[per] = dict(one=one, three=three)
    row = dict(one=dict(final=round(float(one.iloc[-1]), 1), dd=dd(one.values), closed=n1), three=dict(final=round(float(three.iloc[-1]), 1), dd=dd(three.values), closed=sum(p[1] for p in parts.values())),
               alone={nm: dict(final=round(float(p[0].iloc[-1] * 3), 1), dd=dd(p[0].values), closed=p[1]) for nm, p in parts.items()})
    if per == '2022+': row['three']['years_better'] = yb(three, one, range(2022, 2027))
    res[per] = row; print(per, json.dumps(row), flush=True)
A, B = res['2022+'], res['2018-2021']
res['R30_passed'] = bool(A['three']['final'] > A['one']['final'] and A['three']['years_better'] >= 3 and B['three']['final'] > B['one']['final'] and A['three']['dd'] >= A['one']['dd'] - 2)
print('R30 passed', res['R30_passed'], flush=True)
# ---- M31: above the line of the untouched half-half basket
D7 = pd.read_pickle('/home/claude/research/v21/v7days.pkl'); tg = (D7.target.astype(float).ffill().fillna(0) / 100); tg.index = tg.index.tz_localize('UTC') if tg.index.tz is None else tg.index
tgh = tg.reindex(idx.floor('D')).values
def core(a, b):
    i0, i1 = np.searchsorted(idx, pd.Timestamp(a, tz='UTC')), np.searchsorted(idx, pd.Timestamp(b, tz='UTC')); cash, q, prev, vals, days = 1000., 0., None, [], []
    for i in range(i0, i1):
        x = tgh[i]
        if x != x: continue
        p = O[i]; E = cash + q * p
        if prev is None or abs(x - prev) > 1e-9:
            dq = x * E / p - q; cash -= dq * p + abs(dq * p) * .003; q += dq; prev = x
        if idx[i].hour == 23: vals.append(cash + q * C[i]); days.append(idx[i].floor('D'))
    return pd.Series(vals, index=days)
M = {}
for per, a, b in (('2016+', '2016-01-01', '2026-11-09'), ('2022+', '2022-01-01', '2026-11-09')):
    px = h.close.resample('1D').last(); px = px[(px.index >= a) & (px.index < b)]; hold = 1000 * px / px.iloc[0]; basket = 500 + .5 * hold
    reb = [1000.]; w = .5
    for i in range(1, len(px)):
        r = px.iloc[i] / px.iloc[i - 1] - 1; v = reb[-1] * (1 + w * r); w = w * (1 + r) / (1 + w * r)
        if px.index[i].day == 1: v *= 1 - .003 * abs(w - .5); w = .5
        reb.append(v)
    ms = LP.margin_short_value(D7, pd.Timestamp(a), size=.5); ms.index = pd.DatetimeIndex(ms.index).tz_localize('UTC') if ms.index.tz is None else ms.index
    fam = dict(hold=hold, basket_rebalanced=pd.Series(reb, index=px.index), v7_core=core(a, b), v7_half_short=ms, harvest=S[per]['one'], harvest_three_sizes=S[per]['three'])
    row = {}
    for k, s in fam.items():
        s = s.groupby(level=0).last(); s = s[(s.index >= pd.Timestamp(a, tz='UTC'))]; bl = basket.reindex(s.index, method='ffill'); s = s / s.iloc[0] * 1000
        row[k] = dict(final=round(float(s.iloc[-1]), 0), basket_line=round(float(bl.iloc[-1]), 0), above_pct=round(float((s > bl).mean() * 100), 1), surplus_pct=round(float((s.iloc[-1] / bl.iloc[-1] - 1) * 100), 1))
    M[per] = row; print('M31', per, json.dumps(row), flush=True)
res['M31'] = M; json.dump(res, open('/home/claude/research/v26/r9s.json', 'w'), indent=1, default=str)
