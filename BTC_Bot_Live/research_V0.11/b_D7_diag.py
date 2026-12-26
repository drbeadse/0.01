"""research_V0.11 batch D7: post-run descriptive diagnostic of the D7.1 streams (written after the registered run of b_D7.py; it changes no
verdict, no label and no number of that run). It explains why both detector arms miss their false-alarm budgets: per stream, over the calm
hours of each window, the mean and SD of z, the lag-1 and summed (lags 1..24) autocorrelation, the shares of |z| beyond 3, 4 and 6 (Gaussian
0.27%, 0.0063%, 2e-7%), the largest |z| and the excess kurtosis. Counted as one 'variant' trial in family 'deterministic' (registered
before it runs). Output: out/D7/D7_1_diagnostics_posthoc.json."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, b_D7 as D

def acf(x, k):
    x = x - x.mean(); d = float(np.dot(x, x))
    return float(np.dot(x[:-k], x[k:]) / d) if d > 0 and len(x) > k else np.nan

def stats(z):
    z = z[np.isfinite(z)]
    if len(z) < 50: return dict(n=int(len(z)))
    a = [acf(z, k) for k in range(1, 25)]
    m = z.mean(); s = z.std(ddof=1)
    return dict(n=int(len(z)), mean=float(m), sd=float(s), acf1=a[0], acf_sum_1_24=float(np.nansum(a)), share_abs_gt3=float((np.abs(z) > 3).mean()),
                share_abs_gt4=float((np.abs(z) > 4).mean()), share_abs_gt6=float((np.abs(z) > 6).mean()), max_abs=float(np.abs(z).max()),
                excess_kurtosis=float(((z - m) ** 4).mean() / s ** 4 - 3))

def main():
    prereg = lib.check_prereg(); lib.check_snapshot()
    files = [os.path.join(HERE, f) for f in ('b_D7_diag.py', 'b_D7.py', 'lib.py', 'lib_stats.py')]
    REG = lib.register()
    key = REG.register('deterministic', 'D7.1-diag continuous_learning-H12V: post-run descriptive diagnostic of the stream statistics (batch D7)',
                       dict(batch='D7', arm='D7.1-diag', prereg=prereg), ('2024-09-30', '2026-12-09'), files, kind='variant',
                       note='post-run descriptive diagnostic, no decision, no label change')
    REG.require(key)
    S = D.Streams()
    held = np.asarray((S.hour_t >= D.FIT_END_X) & (S.hour_t < D.PRE_END_X))
    out = dict(prereg_sha256=prereg, key=key, windows={})
    for nm, m in (('fit', S.calm & S.fit), ('held_out', S.calm & held), ('pre_S3', S.calm & S.pre), ('S3', S.calm & S.s3)):
        out['windows'][nm] = {s: stats(S.Z[m, i]) for i, s in enumerate(D.STREAMS)}
    out['scale'] = S.scale
    REG.update(key, 'ran', note='post-run descriptive diagnostic, no decision')
    out['prereg_after'] = lib.check_prereg()
    json.dump(D.jsonable(out), open(os.path.join(D.OUTD, 'D7_1_diagnostics_posthoc.json'), 'w'), indent=1)
    print('wrote D7_1_diagnostics_posthoc.json')

if __name__ == '__main__':
    main()
