# R51 ladder at calibrated levels, R52 signature library, R53 one model for every horizon (PREREG_b part n).
import sys, json, math, time, numpy as np, pandas as pd, d99 as D
sys.path.insert(0, '/home/claude/research/pkg/v94/BTC_Bot_Live/app'); import fwdplan as FP, steps as ST
t0 = time.time(); out = {}
V7 = D.v7days(); d = V7[['o', 'h', 'l', 'c']].rename(columns=dict(o='open', h='high', l='low', c='close')).astype(float); d = d[d.index >= '2013-01-01']
lo_k, hi_k = FP.rolling_k(d); sig = np.log(d.close).diff().rolling(30, min_periods=20).std().shift(1).values; P_ = list(FP.PROBS)
m = D.minutes('2017-12-01'); hh = m.resample('1h').agg(dict(open='first', high='max', low='min', close='last')).dropna(); print('data', round(time.time() - t0), flush=True)
W = pd.read_pickle('families9x.pkl')
def r51(eps_idx, t_idx, a, b, fee=.0025, slip=.0005, eps=.0005, maxd=10):
    ix = hh.index[(hh.index >= a) & (hh.index < b)]; O, H, L, C = (hh[c].reindex(ix).values for c in ('open', 'high', 'low', 'close'))
    dmap = {t: i for i, t in enumerate(d.index)}; cash = 1000.; lots = []; closed = []; vals = []; days = []; orders = []; cur = None; slot = 1000. / 6
    for j, t in enumerate(ix):
        dt = t.floor('D')
        if dt != cur:
            cur = dt; i = dmap.get(dt); orders = []
            if i is not None and np.isfinite(sig[i]) and np.isfinite(lo_k[i]).all():
                op = O[j]
                for e in eps_idx: orders.append(dict(px=op * math.exp(-lo_k[i][e] * sig[i]), k=hi_k[i][t_idx], s=sig[i]))
        for od in list(orders):                                   # buys at E1..E3
            if L[j] <= od['px'] * (1 - eps):
                px = min(O[j], od['px']); amt = min(slot, cash)
                if amt > 5: q = amt / (px * (1 + fee)); cash -= amt; lots.append(dict(q=q, px=px, cost=amt, tgt=px * math.exp(od['k'] * od['s']), t=t))
                orders.remove(od)
        for lt in list(lots):                                     # targets, and the 10-day limit
            if H[j] >= lt['tgt'] * (1 + eps): pr = lt['q'] * max(O[j], lt['tgt']) * (1 - fee); cash += pr; closed.append(pr / lt['cost'] - 1); lots.remove(lt)
            elif (t - lt['t']).days >= maxd: pr = lt['q'] * C[j] * (1 - slip) * (1 - fee); cash += pr; closed.append(pr / lt['cost'] - 1); lots.remove(lt)
        if t.hour == 23: vals.append(cash + sum(l_['q'] for l_ in lots) * C[j]); days.append(dt)
    v = pd.Series(vals, index=pd.DatetimeIndex(days)); cl = np.array(closed)
    return v, dict(lots_closed=len(cl), mean_net_pct=round(float(cl.mean() * 100), 3) if len(cl) else None, t=round(float(cl.mean() / cl.std(ddof=1) * math.sqrt(len(cl))), 2) if len(cl) > 2 else None,
                   by_target_pct=round(float((cl > 0).mean() * 100), 1) if len(cl) else None)
VAR = {'a1': ((1, 2, 3), 2), 'a2': ((1, 2, 3), 3), 'b1': ((2, 3, 4), 2), 'b2': ((2, 3, 4), 3)}; res = {}
for per, a, b in D.PER:
    base = W.harvest[(W.harvest.index >= a) & (W.harvest.index < b)].dropna(); base = base / base.iloc[0] * 1000; row = {'harvest': dict(final=round(float(base.iloc[-1]), 1), dd=D.dd(base.values))}
    for k, (e, ti) in VAR.items():
        v, st = r51(e, ti, a, b); v = v / v.iloc[0] * 1000; row[k] = dict(final=round(float(v.iloc[-1]), 1), dd=D.dd(v.values), years_better=D.years_better(v, base), **st)
    res[per] = row; print('R51', per, json.dumps(row), round(time.time() - t0), flush=True)
nb = {'a1': ['a2', 'b1'], 'a2': ['a1', 'b2'], 'b1': ['b2', 'a1'], 'b2': ['b1', 'a2']}
A_, B_ = res['2018-2021'], res['2022+']
lvl = {k: bool(A_[k]['final'] > A_['harvest']['final'] and B_[k]['final'] > B_['harvest']['final'] and (A_[k]['mean_net_pct'] or 0) > 0 and (A_[k]['t'] or 0) >= 2.4 and (B_[k]['mean_net_pct'] or 0) > 0 and (B_[k]['t'] or 0) >= 2.4 and B_[k]['years_better'] >= 3) for k in VAR}
both = {k: bool(A_[k]['final'] > A_['harvest']['final'] and B_[k]['final'] > B_['harvest']['final']) for k in VAR}
res['R51_level'] = lvl; res['R51_passed'] = {k: bool(lvl[k] and any(both[n] for n in nb[k])) for k in VAR}; out['R51'] = res
# ---- R52 signatures (daily)
dd_ = d[d.index >= '2016-01-01']; Oc, Hc, Lc, Cc = (dd_[c].values for c in ('open', 'high', 'low', 'close')); w = ST.walk(Oc, Hc, Lc, Cc, .01564)
plow = np.zeros(len(dd_), bool); phigh = np.zeros(len(dd_), bool)
for kind, px, k in w['pivots']: (plow if kind == 'L' else phigh)[k] = True
cs = pd.Series(Cc, index=dd_.index); rr = cs.pct_change(); fz = D.funding_daily(); fzz = ((fz - fz.rolling(90, min_periods=60).mean()) / fz.rolling(90, min_periods=60).std())
F = pd.DataFrame(dict(r1=rr.shift(1), r5=cs.pct_change(5).shift(1), vr=(rr.rolling(5).std() / rr.rolling(30).std()).shift(1),
                      pos=((cs - pd.Series(Lc, index=dd_.index).rolling(20).min()) / (pd.Series(Hc, index=dd_.index).rolling(20).max() - pd.Series(Lc, index=dd_.index).rolling(20).min())).shift(1),
                      dow=pd.Series(dd_.index.dayofweek, index=dd_.index).astype(float), fz=fzz.shift(1).reindex(dd_.index)), index=dd_.index)
sigs = {}; fwd = pd.Series(Oc, index=dd_.index).shift(-3) / pd.Series(Oc, index=dd_.index) * (1 - .003) / (1 + .003) - 1
for side, piv in (('low', plow), ('high', phigh)):
    pv = pd.Series(piv, index=dd_.index)
    for f_ in F.columns:
        ref = F[f_][(F.index >= '2020-01-01') & (F.index < '2022-01-01')] if f_ == 'fz' else F[f_][(F.index >= '2016-01-01') & (F.index < '2018-01-01')]
        if f_ == 'dow': cuts = None
        else: cuts = np.nanquantile(ref.dropna(), [.2, .4, .6, .8])
        qn = F[f_] if f_ == 'dow' else pd.Series(np.digitize(F[f_].values, cuts), index=F.index).where(F[f_].notna())
        years = range(2022, 2026) if f_ == 'fz' else range(2018, 2026)
        for qv in sorted(qn.dropna().unique()):
            lifts = {}
            for y in years:
                my = (F.index.year == y) & qn.notna().values
                if my.sum() < 50: continue
                base = pv[my].mean(); inq = my & (qn.values == qv); lifts[y] = round(float(pv[inq].mean() / base), 2) if base > 0 and inq.sum() > 5 else None
            ok = len(lifts) == len(list(years)) and all(v is not None and v >= 1.3 for v in lifts.values())
            key = f'{side}|{f_}|{int(qv)}'; sigs[key] = dict(lifts=lifts, signature=ok)
            if ok and side == 'low':
                tv = {}
                for per, a, b in D.PER:
                    msk = (qn == qv) & (F.index >= a) & (F.index < b); x_ = fwd[msk].dropna()
                    tv[per] = dict(n=len(x_), mean_net_pct=round(float(x_.mean() * 100), 3), t=round(float(x_.mean() / x_.std(ddof=1) * math.sqrt(len(x_))), 2) if len(x_) > 2 else None)
                sigs[key]['trade'] = tv; sigs[key]['passed'] = all(tv[p]['mean_net_pct'] > 0 and (tv[p]['t'] or 0) >= 2.4 for p, _, _ in D.PER)
out['R52'] = dict(pivots=dict(low=int(plow.sum()), high=int(phigh.sum())), signatures={k: v for k, v in sigs.items() if v['signature']}, n_tested=len(sigs),
                  R52_passed=[k for k, v in sigs.items() if v.get('passed')], all=sigs)
print('R52', json.dumps(out['R52']['signatures'])[:900], out['R52']['R52_passed'], round(time.time() - t0), flush=True)
# ---- R53 one model for every horizon
hc = m.close.resample('1h').last().dropna(); hc = hc[hc.index >= '2016-01-01'] if len(hc[hc.index < '2018-01-01']) else hc
mm = D.minutes('2016-01-01'); hc = mm.close.resample('1h').last().dropna(); r = np.log(hc).diff().fillna(0).values
ew = np.empty(len(r)); s2 = r[:500].var()
for i in range(len(r)): s2 = .94 * s2 + .06 * r[i] ** 2; ew[i] = math.sqrt(s2)
res = {}
for hzn in (1, 4):
    fut = pd.Series(r, index=hc.index)[::-1].rolling(hzn).sum()[::-1].shift(-1).values; z = fut / (ew * math.sqrt(hzn)); zs = pd.Series(z, index=hc.index)
    days_ = hc.index.floor('D'); udays = pd.DatetimeIndex(sorted(set(days_))); cov = {}
    qs = {}
    for dday in udays:
        past = zs[(zs.index < dday - pd.Timedelta(hours=hzn)) & (zs.index >= dday - pd.Timedelta(days=365))].dropna()
        if len(past) > 2000: qs[dday] = np.quantile(past.values, [.1, .25, .75, .9])
    Q = np.array([qs.get(dd2, [np.nan] * 4) for dd2 in days_])
    for per, a, b in D.PER:
        msk = (hc.index >= a) & (hc.index < b) & np.isfinite(z) & np.isfinite(Q[:, 0])
        zz = z[msk]; q = Q[msk]
        cov[per] = dict(n=int(msk.sum()), band80_pct=round(float(((zz >= q[:, 0]) & (zz <= q[:, 3])).mean() * 100), 2), band50_pct=round(float(((zz >= q[:, 1]) & (zz <= q[:, 2])).mean() * 100), 2))
        cov[per]['ok'] = bool(77 <= cov[per]['band80_pct'] <= 83 and 47 <= cov[per]['band50_pct'] <= 53)
    cov['passed'] = all(cov[p]['ok'] for p, _, _ in D.PER); res[f'{hzn}h'] = cov
out['R53'] = res; print('R53', json.dumps(res), round(time.time() - t0), flush=True)
json.dump(out, open('r99d.json', 'w'), indent=1)
