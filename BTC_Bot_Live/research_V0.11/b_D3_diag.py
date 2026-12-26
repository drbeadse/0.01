"""research_V0.11 batch D3: post-run descriptive diagnostics of the D3.4 standardized streams (decide nothing; not a trial; written after
the registered run and the fix round to explain the calibration miss). Moments, tail shares against the Gaussian, autocorrelation, and the
quarterly median CEX.IO spread, on the calm hours of the fit window, of all pre-S3 hours and of S3 (fix-round staleness). Output:
out/D3/D3_4_diagnostics_posthoc.json."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
from scipy.stats import norm
import lib, b_D3 as D3, b_D3_fix1 as F

def main():
    Q = D3.Quotes(); q = lib.cex_quotes(); Q.stale = F.stale_minutes(q).reindex(Q.grid).values.astype(float)
    H = D3.Hourly(Q); out = {}
    for nm, z in (('spread', H.zx), ('basis', H.zy)):
        for win, m in (('fit_calm', H.calm & H.fit), ('pre_calm', H.calm & H.pre), ('S3_calm', H.calm & H.s3)):
            x = z[m]; x = x[np.isfinite(x)]; xc = x - x.mean()
            out[f'{nm}/{win}'] = dict(n=len(x), sd=float(x.std()), kurt_excess=float((xc ** 4).mean() / (xc ** 2).mean() ** 2 - 3),
                                      share_gt3=float((np.abs(x) > 3).mean()), share_gt3p69=float((np.abs(x) > 3.686).mean()), gauss_gt3=float(2 * norm.sf(3)),
                                      gauss_gt3p69=float(2 * norm.sf(3.686)), acf1=float(np.corrcoef(x[:-1], x[1:])[0, 1]), acf24=float(np.corrcoef(x[:-24], x[24:])[0, 1]))
    sp = pd.Series(H.sp, index=Q.hour_t)
    out['median_hourly_spread_bp_by_quarter'] = {str(k.date()): float(v) for k, v in sp.resample('QS').median().items()}
    json.dump(out, open(os.path.join(D3.OUTD, 'D3_4_diagnostics_posthoc.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
