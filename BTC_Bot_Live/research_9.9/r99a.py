# R44, R45, R46, R56, R60 (PREREG_b part n): the daily tests.
import json, numpy as np, pandas as pd, d99 as D
V = D.v7days(); o = V.o.astype(float); c = V.c.astype(float); x = V.x; f = D.funding_daily()
out = {}
def per_rows(series_by_key, per, base):
    row = {}
    for k, s in series_by_key.items():
        s = s.dropna(); s = s / s.iloc[0] * 1000; row[k] = dict(final=round(float(s.iloc[-1]), 1), dd=D.dd(s.values))
    for k, s in series_by_key.items():
        if k != base: row[k]['years_better'] = D.years_better(s.dropna(), series_by_key[base].dropna())
    return row
# ---- R44 carry on idle dollars
r7 = V.value.astype(float).pct_change().fillna(0.); res = {}
for per, a, b in (('2020-2021', '2020-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09')):
    ix = V.index[(V.index >= a) & (V.index < b)]; idle = (1 - x).reindex(ix); fd = f.reindex(ix).fillna(0.); f7 = f.rolling(7).sum().shift(1).reindex(ix).fillna(0.)
    S = {'v7': (1 + r7.reindex(ix)).cumprod()}
    for var in ('A', 'B'):
        on = pd.Series(1., index=ix) if var == 'A' else (f7 >= 0).astype(float); held = idle * on; dh = held.diff().abs().fillna(held.iloc[0])
        ov = held * fd - dh * .0042; S[var] = (1 + r7.reindex(ix) + ov).cumprod()
        res.setdefault('carry_income_pct_per_year', {})[f'{per} {var}'] = round(float((held * fd).sum() / ((ix[-1] - ix[0]).days / 365.25) * 100), 2)
        res.setdefault('cost_pct_per_year', {})[f'{per} {var}'] = round(float((dh * .0042).sum() / ((ix[-1] - ix[0]).days / 365.25) * 100), 2)
    res[per] = per_rows(S, per, 'v7')
A_, B_ = res['2020-2021'], res['2022+']
ok = {k: bool(A_[k]['final'] > A_['v7']['final'] and B_[k]['final'] > B_['v7']['final'] and B_[k]['years_better'] >= 3 and A_[k]['dd'] >= A_['v7']['dd'] - 2 and B_[k]['dd'] >= B_['v7']['dd'] - 2) for k in ('A', 'B')}
both = {k: bool(A_[k]['final'] > A_['v7']['final'] and B_[k]['final'] > B_['v7']['final']) for k in ('A', 'B')}
res['R44_level'] = ok; res['R44_passed'] = {'A': ok['A'] and both['B'], 'B': ok['B'] and both['A']}; out['R44'] = res; print('R44', json.dumps(res)[:900], flush=True)
# ---- R45 funding extremes
fz = ((f.shift(1) - f.shift(2).rolling(90, min_periods=60).mean()) / f.shift(2).rolling(90, min_periods=60).std())
def mod(var, zt):
    xs = x.copy(); zz = fz.reindex(xs.index)
    hi = (zz > zt).astype(int); lo = (zz < -zt).astype(int)
    hi7 = hi.rolling(7, min_periods=1).max().astype(bool); lo7 = lo.rolling(7, min_periods=1).max().astype(bool)
    if 'H' in var: xs[hi7] = np.minimum(xs[hi7], .5)
    if 'L' in var: xs[lo7] = np.maximum(xs[lo7], .5)
    return xs
res = {}
for per, a, b in (('2020-2021', '2020-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09')):
    ix = V.index[(V.index >= a) & (V.index < b)]; S = {'v7': pd.Series(D.daily_engine(x.reindex(ix), o.reindex(ix)), index=ix)}
    for var in ('H', 'L', 'HL'):
        for zt in (1.5, 2., 2.5): S[f'{var} z{zt:g}'] = pd.Series(D.daily_engine(mod(var, zt).reindex(ix), o.reindex(ix)), index=ix)
    res[per] = per_rows(S, per, 'v7')
    res.setdefault('days_flagged', {})[per] = {f'z{zt:g}': dict(high=int((fz.reindex(ix) > zt).sum()), low=int((fz.reindex(ix) < -zt).sum())) for zt in (1.5, 2., 2.5)}
keys = [k for k in res['2022+'] if k != 'v7']; res['2018-2021'] = res['2020-2021']
nb = {k: [f"{k.split()[0]} z{z:g}" for z in (1.5, 2., 2.5) if f"z{z:g}" != k.split()[1]] for k in keys}
lvl, pas = D.judge(res, 'v7', nb, keys); del res['2018-2021']; res['R45_level'] = lvl; res['R45_passed'] = pas
# report: open interest change and liquidation extremes (2023+, one period)
oi = D.cmd('btc_open_interest'); ll = D.cmd('btc_long_liquidations_usd'); sl = D.cmd('btc_short_liquidations_usd')
ix = V.index[(V.index >= '2023-01-01') & (V.index < '2026-11-09')]; rep = {}
oic = oi.pct_change(7).shift(1); z_oi = (oic - oic.rolling(90, min_periods=60).mean()) / oic.rolling(90, min_periods=60).std()
liq = (ll - sl).shift(1); z_lq = (liq - liq.rolling(90, min_periods=60).mean()) / liq.rolling(90, min_periods=60).std()
fwd = (c.shift(-7) / c - 1).reindex(ix)
for nm, z in (('open_interest_7d_change', z_oi), ('long_minus_short_liquidations', z_lq)):
    zz = z.reindex(ix)
    rep[nm] = {side: dict(days=int(msk.sum()), next7d_mean_pct=round(float(fwd[msk].mean() * 100), 2) if msk.sum() else None) for side, msk in (('z>2', zz > 2), ('z<-2', zz < -2), ('all', zz.notna()))}
res['report_2023plus'] = rep; out['R45'] = res; print('R45', json.dumps({k: res[k] for k in ('R45_level', 'R45_passed')}), json.dumps(res['2022+'])[:500], flush=True)
# ---- R46 bitcoin and ether
eb, ee = D.coinmetrics('btc'), D.coinmetrics('eth'); vv = V.value.astype(float)
def trend_sleeve(p):
    pos = (p > p.rolling(100).mean()).astype(float).shift(1).fillna(0); r = p.pct_change().fillna(0); val = (1 + pos * r - pos.diff().abs().fillna(0) * .003).cumprod(); return val
TE, TB = trend_sleeve(ee), trend_sleeve(eb); res = {}
for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-05-24')):
    ix = vv.index[(vv.index >= a) & (vv.index < b)]; ix = ix[ix.isin(TE.index) & ix.isin(TB.index)]
    rv7 = vv.reindex(ix).pct_change().fillna(0); rte = TE.reindex(ix).pct_change().fillna(0); rtb = TB.reindex(ix).pct_change().fillna(0)
    def mix(rs):
        val = 1000.; w = np.array([.8, .2]); out_ = []
        for i, t in enumerate(ix):
            if i: val_parts = w * val * (1 + np.array([rv7.iloc[i], rs.iloc[i]])); val = val_parts.sum(); w = val_parts / val
            if i == 0 or t.month != ix[i - 1].month: val -= np.abs(w - np.array([.8, .2])).sum() / 2 * val * .003; w = np.array([.8, .2])
            out_.append(val)
        return pd.Series(out_, index=ix)
    S = {'v7': (1 + rv7).cumprod(), 'v7+eth': mix(rte), 'v7+btc_trend': mix(rtb)}; res[per] = per_rows(S, per, 'v7')
A_, B_ = res['2018-2021'], res['2022+']; k = 'v7+eth'
res['R46_passed'] = bool(A_[k]['final'] > A_['v7']['final'] and B_[k]['final'] > B_['v7']['final'] and A_[k]['final'] > A_['v7+btc_trend']['final'] and B_[k]['final'] > B_['v7+btc_trend']['final']
                         and B_[k]['years_better'] >= 3 and A_[k]['dd'] >= A_['v7']['dd'] - 2 and B_[k]['dd'] >= B_['v7']['dd'] - 2)
res['eth_trend_alone'] = {per: round(float(TE.reindex(ee.index[(ee.index >= a) & (ee.index < b)]).iloc[-1] / TE.reindex(ee.index[(ee.index >= a) & (ee.index < b)]).iloc[0] * 1000), 1) for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-05-24'))}
out['R46'] = res; print('R46', json.dumps(res), flush=True)
# ---- R56 size by certainty
s1 = (c.shift(1) > c.shift(8)).astype(int); s2 = (c.shift(1) > c.rolling(100).mean().shift(1)).astype(int); vol = np.log(c).diff().rolling(30).std()
s3 = (vol.shift(1) < vol.rolling(365).median().shift(1)).astype(int); n_ = (s1 + s2 + s3)
res = {}
for per, a, b in D.PER:
    ix = V.index[(V.index >= a) & (V.index < b)]; S = {'v7': pd.Series(D.daily_engine(x.reindex(ix), o.reindex(ix)), index=ix)}
    for nm, fac in (('F1', {3: 1., 2: .75, 1: .5, 0: .25}), ('F2', {3: 1., 2: .8, 1: .6, 0: .4})):
        S[nm] = pd.Series(D.daily_engine((x * n_.map(fac)).reindex(ix), o.reindex(ix)), index=ix)
    res[per] = per_rows(S, per, 'v7'); res.setdefault('signal_days_pct', {})[per] = {int(k_): round(float(v_), 1) for k_, v_ in (n_.reindex(ix).value_counts(normalize=True) * 100).items()}
lvl, pas = D.judge(res, 'v7', {'F1': ['F2'], 'F2': ['F1']}, ['F1', 'F2']); res['R56_level'] = lvl; res['R56_passed'] = pas; out['R56'] = res; print('R56', json.dumps(res)[:700], flush=True)
# ---- R60 second source
def weekly_mom(p, band=.05918):
    w = p.resample('W-SUN').last(); r = w.pct_change(); st = 0.; pos = []
    for v_ in r.values:
        if v_ == v_:
            if v_ > band: st = 1.
            elif v_ < -band: st = 0.
        pos.append(st)
    ps = pd.Series(pos, index=w.index).shift(1).reindex(p.index, method='ffill').fillna(0); rr = p.pct_change().fillna(0); return (1 + ps * rr - ps.diff().abs().fillna(0) * .003).cumprod()
res = {}
for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-05-24')):
    row = {}
    for nm, fn in (('weekly_momentum', weekly_mom), ('trend_100d', trend_sleeve)):
        vals = {}
        for src, p in (('bitstamp', c.copy()), ('coinmetrics', eb.copy())):
            p = p[(p.index >= pd.Timestamp(a, tz='UTC') - pd.Timedelta(days=200)) & (p.index < b)]; s = fn(p); s = s[s.index >= a]; vals[src] = round(float(s.iloc[-1] / s.iloc[0] * 1000), 1)
        vals['diff_pct'] = round(abs(vals['bitstamp'] / vals['coinmetrics'] - 1) * 100, 1); vals['source_sensitive'] = vals['diff_pct'] > 10; row[nm] = vals
    res[per] = row
out['R60'] = res; print('R60', json.dumps(res), flush=True)
json.dump(out, open('r99a.json', 'w'), indent=1)
