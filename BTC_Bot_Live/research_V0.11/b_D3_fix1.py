"""research_V0.11 batch D3, fix round 1 (2.14): rerun of D3.4 (both arms) after a library bug found after the registered run.

D-D3-9. lib.cex_quotes() computes the staleness column as (index.asi8 // 60e9) - (that value at the last change of either side), which
assumes a nanosecond index; under pandas 3.0.5 the quote index is datetime64[s], so every minute maps to minute 0 and stale_min is 0 on
every row (B1's report noted this in passing). D3.4's calm-hour definition reads staleness (L1a: a minute with staleness >= 15 min and
|g_bs| >= 40 bp), so the registered run's calm set never excluded an L1a hour; the calm set feeds the scale s of both streams, hence
the design (k, h, the e-CUSUM shifts), the realized ARL0, the planted delays and the historical alarm list. lib.py is not edited (batch L
owns it): stale_minutes() below is a corrected copy (minutes measured from Timedelta, so the index resolution does not matter). D3.1,
D3.2 and D3.3 never read staleness and are not rerun. Every D3.4 arm is rerun (2.14) and counted as a variant trial (2.9) under the
arm's own name; no second vault_open is added (2.9 counts one per batch that reads S3; the registered run already counted it).
Everything else is b_D3.py unchanged (imported, byte-identical to the registered run), same seeds and settings."""
import os, sys, json, time
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import b_D3 as D3

REGISTERED_B_D3_SHA = None          # filled in main(): the hash of b_D3.py at the fix run (must equal the registered run's code)

def stale_minutes(q):
    """corrected copy of lib.cex_quotes' staleness: minutes since the last change of either side's close (bid or ask), with minutes
    measured as Timedelta from the epoch (independent of the index resolution)"""
    em = ((q.index - pd.Timestamp('1970-01-01', tz='UTC')) // pd.Timedelta(minutes=1)).values.astype(np.int64)
    ch = (q.bid.diff() != 0) | (q.ask.diff() != 0); ch.iloc[0] = True
    last = pd.Series(np.where(ch.values, em, np.nan)).ffill().values
    return pd.Series(em - last, index=q.index)

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D3_fix1.py', 'b_D3.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

def main():
    D3._LOG[0] = os.path.join(D3.OUTD, 'run_log_fix1.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    run1 = json.load(open(os.path.join(D3.OUTD, 'D3.json')))
    D3.log('D3 fix round 1 start; PREREG', prereg[:16], '; b_D3.py', lib.sha256_file(os.path.join(HERE, 'b_D3.py'))[:12])
    REG = lib.register(); K = {}
    for arm, hyp, what in D3.ARMS:
        if not arm.startswith('D3.4'): continue
        cfg = dict(D3.arm_config(arm, prereg), fix='D-D3-9 corrected staleness (lib.cex_quotes stale_min is 0 under pandas 3)', run1_key=run1['keys'][arm])
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D3)', cfg, D3.WINDOW[arm], code_files(), kind='variant',
                              note='fix round 1: rerun of every D3.4 arm after D-D3-9 (lib.cex_quotes staleness is 0 under pandas 3; corrected copy in b_D3_fix1.py); counted (2.9, 2.14)')
    D3.log('registered', {k: v[:16] for k, v in K.items()})
    Q = D3.Quotes()
    q = lib.cex_quotes(); st = stale_minutes(q).reindex(Q.grid).values.astype(float)
    chk = dict(lib_stale_max=float(np.nanmax(Q.stale)), corrected_max=float(np.nanmax(st)), corrected_share_ge15=float(np.nanmean(st >= 15)),
               corrected_share_ge1=float(np.nanmean(st >= 1)))
    Q.stale = st
    D3.log('staleness corrected', chk)
    A34, R34 = D3.d34(Q, K); D3.log('D3.4 rerun done', round(time.time() - t0), 's')
    pd.DataFrame([dict(kind=r['kind'], tau=r['tau'], pre_s3=r['pre_s3'], **{f'{d}_{f}': r[d][f] for d in ('cusum', 'ecusum', 'fixed_l1c') if d in r for f in ('delay_h', 'confounded')}) for r in R34]).to_csv(
        os.path.join(D3.OUTD, 'D3_4_plants_fix1.csv.gz'), index=False)
    for arm in ('cusum', 'ecusum'):
        dd = A34['decision'][arm]; k = K[f'D3.4-{arm}']
        REG.update(k, 'ran', n=D3.D34_N_PLANT * 3); REG.update(k, 'passed' if dd['met'] else 'failed', n=D3.D34_N_PLANT * 3,
                   note=f"fix round 1 (supersedes run 1): ARL0 spread {dd['arl0_spread_years']:.3f} y, basis {dd['arl0_basis_years']:.3f} y; median delay 2x spread {dd['median_delay_spread_h']} h")
    res = dict(prereg_sha256=prereg, b_D3_sha256=lib.sha256_file(os.path.join(HERE, 'b_D3.py')), keys=K, staleness_check=chk, D34=A34,
               elapsed_s=time.time() - t0, prereg_after=lib.check_prereg())
    json.dump(D3.jsonable(res), open(os.path.join(D3.OUTD, 'D3_fix1.json'), 'w'), indent=1)
    D3.log('D3 fix round 1 done', round(time.time() - t0), 's')

if __name__ == '__main__':
    main()
