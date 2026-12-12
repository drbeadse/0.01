"""V0.04: two measurements on the real Bitstamp minutes (data/hist/btc.sqlite, read-only), no network, no key, no account data.
Nothing is chosen here, so there is no PREREG: each part applies a rule that already exists and was fixed before this ran.
  seed: where V8 (v7v) and the V7 control accounts (v7n, v7s, v6c) start in the loop when they are seeded: their last 380 history
        days against V7 with the loop's own Loop.vs_bench (the L3 window), from the same frozen calls the engine makes from 2016;
  exec: execlearn.study (its own 60/40 split: chosen on the first part, reported on the part it did not see) on the real V7 target
        changes since 2022, at the measured fee (maker 0%, taker 0.25%) and at the declared one (0.25% both), half spread 2.2 bp.
Usage: python research_V0.04/r_v004.py [seed] [exec]      Writes research_V0.04/out/."""
import os, sys, gzip, json, time
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(here)
sys.path.insert(0, os.path.join(ROOT, 'tests')); sys.path.insert(0, os.path.join(ROOT, 'app'))
os.environ['BOT_NO_CONTINUE'] = '1'
import histstore as HS
from eng993 import make_home, import_engine
OUT = os.path.join(here, 'out')
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def put(name, v):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, indent=1, default=str)


def engine_on_real_minutes():
    """a test home whose minute files are the store's minutes, and the engine's daily prep on them (as on the user's computer)"""
    home = make_home(dict(record=False, record_binance=False, record_cex=False, record_liq=False, verify_on_start=False, lab_on=False, eth=False, reconcile=False))
    S = HS.Store(HS.path_of(ROOT), ro=True); m = S.m1(); ts = m['em'] * 60; v = m['vs'] / 1e8; CH = 500000
    cols = lambda a, b: zip(ts[a:b].tolist(), m['o'][a:b].tolist(), m['h'][a:b].tolist(), m['l'][a:b].tolist(), m['c'][a:b].tolist(), v[a:b].tolist())
    with gzip.open(f'{home}/data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz', 'wt', compresslevel=1) as f:
        f.write('timestamp,open,high,low,close,volume\n')
        for i in range(0, len(ts), CH): f.write(''.join(f'{a},{b},{c},{d},{e},{g}\n' for a, b, c, d, e, g in cols(i, i + CH)))
    with open(f'{home}/data/updates/btcusd_bitstamp_1min_latest.csv', 'w') as f:
        f.write('timestamp,open,high,low,close,volume\n'); f.write(''.join(f'{a},{b},{c},{d},{e},{g}\n' for a, b, c, d, e, g in cols(len(ts) - 30, len(ts))))
    E = import_engine(home); E.tg_send = lambda t: None; E.tg = lambda t, *a, **k: None
    m0 = E.merge_base(E.load_base()); mm = E.merged(m0, int(m0.index[-1].timestamp()) + 60)
    pr = E.prep(mm, (mm.index[-1].floor('D') - pd.Timedelta(days=3)).strftime('%Y-%m-%d'))
    I_ = E.light_I(mm, pr); F_ = E.W4.forecast(I_['b5'], '1d'); log('minutes', len(mm), 'until', mm.index[-1])
    E.CUR.update(m=mm, pr=pr, I=I_, F=F_)          # what a cycle leaves for the daily jobs (v7_family_hist reads it)
    return home, E, mm, pr, I_, F_


def seed(home, E, mm, pr, I_, F_):
    import loop as LP
    val = lambda r: r['days']['value'].astype(float)
    v7 = val(E.decide_v7(mm, pr, '2016-01-01', I_, F_, hist=True)).iloc[-380:]; L = LP.Loop(home); out = {}
    for f_ in E.SEEDABLE_V7:
        s_ = E.v7_family_hist(f_).iloc[-380:]; vb = L.vs_bench(s_, v7, L.rules.get('window_days', 365)) or {}
        out[f_] = dict(days=len(s_), t=vb.get('t'), gap_pts=vb.get('gap_pts'), dd=vb.get('dd_pct'), bench_dd=vb.get('bench_dd_pct')); log(f_, out[f_])
    put('seed_standings.json', out)


def exec_(home, E, mm, pr, I_, F_):
    import execlearn as XL
    ev = XL.events_from_v7(E.decide_v7(mm, pr, '2016-01-01', I_, F_, hist=True)['days']); log('events', len(ev)); out = {}
    for nm, mk, tk in (('measured', 0., .0025), ('declared', .0025, .0025)):
        out[nm] = XL.study(mm, ev, maker=mk, taker=tk, half_spread=.00022); log(nm, out[nm].get('text'))
    put('exec_study.json', out)


if __name__ == '__main__':
    parts = [a for a in sys.argv[1:] if a in ('seed', 'exec')] or ['seed', 'exec']
    ctx = engine_on_real_minutes()
    if 'seed' in parts: seed(*ctx)
    if 'exec' in parts: exec_(*ctx)
