# R8: profit lock on harvest lots (pre-registered in PREREG.md). Same Ladder code as the live bot (app/harvest.py), k1 m2 widen1, 20 lots.
import sys, json, math, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/pkg/v80/BTC_Bot_Live/frozen'); import reverse_bot_v2 as M
sys.path.insert(0, '/home/claude/research/pkg/v81/BTC_Bot_Live/app'); import harvest as HV
FEE, SLIP = .0025, .0005
m = pd.read_pickle('/home/claude/research/out/m1.pkl')
d = M.bars(m, '1D'); d.index = d.index - pd.Timedelta(days=1); idx = d.index
cm = pd.read_csv('/home/claude/research/pkg/v80/BTC_Bot_Live/frozen/cm_btc.csv', parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]
px = pd.concat([pre, d.close]); F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
b5 = M.bars(m, '5min'); lr = np.log(d.close).diff(); vol = lr.rolling(30, min_periods=30).std(); dt = idx + pd.Timedelta(days=1)
vol5 = pd.Series(vol.values, index=dt).reindex(b5.index, method='ffill').values
g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8); gate = pd.Series(g.values, index=dt).reindex(b5.index, method='ffill').fillna(True).values.astype(bool)
t0 = pd.Timestamp('2022-01-01', tz='UTC'); s = int(np.searchsorted(b5.index, t0))
T = b5.index[s:]; H = b5.high.values[s:]; L = b5.low.values[s:]; C = b5.close.values[s:]; V = b5.volume.values[s:]; VO = vol5[s:]; G = gate[s:]
k, mm, widen = 1., 2., 1.

def sim(a=None):
    lad = HV.Ladder(cash=1000., fee=FEE + SLIP); daily = {}; lockx = 0
    for i in range(len(T)):
        t = T[i]
        if a is not None:
            for lot in list(lad.lots):
                if lot.get('lk') and L[i] <= lot['fl']:
                    q = lot['q']; lad.close_lot(lot, str(t), lot['fl'] * (1 - SLIP), q=q, proceeds=q * lot['fl'] * (1 - SLIP) * (1 - FEE)); lockx += 1
            for lot in lad.lots:
                if not lot.get('lk') and H[i] >= lot['ent'] * (1 + a * (lot['tp'] / lot['ent'] - 1)):
                    lot['lk'] = True; lot['fl'] = lot['ent'] * (1 + 2 * FEE + .002)
        lad.step_bar(str(t), H[i], L[i], C[i], V[i], VO[i], bool(G[i]), k, mm, widen)
        if i == len(T) - 1 or T[i + 1].floor('D') != t.floor('D'): daily[t.floor('D')] = lad.value(C[i])
    q = pd.Series(daily); st = HV.stats(lad.closed, lad.lots, float(C[-1]), FEE + SLIP)
    pn = np.array([x['pnl'] for x in lad.closed]); tt = float(pn.mean() / pn.std() * math.sqrt(len(pn))) if len(pn) > 1 else None
    yrs = {y: round((q[q.index.year == y].iloc[-1] / q[q.index.year == y].iloc[0] - 1) * 100, 2) for y in range(2022, 2027) if (q.index.year == y).sum() > 5}
    return dict(final=round(float(q.iloc[-1]), 2), max_dd=round(float((q / q.cummax() - 1).min() * 100), 1), closed=len(lad.closed), open=len(lad.lots),
                mean_closed_pct=None if not len(pn) else round(float(pn.mean() * 100), 3), t_closed=None if tt is None else round(tt, 2), lock_exits=lockx, years=yrs,
                mean_all_pct=st['mean_all_pct'], t_all=st['t'])
res = dict(base=sim())
for a in (.5, .75):
    r = sim(a); b = res['base']
    nb = sum(1 for y in r['years'] if r['years'][y] > b['years'].get(y, -1e9))
    r['verdict'] = dict(final_higher=r['final'] > b['final'], years_better=nb, lot_mean_t_ok=bool(r['mean_closed_pct'] and r['mean_closed_pct'] > 0 and (r['t_closed'] or 0) >= 2.4))
    r['verdict']['passed'] = bool(r['verdict']['final_higher'] and nb >= 3 and r['verdict']['lot_mean_t_ok'])
    res[f'lock_a{a}'] = r
json.dump(res, open('/home/claude/research/v22/r8.json', 'w'), indent=1, default=str)
for kk, v in res.items(): print(kk, json.dumps(v, default=str))
