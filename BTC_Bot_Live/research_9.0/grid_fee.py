# Exploratory (not pre-registered): a multi-level ladder with small fixed steps, maker orders, at several fee levels, 5-minute bars from 2022.
# Question: at what fee per side do small moves (0.3% .. 1%) pay, with many resting limit orders and a target for every lot?
import sys, json, numpy as np, pandas as pd
m = pd.read_pickle('/home/claude/research/out/m1.pkl'); m = m[m.index >= '2021-12-01']
b = m.resample('5min').agg({'high': 'max', 'low': 'min', 'close': 'last'}).dropna(); b = b[b.index >= '2022-01-01']
H, L, C = b.high.values, b.low.values, b.close.values; T = b.index; n = len(b)
day = T.floor('D'); newday = np.r_[True, day[1:] != day[:-1]]
def run(step, tgt, fee, N=20, eps=.0005):
    cash, lots, anchor = 1000., [], C[0]; closed = []; vals = []; full = 0
    for i in range(n):
        h, l, c = H[i], L[i], C[i]
        keep = []
        for (q, e, tp) in lots:
            if h > tp * (1 + eps): got = q * tp * (1 - fee); cash += got; closed.append(got / (q * e * (1 + fee)) - 1)
            else: keep.append((q, e, tp))
        lots = keep
        if not lots: anchor = max(anchor, c)
        ref = anchor if not lots else lots[-1][1]; lv = ref * (1 - step)
        if len(lots) < N and l < lv * (1 - eps):
            W = cash + sum(q for q, _, _ in lots) * c; amt = min(cash, W / N)
            if amt > 1: q = amt / (lv * (1 + fee)); cash -= amt; lots.append((q, lv, lv * (1 + tgt)))
        if len(lots) >= N: full += 1
        if newday[i] or i == n - 1: vals.append(cash + sum(q for q, _, _ in lots) * c)
    v = np.array(vals); pn = np.array(closed)
    yrs = (T[-1] - T[0]).days / 365.25
    return dict(step=step, tgt=tgt, fee_pct=fee * 100, final=round(float(v[-1]), 1), cagr=round(((v[-1] / 1000) ** (1 / yrs) - 1) * 100, 2), max_dd=round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1),
                closed=len(pn), per_day=round(len(pn) / (yrs * 365.25), 2), mean_lot_pct=round(float(pn.mean() * 100), 3) if len(pn) else None, open_end=len(lots), full_pct=round(full / n * 100, 1))
hold = round(1000 * C[-1] / C[0], 1)
cfg = [(.003, .005), (.005, .006), (.005, .01), (.01, .015), (.01, .02), (.02, .04)]
fees = [.0025, .001, .0005, 0.]
out = dict(hold_final=hold, rows=[])
for f in fees:
    for s, t in cfg:
        r = run(s, t, f); out['rows'].append(r); print(json.dumps(r), flush=True)
json.dump(out, open('/home/claude/research/v23/grid_fee.json', 'w'), indent=1)
print('hold', hold)
