"""research_V0.11 batch B4: post-hoc descriptive sensitivity of B4.2's sleeve-level metrics (decides nothing; no simulation, no trial).

After fix round 1 the sleeve metrics of the decision rule exist under two definitions: the registered time-weighted index (flows out) and
the fix round's sleeve money (released cash at 0 return, the core's return on it left out). Both have a known distortion when a limit
moves cash to the core and back (B4_fix1.py docstring; RESULTS_B4.md, B4.2). This script adds the third natural definition, the sleeve's
money wherever it sits (V + the parked cash with the core's return on it), computed from the registered run's saved daily series
(out/B4/b42_daily.csv), so that the report can say whether the B4.2 keep decision depends on the definition. Written to
out/B4/B4_posthoc.json; labelled post hoc in the report."""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib_stats as LS

def main():
    x = pd.read_csv(os.path.join(HERE, 'out', 'B4', 'b42_daily.csv'), index_col=0); x.index = pd.to_datetime(x.index, utc=True)
    W = {'S1': ('2016-01-01', '2021-12-31'), 'S2': ('2022-01-01', '2025-12-08')}
    out = {}
    for C in ('85', '250', '1000'):
        for fk in ('f0', 'f25'):
            st = {}
            for nm in ('none', 'b', 'e', 'b_refresh'):
                S = (x[f'{C}|{fk}|{nm}|V'] + x[f'{C}|{fk}|{nm}|X'].fillna(0.)).dropna(); r = S.pct_change().dropna()
                for w, (a, b) in W.items():
                    rr = r[(r.index >= a) & (r.index <= b)].values
                    st[(nm, w)] = dict(cagr=LS.cagr(rr) * 100, maxdd=LS.maxdd(rr) * 100, cvar5=LS.cvar(rr) * 100)
            for nm in ('b', 'e', 'b_refresh'):
                for w in W:
                    n0, p0 = st[('none', w)], st[(nm, w)]
                    cut = 1 - abs(p0['maxdd']) / abs(n0['maxdd']) if n0['maxdd'] else None
                    out[f'{C}|{fk}|{nm}|{w}'] = dict(sleeve_none=n0, sleeve_policy=p0, cagr_cost_pts=n0['cagr'] - p0['cagr'], maxdd_cut=cut)
    json.dump(dict(label='post-hoc descriptive sensitivity (decides nothing): sleeve = V + parked cash with the core\'s return', cells=out),
              open(os.path.join(HERE, 'out', 'B4', 'B4_posthoc.json'), 'w'), indent=1)
    print('written', len(out))

if __name__ == '__main__':
    main()
