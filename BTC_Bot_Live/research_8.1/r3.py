# R3: D's HARVEST lots alone (frozen code, unchanged rules), at the user's fee 0.25% + 0.05% slippage. Pre-registered in PREREG.md.
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/pkg/v80/BTC_Bot_Live/frozen'); import reverse_bot_v2 as M
FEE, SLIP = .0025, .0005
m = pd.read_pickle('/home/claude/research/out/m1.pkl')
d = M.bars(m, '1D'); d.index = d.index - pd.Timedelta(days=1); idx = d.index
cm = pd.read_csv('/home/claude/research/pkg/v80/BTC_Bot_Live/frozen/cm_btc.csv', parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]
px = pd.concat([pre, d.close]); F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
b5 = M.bars(m, '5min'); lr = np.log(d.close).diff(); vol = lr.rolling(30, min_periods=30).std(); may = d.close / d.close.rolling(200, min_periods=200).mean(); dt = idx + pd.Timedelta(days=1)
vol5 = pd.Series(vol.values, index=dt).reindex(b5.index, method='ffill').values; may5 = pd.Series(may.values, index=dt).reindex(b5.index, method='ffill').values
day = np.clip(np.searchsorted(idx.values, (b5.index - pd.Timedelta(seconds=1)).floor('D').values), 0, len(idx) - 1); n = len(b5)
out = {}
for start in ('2022-01-01', '2016-01-01'):
    t_start = pd.Timestamp(start, tz='UTC')
    _, choices = M.harvest_walk(b5, vol5, may5, day, len(idx), 500., FEE, .1, t_start)
    ks, ms, ws = [np.full(n, x) for x in (M.DEFAULT[0], M.DEFAULT[1], M.DEFAULT[3])]
    for y, kk, mm, vv, ww in choices:
        c = int(np.searchsorted(b5.index, pd.Timestamp(f'{y}-01-01', tz='UTC'))); ks[c:], ms[c:], ws[c:] = kk, mm, ww
    g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8); gate = pd.Series(g.values, index=dt).reindex(b5.index, method='ffill').fillna(True).values.astype(bool)
    newday = np.r_[True, day[1:] != day[:-1]]; E5 = np.zeros(n); Vd = pd.Series(d.volume.values, index=dt).reindex(b5.index, method='ffill').fillna(0).values
    s = int(np.searchsorted(b5.index, t_start))
    r = M.unified(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, Vd, vol5, E5, newday, gate, day, s, n, ks, ms, ws, 20, FEE, SLIP, .0005, .1, .1, 1.0, len(idx), 1000.)
    eq, pnl, hold, nl, ent, t0, qty, et, es, ep, eqq, tr = r
    q = pd.Series(eq, index=idx).dropna(); q = q[q.index >= t_start]
    end = q.index[-1]; last = float(b5.close.iloc[-1])
    open_mtm = last * (1 - FEE) / (ent * (1 + FEE)) - 1 if nl else np.array([])
    allp = np.r_[pnl, open_mtm]
    sells = pd.DataFrame({'t': b5.index[et.astype(int)], 'side': es, 'tr': tr}); sells = sells[(sells.tr == 1) & (sells.side < 0)]
    yrs = {}
    for y in range(q.index[0].year, q.index[-1].year + 1):
        a = q[q.index.year == y]
        if len(a) > 5: yrs[y] = round((a.iloc[-1] / a.iloc[0] - 1) * 100, 2)
    tt = float(pnl.mean() / pnl.std() * np.sqrt(len(pnl))) if len(pnl) > 1 else None
    ta = float(allp.mean() / allp.std() * np.sqrt(len(allp))) if len(allp) > 1 else None
    hb = d.close[d.index >= t_start]; hold_ret = float(hb.iloc[-1] / hb.iloc[0] - 1) * 100
    row = dict(choices=[list(map(float, c)) for c in choices], closed=len(pnl), open=int(nl), mean_closed_pct=round(float(pnl.mean() * 100), 3) if len(pnl) else None,
               t_closed=round(tt, 2) if tt else None, mean_incl_open_pct=round(float(allp.mean() * 100), 3), t_incl_open=round(ta, 2) if ta else None,
               open_mtm_pct=[round(float(x * 100), 1) for x in open_mtm], median_hold_days=round(float(np.median(hold) / 288), 1) if len(hold) else None,
               max_hold_days=round(float(np.max(hold) / 288), 1) if len(hold) else None,
               sleeve_final=round(float(q.iloc[-1]), 2), sleeve_ret_pct=round(float(q.iloc[-1] / 1000 - 1) * 100, 2), sleeve_max_dd=round(float((q / q.cummax() - 1).min() * 100), 1),
               hold_ret_pct=round(hold_ret, 1), years=yrs, gate_share=round(float(gate[s:].mean() * 100), 1), sells_per_year={int(k): int(v) for k, v in sells.groupby(sells.t.dt.year).size().items()})
    if start == '2022-01-01':
        npos = sum(1 for y, v in yrs.items() if 2022 <= y <= 2026 and v > 0)
        row['passed'] = bool(row['mean_incl_open_pct'] > 0 and (ta or 0) >= 2.4 and row['sleeve_final'] > 1000 and npos >= 3)
    out[start] = row; print(start, json.dumps(row, default=str))
json.dump(out, open('r3.json', 'w'), indent=1, default=str)
