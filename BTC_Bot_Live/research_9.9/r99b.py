# R54 stress, R55 which family wins, R57 harvest steps by state, R58 red team (harvest, half short), R59 sensitivity (PREREG_b part n).
import json, time, numpy as np, pandas as pd, d99 as D
t0 = time.time()
src = open('/home/claude/research/v26/r9t.py').read(); src = src[:src.index("R = V.pct_change()")].replace('@njit(cache=True)', '@njit')
g = {'__name__': 'r99b'}; exec(src, g); V = g['V'].copy(); V.to_pickle('families9.pkl'); print('families', list(V.columns), round(time.time() - t0), flush=True)
HV, LP, h, idx, H, L, C, i0, i1, vold, D7, daily = (g[k] for k in ('HV', 'LP', 'h', 'idx', 'H', 'L', 'C', 'i0', 'i1', 'vold', 'D7', 'daily'))
def ladder(vol, kfun=None, m=2., fee=.003):
    Ld = HV.Ladder(cash=1000., fee=fee); vals, days = [], []
    for i in range(i0, i1):
        if vol[i] == vol[i]: Ld.step_bar(str(idx[i]), H[i], L[i], C[i], 1., float(vol[i]), True, kfun(i) if kfun else 1., m, 1.)
        if idx[i].hour == 23: vals.append(Ld.value(C[i])); days.append(idx[i])
    return daily(vals, days)
out = {}
# volatility third from the last 365 days (known before each hour)
vs = pd.Series(vold, index=idx); q1 = vs.rolling(365 * 24, min_periods=2000).quantile(1 / 3).shift(1).values; q2 = vs.rolling(365 * 24, min_periods=2000).quantile(2 / 3).shift(1).values
third = np.where(np.isnan(q1), 1, np.where(vold < q1, 0, np.where(vold < q2, 1, 2)))
EXTRA = {}
EXTRA['harvest_U'] = ladder(vold, lambda i: (.75, 1., 1.5)[third[i]]); EXTRA['harvest_D'] = ladder(vold, lambda i: (1.5, 1., .75)[third[i]]); print('R57 ladders', round(time.time() - t0), flush=True)
EXTRA['harvest_x2cost'] = ladder(vold, fee=.006)
for k_ in (.75, 1.25): EXTRA[f'harvest_k{k_:g}'] = ladder(vold, lambda i, k_=k_: k_)
for m_ in (1.5, 2.5): EXTRA[f'harvest_m{m_:g}'] = ladder(vold, m=m_)
A0 = '2016-01-01'
EXTRA['half_short_x2cost'] = LP.margin_short_value(D7, pd.Timestamp(A0), fee_spot=.006, mopen=.003, mclose=.003, roll=.0024, size=.5)
for s_ in (.4, .6): EXTRA[f'half_short_{int(s_ * 100)}'] = LP.margin_short_value(D7, pd.Timestamp(A0), size=s_)
for k, s in EXTRA.items():
    s.index = pd.DatetimeIndex(s.index); s.index = s.index.tz_localize('UTC') if s.index.tz is None else s.index; EXTRA[k] = s.groupby(s.index.floor('D')).last()
W = pd.concat([V, pd.DataFrame(EXTRA)], axis=1); W.to_pickle('families9x.pkl'); print('extra done', round(time.time() - t0), flush=True)
def seg(s, a, b): s = s[(s.index >= a) & (s.index < b)].dropna(); return s / s.iloc[0] * 1000
def stat(s): return dict(final=round(float(s.iloc[-1]), 1), dd=D.dd(s.values))
# ---- R57
res = {}
for per, a, b in D.PER:
    base = seg(W.harvest, a, b); row = {'harvest': stat(base)}
    for k in ('harvest_U', 'harvest_D'): s = seg(W[k], a, b); row[k] = dict(stat(s), years_better=D.years_better(s, base))
    res[per] = row
A_, B_ = res['2018-2021'], res['2022+']
res['R57_passed'] = {k: bool(A_[k]['final'] > A_['harvest']['final'] and B_[k]['final'] > B_['harvest']['final'] and B_[k]['years_better'] >= 3 and A_[k]['dd'] >= A_['harvest']['dd'] - 2 and B_[k]['dd'] >= B_['harvest']['dd'] - 2) for k in ('harvest_U', 'harvest_D')}
out['R57'] = res; print('R57', json.dumps(res), flush=True)
# ---- R58 (harvest and half short; V7 core is in r99c) and R59
hold = W.hold; basket = (500 + 500 * W.hold / 1000)
def vs_bench(k, bench):
    r = {}
    for per, a, b in D.PER:
        s = seg(W[k], a, b); bb = seg(bench, a, b); r[per] = dict(stat(s), bench=round(float(bb.iloc[-1]), 1), above=bool(s.iloc[-1] > bb.iloc[-1]))
    r['robust'] = all(r[p]['above'] for p, _, _ in D.PER); return r
out['R58_part'] = dict(harvest_x2cost=dict(judged_against='basket line', **vs_bench('harvest_x2cost', basket)), harvest=dict(judged_against='basket line', **vs_bench('harvest', basket)),
                       half_short_x2cost=dict(judged_against='holding', **vs_bench('half_short_x2cost', hold)), half_short=dict(judged_against='holding', **vs_bench('v7_half_short', hold)))
sens = {}
for grp, base, ks in (('harvest step multiplier', 'harvest', ('harvest_k0.75', 'harvest_k1.25')), ('harvest target multiplier', 'harvest', ('harvest_m1.5', 'harvest_m2.5')), ('half short size', 'v7_half_short', ('half_short_40', 'half_short_60'))):
    r = {}
    for per, a, b in D.PER:
        bs = seg(W[base], a, b).iloc[-1]; r[per] = {k: dict(final=round(float(seg(W[k], a, b).iloc[-1]), 1), change_pct=round(float(seg(W[k], a, b).iloc[-1] / bs - 1) * 100, 1)) for k in ks}; r[per]['base'] = round(float(bs), 1)
    r['fragile'] = any(abs(v['change_pct']) > 20 for p, _, _ in D.PER for k, v in r[p].items() if k != 'base'); sens[grp] = r
out['R59'] = sens; print('R58/R59', json.dumps(out['R58_part'])[:600], json.dumps(sens)[:600], flush=True)
# ---- R54 stress
c = D.v7days().c.astype(float)
def wmom(p, band=.05918):
    w = p.resample('W-SUN').last(); r = w.pct_change(); st = 0.; pos = []
    for v_ in r.values:
        if v_ == v_: st = 1. if v_ > band else 0. if v_ < -band else st
        pos.append(st)
    ps = pd.Series(pos, index=w.index).shift(1).reindex(p.index, method='ffill').fillna(0); rr = p.pct_change().fillna(0); return 1000 * (1 + ps * rr - ps.diff().abs().fillna(0) * .003).cumprod()
SL = {'v7_core': W.v7_core, 'v7_half_short': W.v7_half_short, 'harvest': W.harvest, 'weekly_momentum': wmom(c[c.index >= '2015-06-01']).reindex(W.index), 'basket': basket, 'hold': W.hold}
WIN = [('2020-03-01', '2020-05-01', 'מרץ 2020'), ('2021-05-01', '2021-08-01', 'מאי-יולי 2021'), ('2022-05-01', '2022-08-01', 'לונה ו-3AC'), ('2022-11-01', '2023-01-01', 'FTX'), ('2024-08-01', '2024-09-01', 'אוגוסט 2024')]
st = {}
for nm, s in SL.items():
    s = s.dropna(); r = {}
    for a, b, he in WIN:
        x = s[(s.index >= a) & (s.index < b)]; pre = s[s.index < a]
        if len(x) < 5: continue
        peak = max(float(pre.iloc[-1]) if len(pre) else float(x.iloc[0]), float(x.cummax().iloc[0])); xx = x / x.iloc[0]
        after = s[s.index >= a]; rec = after[after >= peak]; days_rec = int((rec.index[0] - pd.Timestamp(a, tz='UTC')).days) if len(rec) else None
        r[he] = dict(dd=D.dd(np.r_[float(pre.iloc[-1]) if len(pre) else float(x.iloc[0]), x.values]), worst_day_pct=round(float(x.pct_change().min() * 100), 1), change_pct=round(float(xx.iloc[-1] - 1) * 100, 1), days_to_old_peak=days_rec)
    r['worst_dd'] = min(v['dd'] for v in r.values() if isinstance(v, dict)); r['warning'] = r['worst_dd'] < -50; st[nm] = r
# outage: V7 changes delayed 3 days at each year's worst 3-day fall
V7 = D.v7days(); o = V7.o.astype(float); x = V7.x; out_ = {}
for y in range(2018, 2026):
    cy = c[c.index.year == y]; f3 = (cy.shift(-3) / cy - 1); t = f3.idxmin(); xd = x.copy(); win = (x.index >= t) & (x.index < t + pd.Timedelta(days=3))
    prev = x[x.index < t].iloc[-1]; xd[win] = prev
    ix = x.index[(x.index >= f'{y}-01-01') & (x.index < f'{y + 1}-01-01')]; b0 = D.daily_engine(x.reindex(ix), o.reindex(ix)); b1 = D.daily_engine(xd.reindex(ix), o.reindex(ix))
    out_[y] = dict(fall_start=str(t.date()), fall_pct=round(float(f3.min() * 100), 1), v7_changed_in_window=bool(np.abs(np.diff(x[win].values, prepend=prev)).sum() > 0), year_end_normal=round(float(b0[-1]), 1), year_end_outage=round(float(b1[-1]), 1), cost_pct=round(float(b1[-1] / b0[-1] - 1) * 100, 2))
out['R54'] = dict(windows=st, outage=out_); print('R54', json.dumps(st)[:700], json.dumps(out_)[:400], flush=True)
# ---- R55 which family wins next month
fam = ['v7_core', 'band10', 'v7_half_short', 'harvest', 'harvest_timed', 'zz3', 'zz10', 'hold', 'cash']; M = W[fam].resample('ME').last(); MR = M.pct_change()
dc = c.copy(); trend = (dc > dc.rolling(100).mean()); vol = np.log(dc).diff().rolling(30).std(); vq1 = vol.rolling(365).quantile(1 / 3); vq2 = vol.rolling(365).quantile(2 / 3)
ctx = {}
for t in M.index:
    t0_ = t - pd.offsets.MonthEnd(1); s = dc.index[dc.index <= t0_]
    if not len(s): continue
    d_ = s[-1]; vt = 0 if vol[d_] < vq1[d_] else 1 if vol[d_] < vq2[d_] else 2; ctx[t] = (vt, bool(trend[d_]))
res = {}
for per, a, b in D.PER:
    months = [t for t in M.index if pd.Timestamp(a, tz='UTC') <= t < pd.Timestamp(b, tz='UTC') and t in ctx]
    val = 1000.; cur = 'v7_core'; base = 1000.; vals = []; bases = []; picks = []
    for t in months:
        hist = [u for u in MR.index if u < t and u in ctx and ctx[u] == ctx[t] and MR.loc[u].notna().all()]
        new = MR.loc[hist, fam].mean().idxmax() if len(hist) >= 12 else 'v7_core'
        if new != cur: val *= 1 - .003; cur = new
        val *= 1 + MR.loc[t, cur]; base *= 1 + MR.loc[t, 'v7_core']; vals.append(val); bases.append(base); picks.append(cur)
    sv = pd.Series(vals, index=months); sb = pd.Series(bases, index=months)
    res[per] = dict(v7_core=dict(final=round(base, 1)), rule=dict(final=round(val, 1), years_better=D.years_better(sv, sb) if per == '2022+' else None, picks={k: picks.count(k) for k in set(picks)}))
res['R55_passed'] = bool(res['2018-2021']['rule']['final'] > res['2018-2021']['v7_core']['final'] and res['2022+']['rule']['final'] > res['2022+']['v7_core']['final'] and res['2022+']['rule']['years_better'] >= 3)
out['R55'] = res; print('R55', json.dumps(res), flush=True)
json.dump(out, open('r99b.json', 'w'), indent=1); print('total', round(time.time() - t0))
