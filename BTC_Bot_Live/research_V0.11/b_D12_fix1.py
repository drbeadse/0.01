"""research_V0.11 batch D12, fix round 1 (PREREG 2.14), run once after the registered D12 run (out/D12/D12.json).

(1) Bug that changes reported numbers (D-D12-7): b_D12.sharpe() and sharpe_rows() returned NaN for a series with zero variance. A Zarattini
    lookback that holds cash for a whole window has an all-zero return series, so its Delta-Sharpe was missing (2014: lookbacks 150, 250,
    360; S3: 250, 360), and with it G_S3 and its bootstrap SE. The convention fixed here: the Sharpe ratio of an all-zero series (cash, no
    cost) is 0; any other zero-variance series stays NaN. b_D12.py is not edited (its SHA-256 is in the registered key): the two functions
    are replaced in the module's namespace before D12.1 is rerun with the registered code, seeds and draws. D12.1 is registered again as a
    counted variant (2.9) and its result replaces the registered one in out/D12/D12.json (kept there under 'superseded'); every number
    that was not missing must come out identical (checked leaf by leaf). The decision rule is not touched. D12.1 reads S3 again, so one
    more vault_open is counted.
(2) Post-run descriptive check (registered as infrastructure, decides nothing; D-D12-8): the D12.4 excess over the constant-exposure
    benchmark is gross of costs (the entry fixes no cost model), and the board sources trade on hourly to daily grids. To let the
    labels be read, this computes for every D12.4 source its one-way turnover per year over the pre-S3 span (the sum of |exposure
    change| on the source's own decision grid / years; for V7ns and the range bid from the engine's daily exposure, a lower bound; for
    the crash-buy 2 x its trades a year; for the ladder (buys + sells) x 1/5 of the starting sleeve a year, an approximation; for the
    harvest from its daily lots value) and the break-even one-way cost per unit of turnover at which the span's excess would be 0
    (excess per year / turnover per year, in bp). The board calls come from the same code as the registered run (deterministic models)."""
import os, sys, json, time, math, shutil, copy
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '2'
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE
import b_D12 as M


def sharpe_fixed(r):
    r = np.asarray(r, float)
    if len(r) < 2: return np.nan
    s = r.std(ddof=1)
    if s > 0: return float(r.mean() / s * np.sqrt(365.))
    return 0. if np.all(r == 0) else np.nan

def sharpe_rows_fixed(R):
    m = R.mean(-1); s = R.std(-1, ddof=1); z = np.all(R == 0, -1)
    with np.errstate(invalid='ignore', divide='ignore'): return np.where(s > 0, m / s * np.sqrt(365.), np.where(z, 0., np.nan))

def leaves(x, p=''):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, f'{p}/{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, f'{p}[{i}]')
    else: yield p, x

def compare_old_new(old, new):
    """every leaf that was not missing in the registered result must be identical; report the leaves that were filled or changed"""
    a = dict(leaves(old)); b = dict(leaves(new)); filled = []; changed = []; mx = 0.
    for k in sorted(set(a) | set(b)):
        if k.startswith('/secs'): continue
        x, y = a.get(k, '<missing>'), b.get(k, '<missing>')
        if x is None or x == '<missing>':
            if y is not None and y != '<missing>': filled.append((k, x, y))
            continue
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool) and not isinstance(y, bool):
            d = abs(float(x) - float(y)); mx = max(mx, d)
            if d > 1e-12: changed.append((k, x, y))
        elif x != y: changed.append((k, x, y))
    return dict(n_leaves=len(set(a) | set(b)), n_filled=len(filled), n_changed=len(changed), max_abs_diff_existing=mx, filled=[list(f) for f in filled], changed=[list(c) for c in changed[:50]])

def turnover_check(P, res_old, key):
    """post-run descriptive: one-way turnover a year on each source's own grid over its pre-S3 span, and the break-even cost (bp)"""
    srcs = res_old['entries']['D12.4']['sources']; out = {}
    def be(nm, turn_yr):
        ex = srcs.get(nm, {}).get('span', {}).get('excess_yr')
        return dict(turnover_yr=turn_yr, excess_yr_pct=ex, breakeven_cost_bp=(ex / 100. / turn_yr * 1e4) if (ex is not None and turn_yr and turn_yr > 0) else None,
                    label=srcs.get(nm, {}).get('label'))
    # board sources: the same reconstruction as the registered run
    bd, _ = P.board(lib.T('2016-01-01'), M.S3END)
    for nm, s in bd.items():
        for Hn, tag in ((None, ''), (1, ' (next-call variant)')):
            g = s['grid'].astype(float); call = s['call'].reindex(g.index); H = s['H'] if Hn is None else Hn
            e = call.rolling(H, min_periods=1).mean()
            if s['shift']: e = e.shift(1)
            e = e.dropna(); sp = srcs.get(nm + tag, {}).get('span', {})
            if not sp.get('first'): continue
            e = e[(e.index >= lib.T(sp['first'])) & (e.index <= M.WEND + pd.Timedelta(days=1))]
            yrs = max((e.index[-1] - e.index[0]).total_seconds() / 86400 / 365., 1e-9)
            out[nm + tag] = dict(be(nm + tag, float(e.diff().abs().sum() / yrs)), grid=('hourly' if s['label'] == 'left' else '4-hour' if s['label'] == 'right' else 'daily'),
                                 decisions=int(call.notna().sum()))
    # engine sources (daily end exposure: a lower bound of the intraday turnover)
    V7 = M.strat_frame(P.bench('V7ns', 'cex0')); V7z = M.strat_frame(P.bench('v7z', 'cex0'))
    for nm, e in (('V7ns', V7.e), ('range-bid', V7.e - V7z.e)):
        e = M.wcut(e, (lib.T('2014-01-01'), M.WEND)); yrs = len(e) / 365.
        out[nm] = dict(be(nm, float(e.diff().abs().sum() / yrs)), grid='daily (engine end-of-day exposure; lower bound)')
    # sleeves
    D = P.minutes('2013-12-01', '2026-12-09'); i0 = D.idx('2014-01-01'); i1 = D.idx('2025-12-09'); X = D.exe_bitstamp()
    cb = LE.sleeve_crashbuy(D, i0, i1, fee=0., X=X, cap_usd=0., key=key); ld = LE.sleeve_ladder(D, i0, i1, fee=0., X=X, cap_usd=0., key=key)
    yrs = (i1 - i0) / 1440. / 365.
    out['crash-buy'] = dict(be('crash-buy', 2. * len(cb['trades']) / yrs), grid='minute (each trade in and out of the whole sleeve)', trades=int(len(cb['trades'])))
    out['ladder'] = dict(be('ladder', (ld['buys'] + ld['tp'] + ld['timeouts']) * .2 / yrs), grid='minute (lots of 1/5 of the starting sleeve; approximate)', buys=int(ld['buys']))
    del D
    HI = P.harvest_inputs()
    for C, nm in ((85., 'harvest-85'), (1000., 'harvest-1000 (ref)')):
        df, Dd = M.harvest(P, key, HI, C); Dd = M.wcut(Dd, (lib.T('2016-01-01'), M.WEND)); yrs = len(Dd) / 365.
        trd = (Dd.LV.diff().abs() / Dd.V).clip(upper=1.)          # day-level change in the lots' share (a lower bound)
        out[nm] = dict(be(nm, float(trd.sum() / yrs)), grid='daily lots value / sleeve value (lower bound)', buys=int(Dd.buys.sum()), sells=int(Dd.sells.sum()))
    return out

def main():
    t0 = time.time(); M.LOGF = os.path.join(M.OUTD, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot(); M.log('fix round 1 start; PREREG', pre[:16])
    p = os.path.join(M.OUTD, 'D12.json'); res = json.load(open(p))
    if res.get('fix1'): raise SystemExit('fix round 1 already applied')
    R = lib.register(); k0 = res['keys']['D12.1']; R.require(k0)
    files = M.code_files() + [os.path.abspath(__file__)]
    a, b = M.WINDOWS['D12.1']
    k1 = R.register('deterministic', M.NAMES['D12.1'] + ' (batch D12)', dict(M.CONFIG['D12.1'], fix='Sharpe of an all-zero (cash) series = 0 (D-D12-7)'), (str(a.date()), str(b.date())), files,
                    kind='variant', note='fix round 1 rerun (2.14): zero-variance Sharpe of a cash-only lookback')
    ki = R.register('infrastructure', 'batch D12 post-run descriptive check: one-way turnover and break-even cost of the D12.4 timing sources; decides nothing',
                    dict(sources='D12.4', span='pre-S3'), ('2014-01-01', str(M.WEND.date())), files, kind='research', note='after the registered D12 run; decides nothing')
    R.vault_open('D12 fix round 1'); M.log('registered D12.1 variant', k1[:16], 'infrastructure', ki[:16], '+ vault_open')
    M.sharpe = sharpe_fixed; M.sharpe_rows = sharpe_rows_fixed
    P = M.Real()
    new = M.run_D121(P, k1); new['secs'] = round(time.time() - t0, 1)
    old = res['entries']['D12.1']
    chk = compare_old_new({k: v for k, v in old.items() if k != 'secs'}, M.jsonable({k: v for k, v in new.items() if not k.startswith('_') and k != 'secs'}))
    M.log('D12.1 rerun: filled', chk['n_filled'], 'changed', chk['n_changed'])
    R.update(k1, 'ran', n=new['n'], note='fix round 1 rerun')
    st = 'passed' if new['decision'].startswith('slow tilt proposed') else 'failed'
    R.update(k1, st, n=new['n'], note=M.NOTES['D12.1'] + ' (fix round 1 rerun)')
    pd.DataFrame(new['_rows']).to_csv(os.path.join(M.OUTD, 'D12_1_lookbacks.csv'), index=False, float_format='%.6g')
    turn = turnover_check(P, res, ki); M.log('turnover check done')
    R.update(ki, 'ran', n=len(turn), note='post-run descriptive check written to out/D12/D12.json (post_run_turnover); decides nothing')
    res.setdefault('superseded', {})[f'D12.1|{k0[:16]}'] = old
    res['entries']['D12.1'] = M.jsonable({k: v for k, v in new.items() if not k.startswith('_')})
    res['keys_fix1'] = dict(D12_1=k1, infrastructure=ki)
    res['final_status']['D12.1'] = st
    res['fix1'] = dict(note='D-D12-7: Sharpe of an all-zero series = 0; D12.1 rerun as a counted variant; D-D12-8: post-run turnover check (infrastructure, decides nothing)',
                       compare_with_registered=chk, utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), secs=round(time.time() - t0, 1),
                       prereg_sha256_before=pre, prereg_sha256_after=lib.check_prereg(), bD12_sha256=lib.sha256_file(os.path.join(HERE, 'b_D12.py')))
    res['post_run_turnover'] = M.jsonable(turn)
    json.dump(res, open(p, 'w'), indent=1, default=str)
    M.log('fix round 1 finished', res['fix1']['secs'], 's')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    else: print('usage: b_D12_fix1.py run')
