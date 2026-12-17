#!/usr/bin/env python3
"""BTC bot V6 = frozen V5 decisions + yield on idle cash + selectable exchange fees + optional monthly deposits.
Trading decisions are V5's: V3 core, and the range bid that picks its own settings each quarter from closed trips.
Idle cash earns the 3-month Treasury rate minus 1 point (never below 0), using the rate known the day before.
Paper research code: it holds no exchange keys and sends no orders."""
import argparse, json, os, warnings, importlib.util
import numpy as np, pandas as pd
from numba import njit
warnings.filterwarnings('ignore')
_h = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('v5core', os.path.join(_h, 'reverse_bot_v5.py')); Z = importlib.util.module_from_spec(_s); _s.loader.exec_module(Z)
W = Z.W; V = W.V
EXCHANGES = {'okx': dict(fm=.0008, ft=.001, slip=.0005), 'binance': dict(fm=.001, ft=.001, slip=.0005), 'cex': dict(fm=.0015, ft=.0025, slip=.0005), 'kraken': dict(fm=.0016, ft=.0026, slip=.0005), 'bitstamp': dict(fm=.003, ft=.004, slip=.0005)}
CONFIG = dict(exchange='binance', haircut=.01, eps=.0005, capd=.1, caps=.1, share=1.)


def load_rf(extra=None):
    """Annual rate, decimal, by date. Frozen history, optionally extended by newer rows of a FRED CSV."""
    r = pd.read_csv(os.path.join(_h, 'rf_daily.csv'), parse_dates=['date']).set_index('date').rate
    if extra and os.path.exists(extra):
        try:
            x = pd.read_csv(extra); x.columns = ['date', 'v']; x['v'] = pd.to_numeric(x.v, errors='coerce'); x['date'] = pd.to_datetime(x.date); x = x.dropna().set_index('date').v / 100; r = pd.concat([r, x[x.index > r.index[-1]]])
        except Exception:
            pass
    r.index = r.index.tz_localize('UTC'); return r.sort_index()


@njit
def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld):
    cash = cap0; btc = 0.; taker = ft + slip; st = 0; lv_ = 0.; n_ = 0.; q_ = 0.; ent = 0.; t0 = 0; left = 0; earned = 0.; added = 0.
    eq = np.full(nd, np.nan); xp = np.full(nd, np.nan); lt = [0][:0]; lk = [0][:0]; ls = [0][:0]; lp = [0.0][:0]; lq = [0.0][:0]; lm = [0][:0]; rr = [0.0][:0]; rt = [0][:0]
    for t in range(s, e):
        if dep[t] != 0: cash += dep[t]; added += dep[t]
        if t >= rh0 and st == 1 and t > t0 and Vo[t] > 0 and L[t] < lv_ * (1 - eps):
            n = min(n_, cash / (1 + fm)); q = n / lv_
            if q > 0 and n >= 10:
                cash -= n * (1 + fm); q_ = q; ent = lv_ * (1 + fm); st = 2; t0 = t; left = int(Nb[t]); lt.append(t); lk.append(1); ls.append(1); lp.append(lv_); lq.append(q); lm.append(1)
            else: st = 0
        if ws[t]:
            if st == 1: st = 0
            elif st == 2:
                left -= 1
                if left <= 0:
                    cash += q_ * C[t] * (1 - taker); lt.append(t); lk.append(1); ls.append(-1); lp.append(C[t]); lq.append(q_); lm.append(0); rr.append(C[t] * (1 - taker) / ent - 1); rt.append(t); q_ = 0.; st = 0
        if newday[t]:
            g = cash * yld[t]; cash += g; earned += g
        if newday[t] and E5[t] == E5[t]:
            Wc = cash + (btc + q_) * C[t]; d_ = E5[t] * Wc - btc * C[t]
            if abs(d_) >= .02 * Wc and abs(d_) >= 10:
                d_ = min(abs(d_), capd * Vd[t] * C[t]) * (1.0 if d_ > 0 else -1.0)
                if d_ > 0: d_ = min(d_, cash / (1 + taker))
                if abs(d_) >= 10:
                    if d_ > 0:
                        q = d_ / C[t]; cash -= d_ * (1 + taker); btc += q; lt.append(t); lk.append(0); ls.append(1); lp.append(C[t]); lq.append(q); lm.append(0)
                    else:
                        q = min(-d_ / C[t], btc); cash += q * C[t] * (1 - taker); btc -= q; lt.append(t); lk.append(0); ls.append(-1); lp.append(C[t]); lq.append(q); lm.append(0)
        if ws[t] and t >= rh0 and st == 0 and okb[t] and bL[t] == bL[t]:
            n = min(share * cash, caps * Vd[t] / 6 * C[t])
            if n >= 10: st = 1; n_ = n; lv_ = C[t] * np.exp(-bL[t]); t0 = t
        v = cash + (btc + q_) * C[t]; eq[day[t]] = v; xp[day[t]] = (btc + q_) * C[t] / v if v > 0 else 0.
    return eq, xp, np.array(lt), np.array(lk), np.array(ls), np.array(lp), np.array(lq), np.array(lm), np.array(rr), np.array(rt), cash, btc, st, lv_, n_, q_, ent, t0, left, earned, added


def fees_of(p):
    return EXCHANGES[p.get('exchange', 'binance')]


def replay(P, exchange='binance'):
    return Z.replay(P, {**Z.CONFIG, **EXCHANGES[exchange]})


def simulate(I, start='2012-01-01', capital=1000., F=None, trips=None, rf=None, monthly=0., P=None, **kw):
    p = {**CONFIG, **kw}; fee = fees_of(p); P = P if P is not None else Z.Prep(I, F); T = replay(P, p['exchange']) if trips is None else trips; n = P.n; b = P.b; idx = I['idx']; Q = Z.quarters(idx)
    bL = np.full(n, np.nan); ok = np.zeros(n, bool); Nb = np.full(n, 2); log_ = []
    for a, z in zip(Q[:-1], Q[1:]):
        m = (b.index >= a) & (b.index < z)
        if not m.any(): continue
        g, sc, _ = Z.choose(T, a, Z.CONFIG['min_trips']); log_.append(dict(quarter=str(a.date()), setting=None if g is None else dict(touch_pct=g[0], hold_days=g[1], vol_ratio=g[2]), score=round(sc, 3)))
        if g is None: continue
        kd, N, v = g; bL[m] = (P._on(P.F[f'kd_{kd}']) * P.Rh)[m]; ok[m] = (P.volx >= v)[m]; Nb[m] = N
    E5, s = P.E5(start); okb = (E5 >= 0.) & (E5 <= 1.01) & ok; r_ = load_rf() if rf is None else rf; y_ = ((r_.reindex(idx, method='ffill').ffill().fillna(0.) - p['haircut']).clip(lower=0.) / 365.).shift(1).fillna(0.).values
    yld = np.zeros(n); nd = np.where(I['newday'])[0]; yld[nd] = y_[I['day'][nd]]; ts = pd.Timestamp(start, tz='UTC'); dep = np.zeros(n); flows = [(ts, float(capital))]
    if monthly > 0:
        for d in pd.date_range(ts, idx[-1] + pd.Timedelta(days=32), freq='MS'):
            if d <= ts: continue
            t_ = int(np.searchsorted(b.index, d + pd.Timedelta(minutes=5)))
            if t_ < n: dep[t_] += monthly; flows.append((d, float(monthly)))
    e_ = engine(P.H, P.L, P.C, P.Vo, I['Vd'], E5, I['newday'], I['day'], s, n, len(idx), float(capital), fee['fm'], fee['ft'], fee['slip'], p['eps'], p['capd'], p['caps'], P.ws, bL, okb, float(p['share']), Nb, s, dep, yld)
    eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash, btc, st, lv_, n_, q_, ent, t0, left, earned, added = e_
    q = pd.Series(eq, index=idx).dropna(); x = pd.Series(xp, index=idx)
    L = pd.DataFrame({'time': b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([], tz='UTC'), 'track': np.where(lk == 0, 'CORE', 'BID'), 'side': np.where(ls > 0, 'BUY', 'SELL'), 'price': lp, 'btc': lq, 'maker': lm}); L['usd'] = L.price * L.btc
    L = L.sort_values(['time', 'track', 'side', 'price', 'btc'], kind='mergesort').reset_index(drop=True); Ec = P.Ec.copy(); Ec[Ec.index < ts] = np.nan
    lastv = float(P.volx[P.t_[-1]]); cur = log_[-1]['setting'] if log_ else None; rec = None
    if cur is not None:
        y = T[(cur['touch_pct'], cur['hold_days'], cur['vol_ratio'])]; a = Q[Q <= b.index[-1]][-1]; y = y[y.t < a]; rec = dict(n=int(len(y)), win_pct=round(float((y.ret > 0).mean()) * 100, 1), mean_net_pct=round(float(y.ret.mean()) * 100, 2), last20_mean_pct=round(float(y.ret.tail(20).mean()) * 100, 2))
    order = dict(state=int(st), level=float(lv_) if st == 1 else None, notional=float(n_) if st == 1 else None, qty=float(q_) if st == 2 else 0., entry=float(ent) if st == 2 else None, placed_or_filled=str(b.index[int(t0)]) if st else None, windows_left=int(left) if st == 2 else None, vol_ratio=None if lastv != lastv else round(lastv, 2), vol_needed=None if cur is None else cur['vol_ratio'], setting=cur, setting_record=rec)
    return dict(eq=q, x=x, L=L, RT=pd.DataFrame({'ret': rr, 't': rt.astype(int) if len(rt) else []}), cash=float(cash), btc=float(btc), bid_btc=float(q_) if st == 2 else 0., E=Ec, close=float(b.close.iloc[-1]), order=order, F=P.F, choices=log_, trips=T, interest=float(earned), deposited=float(capital + added), flows=flows)


def irr(flows, final, end):
    """Money-weighted annual return, percent."""
    if final <= 0 or len(flows) < 1: return None
    t = np.array([(x - flows[0][0]).total_seconds() / 86400 / 365.25 for x, _ in flows]); c = np.array([v for _, v in flows]); T_ = max((end - flows[0][0]).total_seconds() / 86400 / 365.25, 1 / 365.25); lo, hi = -.95, 20.
    for _ in range(200):
        m = (lo + hi) / 2
        if float((c * (1 + m) ** (T_ - t)).sum()) > final: hi = m
        else: lo = m
    return round(m * 100, 1)


stats = W.stats


def main():
    ap = argparse.ArgumentParser()
    for k, d in [('--hist', None), ('--latest', None), ('--coinmetrics', None), ('--out', '.'), ('--cut', None), ('--start', '2012-01-01'), ('--tag', ''), ('--exchange', 'binance')]: ap.add_argument(k, default=d)
    ap.add_argument('--capital', type=float, default=1000.)
    a = ap.parse_args(); I = V.build(a.hist, a.latest, a.coinmetrics, a.cut, tfs=()); r = simulate(I, start=a.start, capital=a.capital, exchange=a.exchange)
    r['L'].to_csv(f'{a.out}/ledger{a.tag}.csv', index=False); pd.DataFrame({'bot': r['eq'], 'btc_share': r['x'].reindex(r['eq'].index)}).to_csv(f'{a.out}/equity{a.tag}.csv')
    last = r['close']; held = r['btc'] + r['bid_btc']; S = {'first': str(r['eq'].index[0].date()), 'bot': stats(r['eq']) if len(r['eq']) > 1 else {'final': float(r['eq'].iloc[-1])}, 'actions': len(r['L']), 'value_now': round(r['cash'] + held * last, 2), 'cash': round(r['cash'], 2), 'btc': round(held, 6), 'core_btc': round(r['btc'], 6), 'sleeve_btc': round(r['bid_btc'], 6), 'core_target': None if r['E'].dropna().empty else float(r['E'].dropna().iloc[-1]), 'last_price': last, 'sleeve_trades': len(r['RT']), 'order': r['order'], 'choices': r['choices'][-4:], 'interest': round(r['interest'], 4)}
    json.dump(S, open(f'{a.out}/summary{a.tag}.json', 'w'), indent=1, default=str); print(json.dumps(S, default=str))


if __name__ == '__main__': main()
