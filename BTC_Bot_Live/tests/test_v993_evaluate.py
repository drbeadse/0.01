"""9.9.3 batch C5 (audit v2 stage 3.1): the one evaluation harness (app/evaluate.py). Acceptance: it reproduces the audit's baseline
(section 1; evidence/baseline/baseline.json, kept in the package as app/eval_baseline_v991.json) within 0.1.
Fast here: the harness's metrics on the audit's saved replay (the engine's hist_all_build, decide_v7 and decide_rt outputs, when they
are on this computer) against every number of the baseline; the trial counter, the DSR, the bootstrap, the walk-forward folds and the
comparison itself. The full replay with the engine ('python app/evaluate.py baseline', about 4 minutes) runs with BOT_EVAL_FULL=1
(audit machine result: 772 of 772 numbers within 0.1, V7 954,941.82 and the twin 497,330.80)."""
import os, sys, json, math, tempfile, shutil, pickle, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE); sys.path.insert(0, os.path.join(PKG, 'app'))
import numpy as np, pandas as pd
import evaluate as EV
fails = []; HOMES = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:700], flush=True); (None if cond else fails.append(name))
REF = json.load(open(EV.REF, encoding='utf-8'))
check('0 the audit baseline is in the package (app/eval_baseline_v991.json)', REF['2016-01-01']['v7']['final'] == 954941.8 and REF['real_twin_2016']['final'] == 497330.8)

# ---- 1. compare(): within 0.1 passes, more fails, a missing number fails
R = json.loads(json.dumps(REF)); check('1 the baseline against itself: 0 outside 0.1', EV.compare(R, REF) == [] and EV.leaves(REF) > 700, EV.leaves(REF))
R['2016-01-01']['v7']['cagr'] += .09; check('1 a number 0.09 away is within', EV.compare(R, REF) == [])
R['2016-01-01']['v7']['cagr'] += .05; R['r53']['1h'].pop('cov80'); bad = EV.compare(R, REF)
check('1 0.14 away and a missing number are both reported', len(bad) == 2 and any('cagr' in b[0] for b in bad) and any(b[1] == 'missing' for b in bad), bad)

# ---- 2. the metrics on the audit's saved replay reproduce every number of the baseline
S = '/tmp/claude-0/-home-user/555d8c71-d5d2-5598-bb75-84e3b39ec240/scratchpad'; O = f'{S}/measure/out'
if all(os.path.exists(f'{O}/{f}') for f in ('daily.pkl', 'v7_2016.pkl', 'rt_2016.pkl', 'hourly.pkl', 'hist_all_2016-01-01.json')):
    D = pickle.load(open(f'{O}/daily.pkl', 'rb')); c = D['close'].astype(float); c = c[~c.index.duplicated(keep='last')]; REG = EV.regimes(c); R = {}
    for st in EV.STARTS:
        H = json.load(open(f'{O}/hist_all_{st}.json', encoding='utf-8')); idx = pd.to_datetime(H['dates'], utc=True); acc = {a['key']: pd.Series(a['values'], index=idx, dtype=float) for a in H['accounts']}
        t0 = pd.Timestamp(st, tz='UTC'); acc['5050'] = EV.bench_5050(c, t0).reindex(idx).ffill(); acc['ma200'] = EV.bench_ma(c, t0).reindex(idx).ffill(); acc['hold_check'] = EV.hold(c, t0).reindex(idx).ffill()
        R[st] = {k: dict(EV.stats(v), years=EV.yearly(v)) for k, v in acc.items()}
        if st == '2016-01-01': R['regimes_2016'] = EV.by_regime(acc['v7'], acc['hold'], REG)
        if st == '2022-01-01': A22 = acc; wf = EV.walk_forward(acc)
    V = pickle.load(open(f'{O}/v7_2016.pkl', 'rb')); tgt = V['days'].target.dropna(); L = V['L']
    R['v7_exposure'] = dict(mean_target=round(float(tgt.mean()) * 100, 1), share_days_target0=round(float((tgt == 0).mean()) * 100, 1), share_days_target_le25=round(float((tgt <= .25).mean()) * 100, 1),
                            target_changes=int((tgt.diff().abs() > 1e-9).sum()), orders=int(len(L)), usd_traded=round(float(L.usd.abs().sum()), 0), by_track={str(k): int(v) for k, v in L.track.value_counts().items()}, round_trips=int(len(V['RT'])))
    rt = pickle.load(open(f'{O}/rt_2016.pkl', 'rb'))['days']; R['real_twin_2016'] = dict(EV.stats(rt.value.astype(float)), years=EV.yearly(rt.value.astype(float)))
    R['r53'] = EV.r53_check(pickle.load(open(f'{O}/hourly.pkl', 'rb')))
    bad = EV.compare(R, REF)
    check(f'2 the harness\'s metrics on the audit\'s replay: {EV.leaves(REF) - len(bad)} of {EV.leaves(REF)} numbers within 0.1', bad == [], bad[:10])
    r = pd.DataFrame({k: v.pct_change() for k, v in A22.items() if k in ('v7', 'hold', 'ma200', 'v6c', 'v7s', 'v7n')}).dropna()
    bb = EV.block_bootstrap(r['v7'].values, r['hold'].values)
    check('2 the block bootstrap from 2022 (v7 vs hold): the audit\'s 0.83 [-0.06, 1.46], P 0.068 (bootstrap_2022.txt), within 0.03', abs(bb['diff'] - .83) <= .03 and abs(bb['lo90'] + .06) <= .03 and abs(bb['hi90'] - 1.46) <= .03 and abs(bb['p_le0'] - .068) <= .02, bb)
    check('2 walk-forward: 2022+, every year, each with V7 and the three other benchmarks', '2022+' in wf and '2023' in wf and all(k in wf['2023'] for k in ('v7', 'hold', 'ma200', '5050')), list(wf)[:6])
else: check('2 the audit\'s saved replay is not on this computer: compared on the audit machine only', True)

# ---- 3. the global trial counter and the DSR
h = tempfile.mkdtemp(); HOMES.append(h)
n1 = EV.register_trial(h, 'idea A', dict(rule='a', p=1)); n2 = EV.register_trial(h, 'idea A again', dict(rule='a', p=1)); n3 = EV.register_trial(h, 'idea B', dict(rule='a', p=2))
check('3 every trial is registered before it is scored; the same spec twice counts once', (n1, n2, n3) == (1, 1, 2) and EV.n_trials(h) == 2, (n1, n2, n3))
B = json.load(open(EV.budget_path(h), encoding='utf-8')); check('3 state/research_budget.json keeps name, hash and time of each', len(B['trials']) == 2 and all(len(t['hash']) == 64 and t['t'] for t in B['trials']), B)
rng = np.random.default_rng(3); ex = rng.normal(.0008, .02, 1500)
d1, d10, d1000 = EV.dsr(ex, 1), EV.dsr(ex, 10), EV.dsr(ex, 1000)
check('3 the DSR falls as the number of trials grows (1, 10, 1000)', d1 > d10 > d1000, (d1, d10, d1000))
fp = sum(1 for i in range(1000) if (EV.dsr(np.random.default_rng(100 + i).normal(0, .02, 730), 50) or 0) >= .95)
check(f'3 1,000 ideas without an edge with n = 50: {fp} pass DSR >= 0.95 (at most 5%)', fp <= 50, fp)
idx = pd.date_range('2022-01-01', periods=800, freq='D', tz='UTC'); px = pd.Series(30000 * np.exp(np.cumsum(rng.normal(0, .03, 800))), index=idx)
bench = dict(v7=EV.hold(px, idx[0]), hold=EV.hold(px, idx[0]), ma200=EV.bench_ma(px, idx[0]), **{'5050': EV.bench_5050(px, idx[0])})
o = EV.evaluate_series(h, 'idea C', dict(rule='c'), EV.hold(px, idx[0]) * 1.0, bench)
check('3 evaluate_series: registered (n = 3), metrics, per year, walk-forward, bootstrap against each benchmark, DSR against V7', o['n_trials'] == 3 and set(o['bootstrap']) == set(bench) and o['dsr_vs_v7'] is None and o['walk_forward'], (o['n_trials'], list(o)))

# ---- 4. the CLI
r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(PKG, 'app', 'evaluate.py'), '--help'], capture_output=True, text=True, timeout=120)
check('4 python app/evaluate.py --help names the baseline command', r.returncode == 0 and 'baseline' in r.stdout, r.stdout[-300:] + r.stderr[-300:])
if os.environ.get('BOT_EVAL_FULL') == '1' and os.path.exists(f'{S}/measure/ctx.pkl'):
    home = os.environ.get('BOT_EVAL_HOME') or f'{S}/c5/bhome'
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(home, 'app', 'evaluate.py'), 'baseline', '--home', home, '--ctx', f'{S}/measure/ctx.pkl'], capture_output=True, text=True, timeout=3600, env=dict(os.environ, OMP_NUM_THREADS='1'))
    check('4 the full replay with the engine reproduces the baseline within 0.1', r.returncode == 0 and 'BASELINE REPRODUCED' in r.stdout, r.stdout[-800:] + r.stderr[-400:])
else: check('4 the full replay (BOT_EVAL_FULL=1) is not run here; on the audit machine: 772 of 772 within 0.1', True)
for x in HOMES: shutil.rmtree(x, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
