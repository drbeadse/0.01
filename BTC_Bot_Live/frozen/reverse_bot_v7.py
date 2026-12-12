#!/usr/bin/env python3
"""BTC bot V7 = frozen V6 (V3 core, self-tuning range bid, interest on idle cash, exchange fees) + a short sleeve.
Short sleeve: when the confirmed core target is 25% or less at the start of a day, the bot holds a short perpetual worth 50% of the portfolio;
it closes it at the start of the first day the target is above 25%. Perpetual cost 0.10% per side (fee plus slippage); funding of the previous day is booked each day
(shorts receive positive funding). Basis, margin calls and exchange risk are not modelled.
This version also logs every order placed, filled, expired or skipped, and every daily core decision with its reason.
Paper research code: it holds no exchange keys and sends no orders."""
import argparse, json, os, warnings, importlib.util
import numpy as np, pandas as pd
from numba import njit
warnings.filterwarnings('ignore')
_h = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('v6core', os.path.join(_h, 'reverse_bot_v6.py')); Y6 = importlib.util.module_from_spec(_s); _s.loader.exec_module(Y6)
Z = Y6.Z; W = Y6.W; V = Y6.V; EXCHANGES = Y6.EXCHANGES; load_rf = Y6.load_rf; irr = Y6.irr; stats = Y6.stats; replay = Y6.replay
CONFIG = dict(Y6.CONFIG, short=.5, short_below=.25, perp_cost=.001)
REASON = {0: 'בוצע', 1: 'שינוי קטן מ-2%', 2: 'בוצע חלקית: מגבלת נפח', 3: 'בוצע חלקית: מגבלת מזומן', 4: 'לא בוצע: נשאר פחות מ-10$', 5: 'אין יעד'}
OUTCOME = {1: 'מולאה', 2: 'פגה בסוף היום', 3: 'בוטלה: אין מזומן'}


@njit
def engine(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf):
    cash = cap0; btc = 0.; taker = ft + slip; st = 0; lv_ = 0.; n_ = 0.; q_ = 0.; ent = 0.; t0 = 0; left = 0; earned = 0.; added = 0.; sq = 0.; sent = 0.; cur = -1
    eq = np.full(nd, np.nan); xp = np.full(nd, np.nan); cs = np.full(nd, np.nan); bt = np.full(nd, np.nan); shv = np.zeros(nd); intd = np.zeros(nd); fdd = np.zeros(nd)
    dtg = np.full(nd, np.nan); dwant = np.zeros(nd); dexe = np.zeros(nd); drs = np.full(nd, 5, np.int64)
    lt = [0][:0]; lk = [0][:0]; ls = [0][:0]; lp = [0.0][:0]; lq = [0.0][:0]; lm = [0][:0]; rr = [0.0][:0]; rt = [0][:0]
    ot = [0][:0]; ol = [0.0][:0]; on_ = [0.0][:0]; oo = [0][:0]; oe = [0][:0]; oq = [0.0][:0]
    for t in range(s, e):
        if dep[t] != 0: cash += dep[t]; added += dep[t]
        if t >= rh0 and st == 1 and t > t0 and Vo[t] > 0 and L[t] < lv_ * (1 - eps):
            n = min(n_, cash / (1 + fm)); q = n / lv_
            if q > 0 and n >= 10:
                cash -= n * (1 + fm); q_ = q; ent = lv_ * (1 + fm); st = 2; t0 = t; left = int(Nb[t]); lt.append(t); lk.append(1); ls.append(1); lp.append(lv_); lq.append(q); lm.append(1)
                oo[cur] = 1; oe[cur] = t; oq[cur] = q
            else:
                st = 0; oo[cur] = 3; oe[cur] = t
        if ws[t]:
            if st == 1:
                st = 0; oo[cur] = 2; oe[cur] = t
            elif st == 2:
                left -= 1
                if left <= 0:
                    cash += q_ * C[t] * (1 - taker); lt.append(t); lk.append(1); ls.append(-1); lp.append(C[t]); lq.append(q_); lm.append(0); rr.append(C[t] * (1 - taker) / ent - 1); rt.append(t); q_ = 0.; st = 0
        if newday[t]:
            g = cash * yld[t]; cash += g; earned += g; intd[day[t]] += g
            if sq > 0:
                fg = sq * C[t] * fund[t]; cash += fg; fdd[day[t]] += fg
        if newday[t] and E5[t] == E5[t]:
            if sq > 0 and not SH[t]:
                cash += sq * (sent - C[t]) - sq * C[t] * pf; lt.append(t); lk.append(2); ls.append(1); lp.append(C[t]); lq.append(sq); lm.append(0); sq = 0.
            elif sq == 0. and SH[t] and shs > 0:
                Wd = cash + (btc + q_) * C[t]; sq = shs * Wd / C[t]; sent = C[t]; cash -= sq * C[t] * pf; lt.append(t); lk.append(2); ls.append(-1); lp.append(C[t]); lq.append(sq); lm.append(0)
            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]); d_ = E5[t] * Wc - btc * C[t]; dd = day[t]; dtg[dd] = E5[t]; dwant[dd] = d_; drs[dd] = 1
            if abs(d_) >= .02 * Wc and abs(d_) >= 10:
                w0 = abs(d_); rs_ = 0
                d_ = min(abs(d_), capd * Vd[t] * C[t]) * (1.0 if d_ > 0 else -1.0)
                if abs(d_) < w0 - 1e-9: rs_ = 2
                if d_ > 0:
                    d2 = min(d_, cash / (1 + taker))
                    if d2 < d_ - 1e-9: rs_ = 3
                    d_ = d2
                if abs(d_) >= 10:
                    if d_ > 0:
                        q = d_ / C[t]; cash -= d_ * (1 + taker); btc += q; lt.append(t); lk.append(0); ls.append(1); lp.append(C[t]); lq.append(q); lm.append(0); dexe[dd] = d_
                    else:
                        q = min(-d_ / C[t], btc); cash += q * C[t] * (1 - taker); btc -= q; lt.append(t); lk.append(0); ls.append(-1); lp.append(C[t]); lq.append(q); lm.append(0); dexe[dd] = -q * C[t]
                    drs[dd] = rs_
                else:
                    drs[dd] = 4
        if ws[t] and t >= rh0 and st == 0 and okb[t] and bL[t] == bL[t]:
            n = min(share * cash, caps * Vd[t] / 6 * C[t])
            if n >= 10:
                st = 1; n_ = n; lv_ = C[t] * np.exp(-bL[t]); t0 = t; ot.append(t); ol.append(lv_); on_.append(n); oo.append(0); oe.append(-1); oq.append(0.); cur = len(ot) - 1
        v = cash + (btc + q_) * C[t] + sq * (sent - C[t]); eq[day[t]] = v; xp[day[t]] = (btc + q_ - sq) * C[t] / v if v > 0 else 0.; cs[day[t]] = cash; bt[day[t]] = btc + q_; shv[day[t]] = sq
    return (eq, xp, np.array(lt), np.array(lk), np.array(ls), np.array(lp), np.array(lq), np.array(lm), np.array(rr), np.array(rt), cash, btc, st, lv_, n_, q_, ent, t0, left, earned, added, sq, sent,
            cs, bt, shv, intd, fdd, dtg, dwant, dexe, drs, np.array(ot), np.array(ol), np.array(on_), np.array(oo), np.array(oe), np.array(oq))


def load_funding(path=None, collected=None):
    """Daily funding sums by UTC date. path: CSV date,rate. collected: the PC collector's funding_binance.csv (t ms, rate per 8h)."""
    parts = []
    for p, kind in ((path, 'daily'), (collected, 'raw')):
        if not p or not os.path.exists(p): continue
        try:
            d = pd.read_csv(p)
            if kind == 'daily': s = pd.Series(d.rate.values, index=pd.to_datetime(d.date, utc=True))
            else: s = pd.Series(d.rate.values, index=pd.to_datetime(d.t, unit='ms', utc=True)).resample('1D').sum()
            parts.append(s.astype(float))
        except Exception:
            pass
    if not parts: return pd.Series(dtype=float)
    s = pd.concat(parts); return s[~s.index.duplicated(keep='last')].sort_index()


def simulate(I, start='2012-01-01', capital=1000., F=None, trips=None, rf=None, monthly=0., P=None, funding=None, **kw):
    p = {**CONFIG, **kw}; fee = EXCHANGES[p.get('exchange', 'binance')]; P = P if P is not None else Z.Prep(I, F); T = replay(P, p['exchange']) if trips is None else trips; n = P.n; b = P.b; idx = I['idx']; Q = Z.quarters(idx)
    bL = np.full(n, np.nan); ok = np.zeros(n, bool); Nb = np.full(n, 2); log_ = []; vneed = np.full(n, np.nan); kdx = np.full(n, np.nan)
    for a, z in zip(Q[:-1], Q[1:]):
        m = (b.index >= a) & (b.index < z)
        if not m.any(): continue
        g, sc, _ = Z.choose(T, a, Z.CONFIG['min_trips']); log_.append(dict(quarter=str(a.date()), setting=None if g is None else dict(touch_pct=g[0], hold_days=g[1], vol_ratio=g[2]), score=round(sc, 3)))
        if g is None: continue
        kd, N, v = g; bL[m] = (P._on(P.F[f'kd_{kd}']) * P.Rh)[m]; ok[m] = (P.volx >= v)[m]; Nb[m] = N; vneed[m] = v; kdx[m] = kd
    E5, s = P.E5(start); okb = (E5 >= 0.) & (E5 <= 1.01) & ok; r_ = load_rf() if rf is None else rf; y_ = ((r_.reindex(idx, method='ffill').ffill().fillna(0.) - p['haircut']).clip(lower=0.) / 365.).shift(1).fillna(0.).values
    nd_ = np.where(I['newday'])[0]; yld = np.zeros(n); yld[nd_] = y_[I['day'][nd_]]; fs = pd.Series(dtype=float) if funding is None else funding
    fv = fs.reindex(idx - pd.Timedelta(days=1)).fillna(0.).values if len(fs) else np.zeros(len(idx)); fund = np.zeros(n); fund[nd_] = fv[I['day'][nd_]]
    SH = (E5 <= p['short_below']) & np.isfinite(E5); ts = pd.Timestamp(start, tz='UTC'); dep = np.zeros(n); flows = [(ts, float(capital))]
    if monthly > 0:
        for d in pd.date_range(ts, idx[-1] + pd.Timedelta(days=32), freq='MS'):
            if d <= ts: continue
            t_ = int(np.searchsorted(b.index, d + pd.Timedelta(minutes=5)))
            if t_ < n: dep[t_] += monthly; flows.append((d, float(monthly)))
    R = engine(P.H, P.L, P.C, P.Vo, I['Vd'], E5, I['newday'], I['day'], s, n, len(idx), float(capital), fee['fm'], fee['ft'], fee['slip'], p['eps'], p['capd'], p['caps'], P.ws, bL, okb, float(p['share']), Nb, s, dep, yld, SH, float(p['short']), fund, float(p['perp_cost']))
    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash, btc, st, lv_, n_, q_, ent, t0, left, earned, added, sq, sent, cs, bt, shv, intd, fdd, dtg, dwant, dexe, drs, ot, ol, on_, oo, oe, oq) = R
    q = pd.Series(eq, index=idx).dropna(); x = pd.Series(xp, index=idx)
    L = pd.DataFrame({'time': b.index[lt.astype(int)] if len(lt) else pd.DatetimeIndex([], tz='UTC'), 'track': np.select([lk == 0, lk == 1], ['CORE', 'BID'], 'SHORT'), 'side': np.where(ls > 0, 'BUY', 'SELL'), 'price': lp, 'btc': lq, 'maker': lm}); L['usd'] = L.price * L.btc
    L = L.sort_values(['time', 'track', 'side', 'price', 'btc'], kind='mergesort').reset_index(drop=True); Ec = P.Ec.copy(); Ec[Ec.index < ts] = np.nan
    O = pd.DataFrame({'placed': b.index[ot.astype(int)] if len(ot) else pd.DatetimeIndex([], tz='UTC'), 'level': ol, 'usd': on_, 'outcome': oo, 'end': [b.index[int(x_)] if x_ >= 0 else pd.NaT for x_ in oe], 'qty': oq, 'ref': P.C[ot.astype(int)] if len(ot) else []})
    D = pd.DataFrame({'value': eq, 'exposure': xp, 'cash': cs, 'btc': bt, 'short_btc': shv, 'interest': intd, 'funding': fdd, 'target': dtg, 'wanted': dwant, 'done': dexe, 'reason': drs}, index=idx).dropna(subset=['value'])
    lastv = float(P.volx[P.t_[-1]]); cur = log_[-1]['setting'] if log_ else None; rec = None
    if cur is not None:
        y = T[(cur['touch_pct'], cur['hold_days'], cur['vol_ratio'])]; a = Q[Q <= b.index[-1]][-1]; y = y[y.t < a]; rec = dict(n=int(len(y)), win_pct=round(float((y.ret > 0).mean()) * 100, 1), mean_net_pct=round(float(y.ret.mean()) * 100, 2), last20_mean_pct=round(float(y.ret.tail(20).mean()) * 100, 2))
    order = dict(state=int(st), level=float(lv_) if st == 1 else None, notional=float(n_) if st == 1 else None, qty=float(q_) if st == 2 else 0., entry=float(ent) if st == 2 else None, placed_or_filled=str(b.index[int(t0)]) if st else None, windows_left=int(left) if st == 2 else None, vol_ratio=None if lastv != lastv else round(lastv, 2), vol_needed=None if cur is None else cur['vol_ratio'], setting=cur, setting_record=rec)
    plan = pd.DataFrame({'t': P.t_, 'level_dist': bL[P.t_], 'vol_ratio': P.volx[P.t_], 'vol_needed': vneed[P.t_], 'touch_pct': kdx[P.t_], 'active': okb[P.t_], 'range': np.expm1(P.Rh[P.t_])}, index=b.index[P.t_])
    return dict(eq=q, x=x, L=L, RT=pd.DataFrame({'ret': rr, 't': rt.astype(int) if len(rt) else []}), cash=float(cash), btc=float(btc), bid_btc=float(q_) if st == 2 else 0., short_btc=float(sq), short_entry=float(sent) if sq > 0 else None,
                E=Ec, close=float(b.close.iloc[-1]), order=order, F=P.F, choices=log_, trips=T, interest=float(earned), deposited=float(capital + added), flows=flows, orders=O, days=D, plan=plan, funding_total=float(fdd.sum()))


def value_now(r, px):
    return r['cash'] + (r['btc'] + r['bid_btc']) * px + r['short_btc'] * ((r['short_entry'] or px) - px)


def main():
    ap = argparse.ArgumentParser()
    for k, d in [('--hist', None), ('--latest', None), ('--coinmetrics', None), ('--out', '.'), ('--cut', None), ('--start', '2012-01-01'), ('--tag', ''), ('--exchange', 'binance'), ('--funding', None)]: ap.add_argument(k, default=d)
    ap.add_argument('--capital', type=float, default=1000.)
    a = ap.parse_args(); I = V.build(a.hist, a.latest, a.coinmetrics, a.cut, tfs=())
    fu = load_funding(a.funding)
    if a.cut and len(fu): fu = fu[fu.index < pd.Timestamp(a.cut, tz='UTC').floor('D')]
    r = simulate(I, start=a.start, capital=a.capital, exchange=a.exchange, funding=fu)
    r['L'].to_csv(f'{a.out}/ledger{a.tag}.csv', index=False); r['orders'].to_csv(f'{a.out}/orders{a.tag}.csv', index=False); pd.DataFrame({'bot': r['eq'], 'btc_share': r['x'].reindex(r['eq'].index)}).to_csv(f'{a.out}/equity{a.tag}.csv')
    if len(r['eq']) == 0:
        S = {'status': 'no_data', 'note': 'no price data after the start date yet', 'start': a.start}; json.dump(S, open(f'{a.out}/summary{a.tag}.json', 'w'), indent=1); print(json.dumps(S)); return
    last = r['close']; S = {'first': str(r['eq'].index[0].date()), 'bot': stats(r['eq']) if len(r['eq']) > 1 else {'final': float(r['eq'].iloc[-1])}, 'actions': len(r['L']), 'value_now': round(value_now(r, last), 2), 'cash': round(r['cash'], 2), 'btc': round(r['btc'] + r['bid_btc'], 6), 'short_btc': round(r['short_btc'], 6), 'core_target': None if r['E'].dropna().empty else float(r['E'].dropna().iloc[-1]), 'last_price': last, 'sleeve_trades': len(r['RT']), 'orders': len(r['orders']), 'order': r['order'], 'choices': r['choices'][-4:], 'interest': round(r['interest'], 4), 'funding': round(r['funding_total'], 4)}
    json.dump(S, open(f'{a.out}/summary{a.tag}.json', 'w'), indent=1, default=str); print(json.dumps(S, default=str))


if __name__ == '__main__': main()
