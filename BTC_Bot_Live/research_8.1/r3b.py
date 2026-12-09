# R3 robustness (reported, not a gate): fewer lots (a small real budget), and lot size limited by the exchange minimum.
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/pkg/v80/BTC_Bot_Live/frozen'); import reverse_bot_v2 as M
exec(open('r3.py').read().split("out = {}")[0])
t_start = pd.Timestamp('2022-01-01', tz='UTC')
_, choices = M.harvest_walk(b5, vol5, may5, day, len(idx), 500., FEE, .1, t_start)
ks, ms, ws = [np.full(n, x) for x in (M.DEFAULT[0], M.DEFAULT[1], M.DEFAULT[3])]
for y, kk, mm, vv, ww in choices:
    c = int(np.searchsorted(b5.index, pd.Timestamp(f'{y}-01-01', tz='UTC'))); ks[c:], ms[c:], ws[c:] = kk, mm, ww
g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8); gate = pd.Series(g.values, index=dt).reindex(b5.index, method='ffill').fillna(True).values.astype(bool)
newday = np.r_[True, day[1:] != day[:-1]]; E5 = np.zeros(n); Vd = pd.Series(d.volume.values, index=dt).reindex(b5.index, method='ffill').fillna(0).values
s = int(np.searchsorted(b5.index, t_start)); out = {}
for N_, cap0 in ((4, 60.), (8, 120.), (20, 1000.), (20, 300.)):
    r = M.unified(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, Vd, vol5, E5, newday, gate, day, s, n, ks, ms, ws, N_, FEE, SLIP, .0005, .1, .1, 1.0, len(idx), cap0)
    eq, pnl, hold, nl, ent, t0, qty, et, es, ep, eqq, tr = r
    q = pd.Series(eq, index=idx).dropna(); q = q[q.index >= t_start]; last = float(b5.close.iloc[-1])
    om = last * (1 - FEE) / (ent * (1 + FEE)) - 1 if nl else np.array([]); allp = np.r_[pnl, om]
    yrs = {y: round((q[q.index.year == y].iloc[-1] / q[q.index.year == y].iloc[0] - 1) * 100, 1) for y in range(2022, 2027)}
    out[f'N{N_}_cap{int(cap0)}'] = dict(closed=len(pnl), open=int(nl), mean_closed=round(float(pnl.mean() * 100), 2), mean_all=round(float(allp.mean() * 100), 2),
        t_all=round(float(allp.mean() / allp.std() * np.sqrt(len(allp))), 2), ret=round(float(q.iloc[-1] / cap0 - 1) * 100, 1), dd=round(float((q / q.cummax() - 1).min() * 100), 1), years=yrs,
        min_lot_usd=round(cap0 / N_, 1), btc_share_now=round(float((qty * last).sum() / q.iloc[-1] * 100), 1))
print(json.dumps(out, indent=1)); json.dump(out, open('r3b.json', 'w'), indent=1)
