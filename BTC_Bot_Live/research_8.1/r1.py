# R1: V7 core in spot vs "spot-net" (0% BTC during V7's short window). Pre-registered in PREREG.md.
import json, numpy as np, pandas as pd
D = pd.read_pickle('v7days.pkl')
COST = .0025 + .0005
c = D.c.astype(float); o = D.o.astype(float)
tgt = D.target.astype(float).ffill().fillna(0) / 100
win = (D.short.astype(float) > 0)
# V8 candidate scale: known at previous day's close, 20d realized vol, target 40%
rv = np.log(c).diff().rolling(20, min_periods=15).std() * np.sqrt(365)
sc = (0.40 / rv).clip(upper=1.).fillna(1.).shift(1).fillna(1.)
def run(expo, start, end=None):
    e = expo[(expo.index >= start) & ((expo.index <= end) if end else True)]
    cc = c.reindex(e.index); oo = o.reindex(e.index)
    cash, btc = 1000., 0.; vals = []; trades = 0; prev = None
    for d, x in e.items():
        p = oo[d]; v = cash + btc * p
        if prev is None or abs(x - prev) > 1e-9:
            want = x * v / p; dq = want - btc
            if abs(dq * p) > 1e-6:
                cash -= dq * p + abs(dq * p) * COST; btc = want; trades += 1
            prev = x
        vals.append(cash + btc * cc[d])
    s = pd.Series(vals, index=e.index); return s, trades
def stats(s):
    r = s.pct_change().dropna(); dd = (s / s.cummax() - 1).min() * 100
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    return dict(final=round(float(s.iloc[-1]), 2), cagr=round(((s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1) * 100, 2), max_dd=round(float(dd), 1),
                sharpe=round(float(r.mean() / r.std() * np.sqrt(365)), 2) if r.std() > 0 else None)
def years(a, b):
    out = {}
    for y in range(a.index[0].year, a.index[-1].year + 1):
        aa = a[a.index.year == y]; bb = b[b.index.year == y]
        if len(aa) < 5: continue
        ra = aa.iloc[-1] / aa.iloc[0] - 1; rb = bb.iloc[-1] / bb.iloc[0] - 1
        out[y] = dict(base=round(ra * 100, 2), net=round(rb * 100, 2), better=bool(rb > ra))
    return out
res = {}
for name, base_e, net_e in (('V7', tgt, tgt.where(~win, 0.)), ('V8cand', (tgt * sc).round(2), (tgt * sc).round(2).where(~win, 0.))):
    for per, st, en in (('2022+', '2022-01-01', None), ('2016-2021', '2016-01-01', '2021-12-31'), ('2012+', '2012-01-02', None)):
        a, ta = run(base_e, st, en); b, tb = run(net_e, st, en); hold, _ = run(pd.Series(1., index=tgt.index), st, en)
        sa, sb = stats(a), stats(b); y = years(a, b)
        row = dict(base=sa, net=sb, hold=stats(hold), trades_base=ta, trades_net=tb, years=y)
        if per == '2022+':
            ok_a = sb['final'] > sa['final']; ok_b = sb['max_dd'] >= sa['max_dd'] - 2; nb = sum(v['better'] for k, v in y.items() if 2022 <= k <= 2026)
            row['verdict'] = dict(final_higher=ok_a, dd_ok=ok_b, years_better=nb, passed=bool(ok_a and ok_b and nb >= 3))
        res[f'{name} {per}'] = row
json.dump(res, open('r1.json', 'w'), indent=1, ensure_ascii=False)
for k, v in res.items(): print(k, json.dumps({kk: vv for kk, vv in v.items() if kk != 'years'}), '\n   years', v['years'])
