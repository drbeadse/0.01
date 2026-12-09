# R6 (14ו re-run, margin costs) and R7 (account drawdown control). Pre-registered in PREREG.md.
import json, numpy as np, pandas as pd
D = pd.read_pickle('/home/claude/research/v21/v7days.pkl')
SPOT = .0025 + .0005; MOPEN = .001 + .0005; MCLOSE = .001 + .0005; ROLL = .00005 * 24
c = D.c.astype(float); o = D.o.astype(float)
tgt = D.target.astype(float).ffill().fillna(0) / 100
sfrac = (D.short.astype(float).fillna(0) * o / D.value.astype(float).shift(1)).clip(0, 1).fillna(0)   # 'short' is V7's short BTC qty; fraction of value at the open
sfrac = sfrac.where(sfrac > 1e-4, 0.)
schg = D.short.astype(float).fillna(0).diff().abs() > 1e-9

def run(long_x, short_x, start, end=None, dd_rule=None, drop_trip=None):
    idx = long_x.index[(long_x.index >= start) & ((long_x.index <= end) if end else True)]
    cash, btc, sq, sent = 1000., 0., 0., 0.   # sq = short BTC qty, sent = short entry notional
    vals, prevx, prevs = [], None, None
    peak, cut = 1000., False; hist = []; trips = []; tr = None
    for i, d in enumerate(idx):
        p = o[d]; v = cash + btc * p - sq * p + (sent if sq > 0 else 0)
        x = float(long_x[d]); s = float(short_x[d])
        if drop_trip is not None and drop_trip[0] <= d <= drop_trip[1]: s = 0.
        if dd_rule:
            X, f = dd_rule
            if not cut and v < peak * (1 - X): cut = True
            if cut and len(hist) >= 20 and c[idx[i - 1]] > max(hist[-21:-1]): cut, peak = False, v
            if cut: x = x * f
        if prevx is None or abs(x - prevx) > 1e-9:
            want = x * v / p; dq = want - btc
            if abs(dq * p) > 1e-6: cash -= dq * p + abs(dq * p) * SPOT; btc = want
            prevx = x
        if s <= 0 and sq > 0:                       # window closed: buy back the whole short
            pnl = sent - sq * p; cash += pnl - sq * p * MCLOSE
            tr['exit'] = d; tr['pnl'] += pnl - sq * p * MCLOSE; trips.append(tr); tr = None; sq, sent = 0., 0.
        elif s > 0 and (sq == 0 or bool(schg[d])):   # open, or resize only when V7 itself changed its short
            v2 = cash + btc * p + (sent - sq * p if sq > 0 else 0); want = s * v2 / p; dq = want - sq
            if sq == 0: tr = dict(entry=d, px=p, pnl=0., worst=0.)
            if dq > 0: cash -= dq * p * MOPEN; tr['pnl'] -= dq * p * MOPEN; sent += dq * p
            elif dq < 0:
                part = -dq / sq; pnl = part * (sent - sq * p); cash += pnl - (-dq) * p * MCLOSE; tr['pnl'] += pnl - (-dq) * p * MCLOSE; sent *= (1 - part)
            sq = want
        if sq > 0:
            cash -= sq * c[d] * ROLL; tr['pnl'] -= sq * c[d] * ROLL
            tr['worst'] = max(tr['worst'], float(D.h[d]) / tr['px'] - 1)
        val = cash + btc * c[d] + (sent - sq * c[d] if sq > 0 else 0)
        vals.append(val); peak = max(peak, val); hist.append(c[d])
    if tr: tr['exit'] = idx[-1]; tr['pnl'] += sent - sq * c[idx[-1]]; tr['open'] = True; trips.append(tr)
    return pd.Series(vals, index=idx), trips

def stats(s):
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    return dict(final=round(float(s.iloc[-1]), 1), cagr=round(((s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1) * 100, 2), max_dd=round(float((s / s.cummax() - 1).min() * 100), 1))
def years(a, b):
    out = {}
    for y in range(a.index[0].year, a.index[-1].year + 1):
        aa, bb = a[a.index.year == y], b[b.index.year == y]
        if len(aa) > 5: out[y] = dict(base=round((aa.iloc[-1] / aa.iloc[0] - 1) * 100, 2), new=round((bb.iloc[-1] / bb.iloc[0] - 1) * 100, 2))
    return out
zero = pd.Series(0., index=tgt.index)
res = {}
# ---- R6
for per, st, en in (('2022+', '2022-01-01', None), ('2016-2021', '2016-01-01', '2021-12-31')):
    base, _ = run(tgt, zero, st, en); new, trips = run(tgt, sfrac, st, en)
    row = dict(base=stats(base), with_margin_short=stats(new), years=years(base, new), trips=len(trips),
               trip_list=[dict(entry=str(t['entry'].date()), exit=str(t['exit'].date()), pnl=round(t['pnl'], 1), worst_up_pct=round(t['worst'] * 100, 1)) for t in trips])
    if trips:
        best = max(trips, key=lambda t: t['pnl']); rob, _ = run(tgt, sfrac, st, en, drop_trip=(best['entry'], best['exit']))
        row['without_best_trip'] = stats(rob); row['best_trip'] = dict(entry=str(best['entry'].date()), pnl=round(best['pnl'], 1))
    if per == '2022+':
        a = row['with_margin_short']['final'] > row['base']['final']; b = row['with_margin_short']['max_dd'] >= row['base']['max_dd'] - 2
        cc = row.get('without_best_trip', row['base'])['final'] >= row['base']['final']
        row['verdict'] = dict(final_higher=a, dd_ok=b, robust_without_best=cc, passed=bool(a and b and cc))
    res[f'R6 {per}'] = row
# ---- R7
for X in (.10, .20):
    for f in (.5, 0.):
        key = f'R7 X{int(X*100)} f{f}'; res[key] = {}
        for per, st, en in (('2022+', '2022-01-01', None), ('2016-2021', '2016-01-01', '2021-12-31')):
            base, _ = run(tgt, zero, st, en); new, _ = run(tgt, zero, st, en, dd_rule=(X, f))
            res[key][per] = dict(base=stats(base), new=stats(new), years=years(base, new))
        A, B = res[key]['2022+'], res[key]['2016-2021']
        ok_a = A['new']['max_dd'] >= A['base']['max_dd'] + 5; ok_b = A['new']['final'] >= .95 * A['base']['final']
        ok_c = B['new']['max_dd'] > B['base']['max_dd'] and B['new']['final'] >= .9 * B['base']['final']
        res[key]['verdict'] = dict(dd_better_5=ok_a, final_95=ok_b, secondary_ok=ok_c, passed=bool(ok_a and ok_b and ok_c))
json.dump(res, open('r6r7.json', 'w'), indent=1, default=str)
for k, v in res.items():
    vv = {kk: vv for kk, vv in v.items() if kk not in ('years', 'trip_list')}
    if 'R7' in k: vv = {p: ({q: w for q, w in x.items() if q != 'years'} if isinstance(x, dict) and 'base' in x else x) for p, x in v.items()}
    print(k, json.dumps(vv, default=str))
