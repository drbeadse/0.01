"""research_V0.12 design input (tf28.md): candle counts per frame and window from DATE ARITHMETIC ONLY.
Reads no price, no return, no volume: only tf28's calendar (cid, bounds, LEN_MIN, nests) and the store's first and last minute, which are
passed in as constants (read from histstore.Store.span()/first_min()/last_min() on 2026-12-22 and written in tf28.md section 2).
A candle counts in a window when [t0, t1) lies wholly inside the window [a, b) (minutes, UTC). Output: tf28_counts.json beside this file."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app'))
import tf28 as TF

FIRST_MIN = 21894517            # 2011-08-18 12:37 UTC, the store's first minute
LAST_MIN = 29946523             # 2026-12-09 04:43 UTC, the store's last minute
def em(s): return int(np.datetime64(s, 'm').astype(np.int64))
END = LAST_MIN + 1
W = dict(S0=(em('2011-08-18T00:00'), em('2014-01-01T00:00')), S1=(em('2014-01-01T00:00'), em('2022-01-01T00:00')),
         S1i=(em('2018-01-01T00:00'), em('2022-01-01T00:00')), S2=(em('2022-01-01T00:00'), em('2025-12-09T00:00')),
         S3=(em('2025-12-09T00:00'), em('2026-12-09T00:00')), ALL=(FIRST_MIN, END),
         CEX_fit=(em('2024-09-30T00:00'), em('2025-07-01T00:00')), CEX_held=(em('2025-07-01T00:00'), em('2025-12-09T00:00')),
         BIN_S1=(em('2017-08-17T00:00'), em('2022-01-01T00:00')))
FWD = dict(FV365=365 * 1440, FV730=730 * 1440)


def count(name, a, b):
    a = max(a, FIRST_MIN); b = min(b, END)
    if b <= a: return 0
    k0 = int(TF.cid(np.array([a]), name)[0]); k1 = int(TF.cid(np.array([b - 1]), name)[0])
    ks = np.arange(k0, k1 + 1, dtype=np.int64); t0, t1 = TF.bounds(name, ks)
    return int(((t0 >= a) & (t1 <= b)).sum())


def phases(name):
    """phase grid fixed for PREREG-2 (tf28.md 4.3): the number of distinct anchors of the frame's candle grid that the pooled statistic uses"""
    L = TF.LEN_MIN[name]; k = TF.kind(name)
    if name == '1m': return 1
    if k == 'min' and L <= 60: return L // 5 if L > 5 else 5        # 5-minute steps up to 1h (5m: 1-minute steps)
    if k == 'min': return L // 60                                     # hourly steps 2h-12h
    if name == '1d': return 24                                        # hourly steps
    if k == 'day': return int(L // 1440)                              # day steps 2d, 3d
    if k == 'week': return int(L // 1440)                             # day steps 1w-3w
    return None                                                       # months and years: calendar only, plus daily-start rolling windows


out = {}
for n in TF.NAMES:
    r = dict(len_min=TF.LEN_MIN[n], kind=TF.kind(n), group=next(g for g, ns in ((0, TF.NAMES[:5]), (1, TF.NAMES[5:12]), (2, TF.NAMES[12:15]), (3, TF.NAMES[15:18]), (4, TF.NAMES[18:22]), (5, TF.NAMES[22:])) if n in ns),
             parents=list(TF.parents(n)), children=list(TF.children(n)), phases=phases(n))
    for w, (a, b) in W.items():
        r[w] = count(n, a, b); r[w + '_neff'] = round(TF.n_eff(min(b, END) - max(a, FIRST_MIN), n), 1)
    for w, span in FWD.items(): r[w] = round(span / TF.LEN_MIN[n], 1)
    EN = {'נמדד': 'measured', 'מדווח בלבד': 'descriptive', 'לא הוכרע': 'undecided'}
    r['label_S1'] = EN[TF.sample_verdict(r['S1'])]; r['label_S2'] = EN[TF.sample_verdict(r['S2'])]; r['label_S1i'] = EN[TF.sample_verdict(r['S1i'])]
    out[n] = r
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tf28_counts.json')
json.dump(dict(note='date arithmetic only; no prices read', windows={k: [str(np.datetime64(a, 'm')), str(np.datetime64(b, 'm'))] for k, (a, b) in W.items()}, frames=out), open(p, 'w'), indent=1)
hdr = ['frame', 'ph', 'S0', 'S1', 'S1i', 'S2', 'S3', 'ALL', 'CEXfit', 'CEXheld', 'FV365', 'FV730', 'lab S1i/S2']
print(' | '.join(hdr))
for n, r in out.items():
    print(' | '.join(str(x) for x in (n, r['phases'], r['S0'], r['S1'], r['S1i'], r['S2'], r['S3'], r['ALL'], r['CEX_fit'], r['CEX_held'], r['FV365'], r['FV730'], r['label_S1i'] + '/' + r['label_S2'])))
