# R63 (large harvest steps alone): PREREG_b part n, addendum 7. Split from r99h.py (R62) so that numba's module lookup does not re-run R62.
import json, time, numpy as np, pandas as pd, d99 as D
t0 = time.time(); out = {}
# ---- R63: the harvest ladder of R57 with a constant step multiplier
src = open('/home/claude/research/v26/r9t.py').read(); src = src[:src.index("R = V.pct_change()")].replace('@njit(cache=True)', '@njit')
import sys, types; mod = types.ModuleType('r9t_exec'); sys.modules['r9t_exec'] = mod; exec(src, mod.__dict__); g = mod.__dict__
HV, h5, idx5, H5, L5, C5, i0, i1, vold, daily = (g[k] for k in ('HV', 'h', 'idx', 'H', 'L', 'C', 'i0', 'i1', 'vold', 'daily'))
def ladder(k, fee=.003, m_=2.):
    Ld = HV.Ladder(cash=1000., fee=fee); vals, days, bt, us = [], [], [], []
    for i in range(i0, i1):
        if vold[i] == vold[i]: Ld.step_bar(str(idx5[i]), H5[i], L5[i], C5[i], 1., float(vold[i]), True, k, m_, 1.)
        if idx5[i].hour == 23: vals.append(Ld.value(C5[i])); days.append(idx5[i]); bt.append(sum(l['q'] for l in Ld.lots)); us.append(Ld.cash)
    return daily(vals, days), pd.Series(bt, index=pd.DatetimeIndex(days)), pd.Series(us, index=pd.DatetimeIndex(days))
R = {}; S = {}
for k in (1., 1.5, 2., 3.):
    v, bt, us = ladder(k); S[k] = (v, bt, us); print('R63 ladder', k, round(time.time() - t0), flush=True)
def seg(s, a, b): s = s[(s.index >= a) & (s.index < b)].dropna(); return s / s.iloc[0] * 1000
for p, a, b in D.PER:
    R[p] = {}
    for k, (v, bt, us) in S.items():
        s = seg(v, a, b); w = (v.index >= a) & (v.index < b); r_ = dict(final=round(float(s.iloc[-1]), 1), dd=D.dd(s.values))
        bw, uw, vw = bt[w], us[w], v[w]; r_['btc_end_per_1000'] = round(float(bw.iloc[-1] / vw.iloc[0] * 1000), 5); r_['usd_end_per_1000'] = round(float(uw.iloc[-1] / vw.iloc[0] * 1000), 1)
        if k != 1.: r_['years_better'] = D.years_better(seg(v, '2022-01-01', '2026-11-09'), seg(S[1.][0], '2022-01-01', '2026-11-09'))
        R[p][str(k)] = r_
A_, B_ = R['2018-2021'], R['2022+']; base = '1.0'
first2 = {k: bool(A_[k]['final'] > A_[base]['final'] and B_[k]['final'] > B_[base]['final']) for k in ('1.5', '2.0', '3.0')}
full = {k: bool(first2[k] and A_[k]['dd'] >= A_[base]['dd'] - 2 and B_[k]['dd'] >= B_[base]['dd'] - 2 and B_[k]['years_better'] >= 3) for k in first2}
nb = {'1.5': ['2.0'], '2.0': ['1.5', '3.0'], '3.0': ['2.0']}
R['R63_passed'] = {k: bool(full[k] and any(first2[n] for n in nb[k])) for k in full}; R['R63_first2'] = first2; R['R63_full'] = full
out['R63'] = R; json.dump(out, open('r99i.json', 'w'), indent=1); print('R63', json.dumps(R), round(time.time() - t0), flush=True)
