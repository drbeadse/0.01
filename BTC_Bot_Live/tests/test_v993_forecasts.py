"""9.9.3 batch C4 (audit v9.9.1 R6, v3 Q9/Q10, v2 stage 3.4/4.1/4.2): forecast display upgrades, shadow only (no order reads them).
R53 graded on its own horizon (reproducing audit_v991/evidence/rmt.py first), the R53 band by volatility tercile, R62 with a rolling
calibration, nested bands across horizons, predlog's PIT / CRPS / conditional coverage / overlap-aware SE, and the learner without the
on-chain columns after the frozen file ends."""
import sys, os, tempfile, json, ast, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import rangemodel as RG, horizons as HZ, predlog as PL
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:400]); (None if cond else fails.append(name))
R0, H0, P0 = dict(RG.SAFE), dict(HZ.SAFE), dict(PL.SAFE)
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app')

# ---- 1. R6: R53's live grade on the band's own horizon (audit_v991/evidence/rmt.py)
rng = np.random.default_rng(1); n = 60 * 24 * 460
ix = pd.date_range('2024-01-01', periods=n, freq='1min', tz='UTC'); c = pd.Series(30000 * np.exp(np.cumsum(rng.normal(0, .0008, n))), index=ix); m = pd.DataFrame(dict(close=c))
def run_live(at_on):
    RG.SAFE.update(at_horizon=at_on, tercile=False); R = RG.Ranges(tempfile.mkdtemp())
    for i in range(n - 60 * 24 * 30, n - 60 * 6, 60): R.record(RG.hourly(m.iloc[:i + 5]), at=ix[i + 4])     # live: minutes HH:00..HH:04 of the new hour
    return R
mc_ = c.copy(); close_at = lambda ts: (lambda v: None if v is None else float(v))(mc_.get(pd.Timestamp(ts).floor('min')))
R = run_live(False); g_old = R.grade(RG.hourly(m))['1h']
rows = [r for r in R.rows() if r['h'] == 1]; true = np.mean([r['q10'] <= c.get(pd.Timestamp(r['t']) + pd.Timedelta(minutes=4) + pd.Timedelta(hours=1)) <= r['q90'] for r in rows]) * 100
check(f'9.9.2 reproduced: the live grade reports {g_old["band80_pct"]}% for bands whose true 1-hour coverage is {true:.1f}% (graded about 1h55m later)', g_old['band80_pct'] < true - 8, (g_old, true))
RG.SAFE.update(R0); R = run_live(True); RG.SAFE.update(R0); g_new = R.grade(RG.hourly(m), close_at)['1h']
check(f'9.9.3: with "at" and the minute closes the grade is the true coverage ({g_new["band80_pct"]}% vs {true:.1f}%)', abs(g_new['band80_pct'] - true) < .2 and g_new['n'] == len(rows), (g_new, true))
check('9.9.3: every recorded band keeps the minute of its price', all(r.get('at') for r in R.rows()))
Hh = HZ.Horizons(tempfile.mkdtemp(), clock=lambda: ix[-1].timestamp()); gh = Hh.grade(close_at, r53_rows=R.rows())
check(f'9.9.3: the horizons page grades R53 from the same minute: {gh[60]["R53"]["coverage"]}%', abs(gh[60]['R53']['coverage'] - true) < .2, gh.get(60))
check('9.9.3: and with the miss clustering and an overlap-aware SE', 'cond' in gh[60]['R53'] and gh[60]['R53']['coverage_se'] is not None and gh[60]['R53']['cond'].get('p_ind') is not None, gh[60]['R53'])

# ---- 2. Q10: the band by volatility tercile
sg = np.abs(np.random.default_rng(2).normal(1, .3, 3000)); t_ = RG.vol_terciles(sg, 2000, yr=1000, min_n=500)
bf = [min(2, int(np.mean(sg[i - 999:i] < sg[i]) * 3)) for i in range(2000, 3000)]
check('vol_terciles equals the brute-force percentile in the previous year', list(t_[2000:]) == bf, (list(t_[2000:2010]), bf[:10]))
rng = np.random.default_rng(5); H = 24 * 800; hix = pd.date_range('2024-01-01', periods=H, freq='1h', tz='UTC')
vol = np.where((np.arange(H) // 500) % 3 == 0, .012, .004)                      # stormy stretches a third of the time
shock = np.where(vol > .01, rng.standard_t(3, H) / math.sqrt(3), rng.normal(0, 1, H))   # fat tails only in the stormy hours
hc = pd.Series(30000 * np.exp(np.cumsum(vol * shock)), index=hix)
for k in range(H - 1, 0, -1):
    if vol[k] > .01 and vol[k - 200] > .01: break
hc_s = hc.iloc[:k + 1]; b0 = RG.bands(hc_s); bt = RG.bands_tercile(hc_s)
check('9.9.3: in a stormy stretch the tercile band uses the high tercile\'s own pool', bt and bt[1]['tercile'] == 2 and bt[1]['pool'] >= 500, bt)
z = lambda b: math.log(b['q90'] / b['q10']) / (b['sigma_pct'] / 100)
check('9.9.3: ... and follows that tercile\'s own distribution (t(3) shocks there: narrower 10-90 in sigma units than the pooled R53)', z(bt[1]) < z(b0[1]) - .1, (z(bt[1]), z(b0[1])))
Rt = RG.Ranges(tempfile.mkdtemp()); Rt.record(hc_s, at=hc_s.index[-1]); rt_ = Rt.rows('t')
check('9.9.3: the tercile band is recorded beside R53 (log_t.jsonl, model R53t) and is in the view', rt_ and rt_[0]['model'] == 'R53t' and 'now_t' in Rt.view(hc_s) and RG.RESEARCH_T['1h']['terciles_2022'])

# ---- 3. R62 with a rolling calibration
mi = pd.date_range('2025-01-01', periods=1440 * 400, freq='1min', tz='UTC'); cc = 50000 * np.exp(np.cumsum(np.random.default_rng(7).normal(0, .0006, len(mi))))
q = HZ.rolling_q(cc, mi, horizons=(60, 240, 1440))
check('9.9.3: on a constant-volatility path the rolling quantiles are near the normal +-1.28', all(abs(q[h][0] + 1.2816) < .12 and abs(q[h][1] - 1.2816) < .12 for h in q) and set(q) == {60, 240, 1440}, q)
b_fixed = HZ.bands(50000., .0006, (60,)); b_roll = HZ.bands(50000., .0006, (60,), q=q)
check('9.9.3: bands(q=...) uses the rolling quantiles (the fixed 2017 ones are narrower at 1 hour)', b_roll[60]['width_pct'] > b_fixed[60]['width_pct'], (b_roll, b_fixed))
Hr = HZ.Horizons(tempfile.mkdtemp()); vv = Hr.view(50000., .0006, None, q_roll=q)
check('9.9.3: the horizons view shows R62r beside R62', 'R62r' in vv['rows'][3]['now'] and vv['q_roll'] and 'R62r' in HZ.MODELS, vv['rows'][3]['now'])

# ---- 4. nested bands across horizons (N11)
rng = np.random.default_rng(3); viol = 0
for _ in range(300):
    bb = {h: dict(lo=50000 * (1 - rng.uniform(.001, .05)), hi=50000 * (1 + rng.uniform(.001, .05))) for h in (60, 240, 1440, 10080)}
    nb = HZ.Horizons.nest(bb); viol += HZ.Horizons.violations(nb)
    assert all(nb[h]['lo'] <= bb[h]['lo'] + .006 and nb[h]['hi'] >= bb[h]['hi'] - .006 for h in bb)
check('9.9.3: 0 violations after nesting on 300 random sets (each band only widened)', viol == 0, viol)
check('violations() counts a longer band that does not contain a shorter one', HZ.Horizons.violations({60: dict(lo=90, hi=110), 240: dict(lo=95, hi=120)}) == 1)

# ---- 5. predlog: conditional coverage, overlap-aware SE, PIT, CRPS (stage 3.4)
rng = np.random.default_rng(11); hits = (rng.random(3000) < .8).astype(float); cc_ = PL.cond_coverage(hits, .8)
check(f'iid hits with 80% coverage: {100 - cc_["miss_pct"]:.1f}% inside (77-83), independence not rejected (p {cc_["p_ind"]})', 77 <= 100 - cc_['miss_pct'] <= 83 and cc_['p_ind'] > .01, cc_)
runs = np.ones(3000); k = 0
while k < 3000: k += int(rng.integers(5, 30)); runs[k:k + 3] = 0; k += 3
cr = PL.cond_coverage(runs[:3000], .8)
check(f'misses in runs: P(miss after miss) {cr["p_miss_after_miss"]}% and independence rejected', cr['p_miss_after_miss'] > 50 and cr['p_ind'] < .001, cr)
y = rng.normal(0, 1, 4000); s30 = np.convolve(y, np.ones(30), 'valid'); ins = (np.abs(s30) <= 1.2816 * math.sqrt(30)).astype(float)
se_nw = PL.se_overlap(ins, 29); se_iid = PL.se_overlap(ins, 0)
check(f'overlapping 30-day outcomes: the overlap-aware SE ({se_nw*100:.2f} pts) is several times the i.i.d. one ({se_iid*100:.2f})', se_nw > 3 * se_iid, (se_nw, se_iid))
yy = rng.normal(0, 1, 5000); pt = PL.pit_bins(yy, np.full(5000, -1.2816), np.zeros(5000), np.full(5000, 1.2816), .8)
check(f'PIT of an honest band: {pt["observed"]} against {pt["expected"]}', pt['gap'] < 1.5, pt)
pb = PL.pit_bins(yy + .8, np.full(5000, -1.2816), np.zeros(5000), np.full(5000, 1.2816), .8); check('PIT of a biased band shows the bias', pb['gap'] > 8 and pb['observed'][3] > 25, pb)
qs = lambda mu, s: {.1: np.full(5000, mu - 1.2816 * s), .5: np.full(5000, mu), .9: np.full(5000, mu + 1.2816 * s)}
c_ok, c_wide, c_bias = PL.crps_q(yy, qs(0, 1)), PL.crps_q(yy, qs(0, 3)), PL.crps_q(yy, qs(1, 1))
check(f'CRPS (from quantiles): honest {c_ok:.3f} < too wide {c_wide:.3f} and < biased {c_bias:.3f}', c_ok < c_wide and c_ok < c_bias)
h_ = tempfile.mkdtemp(); os.makedirs(h_ + '/state'); days = pd.date_range('2025-01-01', periods=200, freq='D'); rows_ = []
for i, d in enumerate(days):
    yv = 1 + rng.normal(0, .05); rows_.append(dict(key=f'mc30_{d.date()}', kind='mc', made=str(d.date()), due=str((d + pd.Timedelta(days=30)).date()), h=30, lo=.936, hi=1.064, p=1., prob=80, ref=1000., y=yv, outcome=float(.936 <= yv <= 1.064)))
    rows_.append(dict(key=f'dir7_{d.date()}', kind='dir', made=str(d.date()), due=str((d + pd.Timedelta(days=7)).date()), h=7, p=.55, ref=1000., y=1., outcome=float(rng.random() < .5)))
pd.DataFrame(rows_).reindex(columns=PL.COLS).to_csv(h_ + '/state/predictions.csv', index=False); sm = PL.summary(h_)
mcr = sm['mc'][0]; dr = sm['dir'][0]
check('predlog.summary: mc rows carry PIT, CRPS, the conditional coverage and an overlap-aware SE (lag 29)', mcr.get('pit') and mcr.get('crps') is not None and mcr.get('cond', {}).get('p_ind') is not None and mcr['overlap_lag'] == 29 and mcr['coverage_se'] > 0, mcr)
check('predlog.summary: dir rows carry the Brier SE with the overlap of 7-day forecasts', dr.get('brier_se') and dr['overlap_lag'] == 6, dr)
PL.SAFE['metrics'] = False; sm0 = PL.summary(h_); PL.SAFE.update(P0)
check('switch off: the 9.9.2 summary (no new fields)', 'pit' not in sm0['mc'][0] and 'brier_se' not in sm0['dir'][0])

# ---- 6. learner: no on-chain columns after the frozen file ends (E4 c)
src = open(os.path.join(app, 'learner.py'), encoding='utf-8').read(); tree = ast.parse(src); ns = dict(pd=pd, np=np)
for nd in tree.body:
    if isinstance(nd, ast.FunctionDef) and nd.name in ('oc_end', 'quarter_cut', 'invalidate'): exec(compile(ast.Module([nd], []), 'learner.py', 'exec'), ns)
cm = pd.DataFrame(dict(CapMVRVCur=np.r_[np.ones(100), np.full(30, np.nan)]), index=pd.date_range('2026-02-12', periods=130, freq='D', tz='UTC'))
end = ns['oc_end'](cm); Q = pd.date_range(pd.Timestamp('2025-10-01', tz='UTC'), periods=5, freq='QS')
check('learner: the on-chain file\'s last day is the last valid value', str(end.date()) == '2026-05-22', end)
cut = [ns['quarter_cut'](a, b, end) for a, b in zip(Q[:-1], Q[1:])]
check('learner: quarters with days after it are fitted without the on-chain columns (Q2 2026 on), earlier ones unchanged', cut == [False, False, True, True], cut)
st = dict(done=[str(a.date()) for a in Q[:-1]], models={str(a.date()): {1: 'm'} for a in Q[:-1]}, oos={1: {pd.Timestamp('2026-04-05', tz='UTC'): 1, pd.Timestamp('2026-01-05', tz='UTC'): 2}})
nq = ns['invalidate'](st, end, Q, 'cut:x'); n2 = ns['invalidate'](st, end, Q, 'cut:x')
check('learner: the cache of those quarters is rebuilt once (and not again for the same file)', nq == 2 and n2 == 0 and st['done'] == ['2025-10-01', '2026-01-01'] and list(st['oos'][1].values()) == [2], (nq, n2, st))
check('learner: fit drops the on-chain columns, the output says so, and the engine keeps it', 'if drop_oc: use[OCI]=False' in src and "out['onchain']=" in src and "drop_oc=OC_CUT and quarter_cut(a_,b_,CM_LAST)" in src
      and "forecast_onchain=o.get('onchain')" in open(os.path.join(app, 'engine.py'), encoding='utf-8').read())

es = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: R53 bands keep the minute (record(hc,at=...)), graded with the minute closes, R53t and R62r reach the horizons view and are recorded',
      'rgm().record(hc,at=m.index[-1])' in es and 'rgm().grade(hourly_closes(),minute_close_at())' in es and "q_roll=r62_roll()" in es and "record_model('R62r'" in es and "(RGM,'forecasts'),(HZM,'forecasts'),(PLG,'forecasts')" in es)
print('passed all' if not fails else f'FAILED {len(fails)}: {fails}')
sys.exit(1 if fails else 0)
