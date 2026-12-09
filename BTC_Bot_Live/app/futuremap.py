"""9.2: the map of the future. Thousands of possible price paths for the next 30 days, built only from what is known today, and the
account as it is now walked along each one: the range of the price and of the account's value after 1, 7 and 30 days, the chance that
each resting order is reached, and the chance of a loss or a gain of a given size.

How a path is made (written in research_9.2/PREREG_b.md before its calibration was measured, tests R24 and R24b): every past day's move is divided
by the volatility that was known before that day (a variance that follows yesterday's squared move: s2' = (1-a-b)V + a*r^2 + b*s2, with
a 0.06, b 0.92 and V the mean squared move of the three years before; fixed numbers, nothing fitted). A path is built from blocks of five
consecutive past days (the close, the high and the low of each day together), multiplied by a volatility that starts from today's and
follows the path's own moves. The direction is not forecast: the moves are centred on zero (R24b: without the drift of the past the
tails are balanced, 10.4% below and 11.7% above the 30-day band, against 14.8% and 9.8% with it), so the map is about ranges and chances.

The calibration measured from 2022 is in research_9.2/r9y.json and is shown on the page next to the map. Nothing here sends an order."""
import math
import numpy as np, pandas as pd
import harvest as HV

A, B, VYEARS, BLOCK, MIN_HIST = .06, .92, 1095, 5, 400
QS = (5, 10, 25, 50, 75, 90, 95)


def filt(d):
    """The causal volatility filter. d: daily bars (open, high, low, close). Returns the variance known before each day, the standardized
    moves (close, high, low against the previous close) and the variance for the day after the last one."""
    c = d.close.values.astype(float); r = np.diff(np.log(c)); n = len(r)
    V = pd.Series(r ** 2).rolling(VYEARS, min_periods=200).mean().shift(1).bfill().values
    s2 = np.empty(n); s2[0] = V[0] if np.isfinite(V[0]) else float(np.mean(r[:60] ** 2))
    for i in range(1, n): s2[i] = (1 - A - B) * V[i] + A * r[i - 1] ** 2 + B * s2[i - 1]
    sg = np.sqrt(s2); zc = r / sg; zh = np.log(d.high.values[1:] / c[:-1]) / sg; zl = np.log(d.low.values[1:] / c[:-1]) / sg
    nxt = (1 - A - B) * float(np.mean(r[-VYEARS:] ** 2)) + A * r[-1] ** 2 + B * s2[-1]
    return dict(s2=s2, zc=zc, zh=zh, zl=zl, next=float(nxt), V=float(np.mean(r[-VYEARS:] ** 2)), r=r)


def simulate(zc, zh, zl, s2_start, V, horizon=30, n=2000, seed=0, center=False):
    """n paths of `horizon` days. Returns the close, the high and the low of each day as ratios to the starting price (n x horizon).
    center (test R24b): the standardized moves are centred on zero, so the paths carry no drift."""
    if center: mu = float(np.mean(zc)); zc = zc - mu; zh = zh - mu; zl = zl - mu
    rng = np.random.default_rng(seed); nb = int(math.ceil(horizon / BLOCK)); m = len(zc) - BLOCK
    st = rng.integers(0, m + 1, size=(n, nb)); ix = (st[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(n, -1)[:, :horizon]
    ZC, ZH, ZL = zc[ix], zh[ix], zl[ix]; s2 = np.full(n, s2_start); lc = np.zeros(n); C = np.empty((n, horizon)); H = np.empty((n, horizon)); L = np.empty((n, horizon))
    for t in range(horizon):
        sg = np.sqrt(s2); r = ZC[:, t] * sg; H[:, t] = np.exp(lc + np.maximum(ZH[:, t] * sg, np.maximum(r, 0))); L[:, t] = np.exp(lc + np.minimum(ZL[:, t] * sg, np.minimum(r, 0)))
        lc = lc + r; C[:, t] = np.exp(lc); s2 = (1 - A - B) * V + A * r ** 2 + B * s2
    return C, H, L


def calibration(d, start='2022-01-01', horizons=(7, 30), n=400, center=False):
    """R24 (and R24b with center=True): from `start`, every day: the 10%-90% band of the return after each horizon, from data before that day only, against what
    happened. Returns for each horizon the share inside the band and below / above it."""
    f = filt(d); idx = d.index[1:]; c = d.close.values.astype(float); out = {}
    i0 = int(np.searchsorted(idx, pd.Timestamp(start, tz=idx.tz))); res = {h: [] for h in horizons}
    for i in range(i0, len(idx) - max(horizons)):
        if i < MIN_HIST: continue
        r = f['r'][:i]; V = float(np.mean(r[-VYEARS:] ** 2)); C, _, _ = simulate(f['zc'][:i], f['zh'][:i], f['zl'][:i], f['s2'][i], V, max(horizons), n, seed=i, center=center)
        for h in horizons:
            lo, hi = np.quantile(C[:, h - 1], [.1, .9]); real = c[i + h] / c[i]            # c[i] = the close before day idx[i]
            res[h].append((real < lo, real > hi))
    for h in horizons:
        a = np.array(res[h]); out[str(h)] = dict(n=int(len(a)), inside_pct=round(float((~a.any(1)).mean() * 100), 1), below_pct=round(float(a[:, 0].mean() * 100), 1), above_pct=round(float(a[:, 1].mean() * 100), 1))
    return out


def _q(x): return {f'q{q}': round(float(np.quantile(x, q / 100)), 2) for q in QS}


def build(d, px, usd, btc, hv=None, orders=None, horizon=30, n=2000, n_ladder=300, seed=None, min_usd=12.5):
    """The map for the page. d: completed daily bars; px: the price now; usd, btc: the account (everything, the ladder's lots included).
    hv: dict(state, vol, params, real) of the harvest ladder (walked along the paths only when it trades real money).
    orders: [dict(side, price, label)] resting orders whose chance of being reached is wanted."""
    if d is None or len(d) < MIN_HIST: return dict(ok=False, error='אין מספיק היסטוריה יומית')
    f = filt(d); seed = int(d.index[-1].value // 10 ** 9 % 2 ** 31) if seed is None else seed
    C, H, L = simulate(f['zc'], f['zh'], f['zl'], f['next'], f['V'], horizon, n, seed, center=True)
    days = (1, 7, 30) if horizon >= 30 else tuple(x for x in (1, 7) if x <= horizon); v0 = usd + btc * px
    price = {str(k): dict(_q(C[:, k - 1] * px), up_pct=round(float((C[:, k - 1] > 1).mean() * 100), 1)) for k in days}
    hold = {str(k): dict({q: round((v / v0 - 1) * 100, 2) for q, v in _q(usd + btc * px * C[:, k - 1]).items()}) for k in days} if v0 > 0 else {}
    cmin = np.minimum.accumulate(L, 1); cmax = np.maximum.accumulate(H, 1); reach = []
    for o in (orders or []):
        try: p = float(o['price'])
        except Exception: continue
        if p <= 0: continue
        hit = (cmin <= p / px) if o.get('side') == 'buy' else (cmax >= p / px)
        first = np.where(hit.any(1), hit.argmax(1) + 1, 0); med = float(np.median(first[first > 0])) if (first > 0).any() else None
        reach.append(dict(side=o.get('side'), label=o.get('label'), price=round(p, 1), dist_pct=round((p / px - 1) * 100, 2), usd=o.get('usd'),
                          **{f'p{k}': round(float(hit[:, k - 1].mean() * 100), 1) for k in days}, median_days=med))
    out = dict(ok=True, px=round(px, 1), start_value=round(v0, 2), paths=n, horizon=horizon, sigma_now_pct=round(math.sqrt(f['next']) * 100, 2), sigma_long_pct=round(math.sqrt(f['V']) * 100, 2),
               price=price, hold=hold, reach=reach, made=str(d.index[-1])[:10],
               fan=[[k + 1] + [round(float(x), 1) for x in np.quantile(C[:, k] * px, [.05, .25, .5, .75, .95])] for k in range(horizon)])
    if v0 > 0:
        loss = {str(k): {f'{x}': round(float(((usd + btc * px * C[:, k - 1]) / v0 - 1 <= -x / 100).mean() * 100), 1) for x in (5, 10, 20)} for k in days}
        gain = {str(k): {f'{x}': round(float(((usd + btc * px * C[:, k - 1]) / v0 - 1 >= x / 100).mean() * 100), 1) for x in (5, 10, 20)} for k in days}
        out.update(loss=loss, gain=gain)
    # the harvest ladder walked along a sample of the paths, day by day (a day's low before its high when the day closed up, else the high first)
    if hv and hv.get('state') and hv.get('real') and hv.get('vol') and v0 > 0:
        P = hv.get('params') or {}; k_, m_, w_ = float(P.get('k', 1.)), float(P.get('m', 2.)), float(P.get('widen', 1.)); nl = min(n_ladder, n); res = {str(k): [] for k in days}; closed = []; bought = []
        L0 = HV.Ladder(state=hv['state']); base_cash = L0.cash; base_btc = sum(l['q'] for l in L0.lots); c0 = len(L0.closed); o0 = len(L0.lots)
        for j in range(nl):
            Lj = HV.Ladder(state=hv['state'])
            for t in range(max(days)):
                Lj.step_bar(f'sim{t}', float(H[j, t] * px), float(L[j, t] * px), float(C[j, t] * px), 1., float(hv['vol']), True, k_, m_, w_)
                if str(t + 1) in res:
                    pj = float(C[j, t] * px); u = usd + (Lj.cash - base_cash); b = btc + (sum(l['q'] for l in Lj.lots) - base_btc); res[str(t + 1)].append((u + b * pj) / v0 - 1)
            closed.append(len(Lj.closed) - c0); bought.append(len(Lj.closed) - c0 + len(Lj.lots) - o0)
        out['with_harvest'] = {k: {q: round(v * 100, 2) for q, v in _q(np.array(x)).items()} for k, x in res.items()}
        out['harvest'] = dict(paths=nl, closed_mean=round(float(np.mean(closed)), 2), closed_q10=int(np.quantile(closed, .1)), closed_q90=int(np.quantile(closed, .9)),
                              buys_mean=round(float(np.mean(bought)), 2), same_paths_hold={k: {q: round(v * 100, 2) for q, v in _q((usd + btc * px * C[:nl, int(k) - 1]) / v0 - 1).items()} for k in res})
    out['notes'] = ['המפה לא מנבאת כיוון: המסלולים בנויים בלי הסחף של העבר, ולכן הסיכוי לסיים מעל המחיר של היום קרוב ל-50%. היא אומרת כמה רחב הטווח וכמה סביר כל מחיר, לפי התנודתיות של היום ולפי איך שהמחיר זז בעבר.',
                    'הליבה נשארת כמו היום לאורך כל מסלול. בפועל V7 משנה אותה פעם ביום, ולכן לטווח של 30 יום זו הערכה גסה יותר.',
                    'הכיול (כמה פעמים המציאות נפלה בתוך הטווח של 10% עד 90%) נמדד מ-2022 ומוצג ליד המפה.']
    return out
