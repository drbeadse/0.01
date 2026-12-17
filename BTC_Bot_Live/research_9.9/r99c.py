# R37 grid inside the core (second run: the first run bought at levels the price had not reached and sold at the buy level; see r99c_first_run_bug.*) and R58 red team of V7 core (double cost, one day late), on the minute path (PREREG_b part n).
import json, math, numpy as np, pandas as pd, d99 as D
from numba import njit
m = D.minutes('2017-12-01'); O, H, L, C = (m[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close')); T = m.index
V7 = D.v7days(); tg = V7.x
day0 = T.floor('D'); first = np.r_[True, day0[1:] != day0[:-1]]; dayend = np.r_[first[1:], True]; fi = np.flatnonzero(first)
def tday_of(shift_days=0):
    t = np.full(len(T), np.nan); s = tg.shift(shift_days) if shift_days else tg; t[fi] = s.reindex(day0[fi]).values; return t
@njit
def run(O, H, L, C, tday, dayend, i0, i1, s, w, fee, slip, eps):
    u = 1000.; q = 0.; prev = -1.; tx = 0.; A = 1.; ls = math.log(1 + s) if s > 0 else 1.; jc = 0; nd = 0
    for i in range(i0, i1):
        if dayend[i]: nd += 1
    vals = np.empty(nd); k = 0; ng = 0; pts = np.empty(5); pc = C[i0 - 1]; sj = np.zeros(400, np.int64); sq = np.zeros(400); ns = 0
    for i in range(i0, i1):
        x = tday[i]
        if x == x and abs(x - prev) > 1e-9:
            p0 = O[i]; E = u + q * p0; dq = x * E / p0 - q; pf = p0 * (1 + slip) if dq > 0 else p0 * (1 - slip)
            if dq > 0: dq = min(dq, u / (pf * (1 + fee)))
            u -= dq * pf + abs(dq * pf) * fee; q += dq; prev = x; tx = x; A = p0; jc = 0; ns = 0
        if s > 0:
            pts[0] = pc; pts[1] = O[i]
            if C[i] >= O[i]: pts[2] = L[i]; pts[3] = H[i]
            else: pts[2] = H[i]; pts[3] = L[i]
            pts[4] = C[i]
            for g in range(1, 5):
                a = pts[g - 1]; b = pts[g]
                if b < a:                                    # falling through level jc (the floor of the band the price was in): buy one lot there
                    while b <= A * math.exp(jc * ls) * (1 - eps):
                        lv = A * math.exp(jc * ls); px = min(a, lv); E = u + q * px
                        if E > 0 and q * px / E < tx + w and u > 1 and ns < 400:
                            amt = min(.05 * E, u); dq = amt / (px * (1 + fee)); u -= dq * px * (1 + fee); q += dq; sj[ns] = jc; sq[ns] = dq; ns += 1; ng += 1
                        jc -= 1
                elif b > a:                                  # rising through level jc + 1: sell the lots bought below it (one level of profit each)
                    while b >= A * math.exp((jc + 1) * ls) * (1 + eps):
                        jc += 1; lv = A * math.exp(jc * ls); px = max(a, lv)
                        while ns > 0 and sj[ns - 1] < jc:
                            E = u + q * px
                            if not (E > 0 and q * px / E > tx - w): break
                            dq = min(sq[ns - 1], q); u += dq * px * (1 - fee); q -= dq; ns -= 1; ng += 1
        pc = C[i]
        if dayend[i]: vals[k] = u + q * C[i]; k += 1
    return vals, ng
FEE, SLIP, EPS = .0025, .0005, .0005; days = day0[dayend]; out = {}
T0, T1 = tday_of(0), tday_of(1); res = {}; red = {}
for per, a, b in D.PER:
    i0, i1 = int(np.searchsorted(T, pd.Timestamp(a, tz='UTC'))), int(np.searchsorted(T, pd.Timestamp(b, tz='UTC')))
    di = pd.DatetimeIndex(days[(days >= pd.Timestamp(a, tz='UTC')) & (days < pd.Timestamp(b, tz='UTC'))]); yrs = (di[-1] - di[0]).days / 365.25
    vb, _ = run(O, H, L, C, T0, dayend, i0, i1, 0., 0., FEE, SLIP, EPS); vb = pd.Series(vb, index=di)
    row = {'v7_core': dict(final=round(float(vb.iloc[-1]), 1), dd=D.dd(vb.values))}
    for s in (.03, .05, .08):
        for w in (.25, .125):
            v, ng = run(O, H, L, C, T0, dayend, i0, i1, s, w, FEE, SLIP, EPS); v = pd.Series(v, index=di)
            row[f's{int(s * 100)} w{w * 100:g}'] = dict(final=round(float(v.iloc[-1]), 1), dd=D.dd(v.values), years_better=D.years_better(v, vb), grid_trades_per_year=round(ng / yrs, 1))
    res[per] = row
    v2, _ = run(O, H, L, C, T0, dayend, i0, i1, 0., 0., .005, .001, EPS); v3, _ = run(O, H, L, C, T1, dayend, i0, i1, 0., 0., FEE, SLIP, EPS); v4, _ = run(O, H, L, C, T1, dayend, i0, i1, 0., 0., .005, .001, EPS)
    hold = 1000 * C[i1 - 1] / O[i0]
    red[per] = dict(v7_core=round(float(vb.iloc[-1]), 1), double_cost=round(float(v2[-1]), 1), one_day_late=round(float(v3[-1]), 1), both=round(float(v4[-1]), 1), hold=round(float(hold), 1))
    print(per, json.dumps(row), json.dumps(red[per]), flush=True)
keys = [k for k in res['2022+'] if k != 'v7_core']
nb = {k: [k2 for k2 in keys if k2 != k and (k2.split()[0] == k.split()[0] or k2.split()[1] == k.split()[1])] for k in keys}
lvl, pas = D.judge(res, 'v7_core', nb, keys); res['R37_level'] = lvl; res['R37_passed'] = pas; out['R37'] = res
for p in red: red[p]['robust_each'] = {k: bool(red[p][k] > red[p]['hold']) for k in ('double_cost', 'one_day_late', 'both')}
red['robust'] = all(all(red[p]['robust_each'].values()) for p, _, _ in D.PER); out['R58_v7'] = red
print('R37', lvl, pas, 'R58', red['robust']); json.dump(out, open('r99c.json', 'w'), indent=1)
