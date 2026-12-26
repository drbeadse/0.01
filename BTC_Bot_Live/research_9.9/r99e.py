# R61 (PREREG_b part n, addendum 2): the harvest step floor.
import json, time, numpy as np, pandas as pd, d99 as D
src = open('/home/claude/research/v26/r9t.py').read(); src = src[:src.index("F = {}")].replace('@njit(cache=True)', '@njit')
g = {'__name__': 'r99e'}; exec(src, g)
HV, h, idx, H, L, C, i0, i1, vold, daily = (g[k] for k in ('HV', 'h', 'idx', 'H', 'L', 'C', 'i0', 'i1', 'vold', 'daily'))
class Floor(HV.Ladder):
    floor = .01
    def level(self, vol, k, widen):
        if vol is None or not (vol == vol): return None
        n = len(self.lots); ref = self.anchor if n == 0 else self.lots[-1]['ent']
        if not ref: return None
        s0 = max(k * vol, self.floor); return ref * (1 - min(.6, s0 * widen ** n))
def ladder(fl):
    Ld = Floor(cash=1000., fee=.003); Ld.floor = fl; vals, days = [], []
    for i in range(i0, i1):
        if vold[i] == vold[i]: Ld.step_bar(str(idx[i]), H[i], L[i], C[i], 1., float(vold[i]), True, 1., 2., 1.)
        if idx[i].hour == 23: vals.append(Ld.value(C[i])); days.append(idx[i])
    s = daily(vals, days); s = s.groupby(s.index.floor('D')).last(); return s, Ld
res = {}
for fl in (.01, .02, .03):
    s, Ld = ladder(fl); cl = [x for x in Ld.closed] if hasattr(Ld, 'closed') else []
    row = {}
    for per, a, b in D.PER:
        x = s[(s.index >= a) & (s.index < b)]; x = x / x.iloc[0] * 1000
        lots = [c_ for c_ in cl if a <= str(c_.get('t1') or '')[:10] < b]
        rets = [c_['usd'] / c_['amt'] for c_ in lots if c_.get('amt')]
        row[per] = dict(final=round(float(x.iloc[-1]), 1), dd=D.dd(x.values), lots=len(rets), mean_net_pct=round(float(np.mean(rets)) * 100, 3) if rets else None)
    res[f'floor{int(fl * 100)}'] = row; print(fl, json.dumps(row), flush=True)
b = res['floor1']; out = {}
for k in ('floor2', 'floor3'):
    out[k] = all(res[k][p]['final'] > b[p]['final'] and res[k][p]['dd'] >= b[p]['dd'] - 2 and (res[k][p]['mean_net_pct'] is None or b[p]['mean_net_pct'] is None or res[k][p]['mean_net_pct'] >= b[p]['mean_net_pct']) for p, _, _ in D.PER)
res['R61_passed'] = out; print(out); json.dump(dict(R61=res), open('r99e.json', 'w'), indent=1)
