"""Tests of batch MV0 (python3 -B tests_b/test_mv0.py): hand-made volatility, the cut before S3, both sides of the gate. Synthetic data only."""
import sys; sys.dont_write_bytecode = True
import os, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt
from bt import R, check, group, lib, load, run
import numpy as np, pandas as pd
import b_mv0 as V

DAYS = pd.date_range('2017-11-01', '2026-12-08', tz='UTC', freq='D')

def world(v):
    def build(ctx, folder):
        os.makedirs(os.path.join(folder, 'cache'), exist_ok=True)
        with open(os.path.join(folder, 'cache', 'I.pkl'), 'wb') as f: pickle.dump(dict(vol=pd.Series(v, index=DAYS), idx=DAYS), f)
    return build

def go(name, v, gates=None):
    to = bt.folder('mv0'); B = R.Batch(**{**V.BATCH.__dict__, 'worlds': {name: R.World(world(v), gates=V.OK if gates is None else gates)}}); c, s = run(B, '--dry', name, '--to', to); o = os.path.join(to, name, 'out', 'MV0')
    return c, s, o, (pd.read_csv(os.path.join(o, 'MV0_counts.csv')) if c == 0 else None)

def limits():
    MM = lib.snap('minmove'); H = lib.snap('harvest').Ladder; r = []
    for fee, fl in ((0., .003), (.0025, .008)): L = H(fee=fee); r += [abs(L.floor() - fl) < 1e-15, L.target(100., fl / 2 * .999, 2.) == 100. * (1 + fl), L.target(100., fl / 2 * 1.001, 2.) > 100. * (1 + fl)]
    check('the bot\'s own ladder: the floor decides exactly below floor / m', all(r)); L = H(); L.mfloor = .005; check('and the policy\'s floor below 0.25% a day', abs(L.target(100., .002499, 2.) - 100.5) < 1e-9 and L.target(100., .0026, 2.) > 100.51)
    check('a volatility of exactly floor / m does not count: both sides give the same target', V.count(pd.Series([.0025, .0015, .004], index=pd.date_range('2018-01-01', periods=3, tz='UTC')))[1]['days_floor_binds'] == 1)
    a = V.mv1_arms(); check('MV1: one arm and four counted variants at 1,000 USD, unseen, not a re-test (2.9)', len(a) == 5 and [x.kind for x in a] == ['test'] + ['variant'] * 4 and all(x.family == 'F-SLEEVE' and x.seen is False and x.retest_of is None and x.config['account'] == 1000 for x in a) and len({x.config['fill'] for x in a if x.config['fee'] == 0.}) == 4)

def counts():
    g = np.random.default_rng(1); v = g.uniform(.0005, .006, len(DAYS)); c, s, o, d = go('mix', v); prev = pd.Series(v, index=DAYS + pd.Timedelta(days=1)); ok = c == 0
    for w, a, b in (('S1i', '2018-01-01', '2021-12-31'), ('S2', '2022-01-01', '2025-12-08'), ('S1i+S2', '2018-01-01', '2025-12-08')):
        x = prev[a:b]
        for fl, lim in ((.3, .0015), (.5, .0025), (.8, .004)): y = d[(d.window == w) & (d.floor_pct == fl)].iloc[0]; ok &= y.days == len(x) and y.days_floor_binds == int((x < lim).sum())
    check('counts per window use the volatility of the previous engine close', ok, s.strip()[-200:]); x = prev['2018-01-01':'2025-12-08']; D = pd.read_csv(os.path.join(o, 'MV0_decisions.csv')).set_index(['decision', 'fee_pct'])
    tgt = lambda f: 1 + np.maximum(2 * x, f); y0, y25 = D.loc[('hv_target', 0.)], D.loc[('hv_target', .25)]
    check('the share that differs equals a comparison of the targets themselves', y0.differs == int((abs(tgt(.005) - tgt(.003)) > 1e-12).sum()) and y25.differs == int((abs(tgt(.005) - tgt(.008)) > 1e-12).sum()))
    check('days with the full difference and days with less add up', y0.by_the_largest == int((x < .0015).sum()) and y0.by_the_largest + y0.by_less == y0.differs and y25.by_the_largest == int((x < .0025).sum()) and y25.by_the_largest + y25.by_less == y25.differs)
    q = D.reset_index().set_index('decision'); check('the constant limits and the swing target', q.loc['missed_need'].share == 1 and round(q.loc['missed_need'].largest_difference_points, 6) == -.01 and round(q.loc['cost_gate'].largest_difference_points, 6) == -.05 and np.isnan(q.loc['swing_target'].share) and 'forward only' in q.loc['swing_target'].note)
    w = v.copy(); w[DAYS >= pd.Timestamp('2025-12-08', tz='UTC')] = 1e-6; w[DAYS < pd.Timestamp('2017-12-31', tz='UTC')] = 1e-6; c2, s2, o2, d2 = go('future', w); check('nothing after the close of 2025-12-07 or before the last of 2017 changes a number', c2 == 0 and d2.equals(d) and open(os.path.join(o, 'gate.json')).read() == open(os.path.join(o2, 'gate.json')).read())
    seen = []; cut = lib.s3_cut
    def spy(x, *a, **k): y = cut(x, *a, **k); seen.append((len(x), y.index.max())); return y
    lib.s3_cut = spy
    try: go('spy', v)
    finally: lib.s3_cut = cut
    check('the S3 rows of the cached series are cut before anything is computed', seen == [(len(DAYS), pd.Timestamp('2025-12-08', tz='UTC'))], seen)
    c3, s3, o3, d3 = go('gap', np.where(np.arange(len(v)) == 700, np.nan, v)); check('a day without a volatility is counted as missing, not as binding', list(d3.days_without_vol) == [1, 1, 1, 0, 0, 0, 1, 1, 1] and d3.days.max() == 2898)
    txt = ''.join(open(os.path.join(o, f), encoding='utf-8').read() for f in os.listdir(o)); check('outputs are English, and no volatility level is in them', txt.isascii() and not any(k in txt for k in ('mean', 'median', 'average')))

def gate():
    n = 2899; first = int(np.flatnonzero(DAYS == pd.Timestamp('2017-12-31', tz='UTC'))[0])
    for name, k, opens in (('at', 145, True), ('under', 144, False)):
        v = np.full(len(DAYS), .02); v[first:first + k] = .002; v[first + k:first + k + 900] = .003      # days that bind stage 0's floor at the 0.25% fee only do not count
        c, s, o, d = go(name, v); g = load(o, 'gate.json'); L = bt.lines(os.path.join(o, '..', '..', 'trials.jsonl')); m = [r for r in L if r['name'].startswith('MV1')]
        check(f'{k} of {n} days ({k / n:.4%}): MV1 {"opens" if opens else "stays closed"}', c == 0 and g['mv1_runs'] is opens and g['passed'] is True and g['mv1_keys_registered_by'] == ('HV' if opens else 'MV0'), g)
        if opens: check('open: MV1 is left to HV, nothing of it is registered here', not m)
        else: check('closed: MV1\'s five keys are registered and archived, with the reason', [r['status'] for r in m] == ['registered', 'archived'] * 5 or sorted(r['status'] for r in m) == ['archived'] * 5 + ['registered'] * 5, [r['status'] for r in m]); check('and the note says why', all(r['note'].endswith('not run: the policy does not bind') for r in m if r['status'] == 'archived'))
    c, s, o, d = go('tf0fail', np.full(len(DAYS), .02), gates={'TF0': dict(passed=False, stop_reason='not run: data defect')}); check('MV0 is not in the list that waits for a passed TF0: it runs', c == 0)
    m, h = R.Batch(**{**V.BATCH.__dict__}), bt.folder('mv0real'); bt.run_ok(m, h); c, s = run(m, home=h); check('a real run without a complete TF0 is refused', c == 2 and 'MV0 runs after TF0' in s and not os.path.exists(os.path.join(h, 'trials.jsonl')), s.strip())

for g in (limits, counts, gate): group(g)
bt.end()
