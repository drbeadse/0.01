"""Tests of batch TF0 (python3 -B tests_b/test_tf0.py): hand-made cases, an independent second computation of the concordance, and a short run of
the whole batch on an 80-day synthetic store. Synthetic data only."""
import sys; sys.dont_write_bytecode = True
import contextlib, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt
from bt import R, check, group, lib, load, run
import numpy as np, pandas as pd
import b_tf0 as T, v12_worlds as VW

D = lambda s: lib._day(s)

def declared():
    fam = {}
    for a in T.ARMS: fam[a.family] = fam.get(a.family, 0) + 1
    check('six checks, one reading key, seven archived arms', fam == {'deterministic': 7, 'F-VOL': 5, 'F-DIST': 2} and [a.id for a in T.ARMS if a.kind == 'variant'] == ['TF0.4-readings'], fam)
    tf = {a.id: a for a in T.ARMS if a.archived}
    check('the seven arms of batch TF carry the owner\'s note', len(tf) == 7 and {a.archived for a in tf.values()} == {"not run: owner's decision before any outcome was read"} and set(tf) == {'TFR-1h', 'TFR-2h', 'TFR-4h', 'TFR-12h', 'TFR-1d', 'TFB-2h', 'TFB-12h'})
    check('TFB is a seen re-test of B7.5, TFR is new', all(a.retest_of == 'B7.5' and a.seen for i, a in tf.items() if i[:3] == 'TFB') and all(a.retest_of is None and a.seen is False for i, a in tf.items() if i[:3] == 'TFR'))
    check('the registered limits', (T.NOTRADE_MAX, T.TIE_MAX, T.KAPPA_MIN, T.LAG_MAX, T.STALE_MIN, T.MOVE, T.CEX0, T.END) == (.05, .10, .8, 1., 15, .005, '2024-09-30', '2025-12-09'))

def census():
    t0 = D('2018-01-01') * 1440; em = np.arange(t0, t0 + 365 * 1440); fl = np.zeros(len(em), int); fl[:30000] = 1; fl[30000:30100] = 2; fl[30100:30150] = 3
    r = T.year_row(2018, em, fl, 0, D('2025-12-09') * 1440); check('flags of a full year', (r['without_a_trade'], r['repaired'], r['live'], r['missing']) == (30000, 100, 50, 0) and abs(r['share_without_a_trade'] - 30150 / 525600) < 1e-12 and abs(r['share_by_the_flag_alone'] - 30000 / 525600) < 1e-12 and r['removed_from_intraday'] is True)
    r = T.year_row(2018, em[30150:], fl[30150:], 0, D('2025-12-09') * 1440); check('a minute that the store does not hold has no trade either', r['missing'] == 30150 and r['removed_from_intraday'] is True)
    r = T.year_row(2018, em, np.r_[np.ones(26280, int), np.zeros(365 * 1440 - 26280, int)], 0, D('2025-12-09') * 1440); check('exactly 5% is not more than 5%', r['share_without_a_trade'] == .05 and r['removed_from_intraday'] is False)
    r = T.year_row(2016, em[:0], fl[:0], D('2016-01-01') * 1440, D('2025-12-09') * 1440); check('a year outside S1i and S2 is never removed', r['removed_from_intraday'] is False and r['share_without_a_trade'] == 1)
    r = T.year_row(2025, em[:0], fl[:0], 0, D('2025-12-09') * 1440); check('2025 ends on 2025-12-08', r['minutes'] == 342 * 1440); r = T.year_row(2011, em[:0], fl[:0], D('2011-08-18') * 1440 + 757, D('2025-12-09') * 1440); check('the first year starts at the first minute', r['minutes'] == 136 * 1440 - 757)
    x = lambda ih, il, n: T.tie_row('4h', 'S2', dict(ih=np.array(ih), il=np.array(il), n=np.array(n)))
    r = x([5, 7, -1, 9], [5, 8, -1, 3], [1, 2, 0, 2]); check('ties: an empty candle is no candle', (r['candles'], r['ties'], r['excluded']) == (3, 1, True))
    r = x([1] + [2] * 9, [1] + [3] * 9, [1] * 10); check('exactly 10% is not above 10%', r['share'] == .1 and r['excluded'] is False); check('a window without candles', x([], [], [])['share'] is None)

def naive(o, h, l, ok, s, L):
    if not all(ok[s:s + L]): return False, -1, -1
    a, b = o[s] * 1.005, o[s] * .995; u = [j for j in range(L) if h[s + j] >= a]; d = [j for j in range(L) if l[s + j] <= b]; return True, u[0] if u else -1, d[0] if d else -1

def reach():
    g = np.random.default_rng(1); n = 6000; c = 100 * np.exp(np.cumsum(g.normal(0, .001, n))); o = np.r_[100, c[:-1]]; h = np.maximum(o, c) * 1.0003; l = np.minimum(o, c) * .9997; ok = g.random(n) > .001; s = np.arange(0, n - 60, 60)
    w, u, d = T.first_reach(o, h, l, ok, s, 60, .005); N = [naive(o, h, l, ok, i, 60) for i in s]; check('first reach equals a plain loop', [tuple(x) for x in zip(w.tolist(), u.tolist(), d.tolist())] == N and 0 < w.sum() < len(s) and (u >= 0).any() and (d >= 0).any())
    o = np.full(3, 200.); w, u, d = T.first_reach(o, np.array([200., 201., 202.]), np.array([200., 199.01, 199.]), np.ones(3, bool), np.array([0]), 3, .005); check('a reach is at the level, not beyond it', (u[0], d[0]) == (1, 2), (u, d))
    x = np.r_[np.ones(20, bool), np.zeros(15, bool), np.ones(15, bool)[:0], np.ones(5, bool), np.zeros(10, bool)]; y = np.r_[np.ones(20, bool), np.zeros(15, bool), np.zeros(5, bool), np.ones(10, bool)]
    check('kappa of the text-book table (20, 5, 10, 15) is 0.4', abs(T.kappa(x, y) - .4) < 1e-12); check('kappa is undefined for two constant series and for none', T.kappa([1, 1], [1, 1]) is None and T.kappa([], []) is None and T.kappa([1, 1], [0, 0]) == 0.)
    W = np.ones(4, bool); a = (W, np.array([3, -1, 5, 9]), np.array([-1, 2, -1, 0])); b = (np.array([1, 1, 1, 0], bool), np.array([5, -1, 4, 0]), np.array([-1, 2, 7, 0])); r = T.concordance(a, b)
    check('lag: over the reaches that both venues have, absolute; signed as a reading', (r['lag'], r['signed_lag'], r['candles']) == (1., 0., 3) and abs(r['kappa'] - T.kappa([1, 0, 1, 0, 1, 0], [1, 0, 1, 0, 1, 1])) < 1e-12, r)
    check('nothing about how often a reach happens leaves the function', set(r) == {'kappa', 'lag', 'signed_lag', 'candles'})
    check('the rule: 0.8 and one minute pass, anything worse or undefined does not', [T.verdict(*x)[0] for x in ((.8, 1.), (.7999, 0.), (.9, 1.5), (None, 0.), (.9, None))] == [True, False, False, False, False])

def second(M, bid, ask, a, b, rule, sided=False):
    """the concordance again, from the text, with pandas: whole candles only, both venues, bid high up, ask low down"""
    f = lambda A: pd.DataFrame({k: A[k] for k in 'ohlc'}, index=pd.to_datetime(A['em'] * 60, unit='s'))
    X = f(M).add_prefix('t').join(f(bid).add_prefix('b'), how='outer').join(f(ask).add_prefix('a'), how='outer'); X = X[(X.index >= pd.Timestamp('1970-01-01') + pd.Timedelta(days=a)) & (X.index < pd.Timestamp('1970-01-01') + pd.Timedelta(days=b))]
    want = {'4h': 240, '1w': 10080, '15m': 15}[rule]; key = X.index.floor(f'{want}min') if rule != '1w' else X.index.normalize() - pd.to_timedelta(X.index.dayofweek, unit='D'); I, J, lag = [], [], []
    for _, g in X.groupby(key):
        if len(g) != want or g.isna().any().any(): continue
        ob, oq = g.to.iloc[0], (g.bo.iloc[0] + g.ao.iloc[0]) / 2
        for x, y in ((g.th >= ob * 1.005, g.bh >= oq * 1.005), (g.tl <= ob * .995, g.al <= oq * .995)):
            I.append(x.any()); J.append(y.any())
            if x.any() and y.any(): lag.append(abs(int(np.argmax(y.values)) - int(np.argmax(x.values))))
    I, J = np.array(I), np.array(J); po = (I == J).mean(); pe = I.mean() * J.mean() + (1 - I.mean()) * (1 - J.mean()); return (po - pe) / (1 - pe), float(np.median(lag))

def table():
    a, b = D('2025-08-04'), D('2025-10-20'); M = VW.minutes('PW', VW.words(3), a, b, notrade=.03); g = np.random.default_rng(3); bid, ask = VW.quotes(M, g, day0=a, gap_bp=6., half_bp=8., lag=1, drop_day=a + 11)
    rows, more = T.reach_table(M, bid, ask, a, b, held=a + 40); by = {r['frame']: r for r in rows}
    for nm in ('15m', '4h'): k, lg = second(M, bid, ask, a, b, nm); check(f'{nm}: kappa and lag equal a second computation from the text', abs(by[nm]['kappa'] - k) < 1e-9 and by[nm]['median_lag_min'] == lg, (by[nm]['kappa'], lg))
    x = by['1w']; check('1w: both venues reach on both sides in every week, so kappa is undefined and the proxy is not validated', x['kappa'] is None and x['result'] == 'fail' and x['why'] == 'kappa undefined', x)
    Q = VW.minutes('PW', VW.words(4), a, b, sigma=.0025, notrade=.03); qb, qa = VW.quotes(Q, g, day0=a, gap_bp=6., half_bp=8., lag=1, drop_day=a + 11); r1 = T.reach_table(Q, qb, qa, a, b, frames=('1w',), held=a + 40)[0][0]; k, lg = second(Q, qb, qa, a, b, '1w')
    check('1w in a quiet world: Monday weeks, equal to the second computation', r1['kappa'] is not None and abs(r1['kappa'] - k) < 1e-9 and r1['median_lag_min'] == lg, (r1['kappa'], k, lg))
    check('one row per frame of DX-MD, columns are kappa, lag and the verdict only', [r['frame'] for r in rows] == ['5m', '10m', '15m', '30m', '1h', '2h', '3h', '4h', '6h', '10h', '12h', '1d', '2d', '3d', '1w'] and all(set(r) == {'frame', 'kappa', 'median_lag_min', 'result', 'why', 'label'} for r in rows))
    check('a frame that fails is labelled', all((r['result'] == 'pass') == (r['label'] == '' and r['why'] == '') and (r['result'] == 'pass' or r['label'] == 'proxy not validated') for r in rows) and any(r['result'] == 'fail' for r in rows), [r['result'] for r in rows])
    k = np.ones(len(ask['em']), bool); k[60 * 24 * 20 + 30:60 * 24 * 20 + 33] = False; part = {f: v[k] for f, v in ask.items()}; r4, m4 = T.reach_table(M, bid, part, a, b, frames=('4h',), held=a + 40); kk, lg = second(M, bid, part, a, b, '4h')
    check('a candle that lacks minutes on one side of the book only is left out', abs(r4[0]['kappa'] - kk) < 1e-9 and m4[0]['candles_compared'] == more[7]['candles_compared'] - 1, (m4[0]['candles_compared'], more[7]['candles_compared']))
    r2, m2 = T.reach_table(M, ask, bid, a, b, frames=('4h',), held=a + 40); check('bid and ask are not interchangeable in it', r2[0]['kappa'] != by['4h']['kappa'])
    far = {c: v.copy() for c, v in M.items()}; x, y = VW.quotes(far, np.random.default_rng(3), day0=a, gap_bp=0., half_bp=.1); r3, _ = T.reach_table(M, x, y, a, b, frames=('1h', '4h')); check('quotes that follow the trades validate the proxy', all(r['result'] == 'pass' for r in r3), [r['kappa'] for r in r3])
    A, ok = T.dense(dict(em=np.array([a * 1440 + 2]), o=np.array([7.])), 'o', a, a + 1); check('minutes that a venue does not hold are missing, not zero', ok.sum() == 1 and A[0][2] == 7. and np.isnan(A[0][0]))
    A, ok = T.dense(dict(em=np.array([a * 1440, a * 1440 + 1]), o=np.array([7., np.nan]), h=np.array([7., 8.])), 'oh', a, a + 1); check('a row without a price is a missing minute', ok.tolist()[:3] == [True, False, False])

def stale():
    a = D('2025-01-30'); em = np.arange(a * 1440, (a + 4) * 1440); em = em[(em < (a + 1) * 1440) | (em >= (a + 1) * 1440 + 100)]; q = pd.DataFrame(dict(stale_min=np.zeros(len(em))), index=pd.to_datetime(em * 60, unit='s')); q.iloc[5, 0] = 15; q.iloc[6, 0] = 14; q.iloc[-1, 0] = 400
    r = T.stale_rows(q, a, a + 4); check('stale minutes per month, 15 counts and 14 does not', [(x['month'], x['stale'], x['minutes'], x['without_a_quote']) for x in r] == [('2025-01', 1, 2780, 100), ('2025-02', 1, 2880, 0)], r)

def grids():
    a = D('2024-01-01'); M = VW.minutes('PW', VW.words(9), a, a + 45, notrade=.10); k = np.ones(len(M['em']), bool); k[5000:5190] = False; k[20000:23000] = False; k[-420:] = False; M = {c: v[k] for c, v in M.items()}; keep, pg = lib._STORE, lib.phase_grid
    try:
        lib._STORE = T.MinuteStore(M); check('phase grids obey the merge rules on minutes with gaps', all(T.grid_rules(n, o, M, a, a + 45) == [] for n, o in (('5m', 3), ('30m', 5), ('4h', 60), ('10h', 300), ('1d', 780), ('1w', 4320))))
        for f, i in (('lbh', 7), ('tie', 0), ('n_trade', -1), ('t1', 3)):
            def broken(*x, **y): r = {c: np.array(v) for c, v in pg(*x, **y).items()}; r[f][i] += 1; return r
            lib.phase_grid = broken; got = T.grid_rules('4h', 60, M, a, a + 45); check(f'one wrong {f} is found and named', got == [f], got)
    finally: lib._STORE, lib.phase_grid = keep, pg

def words_of_report():
    H = lib.snap('histstore'); v = T.english(dict(ok=True, at=5, journal='x', why='y', minutes=3, flags={H.FLAG_HE[k]: k for k in H.FLAG_HE}, frames={'1h': dict(he=lib.snap('tf28').HE['1h'], candles=2)}))
    check('the stored verify report is in English and has no clock', json.dumps(v, ensure_ascii=False).isascii() and v['flags'] == {T.FLAGS[k]: k for k in H.FLAG_HE} and not {'at', 'why', 'journal'} & set(v), v)

def small_world(sql=None):
    def build(ctx, folder):
        M = VW.minutes('PW', VW.words(ctx.seed(0, R.W_PW)), D('2025-10-01'), D('2025-12-20'), notrade=.03); p = VW.store(folder, M, dict(zip(('cex_bid', 'cex_ask'), VW.quotes(M, np.random.default_rng(1), day0=D('2025-10-01')))))
        if sql: T.corrupt(p, sql)
    return build

def closed_verify():
    class Fake:
        def verify(self, sample_blocks=0): assert sample_blocks is None; return self.v
    class C: s3 = staticmethod(lambda what: contextlib.nullcontext())
    keep = lib._STORE; got = []
    try:
        for k in (None, *T.VERIFY_ZERO): lib._STORE = Fake(); lib._STORE.v = dict(ok=True, minutes=1, **{x: int(x == k) for x in T.VERIFY_ZERO}); got.append(T.tf0_1(C())['ok'])
    finally: lib._STORE = keep
    check('TF0.1 needs ok and each of the five counts at 0, on all blocks', got == [True] + [False] * 5, got)
    f = bt.folder('verify'); M = VW.minutes('PW', VW.words(5), D('2025-12-05'), D('2025-12-12'))
    VW.store(f, M)
    with R.synthetic_only(f): check('verify reads S3 rows, so the store refuses it without an open vault', bt.raises(lib.S3Refused, lambda: lib.store().verify(sample_blocks=None)) is not None)

def whole():
    B = R.Batch(**{**T.BATCH.__dict__, 'worlds': {'ok': R.World(small_world()), 'bad': R.World(small_world('UPDATE bar SET h = h * 1.001 WHERE ' + T.H1.replace('500', '30')))}}); to = bt.folder('tf0')
    c, s = run(B, '--dry', 'ok', '--to', to); o = os.path.join(to, 'ok', 'out', 'TF0'); L = bt.lines(os.path.join(to, 'ok', 'trials.jsonl')); G = load(o, 'gate.json')
    check('the whole batch passes on a clean store', c == 0 and G['passed'] is True and G['stop_reason'] is None and 'TF0 passes' in s, s.strip()[-300:])
    check('the gate has a verdict for each frame of DX-MD', list(G['proxy']) == list(T.FRAMES_REACH) and all(v['trade_through_bp'] == (1 if v['validated'] else 5) for v in G['proxy'].values()) and G['fill_ratio_held_out'] == {'from': '2025-07-01', 'ratio': 1.07} and G['stale_minutes_excluded_from'] == 15)
    st = {}; [st.setdefault(r['name'][:14], []).append(r['status']) for r in L if r['kind'] != 'vault_open']; check('TF arms: registered and archived; checks: registered, ran, verdict', st['TFR-1h tempora'] == ['registered', 'archived'] and st['TF0.1 full his'] == ['registered', 'ran', 'passed'] and st['TF0.5 CEX.IO s'] == ['registered', 'ran'], st)
    rt = load(o, 'runtime.json'); check('only TF0.1 opens S3', [x['what'] for x in rt['s3_reads']] == ['TF0.1: histstore.verify compares every stored row, S3 included'])
    txt = {f: open(os.path.join(o, f), encoding='utf-8').read() for f in os.listdir(o)}; check('outputs are English', all(v.isascii() for v in txt.values()), [f for f, v in txt.items() if not v.isascii()])
    check('no row dated 2025-12-09 or later enters TF0.2 to TF0.5', load(o, 'TF0_4_basis_by_year.json')['cex']['2025']['minutes'] <= 69 * 1440 and pd.read_csv(os.path.join(o, 'TF0_5_stale_by_month.csv')).minutes.sum() == 69 * 1440 and pd.read_csv(os.path.join(o, 'TF0_2_minutes_by_year.csv')).iloc[-1].with_a_trade <= 69 * 1440)
    ck = next(x for x in os.listdir(os.path.join(to, 'ok', 'state', 'TF0')) if x.startswith('ck_')); v = R._load(os.path.join(to, 'ok', 'state', 'TF0', ck, 'TF0.4.pkl'))['v']; check('the checkpoint of TF0.4 holds what the outputs hold, no reach count', set(v) == {'rows', 'readings', 'basis'} and set(v['readings'][0]) == {'frame', 'candles_compared', 'signed_lag', 'kappa_up', 'kappa_down', 'kappa_fit', 'kappa_held', 'kappa_all_phases', 'lag_all_phases'}, list(v['readings'][0]))
    check('before the last step only names and seconds are printed', all('kappa' not in x and '%' not in x for x in s.split('step TF0.6 done')[0].splitlines()))
    dv = load(o, 'deviations.json'); check('the extra readings are written down as a deviation', [x['id'] for x in dv] == ['D-V12-TF0-1'])
    c, s = run(B, '--dry', 'bad', '--to', to); o = os.path.join(to, 'bad', 'out', 'TF0'); L = bt.lines(os.path.join(to, 'bad', 'trials.jsonl')); G = load(o, 'gate.json')
    check('one wrong stored candle stops the batch', c == 0 and G == dict(passed=False, stop_reason='not run: data defect') and 'mismatches 1' in s and 'TF0 does not pass' in s, s.strip()[-300:])
    st = os.path.join(to, 'bad', 'state', 'TF0'); ck = os.path.join(st, next(x for x in os.listdir(st) if x.startswith('ck_'))); check('nothing after TF0.1 is computed from a store with a defect', [R._load(os.path.join(ck, f'TF0.{i}.pkl'))['v'] for i in range(2, 7)] == [None] * 5)
    arch = [r for r in L if r['status'] == 'archived' and r['name'].startswith('TF0')]; check('and archives TF0.2 to TF0.6 without a number', len(arch) == 6 and all('not run: data defect' in r['note'] for r in arch) and not [f for f in os.listdir(o) if f.startswith(('TF0_2', 'TF0_3', 'TF0_4', 'TF0_5', 'TF0_6'))])

for g in (declared, census, reach, table, stale, grids, words_of_report, closed_verify, whole): group(g)
bt.end()
