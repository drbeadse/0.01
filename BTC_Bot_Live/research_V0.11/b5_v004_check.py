"""post-run descriptive validation: research V0.04 part B reproduced with its own conventions (events at D + 1 day + 5 min, half-spread
2.2 bp, maker 0, taker 0.25%, execlearn.study's 60/40 split), from the B5 event set. Changes no verdict."""
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/user/0.01/BTC_Bot_Live/research_V0.11')
import pickle, numpy as np, pandas as pd
import lib, b5_execution as B
XL = lib.snap('execlearn')
days = pickle.load(open(B.BENCH_FILE, 'rb'))['days']
ev = XL.events_from_v7(days, since='2022-01-01')
ev = [(t, s) for t, s in ev if t <= pd.Timestamp('2026-11-22 00:05', tz='UTC')]
m = lib.minutes('2021-12-01', '2026-12-10')[['open', 'high', 'low', 'close']]
out = {}
for nm, mk, tk in (('measured', 0., .0025), ('zero', 0., 0.)):
    r = XL.study(m, ev, maker=mk, taker=tk, half_spread=.00022)
    out[nm] = dict(n=r['n'], n_train=r['n_train'], n_test=r['n_test'], since=r['since'], until=r['until'],
                   train={k: r['train'][k]['mean_bp'] for k in ('now', 'm15', 'h1', 'h4')}, test={k: r['test'][k]['mean_bp'] for k in ('now', 'm15', 'h1', 'h4')},
                   maker_pct_test={k: r['test'][k]['maker_pct'] for k in ('m15', 'h1', 'h4')})
pub = json.load(open('/home/user/0.01/BTC_Bot_Live/research_V0.04/out/exec_study.json'))['measured']
out['published_measured'] = dict(n=pub['n'], since=pub['since'], until=pub['until'], train={k: pub['train'][k]['mean_bp'] for k in ('now', 'm15', 'h1', 'h4')},
                                 test={k: pub['test'][k]['mean_bp'] for k in ('now', 'm15', 'h1', 'h4')})
json.dump(out, open('/home/user/0.01/BTC_Bot_Live/research_V0.11/out/B5/B5_v004_reproduction.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
