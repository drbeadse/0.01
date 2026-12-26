# R42: risk budget across the sleeves that passed (PREREG_b part m). Daily values from r9t.py's own code.
import json, numpy as np, pandas as pd
src = open('/home/claude/research/v26/r9t.py').read(); src = src[:src.index("R = V.pct_change()")].replace('@njit(cache=True)', '@njit')
g = {'__name__': 'r42'}; exec(src, g); V = g['V'][['v7_core', 'v7_half_short', 'harvest']].copy(); V.to_pickle('families.pkl')
# V7 core on the R35 minute engine is the stated baseline; r9t's hourly core is the same rule on hours. Both are reported.
R = V.pct_change().fillna(0.)
def run(start, end, rule):
    st, en = pd.Timestamp(start, tz='UTC'), pd.Timestamp(end, tz='UTC'); days = V.index[(V.index >= st) & (V.index < en)]
    val = 1000.; w = None; out = []
    for i, t in enumerate(days):
        if i > 0: val *= 1 + sum(wt * R.loc[t, k] for k, wt in w.items())
        if i == 0 or t.month != days[i - 1].month:
            if rule == 'v7_core': nw = {'v7_core': 1.}
            elif rule == 'C': nw = {'v7_half_short': .7, 'harvest': .3}
            else:
                past = R.loc[:t].iloc[-91:-1]; vol = past.std(); iv = 1 / vol.replace(0, np.nan); nw = (iv / iv.sum()).fillna(0).to_dict()
                if rule == 'E60':
                    for _ in range(10):
                        over = {k: x for k, x in nw.items() if x > .6}
                        if not over: break
                        ex = sum(x - .6 for x in over.values()); rest = {k: x for k, x in nw.items() if x <= .6}; rs = sum(rest.values())
                        nw = {**{k: .6 for k in over}, **{k: x + ex * x / rs for k, x in rest.items()}}
            if w is not None:
                turn = sum(abs(nw.get(k, 0) - w.get(k, 0)) for k in set(nw) | set(w)) / 2; val *= 1 - .003 * turn
            w = nw
        out.append(val)
    return pd.Series(out, index=days)
def stats(s, base=None):
    r = dict(final=round(float(s.iloc[-1]), 1), dd=round(float((s / s.cummax() - 1).min() * 100), 1))
    r['final_per_dd'] = round(r['final'] / abs(r['dd']), 1)
    if base is not None:
        r['years_better'] = int(sum(1 for y in range(2022, 2027) if (s.index.year == y).sum() > 5 and s[s.index.year == y].iloc[-1] / s[s.index.year == y].iloc[0] > base[base.index.year == y].iloc[-1] / base[base.index.year == y].iloc[0]))
    return r
res = dict(prereg='PREREG_b part m (R42)', minute_engine_v7_core={'2018-2021': 6601.6, '2022+': 3287.8}, periods={})
for per, a, b in (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2026-11-09')):
    base = run(a, b, 'v7_core'); row = {'v7_core': stats(base)}
    for rule in ('E', 'E60', 'C'): row[rule] = stats(run(a, b, rule), base)
    w = run(a, b, 'E'); res['periods'][per] = row; print(per, json.dumps(row), flush=True)
# the weights E chose (last day of each year), for the report
wts = {}
for y in range(2018, 2027):
    t = V.index[V.index.year == y][-1]; past = R.loc[:t].iloc[-91:-1]; iv = 1 / past.std(); wts[y] = {k: round(float(x), 2) for k, x in (iv / iv.sum()).items()}
res['E_weights_end_of_year'] = wts
A, B = res['periods']['2018-2021'], res['periods']['2022+']
res['R42_passed'] = {k: bool(A[k]['final'] > A['v7_core']['final'] and B[k]['final'] > B['v7_core']['final'] and B[k]['years_better'] >= 3
                             and A[k]['dd'] >= A['v7_core']['dd'] - 2 and B[k]['dd'] >= B['v7_core']['dd'] - 2) for k in ('E', 'E60', 'C')}
print('R42', res['R42_passed'], wts); json.dump(res, open('r42.json', 'w'), indent=1)
