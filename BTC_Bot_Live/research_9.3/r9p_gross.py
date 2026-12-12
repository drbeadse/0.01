# R38: every time frame, bound to its candles and free of them, several methods. Pre-registered in PREREG_b part i.
import json, math, time, numpy as np, pandas as pd
from numba import njit
t0 = time.time()
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2016-12-01'][['open', 'high', 'low', 'close']]
O, H, L, C = (m[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); TS = m.index; NM = len(m)
TF = [('1m', 1), ('5m', 5), ('15m', 15), ('1h', 60), ('4h', 240), ('1d', 1440), ('1w', 10080), ('1mo', 43200), ('1y', 525600)]
NAMES = {'1m': 'דקה', '5m': '5 דקות', '15m': '15 דקות', '1h': 'שעה', '4h': '4 שעות', '1d': 'יום', '1w': 'שבוע', '1mo': 'חודש', '1y': 'שנה'}
BAND, FEE, SLIP, EPS, BORROW = .006, 0., 0., .0005, .0003 / 1440
emin = (TS.as_unit('s').asi8 // 60).astype(np.int64); eday = emin // 1440
yr = TS.year.values.astype(np.int64); mo = TS.month.values.astype(np.int64)
@njit(cache=True)
def roll_ext(x, N, mx):                       # max (mx=1) or min of x[i-N..i-1], NaN until a full window exists
    n = len(x); out = np.full(n, np.nan); dq = np.empty(n, np.int64); h = 0; t = 0
    for i in range(1, n):
        j = i - 1
        while t > h and ((x[dq[t - 1]] <= x[j]) if mx else (x[dq[t - 1]] >= x[j])): t -= 1
        dq[t] = j; t += 1
        while dq[h] < i - N: h += 1
        if i >= N: out[i] = x[dq[h]]
    return out
def candle_ids(name, N):
    if name == '1w': return (eday + 3) // 7
    if name == '1mo': return yr * 12 + mo
    if name == '1y': return yr
    return emin // N
def bound_arrays(name, N):
    cid = candle_ids(name, N); st = np.r_[0, np.flatnonzero(cid[1:] != cid[:-1]) + 1]; en = np.r_[st[1:] - 1, NM - 1]
    Hc = np.maximum.reduceat(H, st); Lc = np.minimum.reduceat(L, st); Oc = O[st]; Cc = C[en]
    j = np.searchsorted(st, np.arange(NM), side='right') - 1                     # candle of each minute
    bh = np.full(NM, np.nan); bl = np.full(NM, np.nan); ok = j >= 1
    bh[ok] = Hc[j[ok] - 1]; bl[ok] = Lc[j[ok] - 1]
    sig = np.full(NM, np.nan); s1 = st[1:]; sig[s1] = Cc[:-1] / Oc[:-1] - 1                # acted on only at the first minute of a new candle
    return bh, bl, sig
def free_arrays(N):
    fh = roll_ext(H, N, 1); fl = roll_ext(L, N, 0); sig = np.full(NM, np.nan); sig[N + 1:] = C[N:-1] / C[:-N - 1] - 1
    return fh, fl, sig
@njit(cache=True)
def states(sig, band):
    n = len(sig); s = np.zeros(n); cur = 0.
    for i in range(n):
        x = sig[i]
        if x == x:
            if x > band: cur = 1.
            elif x < -band: cur = 0.
        s[i] = cur
    return s
@njit(cache=True)
def sim(O, H, L, C, i0, i1, meth, lvh, lvl, sig, sth, tgt, band, fee, slip, eps, borrow, dayend):
    u = 1000.; q = 0.; w = 0.; ntr = 0; fees = 0.; ruin = False
    nd = 0
    for i in range(i0, i1):
        if dayend[i]: nd += 1
    vals = np.empty(nd); k = 0; prev = C[i0 - 1]; seg = np.empty(5)
    for i in range(i0, i1):
        if ruin:
            if dayend[i]: vals[k] = 0.; k += 1
            continue
        if q < 0: u -= -q * C[i] * borrow
        seg[0] = prev; seg[1] = O[i]
        if C[i] >= O[i]: seg[2] = L[i]; seg[3] = H[i]
        else: seg[2] = H[i]; seg[3] = L[i]
        seg[4] = C[i]; xh = lvh[i]; xl = lvl[i]
        for g in range(1, 5):
            a = seg[g - 1]; b = seg[g]; tw = -9.; px = 0.
            if meth >= 2 and meth <= 6 and xh == xh and xl == xl:
                hi = max(a, b); lo = min(a, b)
                if meth == 2:
                    if w == 0. and hi >= xh: tw = 1.; px = (a if a >= xh else xh) * (1 + slip)
                    elif w == 1. and lo <= xl: tw = 0.; px = (a if a <= xl else xl) * (1 - slip)
                elif meth == 3:
                    if w < 1. and hi >= xh: tw = 1.; px = (a if a >= xh else xh) * (1 + slip)
                    elif w > -.5 and lo <= xl: tw = -.5; px = (a if a <= xl else xl) * (1 - slip)
                elif meth == 4 or meth == 6:
                    if w == 0. and lo <= xl * (1 - eps) and (meth == 4 or sth[i] == 1.): tw = 1.; px = a * (1 + slip) if a <= xl * (1 - eps) else xl
                    elif w == 1. and hi >= xh * (1 + eps): tw = 0.; px = a * (1 - slip) if a >= xh * (1 + eps) else xh
                elif meth == 5:
                    if w < 1. and lo <= xl * (1 - eps): tw = 1.; px = a * (1 + slip) if a <= xl * (1 - eps) else xl
                    elif w > -.5 and hi >= xh * (1 + eps): tw = -.5; px = a * (1 - slip) if a >= xh * (1 + eps) else xh
            if tw > -9.:
                E = u + q * px; dq = tw * E / px - q; cost = abs(dq * px) * fee; u -= dq * px + cost; q += dq; fees += cost; ntr += 1; w = tw
            if g == 1:                                                                   # market decisions at the open, after the jump
                p = O[i]; tw = -9.
                if meth == 0 or meth == 1:
                    s = sig[i]
                    if s == s:
                        if s > band and w != 1.: tw = 1.
                        elif s < -band and w != (0. if meth == 0 else -.5): tw = 0. if meth == 0 else -.5
                elif meth == 6:
                    if w == 1. and sth[i] == 0.: tw = 0.
                elif meth == 7:
                    if abs(tgt[i] - w) >= 1. / 9 - 1e-9: tw = tgt[i]
                if tw > -9.:
                    px = p * (1 + slip) if tw > w else p * (1 - slip)
                    E = u + q * px; dq = tw * E / px - q; cost = abs(dq * px) * fee; u -= dq * px + cost; q += dq; fees += cost; ntr += 1; w = tw
        E = u + q * C[i]
        if E <= 0: ruin = True; u = 0.; q = 0.
        prev = C[i]
        if dayend[i]: vals[k] = max(u + q * C[i], 0.); k += 1
    return vals, ntr, fees, u, q
dayend = np.r_[eday[1:] != eday[:-1], True]
dayidx = pd.DatetimeIndex(TS[dayend].floor('D'))
print('data', round(time.time() - t0, 1), 's', flush=True)
A = {}
for nm, N in TF:
    bh, bl, bs = bound_arrays(nm, N); fh, fl, fs = free_arrays(N)
    A[nm] = dict(bound=(bh, bl, bs, states(bs, BAND)), free=(fh, fl, fs, states(fs, BAND)))
    print('arrays', nm, round(time.time() - t0, 1), 's', flush=True)
HI = {}
for k_, (nm, N) in enumerate(TF):
    up = [n2 for n2, N2 in TF if N2 >= 24 * N]; HI[nm] = up[0] if up else None
VOTE = {md: np.mean([A[nm][md][3] for nm, _ in TF], axis=0) for md in ('bound', 'free')}
V7 = {'2018-2021': 6601.6, '2022+': 3287.8}
PER = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09'))
METH = {'mom': 0, 'mom_ls': 1, 'brk': 2, 'brk_ls': 3, 'fade': 4, 'fade_ls': 5, 'align': 6, 'vote': 7}
def ddv(v): return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)
res = dict(prereg='PREREG_b part i; report only: no fee and no slippage, not a pass test', bench={}, cases={}); dummy = np.zeros(NM)
for per, a, b in PER:
    i0, i1 = int(np.searchsorted(TS, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(TS, pd.Timestamp(b, tz='UTC')))
    di = dayidx[(dayidx >= pd.Timestamp(a, tz='UTC')) & (dayidx < pd.Timestamp(b, tz='UTC'))]
    dc = pd.Series(C[dayend], index=dayidx).reindex(di); p0 = O[i0]; hold = 1000 * dc / p0; basket = 500 + 500 * dc / p0; yrs = (TS[i1 - 1] - TS[i0]).days / 365.25
    res['bench'][per] = dict(hold=round(float(hold.iloc[-1]), 1), hold_dd=ddv(hold.values), basket_line=round(float(basket.iloc[-1]), 1), v7_core=V7[per])
    for mname, code in METH.items():
        for md in ('bound', 'free'):
            for nm, N in TF:
                if mname == 'vote' and nm != '1m': continue
                if mname == 'align' and HI[nm] is None: continue
                lh, ll, sg, _ = A[nm][md]; sth = A[HI[nm]][md][3] if mname == 'align' else dummy; tg = VOTE[md] if mname == 'vote' else dummy
                v, ntr, fees, u, q = sim(O, H, L, C, i0, i1, code, lh, ll, sg, sth, tg, BAND, FEE, SLIP, EPS, BORROW, dayend)
                v = pd.Series(v, index=di); key = f'{mname}|{md}|{"all" if mname == "vote" else nm}'
                row = dict(final=round(float(v.iloc[-1]), 1), dd=ddv(np.maximum(v.values, 1e-9)), trades_per_year=round(ntr / yrs, 1),
                           fees_pct_per_year=round(float(fees / yrs / v.mean() * 100), 2) if v.mean() > 0 else None,
                           above_line_pct_days=round(float((v > basket).mean() * 100), 1), btc_end=round(float(q), 5), usd_end=round(float(u), 1),
                           btc_vs_basket=round(float(q / (500 / p0)), 3), usd_vs_basket=round(float(u / 500), 3))
                if per == '2022+':
                    row['years_above_line'] = int(sum(1 for y in range(2022, 2027) if (v.index.year == y).sum() > 5 and v[v.index.year == y].iloc[-1] / v[v.index.year == y].iloc[0] > basket[basket.index.year == y].iloc[-1] / basket[basket.index.year == y].iloc[0]))
                res['cases'].setdefault(key, {})[per] = row
    print('done', per, round(time.time() - t0, 1), 's', flush=True)
B1, B2 = res['bench']['2018-2021'], res['bench']['2022+']
def lvl1(c): x, y = c['2018-2021'], c['2022+']; return x['final'] > B1['hold'] and x['final'] > B1['basket_line'] and y['final'] > B2['hold'] and y['final'] > B2['basket_line'] and y['years_above_line'] >= 3 and y['dd'] >= B2['hold_dd']
def lvl2(c): return lvl1(c) and c['2018-2021']['final'] > B1['v7_core'] and c['2022+']['final'] > B2['v7_core']
order = [nm for nm, _ in TF]
for key, c in res['cases'].items():
    mname, md, nm = key.split('|'); c['level1'] = bool(lvl1(c)); c['level2'] = bool(lvl2(c))
for key, c in res['cases'].items():
    mname, md, nm = key.split('|')
    if nm == 'all': c['guard'] = 'no neighbour (vote uses all time frames)'; c['counts'] = c['level1']; continue
    k_ = order.index(nm); nb = [order[j] for j in (k_ - 1, k_ + 1) if 0 <= j < len(order)]
    c['neighbour_level1'] = [n2 for n2 in nb if res['cases'].get(f'{mname}|{md}|{n2}', {}).get('level1')]
    c['counts'] = bool(c['level1'] and c['neighbour_level1'])
res['summary'] = dict(cases=len(res['cases']), level1=[k for k, c in res['cases'].items() if c['level1']], level2=[k for k, c in res['cases'].items() if c['level2']],
                      counted=[k for k, c in res['cases'].items() if c['counts']],
                      above_line_both=[k for k, c in res['cases'].items() if c['2018-2021']['final'] > B1['basket_line'] and c['2022+']['final'] > B2['basket_line']])
json.dump(res, open('/home/claude/research/v26/r9p_gross.json', 'w'), indent=1)
print('bench', res['bench']); print('summary', json.dumps(res['summary'], ensure_ascii=False)); print('total', round(time.time() - t0, 1), 's')
