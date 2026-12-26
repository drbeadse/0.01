"""batch D2 post-run diagnostic of the D-D2-9 calibration gap (D-D2-11; decides nothing). Run from identical scratchpad copies: part 1 (year-end paths,
out/D2/D2_calibration_diagnostic.json) registers the infrastructure key; part 2 (the day of the divergence) reuses it. Development checks of the engine wrapper:
see DEV_NEUTRAL at the end (run before the registered run under its own development key)."""
# ---------------- part 1
"""post-run diagnostic of the D-D2-9 calibration gap at 85 + 25 USD (decides nothing; counted under its own infrastructure key)"""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/0.01/BTC_Bot_Live/research_V0.11')
import numpy as np, pandas as pd, json
import lib, lib_engine as LE, b_D2 as K
prereg = lib.check_prereg(); REG = lib.register()
key = REG.register('infrastructure', 'batch D2: post-run diagnostic of the exact-engine calibration gap of the tax kernel at 85 + 25 USD (year-end paths, yearly taxes, the deposit-free and pro-rata variants); decides nothing',
                   dict(batch='D2', purpose='post-run calibration diagnostic', prereg=prereg), (K.START, K.END), K.code_files(), kind='research')
close = LE.engine_close(end=K.END)
def exact(cap, mo, rule, m, deps_extra=()):
    base = K.deps_for(K.START, K.END, mo); wd = []
    for y in range(2014, 2025):
        e = f'{y}-12-31'; r = K.run_eng(key, K.START, e, cap, deps=[(d, x) for d, x in base if d <= K.TT(e)] + wd)
        o = K.tax_kernel(K.ledger_inputs(r, close), rule, m, feedback=False, liquidate=False)
        if o['open_tax'] > 0: wd.append((K.TT(f'{y + 1}-01-01'), -o['open_tax']))
    r = K.run_eng(key, K.START, K.END, cap, deps=base + wd); led = K.ledger_inputs(r, close); o = K.tax_kernel(led, rule, m, feedback=False, liquidate=True)
    return r, led, o, wd
out = {}
for cap, mo in ((85., 25.), (85., 0.)):
    rp = K.run_eng(key, K.START, K.END, cap, deps=K.deps_for(K.START, K.END, mo)); ledp = K.ledger_inputs(rp, close)
    kr = K.tax_kernel(ledp, 'F20', 'FIFO', keep_path=True)
    r, led, o, wd = exact(cap, mo, 'F20', 'FIFO')
    A_k = pd.Series(kr['A'], index=ledp['days']); A_e = pd.Series(led['W'], index=led['days'])
    ye = [d for d in A_k.index if d.month == 12 and d.day == 31] + [A_k.index[-1]]
    tk = {ledp['days'][i].year - 1: x for i, x in kr['pays']}; te = {K.TT(d).year - 1: -x for d, x in wd}
    # pre-tax engine: share of days with negative cash, and reason codes are not kept; exposure difference exact vs pre-tax by year
    xe = r['days'].exposure; xp = rp['days'].exposure
    rows = []
    for d in ye:
        y = d.year
        rows.append(dict(day=str(d.date()), kernel_A=round(float(A_k[d])), exact_A=round(float(A_e[d])), ratio=round(float(A_k[d] / A_e[d]), 4), pre_tax_W=round(float(ledp['W'][list(ledp['days']).index(d)])),
                         tax_kernel=round(tk.get(y, 0.)), tax_exact=round(te.get(y, 0.)), mean_abs_exposure_gap_pts=round(float((xe[xe.index.year == y] - xp[xp.index.year == y]).abs().mean() * 100), 2),
                         neg_cash_days_exact=int((r['days'].cash[r['days'].index.year == y] < -1e-9).sum())))
    out[f'{int(cap)}+{int(mo)}'] = rows
    for x in rows: print(f'{int(cap)}+{int(mo)}', x)
json.dump(out, open('/home/user/0.01/BTC_Bot_Live/research_V0.11/out/D2/D2_calibration_diagnostic.json', 'w'), indent=1)
REG.update(key, 'ran', note='post-run diagnostic, decides nothing')

# ---------------- part 2 (a separate script in the run)
PART2 = r'''
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/0.01/BTC_Bot_Live/research_V0.11'); sys.path.insert(0, '/tmp/claude-0/s/396923183262/scratchpad/d2dev')
import numpy as np, pandas as pd, json
import lib, lib_engine as LE, b_D2 as K
rows = [r for r in lib.register().T.rows() if str(r.get('name', '')).startswith('batch D2: post-run diagnostic') and r.get('status') == 'registered']
key = rows[-1]['key']; close = LE.engine_close(end=K.END)
base = K.deps_for(K.START, K.END, 25.); wd = []
for y in range(2014, 2025):
    e = f'{y}-12-31'; r = K.run_eng(key, K.START, e, 85., deps=[(d, x) for d, x in base if d <= K.TT(e)] + wd)
    o = K.tax_kernel(K.ledger_inputs(r, close), 'F20', 'FIFO', feedback=False, liquidate=False)
    if o['open_tax'] > 0: wd.append((K.TT(f'{y + 1}-01-01'), -o['open_tax']))
re_ = K.run_eng(key, K.START, K.END, 85., deps=base + wd); rp = K.run_eng(key, K.START, K.END, 85., deps=base)
ledp = K.ledger_inputs(rp, close); kr = K.tax_kernel(ledp, 'F20', 'FIFO', keep_path=True)
A_k = pd.Series(kr['A'], index=ledp['days']); A_e = re_['days'].value
ratio = (A_k / A_e); jump = ratio.pct_change().abs()
big = jump[jump > .004]
print('days with |ratio change| > 0.4%:'); print(big.round(4).to_string())
for d in big.index[:6]:
    w = slice(d - pd.Timedelta(days=2), d + pd.Timedelta(days=1))
    print('---', d.date())
    print(pd.DataFrame(dict(pre_W=rp['days'].value[w].round(0), pre_x=rp['days'].exposure[w].round(3), pre_cash=rp['days'].cash[w].round(0), ex_W=re_['days'].value[w].round(0),
                            ex_x=re_['days'].exposure[w].round(3), ex_cash=re_['days'].cash[w].round(0), m=(A_k[w] / rp['days'].value[w]).round(4), ratio=ratio[w].round(4))).to_string())
    for nm, r in (('pre', rp), ('exact', re_)):
        L = r['L']; L = L[(L.day >= d - pd.Timedelta(days=2)) & (L.day <= d)]
        print(nm, L[['day', 'track', 'side', 'price', 'btc']].assign(usd=lambda x: (x.price * x.btc).round(0)).to_string(index=False))
'''
# ---------------- development neutral checks (a separate script, run before the registered run)
DEV_NEUTRAL = r'''
"""D2 development: neutral checks of the engine wrapper on real data (differences and run times only; no arm or benchmark value)"""
import sys, time, os; sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/0.01/BTC_Bot_Live/research_V0.11')
import lib, b_D2 as K
prereg = lib.check_prereg()
REG = lib.register()
key = REG.register('infrastructure', 'batch D2: development neutral checks of the D2 engine wrapper (share switch, cut at the window end) vs lib_engine.run on real data, and run times; only differences and times printed',
                   dict(batch='D2', purpose='development neutral checks', prereg=prereg), (K.START, K.END), K.code_files(), kind='research')
print('dev key', key[:16])
for kw in (dict(), dict(monthly=25.), dict(capital=1000.), dict(share=0.), dict(start='2016-05-01', end='2021-04-30')):
    t0 = time.time(); c = K.neutral_check(key, **kw); print(kw, 'max_abs_diff', c['max_abs_diff'], 'same_days', c['same_days'], 'ledger_rows_equal', c['ledger_rows_equal'], round(time.time() - t0, 1), 's')
t0 = time.time(); r = K.run_eng(key, K.START, K.END, 85.); print('one full run_eng', round(time.time() - t0, 2), 's')
t0 = time.time(); r = K.run_eng(key, '2016-05-01', '2021-04-30', 85.); print('one 5-year run_eng', round(time.time() - t0, 2), 's')
t0 = time.time(); r = K.run_eng(key, K.START, K.END, 85., drift=True, share=0.); print('one drift/v7z run', round(time.time() - t0, 2), 's')
'''
