"""8.1: the range-harvest Ladder against the frozen numba function, lot for lot (synthetic 5-minute bars, several regimes)."""
import os, sys, json
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(H, 'app')); sys.path.insert(0, os.path.join(H, 'frozen'))
import numpy as np, pandas as pd
import harvest as HV
import reverse_bot_v2 as M
R = []
def ok(name, cond, detail=''):
    R.append(dict(name=name, ok=bool(cond), detail=str(detail)[:200])); print(('PASS ' if cond else 'FAIL '), name, detail)

def bars(seed, n_days=240, drift=0., vol=.02):
    rng = np.random.default_rng(seed); n = n_days * 288
    r = rng.normal(drift / 288, vol / np.sqrt(288), n); c = 20000 * np.exp(np.cumsum(r))
    hi = c * np.exp(np.abs(rng.normal(0, vol / np.sqrt(288) * .8, n))); lo = c * np.exp(-np.abs(rng.normal(0, vol / np.sqrt(288) * .8, n)))
    idx = pd.date_range('2023-01-01', periods=n, freq='5min', tz='UTC'); v = rng.uniform(1, 20, n)
    return pd.DataFrame(dict(high=np.maximum(hi, c), low=np.minimum(lo, c), close=c, volume=v), index=idx)

for seed, drift, vv in ((1, 0., .02), (2, -1.5, .03), (3, 1.5, .025), (4, 0., .045)):
    b5 = bars(seed, drift=drift, vol=vv); n = len(b5); day = (np.arange(n) // 288).astype(np.int64); nd = int(day[-1]) + 1
    dc = b5.close.groupby(day).last(); dvol = np.log(dc).diff().rolling(30, min_periods=30).std().values
    vol5 = np.r_[np.full(288, np.nan), np.repeat(dvol, 288)[:n - 288]]          # the previous day's value, as in the engine
    rng = np.random.default_rng(seed + 10); gd = rng.random(nd) > .3; gate = np.r_[np.ones(288, bool), np.repeat(gd, 288)[:n - 288]]
    ks = np.full(n, 1.); ms = np.full(n, 2.); ws = np.full(n, 1.); fee = .0025; cash0 = 1000.
    newday = np.r_[True, day[1:] != day[:-1]]; E5 = np.zeros(n); Vd = np.full(n, 100.)
    r = M.unified(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, Vd, vol5, E5, newday, gate, day, 0, n, ks, ms, ws, 20, fee, .0005, .0005, .1, .1, 1.0, nd, cash0)
    eq, pnl, hold, nl, ent, t0, qty, et, es, ep, eqq, tr = r
    L = HV.Ladder(cash=cash0, fee=fee); evs = []
    H_, L_, C_, V_ = b5.high.values, b5.low.values, b5.close.values, b5.volume.values
    for t in range(n): evs += [(t,) + e for e in L.step_bar(t, H_[t], L_[t], C_[t], V_[t], vol5[t], bool(gate[t]), 1., 2., 1.)]
    fz = [(int(a), 'buy' if s > 0 else 'sell', round(float(p), 6)) for a, s, p, trk in zip(et, es, ep, tr) if trk == 1]
    me = [(int(t), k, round(float(p), 6)) for t, k, _, p, q in evs]
    ok(f'seed {seed}: same orders as the frozen code', fz == me, f'frozen {len(fz)} ladder {len(me)}')
    ok(f'seed {seed}: same closed-lot results', len(pnl) == len(L.closed) and np.allclose(pnl, [c['pnl'] for c in L.closed], atol=1e-9), f'{len(pnl)} lots')
    v_end = L.value(C_[-1]); ok(f'seed {seed}: same final value', abs(v_end - eq[-1]) < 1e-6 * max(1, eq[-1]), f'{v_end:.4f} vs {eq[-1]:.4f}')
    ok(f'seed {seed}: same open lots', nl == len(L.lots) and np.allclose(ent, [l['ent'] for l in L.lots]), f'{nl} open')
# sizing for a small budget: every lot at least the exchange minimum
L = HV.Ladder(cash=60., fee=.0025); ok('60$ with a 12.5$ minimum allows 4 lots', L.n_allowed(65000, 12.5) == 4, L.n_allowed(65000, 12.5))
ok('buy size is equity / N', abs(L.buy_size(65000, 4) - 15.) < 1e-9, L.buy_size(65000, 4))
L.mark(66790.); lv = L.level(.022, 1., 1.); ok('first level is 2.2% under the anchor', abs(lv / 66790. - (1 - .022)) < 1e-12, round(lv, 1))
lot = L.open_lot(0, lv, 15., .022, 2.); ok('target is +4.4% (2 x vol) above the level', abs(lot['tp'] / lv - 1.044) < 1e-12, round(lot['tp'], 1))
ok('next level is under the last entry', abs(L.level(.022, 1., 1.) / lv - (1 - .022)) < 1e-12)
s = HV.stats(L.closed, L.lots, 65000.); ok('stats with an open lot', s['open'] == 1 and s['closed'] == 0, s)
json.dump(R, open(os.path.join(H, 'tests', 'last_v81_harvest.json'), 'w'), ensure_ascii=False, indent=1)
print('passed', sum(r['ok'] for r in R), 'of', len(R))
if not all(r['ok'] for r in R): sys.exit(1)
