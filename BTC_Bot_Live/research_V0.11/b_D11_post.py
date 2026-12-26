"""research_V0.11 batch D11: post-run descriptive checks (decide nothing; written after the registered run of b_D11.py, registered as
infrastructure). They explain three numbers of RESULTS_D11.md and were first run once under a throw-away register during verification:
  1. D11.2: V7ns daily returns at 85 and 1,000 USD are identical over 2017-08-17..2025-12-08 (batch L's benchmark pickles), so the two
     size rows of D11.2 coincide; plus the by-year count of days on which the blended and the Bitstamp feed give a different target.
  2. D11.3 (R): the range bid's realized round-trip P&L in USD by year at 85 USD (no gate), its win share, mean trip return and the
     compounded factor of the trip returns (the USD sum and the CAGR effect can differ in sign: the account is largest in 2025).
  3. D11.3 / D11.5 (LD) at 85 USD: the ladder's lot (1/5 of the 42.5 USD sleeve) against CEX.IO's minimum over the window."""
import os, sys, json, pickle
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, lib_engine as LE
import b_D11 as X

def main():
    prereg = lib.check_prereg(); lib.check_snapshot()
    REG = lib.register()
    key = REG.register('infrastructure', 'batch D11 post-run descriptive checks (85 vs 1,000 USD identity, range-bid trip P&L by year, ladder lot vs minimum); decide nothing',
                       dict(batch='D11', purpose='post-run descriptive checks', prereg=prereg), ('2014-01-01', '2026-11-30'),
                       [os.path.join(HERE, f) for f in ('b_D11_post.py', 'b_D11.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')], kind='research', note='after the registered D11 run; decides nothing')
    out = {}
    # 1. D11.2
    a = pickle.load(open(os.path.join(lib.CACHE, 'bench_V7ns_85_cex0_2014-01-01.pkl'), 'rb'))['days'].value
    c = pickle.load(open(os.path.join(lib.CACHE, 'bench_V7ns_1000_cex0_2014-01-01.pkl'), 'rb'))['days'].value
    w = (a.index >= X.T('2017-08-17')) & (a.index <= X.W_END)
    out['d112_v7ns_85_vs_1000_max_abs_daily_return_diff'] = float(np.max(np.abs(a.pct_change()[w].values - c.pct_change()[w].values)))
    D = pd.read_csv(os.path.join(X.OUTD, 'D11_2_daily_85.csv.gz'), index_col=0, parse_dates=True)
    D = D[(D.index >= X.T('2017-08-17')) & (D.index <= X.T('2026-11-30'))]
    m = D.target_bitstamp.notna() & D.target_blend.notna(); diff = (np.abs(D.target_bitstamp - D.target_blend) > 1e-9) & m
    out['d112_diff_days_by_year'] = {str(y): dict(days=int(m[D.index.year == y].sum()), diff=int(diff[D.index.year == y].sum())) for y in sorted(set(D.index.year))}
    out['d112_mean_abs_target_gap_on_diff_days'] = float(np.abs(D.target_bitstamp - D.target_blend)[diff].mean())
    # 2. D11.3 (R) trip P&L by year
    r = X.run_eng(key, '2016-01-01', X.W_END, 85., 'cex0', share=1., arm='e2', minabs=10., minbtc=X.LOT, glot=X.LOT, gk=0.)
    b = r['L'][r['L'].track == 1].reset_index(drop=True); trips = []; i = 0
    while i < len(b) - 1:
        if b.side[i] > 0 and b.side[i + 1] < 0:
            trips.append((b.time[i], b.price[i] * b.btc[i], b.price[i + 1] * b.btc[i + 1] - b.price[i] * b.btc[i], b.price[i + 1] / b.price[i] - 1)); i += 2
        else: i += 1
    P = pd.DataFrame(trips, columns=['t', 'cost', 'pnl', 'ret'])
    out['d113_R_85'] = dict(trips=int(len(P)), open_at_end=bool(len(b) and b.side.iloc[-1] > 0), win_share=float((P.ret > 0).mean()), mean_trip_ret=float(P.ret.mean()),
                            compounded_factor=float(np.prod(1 + P.ret)), pnl_usd_total=float(P.pnl.sum()), pnl_usd_by_year={str(k): float(v) for k, v in P.groupby(P.t.dt.year).pnl.sum().items()},
                            note='realized round trips before the 2 bp sell slippage (cex0); prices of the ledger')
    # 3. ladder lot at 85 USD vs the minimum
    px = lib.daily_close('engine'); px = px[(px.index >= X.T('2016-01-01')) & (px.index <= X.W_END)]
    mn = np.maximum(10., X.LOT * px)
    out['d113_LD_85'] = dict(lot_usd=85. / 2 / 5, min_usd_min=float(mn.min()), min_usd_max=float(mn.max()), days_lot_ge_min=int((85. / 2 / 5 >= mn).sum()), days=int(len(mn)))
    REG.update(key, 'ran', note='post-run descriptive checks written to out/D11/D11_postrun.json')
    out['prereg_after'] = lib.check_prereg(); out['key'] = key
    json.dump(X.jsonable(out), open(os.path.join(X.OUTD, 'D11_postrun.json'), 'w'), indent=1)
    print(json.dumps(X.jsonable(out), indent=1))

if __name__ == '__main__':
    main()
