#!/usr/bin/env python3
"""BTC bot V4 = frozen V3 core (unchanged) + a range bid on idle cash.
Range bid: at the first 5-minute bar of each UTC day the bot forecasts the coming high-low range from past highs and lows.
If forecast volatility is at least 1.5x its recent average, it rests a limit buy at the level that history says is touched with probability 30%.
The order uses idle cash only, is cancelled at the end of the day, and any position is sold at market two day-boundaries later.
Limit fills need the price to trade through the level by 5 bp, from the next bar on. There is no leverage and no shorting.
Paper research code: it holds no exchange keys and sends no orders."""
import argparse, json, os, warnings, importlib.util
import numpy as np, pandas as pd
from numba import njit
warnings.filterwarnings('ignore')
_h = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('v3core', os.path.join(_h, 'reverse_bot_v3.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
CONFIG = dict(p=30, N=2, vol=1.5, share=1., fm=.001, ft=.001, slip=.0005, eps=.0005, capd=.1, caps=.1)


# ---------- range forecasts: every value for a window uses only windows already finished when it starts ----------
def _keys(index, rule):
    i = index - pd.Timedelta(seconds=1)
    sec = {'1h': 3600, '4h': 14400, '1d': 86400}[rule]
    return ((i - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(seconds=sec)).values.astype('int64')


def windows(b5, rule):
    """Window j starts at its first 5-minute bar t0[j]. Its high and low come from the bars after t0[j], through t0[j+1]."""
    k = _keys(b5.index, rule); H, L, C = b5.high.values, b5.low.values, b5.close.values; n = len(C)
    t0 = np.where(np.r_[True, k[1:] != k[:-1]])[0]; s = t0[:-1] + 1; e = t0[1:] + 1; pairs = np.ravel(np.column_stack([s, e]))
    Hw = np.maximum.reduceat(np.r_[H, -np.inf], pairs)[::2]; Lw = np.minimum.reduceat(np.r_[L, np.inf], pairs)[::2]; t = t0[:-1]; ref = C[t]
    up = np.maximum(np.log(Hw / ref), 0.); dn = np.maximum(np.log(ref / Lw), 0.)
    w = pd.DataFrame({'t0': t, 't1': t0[1:], 'ref': ref, 'hi': Hw, 'lo': Lw, 'up': up, 'dn': dn, 'R': up + dn, 'rc': np.log(C[t0[1:]] / ref)}, index=b5.index[t])
    last = pd.DataFrame({'t0': [t0[-1]], 't1': [n - 1], 'ref': [C[t0[-1]]]}, index=[b5.index[t0[-1]]])
    return pd.concat([w, last])


def _season(idx, rule):
    h = idx - pd.Timedelta(minutes=5); wd = (h.dayofweek.values >= 5).astype(float)
    if rule == '1d': return np.column_stack([wd])
    a = 2 * np.pi * (h.hour.values + h.minute.values / 60) / 24
    return np.column_stack([np.sin(a), np.cos(a), np.sin(2 * a), np.cos(2 * a), wd])


def features(w, b5, rule):
    fl = 1e-5; x = w.R.clip(lower=fl)
    f = {'r1': np.log(x.shift(1)), 'r6': np.log(x.shift(1).rolling(6, min_periods=3).mean()), 'r30': np.log(x.shift(1).rolling(30, min_periods=10).mean())}
    m = {'1h': 3, '4h': 12, '1d': 48}[rule]; t = w.t0.values; hh = pd.Series(b5.high.values).rolling(m, min_periods=1).max().values[t]; ll = pd.Series(b5.low.values).rolling(m, min_periods=1).min().values[t]
    f['rs'] = np.log(np.maximum(np.log(hh / ll), fl)); X = pd.DataFrame(f, index=w.index); S = _season(w.index, rule)
    for i in range(S.shape[1]): X[f's{i}'] = S[:, i]
    return X


CFG = {'1h': dict(step=720, train=26280, minobs=4000, q=8760), '4h': dict(step=180, train=6570, minobs=1000, q=2190), '1d': dict(step=30, train=1095, minobs=300, q=730)}


def forecast(b5, rule, probs=(.2, .3, .4, .5, .6, .7, .8)):
    w = windows(b5, rule); c = CFG[rule]; X = features(w, b5, rule); yv = np.log(w.R.clip(lower=1e-5)).values
    A = np.column_stack([np.ones(len(X)), X.values]); n = len(yv); P = np.full(n, np.nan); valid = np.isfinite(A).all(1)
    for a in range(0, n, c['step']):
        z = min(a + c['step'], n); lo = max(0, a - c['train']); use = np.arange(lo, a); use = use[valid[use] & np.isfinite(yv[use])]
        if len(use) < c['minobs']: continue
        b = np.linalg.lstsq(A[use], yv[use], rcond=None)[0]; seg = np.arange(a, z); seg = seg[valid[seg]]; P[seg] = A[seg] @ b
    Rh = pd.Series(np.exp(P), index=w.index); o = w.copy(); o['Rhat'] = Rh; rd = w.dn / Rh; ru = w.up / Rh
    for p in probs:
        o[f'kd_{int(p * 100)}'] = rd.shift(1).rolling(c['q'], min_periods=c['minobs'] // 2).quantile(1 - p)
        o[f'ku_{int(p * 100)}'] = ru.shift(1).rolling(c['q'], min_periods=c['minobs'] // 2).quantile(1 - p)
    return o


def range_view(F, rule):
    """Levels for the window now open, and how often such levels were touched over the last year of finished windows."""
    x = F.iloc[-1]; ref = float(x.ref); Rh = float(x.Rhat)
    if not np.isfinite(Rh): return None
    lv = {}
    for p in (20, 30, 50, 70, 80):
        lv[str(p)] = dict(low=round(ref * np.exp(-float(x[f'kd_{p}']) * Rh), 2), high=round(ref * np.exp(float(x[f'ku_{p}']) * Rh), 2))
    g = F.dropna(subset=['up', 'Rhat', 'kd_50']).tail({'1h': 8760, '4h': 2190, '1d': 365}[rule]); cal = {}
    for p in (30, 50, 70):
        cal[str(p)] = dict(down=round(float((g.dn >= g[f'kd_{p}'] * g.Rhat).mean()) * 100, 1), up=round(float((g.up >= g[f'ku_{p}'] * g.Rhat).mean()) * 100, 1))
    return dict(rule=rule, start=str(F.index[-1])[:16], ref=round(ref, 2), expected_range_pct=round(float(np.expm1(Rh)) * 100, 2), levels=lv, calibration=cal, n=int(len(g)))


# ---------- engine: V3 core rebalancing plus one range-bid slot ----------
@njit
def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0):
    cash = cap0; btc = 0.; taker = ft + slip; st = 0; lv_ = 0.; n_ = 0.; q_ = 0.; ent = 0.; t0 = 0; left = 0
    eq = np.full(nd, np.nan); xp = np.full(nd, np.nan); lt = [0][:0]; lk = [0][:0]; ls = [0][:0]; lp = [0.0][:0]; lq = [0.0][:0]; lm = [0][:0]; rr = [0.0][:0]; rt = [0][:0]
    for t in range(s, e):
        if t >= rh0 and st == 1 and t > t0 and Vo[t] > 0 and L[t] < lv_ * (1 - eps):
            n = min(n_, cash / (1 + fm)); q = n / lv_
            if q > 0 and n >= 10:
                cash -= n * (1 + fm); q_ = q; ent = lv_ * (1 + fm); st = 2; t0 = t; left = Nb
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


def simulate(I, start='2012-01-01', capital=1000., F=None, **kw):
    """I needs: b5, idx, dt, E0, Vd, newday, day."""
    p = {**CONFIG, **kw}; b = I['b5']; idx = I['idx']; dt = I['dt']; n = len(b); ts = pd.Timestamp(start, tz='UTC')
    Ec = V.confirm(I['E0'], 5).copy(); Ec[Ec.index < ts] = np.nan; E5 = pd.Series(Ec.values, index=dt).reindex(b.index, method='ffill').values; s = int(np.searchsorted(b.index, ts))
    F = forecast(b, '1d') if F is None else F; t_ = F.t0.values.astype(int)
    def on(col):
        a = np.full(n, np.nan); a[t_] = col.values; return a
    ws = np.zeros(n, bool); ws[t_] = True; volx = on(F.Rhat / F.Rhat.rolling(180, min_periods=60).mean().shift(1)); bL = on(F[f"kd_{p['p']}"]) * on(F.Rhat); okb = (E5 >= 0.) & (E5 <= 1.01) & (volx >= p['vol'])
    r = engine(b.high.values, b.low.values, b.close.values, b.volume.values, I['Vd'], E5, I['newday'], I['day'], s, n, len(idx), float(capital), p['fm'], p['ft'], p['slip'], p['eps'], p['capd'], p['caps'], ws, bL, okb, float(p['share']), int(p['N']), s)
    eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash, btc, st, lv_, n_, q_, ent, t0, left = r
    q = pd.Series(eq, index=idx).dropna(); x = pd.Series(xp, index=idx)
    L = pd.DataFrame({'time': b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([], tz='UTC'), 'track': np.where(lk == 0, 'CORE', 'BID'), 'side': np.where(ls > 0, 'BUY', 'SELL'), 'price': lp, 'btc': lq, 'maker': lm}); L['usd'] = L.price * L.btc
    L = L.sort_values(['time', 'track', 'side', 'price', 'btc'], kind='mergesort').reset_index(drop=True)
    last_vol = float(volx[t_[-1]]) if len(t_) else float('nan')
    order = dict(state=int(st), level=float(lv_) if st == 1 else None, notional=float(n_) if st == 1 else None, qty=float(q_) if st == 2 else 0., entry=float(ent) if st == 2 else None, placed_or_filled=str(b.index[int(t0)]) if st else None, windows_left=int(left) if st == 2 else None, vol_ratio=None if last_vol != last_vol else round(last_vol, 2), vol_needed=p['vol'], bid_active_today=bool(okb[t_[-1]]) if len(t_) else False)
    return dict(eq=q, x=x, L=L, RT=pd.DataFrame({'ret': rr, 't': rt.astype(int) if len(rt) else []}), cash=float(cash), btc=float(btc), bid_btc=float(q_) if st == 2 else 0., E=Ec, close=float(b.close.iloc[-1]), order=order, F=F)


def stats(q):
    r = q.pct_change().dropna(); y = max(len(r), 1) / 365
    return dict(final=round(float(q.iloc[-1]), 2), multiple=round(float(q.iloc[-1] / q.iloc[0]), 2), cagr_pct=round(((q.iloc[-1] / q.iloc[0]) ** (1 / y) - 1) * 100, 1), max_dd_pct=round(float((q / q.cummax() - 1).min()) * 100, 1), sharpe=round(float(r.mean() / r.std() * np.sqrt(365)), 2) if len(r) > 2 and r.std() > 0 else None)


def main():
    ap = argparse.ArgumentParser()
    for k, d in [('--hist', None), ('--latest', None), ('--coinmetrics', None), ('--out', '.'), ('--cut', None), ('--start', '2012-01-01'), ('--tag', '')]: ap.add_argument(k, default=d)
    ap.add_argument('--capital', type=float, default=1000.)
    a = ap.parse_args(); I = V.build(a.hist, a.latest, a.coinmetrics, a.cut, tfs=()); r = simulate(I, start=a.start, capital=a.capital)
    r['L'].to_csv(f'{a.out}/ledger{a.tag}.csv', index=False); pd.DataFrame({'bot': r['eq'], 'btc_share': r['x'].reindex(r['eq'].index)}).to_csv(f'{a.out}/equity{a.tag}.csv')
    last = r['close']; held = r['btc'] + r['bid_btc']; S = {'first': str(r['eq'].index[0].date()), 'bot': stats(r['eq']) if len(r['eq']) > 1 else {'final': float(r['eq'].iloc[-1])}, 'actions': len(r['L']), 'value_now': round(r['cash'] + held * last, 2), 'cash': round(r['cash'], 2), 'btc': round(held, 6), 'core_btc': round(r['btc'], 6), 'sleeve_btc': round(r['bid_btc'], 6), 'core_target': None if r['E'].dropna().empty else float(r['E'].dropna().iloc[-1]), 'last_price': last, 'sleeve_trades': len(r['RT']), 'order': r['order'], 'config': CONFIG}
    json.dump(S, open(f'{a.out}/summary{a.tag}.json', 'w'), indent=1, default=str); print(json.dumps(S, default=str))


if __name__ == '__main__': main()
