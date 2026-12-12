#!/usr/bin/env python3
"""BTC bot V5 = frozen V3 core (unchanged) + a range bid that tunes itself.
Same range bid as V4, but its settings are not fixed. At the start of each quarter the bot replays 48 candidate settings on the past,
looks only at round trips already closed before that quarter, and uses the setting with the highest net result (at least 15 closed trips and a positive result, otherwise no bid that quarter).
There is no leverage and no shorting. Paper research code: it holds no exchange keys and sends no orders."""
import argparse, itertools, json, os, warnings, importlib.util
import numpy as np, pandas as pd
from numba import njit
warnings.filterwarnings('ignore')
_h = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('v4core', os.path.join(_h, 'reverse_bot_v4.py')); W = importlib.util.module_from_spec(_s); _s.loader.exec_module(W)
V = W.V
CONFIG = dict(fm=.001, ft=.001, slip=.0005, eps=.0005, capd=.1, caps=.1, share=1., min_trips=15, history_start='2013-06-01', first_quarter='2015-01-01')
GRID = list(itertools.product((20, 30, 50, 70), (1, 2, 3, 5), (1.2, 1.3, 1.5)))


@njit
def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0):
    cash = cap0; btc = 0.; taker = ft + slip; st = 0; lv_ = 0.; n_ = 0.; q_ = 0.; ent = 0.; t0 = 0; left = 0
    eq = np.full(nd, np.nan); xp = np.full(nd, np.nan); lt = [0][:0]; lk = [0][:0]; ls = [0][:0]; lp = [0.0][:0]; lq = [0.0][:0]; lm = [0][:0]; rr = [0.0][:0]; rt = [0][:0]
    for t in range(s, e):
        if t >= rh0 and st == 1 and t > t0 and Vo[t] > 0 and L[t] < lv_ * (1 - eps):
            n = min(n_, cash / (1 + fm)); q = n / lv_
            if q > 0 and n >= 10:
                cash -= n * (1 + fm); q_ = q; ent = lv_ * (1 + fm); st = 2; t0 = t; left = int(Nb[t])
                lt.append(t); lk.append(1); ls.append(1); lp.append(lv_); lq.append(q); lm.append(1)
            else:
                st = 0
        if ws[t]:
            if st == 1: st = 0
            elif st == 2:
                left -= 1
                if left <= 0:
                    cash += q_ * C[t] * (1 - taker); lt.append(t); lk.append(1); ls.append(-1); lp.append(C[t]); lq.append(q_); lm.append(0); rr.append(C[t] * (1 - taker) / ent - 1); rt.append(t); q_ = 0.; st = 0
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
    return eq, xp, np.array(lt), np.array(lk), np.array(ls), np.array(lp), np.array(lq), np.array(lm), np.array(rr), np.array(rt), cash, btc, st, lv_, n_, q_, ent, t0, left


class Prep:
    """Arrays shared by the replay of candidates and by the account."""
    def __init__(self, I, F=None):
        self.I = I; self.b = I['b5']; self.n = len(self.b); self.F = W.forecast(self.b, '1d') if F is None else F; self.t_ = self.F.t0.values.astype(int)
        self.ws = np.zeros(self.n, bool); self.ws[self.t_] = True; self.Rh = self._on(self.F.Rhat); self.volx = self._on(self.F.Rhat / self.F.Rhat.rolling(180, min_periods=60).mean().shift(1))
        self.Ec = V.confirm(I['E0'], 5); self.H, self.L, self.C, self.Vo = self.b.high.values, self.b.low.values, self.b.close.values, self.b.volume.values

    def _on(self, c):
        a = np.full(self.n, np.nan); a[self.t_] = c.values; return a

    def E5(self, start):
        ts = pd.Timestamp(start, tz='UTC'); e = self.Ec.copy(); e[e.index < ts] = np.nan
        return pd.Series(e.values, index=self.I['dt']).reindex(self.b.index, method='ffill').values, int(np.searchsorted(self.b.index, ts))

    def go(self, start, capital, bL, ok, Nb, p):
        I = self.I; E5, s = self.E5(start); okb = (E5 >= 0.) & (E5 <= 1.01) & ok
        return engine(self.H, self.L, self.C, self.Vo, I['Vd'], E5, I['newday'], I['day'], s, self.n, len(I['idx']), float(capital), p['fm'], p['ft'], p['slip'], p['eps'], p['capd'], p['caps'], self.ws, bL, okb, float(p['share']), Nb, s)


def replay(P, p):
    """Round trips of every candidate setting, from the fixed history start."""
    out = {}
    for g in GRID:
        kd, N, v = g; r = P.go(p['history_start'], 1000., P._on(P.F[f'kd_{kd}']) * P.Rh, P.volx >= v, np.full(P.n, N), p); rt = r[9].astype(int)
        out[g] = pd.DataFrame({'ret': r[8], 't': P.b.index[rt] if len(rt) else pd.DatetimeIndex([], tz='UTC')})
    return out


def quarters(idx):
    return pd.date_range(pd.Timestamp(CONFIG['first_quarter'], tz='UTC'), idx[-1] + pd.Timedelta(days=92), freq='QS')


def choose(T, a, min_trips):
    """Only trips closed before quarter start a count."""
    best = None; bv = 0.; board = []
    for g, x in T.items():
        y = x[x.t < a]
        if len(y) < min_trips: continue
        s = float(np.log1p(y.ret).sum()); board.append((g, len(y), s))
        if s > bv: bv = s; best = g
    return best, bv, board


def simulate(I, start='2012-01-01', capital=1000., F=None, trips=None, **kw):
    p = {**CONFIG, **kw}; P = Prep(I, F); T = replay(P, p) if trips is None else trips; n = P.n; Q = quarters(I['idx'])
    bL = np.full(n, np.nan); ok = np.zeros(n, bool); Nb = np.full(n, 2); log_ = []; board = []
    for a, z in zip(Q[:-1], Q[1:]):
        m = (P.b.index >= a) & (P.b.index < z)
        if not m.any(): continue
        g, sc, bd = choose(T, a, p['min_trips']); log_.append(dict(quarter=str(a.date()), setting=None if g is None else dict(touch_pct=g[0], hold_days=g[1], vol_ratio=g[2]), score=round(sc, 3))); board = bd
        if g is None: continue
        kd, N, v = g; bL[m] = (P._on(P.F[f'kd_{kd}']) * P.Rh)[m]; ok[m] = (P.volx >= v)[m]; Nb[m] = N
    r = P.go(start, capital, bL, ok, Nb, p); eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash, btc, st, lv_, n_, q_, ent, t0, left = r; b = P.b; idx = I['idx']
    q = pd.Series(eq, index=idx).dropna(); x = pd.Series(xp, index=idx)
    L = pd.DataFrame({'time': b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([], tz='UTC'), 'track': np.where(lk == 0, 'CORE', 'BID'), 'side': np.where(ls > 0, 'BUY', 'SELL'), 'price': lp, 'btc': lq, 'maker': lm}); L['usd'] = L.price * L.btc
    L = L.sort_values(['time', 'track', 'side', 'price', 'btc'], kind='mergesort').reset_index(drop=True); Ec = P.Ec.copy(); Ec[Ec.index < pd.Timestamp(start, tz='UTC')] = np.nan
    lastv = float(P.volx[P.t_[-1]]); cur = log_[-1]['setting'] if log_ else None; cur_trips = None
    if cur is not None:
        y = T[(cur['touch_pct'], cur['hold_days'], cur['vol_ratio'])]; a = Q[Q <= P.b.index[-1]][-1]; y = y[y.t < a]; cur_trips = dict(n=int(len(y)), win_pct=round(float((y.ret > 0).mean()) * 100, 1), mean_net_pct=round(float(y.ret.mean()) * 100, 2), last20_mean_pct=round(float(y.ret.tail(20).mean()) * 100, 2))
    order = dict(state=int(st), level=float(lv_) if st == 1 else None, notional=float(n_) if st == 1 else None, qty=float(q_) if st == 2 else 0., entry=float(ent) if st == 2 else None, placed_or_filled=str(b.index[int(t0)]) if st else None, windows_left=int(left) if st == 2 else None, vol_ratio=None if lastv != lastv else round(lastv, 2), vol_needed=None if cur is None else cur['vol_ratio'], setting=cur, setting_record=cur_trips)
    return dict(eq=q, x=x, L=L, RT=pd.DataFrame({'ret': rr, 't': rt.astype(int) if len(rt) else []}), cash=float(cash), btc=float(btc), bid_btc=float(q_) if st == 2 else 0., E=Ec, close=float(b.close.iloc[-1]), order=order, F=P.F, choices=log_, trips=T)


stats = W.stats


def main():
    ap = argparse.ArgumentParser()
    for k, d in [('--hist', None), ('--latest', None), ('--coinmetrics', None), ('--out', '.'), ('--cut', None), ('--start', '2012-01-01'), ('--tag', '')]: ap.add_argument(k, default=d)
    ap.add_argument('--capital', type=float, default=1000.)
    a = ap.parse_args(); I = V.build(a.hist, a.latest, a.coinmetrics, a.cut, tfs=()); r = simulate(I, start=a.start, capital=a.capital)
    r['L'].to_csv(f'{a.out}/ledger{a.tag}.csv', index=False); pd.DataFrame({'bot': r['eq'], 'btc_share': r['x'].reindex(r['eq'].index)}).to_csv(f'{a.out}/equity{a.tag}.csv')
    last = r['close']; held = r['btc'] + r['bid_btc']; S = {'first': str(r['eq'].index[0].date()), 'bot': stats(r['eq']) if len(r['eq']) > 1 else {'final': float(r['eq'].iloc[-1])}, 'actions': len(r['L']), 'value_now': round(r['cash'] + held * last, 2), 'cash': round(r['cash'], 2), 'btc': round(held, 6), 'core_btc': round(r['btc'], 6), 'sleeve_btc': round(r['bid_btc'], 6), 'core_target': None if r['E'].dropna().empty else float(r['E'].dropna().iloc[-1]), 'last_price': last, 'sleeve_trades': len(r['RT']), 'order': r['order'], 'choices': r['choices'][-8:]}
    json.dump(S, open(f'{a.out}/summary{a.tag}.json', 'w'), indent=1, default=str); print(json.dumps(S, default=str))


if __name__ == '__main__': main()
