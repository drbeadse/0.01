"""batch D2 dry run of b_D2.main() on a synthetic toy engine with a temporary register (run before the registered rerun from an identical scratchpad copy; D-D2-10)."""
"""dry run of b_D2.main() on synthetic data: the engine, the close series and the quotes are replaced by a synthetic toy (temp register)"""
import sys, os, time; sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/0.01/BTC_Bot_Live/research_V0.11')
import numpy as np, pandas as pd
import lib, lib_engine as LE, b_D2 as K
DAYS = pd.date_range('2011-08-18', '2026-12-09', freq='D', tz='UTC'); n = len(DAYS)
r = np.random.default_rng(11); P = pd.Series(100. * np.cumprod(1 + r.standard_t(4, n) * .03 + .0012), index=DAYS)
E = np.zeros(n); cur = .6
for i in range(n):
    if r.random() < .05: cur = r.choice([0., .25, .5, .75, 1.])
    E[i] = cur
E = pd.Series(E, index=DAYS)
def fake_run(key, start, end, capital, deps=(), share=1., drift=False, ex='cex0', min_rule='auto'):
    lib.register().require(key)
    s, e = K.TT(start), K.TT(end); d = DAYS[(DAYS >= s) & (DAYS <= e)]; dep = pd.Series(0., index=d)
    for ts, x in deps:
        t = K.TT(ts).normalize()
        if t in dep.index: dep[t] += x
    cash = capital; btc = 0.; rows = []; out = []; prev_t = np.nan
    band = .02 if not drift else .04
    for i, day in enumerate(d):
        cash += dep[day]; p = P[day]; A = cash + btc * p; tg = E[day] * (0.9 if share == 0 else 1.)
        dq = tg * A / p - btc
        if abs(dq * p) >= band * A and abs(dq * p) >= 10:
            if dq < 0: dq = max(dq, -btc)
            side = 1 if dq > 0 else -1; cash -= dq * p * (1 + .0002 * side); btc += dq
            rows.append(dict(t=i, day=day, track='CORE', side=side, price=p, btc=abs(dq), px=p * (1 + .0002 * side)))
        if share == 1 and r.random() < .05 and cash > 20:     # a BID-like round trip
            q = 10. / (p * .99); rows.append(dict(t=i, day=day, track='BID', side=1, price=p * .99, btc=q, px=p * .99))
            rows.append(dict(t=i, day=day, track='BID', side=-1, price=p, btc=q, px=p * .9998)); cash += q * (p * .9998 - p * .99)
        v = cash + btc * p; out.append(dict(value=v, exposure=btc * p / v if v > 0 else 0., cash=cash, btc=btc, target=tg))
    D = pd.DataFrame(out, index=d); L = pd.DataFrame(rows, columns=['t', 'day', 'track', 'side', 'price', 'btc', 'px'])
    return dict(days=D, L=L, taker=.0002, fee=dict(fm=0., ft=0., slip=.0002), capital=float(capital), deps=list(deps), start=s, end=e)
K.run_eng = fake_run
K.neutral_check = lambda key, start=K.START, end=K.END, capital=85., monthly=0., share=1.: dict(start=str(start), end=str(end), capital=capital, monthly=monthly, share=share, same_days=True, max_abs_diff=0., ledger_rows_equal=True)
LE.engine_close = lambda end=None: P[P.index <= K.TT(end)]
lib.cex_quotes = lambda a, b: pd.DataFrame(dict(half_spread=np.full(100, 1e-4)), index=pd.date_range('2024-10-01', periods=100, freq='h', tz='UTC'))
K.OUTD = '/tmp/claude-0/s/396923183262/scratchpad/d2dev/dry_out'; os.makedirs(K.OUTD, exist_ok=True)
with lib.temp_register():
    t0 = time.time(); res = K.main(); print('dry run ok', round(time.time() - t0), 's')
print(sorted(res.keys()))
import subprocess
