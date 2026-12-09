# R2 (14י): sell the core when a 5-minute close falls below the day's lower level with touch probability p; re-enter next day or on recovery.
import json, numpy as np, pandas as pd
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2015-11-01']
b5 = m.resample('5min').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
d = m.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
D = pd.read_pickle('v7days.pkl'); tgt = (D.target.astype(float).ffill().fillna(0) / 100); tgt.index = tgt.index.tz_localize('UTC')
sig = np.log(d.close).diff().rolling(30, min_periods=20).std().shift(1)        # known at the open
z = np.log(d.low / d.open) / sig                                               # day low in sigma units
cal = z[(z.index >= '2016-01-01') & (z.index < '2022-01-01')].dropna()
K = {p: float(-np.quantile(cal, p)) for p in (0.20, 0.10)}                     # level = open * exp(-k sigma), touched with rate p on 2016-2021
COST = .003
days = d.index[(d.index >= '2016-01-01')]
g5 = {k: v for k, v in b5.groupby(b5.index.floor('D'))}
def sim(start, end, p=None, reentry=None):
    cash, btc = 1000., 0.; out = {}; trips = []
    for day in days[(days >= start) & (days <= end)]:
        if day not in g5 or day not in tgt.index: continue
        bars = g5[day]; x = float(tgt[day]); op = float(bars.open.iloc[0]); v = cash + btc * op
        want = x * v / op; dq = want - btc
        if abs(dq) * op > 1e-6: cash -= dq * op + abs(dq) * op * COST; btc = want
        if p is not None and x > 0 and np.isfinite(sig.get(day, np.nan)):
            L = op * np.exp(-K[p] * float(sig[day])); out_ = False
            cl = bars.close.values
            for i, cpx in enumerate(cl):
                if not out_ and cpx < L and btc > 0:
                    cash += btc * cpx * (1 - COST); trips.append([day, cpx, None]); held = btc; btc = 0.; out_ = True
                elif out_ and reentry == 'recover' and cpx > L:
                    q = cash * x / cpx if False else held; cost = q * cpx * (1 + COST)
                    if cost > cash: q = cash / (cpx * (1 + COST)); cost = cash
                    cash -= cost; btc = q; trips[-1][2] = cpx; out_ = False
            # reentry 'next' happens at the next day's open through the normal rebalance
        out[day] = cash + btc * float(bars.close.iloc[-1])
    return pd.Series(out), trips
def stats(s):
    r = s.pct_change().dropna(); yrs = (s.index[-1] - s.index[0]).days / 365.25
    return dict(final=round(float(s.iloc[-1]), 1), cagr=round(((s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1) * 100, 2), max_dd=round(float((s / s.cummax() - 1).min() * 100), 1))
res = dict(k=K)
for per, st, en in (('2022+', '2022-01-01', '2026-11-08'), ('2016-2021', '2016-01-01', '2021-12-31')):
    base, _ = sim(pd.Timestamp(st, tz='UTC'), pd.Timestamp(en, tz='UTC'))
    res[per] = dict(base=stats(base))
    for p in (0.20, 0.10):
        for re_ in ('next', 'recover'):
            s, tr = sim(pd.Timestamp(st, tz='UTC'), pd.Timestamp(en, tz='UTC'), p, re_)
            diff = (s.pct_change() - base.pct_change()).dropna(); yrs = (s.index[-1] - s.index[0]).days / 365.25
            ann = ((s.iloc[-1] / base.iloc[-1]) ** (1 / yrs) - 1) * 100
            t = float(diff.mean() / diff.std() * np.sqrt(len(diff))) if diff.std() > 0 else 0.
            yb = {}
            for y in range(s.index[0].year, s.index[-1].year + 1):
                a = s[s.index.year == y]; b = base[base.index.year == y]
                if len(a) > 5: yb[y] = round(((a.iloc[-1] / a.iloc[0]) - (b.iloc[-1] / b.iloc[0])) * 100, 2)
            row = dict(stats=stats(s), exits=len(tr), ann_vs_base_pct=round(ann, 2), t=round(t, 2), year_diff_pts=yb)
            if per == '2022+':
                nb = sum(1 for y, v in yb.items() if 2022 <= y <= 2026 and v > 0)
                row['passed'] = bool(ann > 0 and t >= 2.4 and nb >= 3 and ann > -1)
            res[per][f'p{int(p*100)}_{re_}'] = row
json.dump(res, open('r2.json', 'w'), indent=1, default=str); print(json.dumps(res, indent=1, default=str))
