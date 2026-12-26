"""Batch DX-ST on synthetic data: the variance ratios against the formula written out, the wild bootstrap, the readings and the label for CMR, the returns, the wiring."""
import sys; sys.dont_write_bytecode = True
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt import R, lib, check, group, end, raises, folder
import contextlib, math, re
import numpy as np
import v12_worlds as VW
import b_dxst as B, b_dx_core as X

def slow(y, qs):
    """Lo and MacKinlay 1988 (overlapping returns, unbiased variances, the heteroskedasticity-robust z), from the formulas"""
    T = len(y); mu = y.mean(); s2 = ((y - mu) ** 2).sum() / (T - 1); out = []
    for q in qs:
        P = np.r_[0., np.cumsum(y)]; m = q * (T - q + 1) * (1 - q / T); vr = ((P[q:] - P[:-q] - q * mu) ** 2).sum() / m / s2; e = (y - mu) ** 2; d = [T * (e[j:] * e[:-j]).sum() / e.sum() ** 2 for j in range(1, q)]; th = sum((2 * (q - j) / q) ** 2 * d[j - 1] for j in range(1, q)); out.append((vr, math.sqrt(T) * (vr - 1) / math.sqrt(th)))
    return np.array(out).T

def ratios():
    g = np.random.default_rng(0)
    for n in (4100, 9000):
        y = g.standard_t(4, n) * np.exp(np.cumsum(g.standard_normal(n)) * .03) * 1e-3 + 2e-5; a = np.array(B.ratios(y, B.QS)); b = slow(y, B.QS); check(f'variance ratios and z are those of the formula written out ({n} returns)', np.abs(a / b - 1).max() < 1e-9, f'{np.abs(a / b - 1).max():.1e}')
    y = g.standard_t(4, 420768) * 1e-3; w = (y - y.mean()) ** 2; w /= w.sum(); vr, z = B.ratios(y, B.QS); ph = sum((2 * (12 - j) / 12) ** 2 * (w[j:] * w[:-j]).sum() for j in range(1, 12)); check('and at the real length no rounding error grows', abs(((vr[1] - 1) / z[1]) ** 2 / ph - 1) < 1e-9)
    e = g.standard_normal(60001); r = e[1:] - .3 * e[:-1]; f = e[1:] + .3 * e[:-1]; check('moves that turn back give ratios below 1, moves that go on above 1', (B.ratios(r, B.QS)[0][:3] < .8).all() and (B.ratios(f, B.QS)[0][:3] > 1.2).all()); q = B.ratios(np.zeros(5000), B.QS); check('a series without any move is undefined', np.isnan(q[0]).all() and np.isnan(q[1]).all())
    check('five horizons of 2.2: 15m, 1h, 4h, 1d, 1w in returns of 5 minutes', B.QS.tolist() == [lib.snap('tf28').LEN_MIN[h] // 5 for h in B.HORIZONS] and list(B.HORIZONS) == ['15m', '1h', '4h', '1d', '1w']); check('hourly returns are sums of twelve, their horizons in hours', np.allclose(B.hourly(np.arange(24.)), [66, 210]) and B.QH.tolist() == [lib.snap('tf28').LEN_MIN[h] // 60 for h in B.HOURLY])

def bootstrap():
    """short series with clusters of volatility: the share of false alarms at 5%"""
    g = np.random.default_rng(1); old = B.QS; B.QS = np.array([3, 12, 48]); n = 240; hit = np.zeros(2)
    try:
        for _ in range(n):
            h = np.repeat(np.exp(np.cumsum(g.standard_normal(20)) * .4), 100); y = h * g.standard_t(5, 2000); z = np.abs(B.ratios(y, B.QS)[1]).max(); hit += [B.p_value(z, B.bootstrap(y, g, 99, k).max(1)) <= .05 for k in ('normal', 'signs')]
        y = g.standard_normal(3001); y = y[1:] - .15 * y[:-1]; p = B.p_value(np.abs(B.ratios(y, B.QS)[1]).max(), B.bootstrap(y, g, 199, 'normal').max(1))
    finally: B.QS = old
    check('false alarms at 5% under clusters of volatility, both kinds of weights', (np.abs(hit / n - .05) < .04).all(), (hit / n).round(3).tolist()); check('a small reversal is found', p == .005, p); check('a p-value is never zero', B.p_value(9., np.zeros(99)) == .01 and B.p_value(0., np.zeros(99)) == 1.); check('a series without any move cannot depart', B.p_value(math.nan, np.zeros(99)) == 1.)

def readings():
    g = np.random.default_rng(2); N = np.abs(g.standard_normal((400, 5))); w = lambda z, h: dict(z=np.array(z, float), normal=N, signs=N, vr=np.ones(5), n=5, z_hourly=np.full(3, h), hourly=N[:, :3]); J = lambda a, b, h=0.: {k: v['departs'] for k, v in B.judge(dict(S1i=w(a, h), S2=w(b, h)))['readings'].items()}
    check('both windows far away: every reading', all(J([5] * 5, [-5] * 5, 5.).values())); check('one window far away: only the reading over any window', J([5] * 5, [0.] * 5) == {B.RULE: False, 'both windows': False, 'any window': True, 'both windows, random signs': False, 'both windows, hourly returns': False}); x = J([-6, 0, 0, 0, 0], [-6, 0, 0, 0, 0]); check('5-minute returns alone far away: the registered statistic departs, the rule does not', x[B.FIVE] and not x[B.RULE] and not x['both windows, hourly returns']); check('the label is the first reading', B.RULE == list(B.READINGS)[0])

def label():
    """the sentence for CMR from both entries"""
    gone = ('too small', 'upper reading', 'ruled out', 'rules out', 'nearly blind')
    g = np.random.default_rng(3); N = np.abs(g.standard_normal((400, 5)))
    for st, pdx, cmr, want in ((5., False, {}, 'yes'), (5., True, {}, 'yes'), (0., True, {}, B.ALONE), (0., False, {'CMR-4h R-up': 'passed', 'CMR-4h F-down': 'failed'}, 'no'), (0., None, {}, 'not known'), (5., None, {}, 'yes')):
        c = R.Ctx(B.BATCH, None, None, 1); c.gates = X.gates(pd=pdx); c.gates['CM']['cmr'] = cmr; c.gates['DX-PD']['volatility_after_falls'] = dict(S1i=dict(r=-.0421, level=.0317, pairs=35000, hours_left_out=3), S2=dict(r=None, level=None, pairs=0, hours_left_out=9)); w = lambda zh: dict(z=np.full(5, st), vr=np.full(5, .98), n=400000, normal=N, signs=N, z_hourly=np.full(3, zh), vr_hourly=np.ones(3), hourly=N[:, :3]); r = B.finish(c, dict(bootstrap=dict(S1i=w(st), S2=w(st)), returns=dict(r={}, roll=dict(S1i=6., S2=None), missing=0, without_trade=0))); ln = r.gate['label']
        check(f'DX-ST {"departs" if st else "does not"}, DX-PD {pdx}: {ln}', r.gate['structural_support'] == want and (': yes' in ln) == (st > 0)); t = r.files['DX-ST_RESULTS.txt']; check('  the text says it, names the passed arms or says that there are none', ln in t and ('CMR-4h R-up' in t if cmr else 'No arm of CMR passed' in t) and 'decides nothing' in t.split('\n')[0] and 'can be all of it' not in t)
        l = t.split('\n'); i = next(i for i, x in enumerate(l) if x.startswith('Label for CMR')); check('  the label names its strictness; right under it the registered statistic alone, yes or no per window, and DX-PD\'s; the size of the study once beside the shares', ('strict rule' in l[i] or want in ('not known', B.ALONE)) and l[i + 1].count(' yes (p' if st else ' no (p') == 2 and ('DX-PD' in l[i + 1]) == (pdx is not None) and 'planted structure' in l[i + 2] and '20 to 200 worlds of a kind' in l[i + 2] and 'each world with at most 199 random paths or draws' in l[i + 2] and 'covers weak leverage only' in l[i + 2] and 'one of the two departs in 0 of 420' in l[i + 2] and 'in worlds whose volatility does not cluster within the day; ' + X.CLUSTERED in l[i + 2] and r.gate['five_minutes_per_window'] == dict(S1i=st > 0, S2=st > 0))
        k = [x for x in l[i:] if x.startswith(('  a bounce between', '  a volatility that', '    What these two', '    Synthetic worlds'))]; two = len(k) == 4 and 'could do this without any structure;' in k[0] and 'S1i 6.00 bp, S2 no estimate, read from the prices; too low when the side of the last trade tends to persist, so it is no upper limit' in k[0] and X.BOUNCES + '; which kind of volatility the prices read here have is not measured)' in k[0] and 'could do this without any structure as well' in k[1] and f'{X.YARD}: S1i -0.042, S2 no estimate; {X.LEVEL}: S1i +0.032, S2 no estimate (pairs of hours: S1i 35000, S2 0); {X.NEAR_ZERO}.' in k[1] and X.YARD_WORLDS in k[2] and X.LEVEL_WORLDS in k[2] and X.FALLS in k[3]
        check('  DX-PD departs: the two causes without structure side by side, with their numbers and tables; it does not: Roll\'s number alone', two and (f"DX-PD departs {'as well' if st else 'alone'}." in t) and 'in 0 of 119 of the second (41 of them from day to day only):' in t if pdx else not k and sum('S1i 6.00 bp, S2 no estimate' in x and 'no upper limit' in x and 'decides no label' in x for x in l) == 1); check('  no sentence rules a cause out', not any(x in t for x in gone) and r.gate['roll_bounce_bp_to_each_side'] == dict(S1i=6., S2=None))
        check("  the screen shows the label and DX-ST's own result", r.summary == l[:len(r.summary)] and any(x.startswith('DX-ST d') and 'from a random walk' in x for x in r.summary) and all(any(x.startswith(f'  {k}: largest |z|') for x in r.summary) for k in X.WINDOWS) and any('returns of 1 hour over' in x for x in r.summary) and not any('variance ratio of 1 is' in x for x in r.summary))
        ph = B.p_value(st, N[:, :3].max(1)); check('  its last line is the one of the hourly returns, with both p-values', r.summary[-1] == f'  returns of 1 hour over 4h, 1d and 1w: p = {ph:.4f} in S1i and {ph:.4f} in S2.')
        m = [x for x in l if ': largest |z|' in x]; check('  a direction is named only with a small p; the ratio and p stay', len(m) == 2 and all('variance ratio 0.9800: ' in x and '; p = ' in x and ('the moves partly turn back (below 1)' in x) == (st > 0) and ('within chance' in x) == (st == 0) for x in m)); own = [x for x in l if '0 of 430' in x]; check("  beside DX-ST's own rule stands its own count under a bounce, not DX-PD's", len(own) == 1 and B.OWN in own[0] and X.CLUSTERED not in own[0] and 'at most 99 draws' in own[0])

def not_confirmed():
    g = np.random.default_rng(3); N = np.abs(g.standard_normal((400, 5))); c = R.Ctx(B.BATCH, None, None, 1); c.gates = X.gates(pd=False); w = dict(z=np.full(5, 5.), vr=np.full(5, .98), n=400000, normal=N, signs=N, z_hourly=np.full(3, .1), vr_hourly=np.ones(3), hourly=N[:, :3])
    r = B.finish(c, dict(bootstrap=dict(S1i=w, S2=w), returns=dict(r={}, roll=dict(S1i=6., S2=None), missing=0, without_trade=0))); check('5-minute returns depart, hourly returns do not: no departure, and the text says why', r.gate['departs'] is False and r.gate['by_reading'][B.FIVE] and r.gate['structural_support'] == 'no' and 'can be all of it' in r.files['DX-ST_RESULTS.txt']); check('the screen then ends with the line of the hourly returns and that reason', r.summary[-2].startswith('  returns of 1 hour over 4h, 1d and 1w: p = ') and r.summary[-1].endswith('the bounce between bid and ask can be all of it.'))
    check('the words of a direction: only when p is at most 0.05', [B.word(v, p) for v, p in ((.98, .05), (1.02, .05), (.98, .0501), (1.02, .9))] == ['the moves partly turn back (below 1)', 'the moves partly go on (above 1)', 'within chance', 'within chance'])
    keep = B.RULE; B.RULE = B.FIVE
    try: r = B.finish(c, dict(bootstrap=dict(S1i=w, S2=w), returns=dict(r={}, roll=dict(S1i=6., S2=None), missing=0, without_trade=0)))
    finally: B.RULE = keep
    d = {x['id']: x for x in r.deviations}['D-V12-DX-ST-2']['why']; pr = open(os.path.join(R.HERE, 'PREREG.md'), encoding='utf-8').read(); check('the deviation names the places of the run order, and they are there', 'section 1 ' in d and 'RUN-R of section 16' in d and '2.1' not in d and '**RUN-R (section 1, the run order).**' in pr and '\n**Run order** (' in pr[pr.index('## 1. Batches at a glance and run order'):pr.index('\n## 2')])
    check('the label follows the one name RULE', r.gate['departs'] is True and r.gate['rule'] == B.FIVE and r.gate['structural_support'] == 'yes' and B.READINGS[B.FIVE] in r.deviations[0]['what'])

def bounce():
    """Roll's estimate on a random walk with volatility clusters over the real span, with a bounce of 1, 3, 5 and 8 bp to each side; the sentences beside the label"""
    W = X.W; lc = W.minute_world(VW.words(7, 0, 0), X.AE, 0, .03, 0., W.profile('cos1.5'), .04, 0, .03, W.profile('cos1.5'))[0]; ok = np.ones(X.AE, bool); e = np.random.default_rng(1).integers(0, 2, len(lc)) * 2e-4 - 1e-4; r = {}
    for h in (0, 1, 3, 5, 8): r[h] = X.roll(lc + h * e, 0, ok)
    check('the estimate comes near the planted bounce', all(abs(v - h) < .12 * h + .1 for h in (1, 3, 5, 8) for v in r[h].values()), {h: {k: None if v is None else round(v, 2) for k, v in x.items()} for h, x in r.items()}); check('without a bounce it is small or there is none', all(v is None or v < .6 for v in r[0].values()))
    up = np.cumsum(np.convolve(np.random.default_rng(2).standard_normal(len(lc)), [1., .5], 'same')) * 1e-4; check('no estimate when moves go on', set(X.roll(up, 0, ok).values()) == {None})
    y = lc + 5 * e; y[X.A22 * 1440:] = lc[X.A22 * 1440:] + 1 * e[X.A22 * 1440:]; q = X.roll(y, 0, ok); a = X.A18 - 1; check('the windows apart, and the same from a later first day', q['S1i'] > 4 and q['S2'] < 1.5 and X.roll(y[a * 1440:], a, ok) == q)
    off = ok.copy(); off[X.A18:X.A18 + 700] = False; z = y.copy(); z[:(X.A18 + 700) * 1440 - 1] = 0.; check('days that TF0 removed do not count', X.roll(z, 0, off) == X.roll(y, 0, off) != q)
    g = np.random.default_rng(4); new = g.random(len(lc)) >= .5; new[0] = True; k = np.maximum.accumulate(np.where(new, np.arange(len(lc)), 0)); y = X.roll(lc + 5 * e[k], 0, ok); check('a side that persists makes the estimate too low: 5 bp with half of the sides kept reads 2.5', all(abs(v - 2.5) < .3 for v in y.values()), {k: round(v, 2) for k, v in y.items()})
    form = lambda q: re.sub(r'(S1i|S2) (no estimate|\d+\.\d+ bp)', r'\1 x', q); f = {k: dict(r=-.05, level=-.06, pairs=9, hours_left_out=0) for k in X.WINDOWS}; q = [dict(S1i=a, S2=b) for a in (None, .2, 1., 2.4, 3., 9.) for b in (None, .2, 1., 2.4, 3., 9.)]; check('one form of the sentence whatever the estimate reads, with a departure and without', len({form(X.causes(z, f)[0]) for z in q}) == 1 == len({form(X.bounce_line(z)) for z in q}) and form(X.bounce_line(q[8])) != X.bounce_line(q[8]))
    h = lambda q: re.sub(r'S1i \d+, S2 \d+\)', 'n)', re.sub(r'(S1i|S2) (no estimate|[+-]0\.\d{3})(?=[,; ])', r'\1 x', q)); q = [{k: dict(r=v, level=u, pairs=n, hours_left_out=0) for k in X.WINDOWS} for v in (None, -.2, -.07, .01, .3) for u, n in ((None, 0), (-.2, 80), (.004, 35000))]; check("and one of the two yardsticks', which rules nothing out", len({tuple(h(y) for y in X.causes(r[1], z)[1:]) for z in q}) == 1 == len({h(X.falls_line(z)) for z in q}) and all(X.NEAR_ZERO in X.causes(r[1], z)[1] and X.NEAR_ZERO in X.falls_line(z) and 'no limit either way: the worlds are synthetic' in X.falls_line(z) for z in q) and X.NEAR_ZERO == 'a value near zero does not rule this cause out')
    check('the table of the worlds: both kinds of volatility and a bounce that grows with it', X.BOUNCES == 'where the volatility changes from day to day only, 3 bp in both windows 0 of 30, in a repeat 2 of 16; 1 bp with 8 bp 0 of 40; 3 bp with 8 bp 5 of 40; 5 bp in both 5 of 8; 8 bp in both 8 of 8; 5 bp with half of the sides kept 9 of 20; 8 bp with 65% kept 20 of 20; where it also clusters within the day, 3 bp in both 8 of 8; 2.5 bp 6 of 6; 2 bp 2 of 8; 1.5 bp 0 of 6; 1 bp with 8 bp 0 of 6; 3 bp when the bounce grows with the volatility 0 of 8, with its square root 0 of 6')
    check('that of the volatility holds the cells of both checks, by its half-life', all(x in X.FALLS for x in ('correlation of 0.3 ', ': 0 or 1 of 12, depending on the random signs; 0.4: 8 of 12; 0.5: 12 of 12, all three with a half-life of the volatility of 2.3 hours;', 'with 35 minutes 0.3: 2 of 6, 0.5: 6 of 6; with 10 minutes 0.5: 3 of 3;', 'from day to day only, 0.4: 0 of 31, 0.7: 0 of 10;', '0.15 and 0.3: 0 of 14, 0.3 and 0.5: 1 of 20, 0.5 and 0.7: 8 of 8')))
    check('and the readings of the two yardsticks name the half-life they hold for', all(x in X.YARD_WORLDS for x in ('-0.07 at 0.3, -0.10 at 0.4 and -0.13 at 0.5 when a rise of the volatility has a half-life of 2.3 hours', 'near zero (35 minutes, 0.5: 0.00 to -0.04) or positive (10 minutes, 0.5: +0.12 to +0.15), although the rule departs there')) and all(x in X.LEVEL_WORLDS for x in ('-0.02 to -0.05 with a half-life of 10 minutes', '-0.11 to -0.16 with 35 minutes', '-0.13 to -0.16 with 2.3 hours', '-0.07 to -0.10 with 11.5 hours', '-0.015 to +0.017 without such a rise')) and X.YARD_WORLDS in X.READ and X.LEVEL_WORLDS in X.READ)
    check('no limit of a bounce that is small enough is left in the code', not hasattr(X, 'SMALL_BOUNCE') and not any(x in open(os.path.join(R.HERE, p), encoding='utf-8').read().lower() for p in ('b_dx_core.py', 'b_dxpd.py', 'b_dxpd_core.py', 'b_dxst.py') for x in ('too small', 'upper reading', 'nearly blind')))

@contextlib.contextmanager
def world(lc):
    old = X.C.minutes; seen = []
    def m(a, b): seen.append((a, b)); return dict(lc=lc, tr=np.ones(len(lc), bool), missing=0)
    X.C.minutes = m
    try: yield seen
    finally: X.C.minutes = old

def returns():
    n = (X.AE - X.A18 + 1) * 1440; lc = np.arange(n) * 1e-6; c = R.Ctx(B.BATCH, None, None, 1); c.gates = X.gates(pd=False)
    with world(lc) as seen: a = B.returns_(c)['r']; c.gates = X.gates(pd=False, years_removed_intraday=[2023]); b = B.returns_(c)['r']
    check('the minutes of S1i and S2 and the last close before them, nothing of 2025-12-09', seen[0] == (X.A18 - 1, X.AE)); check('288 returns a day, every one of 5 minutes', [len(a[k]) for k in a] == [1461 * 288, 1438 * 288] and np.allclose(np.r_[a['S1i'], a['S2']], 5e-6)); check('the days of a removed year are out', len(b['S1i']) == 1461 * 288 and len(b['S2']) == (1438 - 365) * 288)
    lc2 = lc.copy(); k = 1440 + (X.A22 - X.A18) * 1440; lc2[k:] += 1.; c.gates = X.gates(pd=False)
    with world(lc2): d = B.returns_(c)['r']
    check('a change after 2021 changes nothing in S1i', np.array_equal(a['S1i'], d['S1i']) and d['S2'][0] > 1)

def wiring():
    A = [a for a in B.ARMS if a.kind == 'test']; v = [a for a in B.ARMS if a.kind == 'variant']; check('one more counted key for all other readings together', [a.id for a in v] == [B.OTHER] and v[0].note.startswith('reading') and B.BATCH.planned == {'descriptive': len(A) + 1}); R._check_arms(B.BATCH, B.ARMS); check('one counted key in block 11', len(A) == 1 and A[0].kind == 'test' and A[0].block == '11' and A[0].family == 'descriptive' and A[0].name.startswith('DX-ST ')); check('no S3; after TF0, HV, CM and DX-PD', B.BATCH.s3 is False and B.BATCH.needs == ('TF0', 'HV', 'CM', 'DX-PD')); c = R.Ctx(B.BATCH, None, None, 1); check('the seed of 2.8', c.seed(X.ROW['DX-ST'], X.wtype(c)) == 20269225); c.gates = B.WORLDS['TF0-failed'].gates; check('without TF0 nothing runs', B.BATCH.blocked(c) == 'not run: data defect')
    h = folder('home'); code = R.main(B.BATCH, [], home=h); check('the real path is refused without a permission file', code == 2 and not os.path.exists(os.path.join(h, 'trials.jsonl'))); check('no raw call of a guarded function', not any(lib.audit_raw_calls(os.path.join(R.HERE, x), force=True) for x in ('b_dxst.py', 'b_dx_core.py')))
    f = folder('needs'); import bt; bt.run_ok(B.BATCH, f); code, t = bt.run(B.BATCH, home=f); check('with a permission but without the batches before it the run is refused', code == 2 and 'TF0' in t, t.strip()[-160:])


if __name__ == '__main__':
    GROUPS = (ratios, bootstrap, readings, label, not_confirmed, bounce, returns, wiring); want = sys.argv[1:]
    for g in GROUPS:
        if not want or g.__name__ in want: group(g)
    end()
