# R11, R12, R12d, R16 as pre-registered in PREREG.md.
import json, math, time, sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/research/v24'); import pathlib9 as P
t00 = time.time()
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2013-01-01']
h = P.hourly(m); del m
F = P.features(h); X = F.values; idx = h.index; O, H, L, C = (h[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close'))
yr = idx.year.values; day = idx.floor('D')
PL = {k: P.path_label(O, H, L, b, T) for k, (b, T) in enumerate(P.PATHS)}
DL = {k: P.dir_label(O, C, hh) for k, hh in enumerate(P.DIRS)}
FEES = [.0025, .001, .0005]
LAB = {f: [P.plan_label(O, H, L, C, o, tp, sl, P.TF, P.TH, f, .0005) for (o, tp, sl) in P.PLANS] for f in FEES}
print('labels', round(time.time() - t00), 's', flush=True)
YEARS = list(range(2018, 2027))
okX = np.all(np.isfinite(X[:, :15]), 1)
pred = {f'path{k}': np.full(len(idx), np.nan) for k in PL}; base = {f'path{k}': np.full(len(idx), np.nan) for k in PL}
pred.update({f'dir{k}': np.full(len(idx), np.nan) for k in DL}); base.update({f'dir{k}': np.full(len(idx), np.nan) for k in DL})
EV = {f: np.full((len(idx), len(P.PLANS)), np.nan) for f in FEES}; EVc = {f: np.full((len(idx), len(P.PLANS)), np.nan) for f in FEES}
for Y in YEARS:
    tr = okX & (idx < pd.Timestamp(f'{Y}-01-01', tz=idx.tz) - pd.Timedelta(hours=72)); te = okX & (yr == Y)
    if te.sum() == 0: continue
    for name, y in list(PL.items()):
        k = f'path{name}'; trm = tr & (y >= 0); mdl = P.hgb().fit(X[trm], y[trm]); tem = te
        pred[k][tem] = mdl.predict_proba(X[tem])[:, 1]; base[k][tem] = y[trm].mean()
    for name, y in list(DL.items()):
        k = f'dir{name}'; trm = tr & np.isfinite(y); mdl = P.hgb().fit(X[trm], y[trm]); pred[k][te] = mdl.predict_proba(X[te])[:, 1]; base[k][te] = y[trm].mean()
    for j in range(len(P.PLANS)):
        cls = LAB[FEES[0]][j][0]; trm = tr & (cls >= 0)
        mdl = P.hgb().fit(X[trm], cls[trm]); pr = np.zeros((te.sum(), 4)); pr[:, mdl.classes_.astype(int)] = mdl.predict_proba(X[te])
        freq = np.array([(cls[trm] == c).mean() for c in range(4)])
        for f in FEES:
            pn = LAB[f][j][1]; mp = np.array([pn[trm & (cls == c)].mean() if (trm & (cls == c)).any() else 0. for c in range(4)])
            EV[f][te, j] = pr @ mp; EVc[f][te, j] = freq @ mp
    print('year', Y, round(time.time() - t00), 's', flush=True)
res = dict(prereg='v24/PREREG.md')
# ---- R12 / R12d
def skill(k, label):
    m_ = np.isfinite(pred[k]) & np.isfinite(label) & (label >= 0)
    df = pd.DataFrame(dict(d=day[m_], bm=(pred[k][m_] - label[m_]) ** 2, bb=(base[k][m_] - label[m_]) ** 2, y=yr[m_]))
    out = {}
    for per, a, b in (('2022+', 2022, 2026), ('2018-2021', 2018, 2021)):
        g = df[(df.y >= a) & (df.y <= b)].groupby('d')[['bm', 'bb']].mean(); dd = g.bb - g.bm
        bss = 1 - g.bm.mean() / g.bb.mean(); t = float(dd.mean() / dd.std() * math.sqrt(len(dd)))
        out[per] = dict(n_hours=int(((df.y >= a) & (df.y <= b)).sum()), brier=round(float(g.bm.mean()), 5), brier_base=round(float(g.bb.mean()), 5), bss_pct=round(bss * 100, 2), t=round(t, 2))
    out['passed'] = bool(out['2022+']['bss_pct'] >= 1 and out['2022+']['t'] >= 2.4); return out
for k, (b, T) in enumerate(P.PATHS): res[f'R12 +-{b*100:g}% {T}h'] = skill(f'path{k}', PL[k])
for k, hh in enumerate(P.DIRS): res[f'R12d up after {hh}h'] = skill(f'dir{k}', DL[k])
# ---- R11 / R16 planner
def cell(i, vt):
    v = X[i, list(F.columns).index('v24')]; tr_ = X[i, list(F.columns).index('r168')]
    return (int(np.searchsorted(vt, v)), int(tr_ > 0), int(idx[i].hour // 6))
def simulate(f, ev, lessons=None, start=2018):
    E, slots, trades = 1000., [], []
    i0 = int(np.searchsorted(idx, pd.Timestamp(f'{start}-01-01', tz=idx.tz)))
    vts = {}
    for i in range(i0, len(idx) - P.TF - P.TH - 2):
        if slots:
            for s_ in [s_ for s_ in slots if s_[0] <= i]: E += s_[1]
            slots = [s_ for s_ in slots if s_[0] > i]
        if len(slots) >= 3 or not np.all(np.isfinite(ev[i])): continue
        j = int(np.argmax(ev[i]))
        if ev[i, j] <= .0005: continue
        Y = yr[i]
        if lessons is not None:
            if Y not in vts: vts[Y] = lessons(Y)
            vt, bad = vts[Y]
            if cell(i, vt) in bad: continue
        cls, pn, en = LAB[f][j]
        if cls[i] < 0: continue
        size = E / 3; slots.append((en[i] + 1, size * pn[i])); trades.append((i, j, int(cls[i]), float(pn[i]), int(en[i])))
    E += sum(s_[1] for s_ in slots)
    return E, trades
def stats(E, trades):
    fl = [t for t in trades if t[2] != 0]; pn = np.array([t[3] for t in fl]); ys = {}
    for t in fl: ys.setdefault(int(yr[t[0]]), []).append(t[3])
    t_ = float(pn.mean() / pn.std() * math.sqrt(len(pn))) if len(pn) > 1 else 0.
    return dict(final=round(E, 1), trades=len(trades), filled=len(fl), mean_pct=round(float(pn.mean() * 100), 3) if len(pn) else None, t=round(t_, 2),
                win_pct=round(float((pn > 0).mean() * 100), 1) if len(pn) else None, year_sum_pct={y: round(sum(v) * 100, 2) for y, v in sorted(ys.items())})
for f in FEES:
    key = f'fee {f*100:g}%'; r = {}
    for per, st in (('2022+', 2022), ('2018+', 2018)):
        E, tr = simulate(f, EV[f], start=st); Ec, trc = simulate(f, EVc[f], start=st)
        r[per] = dict(model=stats(E, tr), control=stats(Ec, trc))
        if per == '2022+':
            s = r[per]['model']; ny = sum(1 for y, v in s['year_sum_pct'].items() if 2022 <= y <= 2026 and v > 0)
            r['verdict'] = dict(mean_t_ok=bool(s['mean_pct'] and s['mean_pct'] > 0 and s['t'] >= 2.4), years_positive=ny, beats_control=s['final'] > r[per]['control']['final'])
            r['passed'] = bool(r['verdict']['mean_t_ok'] and ny >= 3 and r['verdict']['beats_control'])
            base_tr = tr
    # R16 lessons, from the model planner's own earlier trades (from 2018)
    E18, tr18 = simulate(f, EV[f], start=2018)
    def lessons(Y, tr18=tr18):
        past = [t for t in tr18 if yr[t[0]] < Y and t[2] != 0]
        vv = X[[t[0] for t in past], list(F.columns).index('v24')] if past else np.array([])
        vt = np.quantile(vv, [1 / 3, 2 / 3]) if len(vv) > 30 else np.array([np.inf, np.inf])
        cells = {}
        for t in past: cells.setdefault(cell(t[0], vt), []).append(t[3])
        bad = {c for c, v in cells.items() if len(v) >= 20 and np.mean(v) < 0 and np.mean(v) / (np.std(v) + 1e-12) * math.sqrt(len(v)) <= -2}
        return vt, bad
    El, trl = simulate(f, EV[f], lessons=lessons, start=2022); E0, tr0 = simulate(f, EV[f], start=2022)
    sl, s0 = stats(El, trl), stats(E0, tr0)
    nb = sum(1 for y in range(2022, 2027) if sl['year_sum_pct'].get(y, 0) > s0['year_sum_pct'].get(y, 0))
    r['R16 lessons'] = dict(with_lessons=sl, without=s0, years_better=nb, n_lessons_2026=len(lessons(2026)[1]), passed=bool(sl['final'] > s0['final'] and nb >= 3))
    res[f'R11 {key}'] = r
    print(key, json.dumps({k: (v if k != '2018+' else '...') for k, v in r.items()}, default=str)[:900], flush=True)
json.dump(res, open('/home/claude/research/v24/r11_12.json', 'w'), indent=1, default=str)
for k, v in res.items():
    if k.startswith('R12'): print(k, v)
print('done', round(time.time() - t00), 's')
