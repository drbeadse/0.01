"""9.3: the error engine (forecasts, where they err, closed lots, execution and the research's assumptions, why tests failed, ideas, the
corrected day forecast), the registry with causes, the research of 9.3 against its files, the all-timeframes engine (levels bound and free,
seconds, zigzag, the small-gap journal), the weekly paper lead and its forward test, the AI tools, the audit, the engine's wiring and the pages."""
import os, sys, json, tempfile, gzip, math, re
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); home0 = os.path.join(here, '..'); sys.path.insert(0, app); sys.path.insert(0, here)
import numpy as np, pandas as pd
import errors as ER, tfengine as TF, registry as REG, selfcorr as SCR, predlog as PLG, loop as LP, audit as AUD, aibrain as AB, requirements as RQ
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
rng = np.random.default_rng(7)

# ---- 1. the registry: causes for every failed test, the 9.3 tests against their files
S = REG.summary(); ck = REG.check(home0)
check('registry: at least the 44 tests of 9.3, the 6 that passed (R41 new) still pass', S['total'] >= 44 and {'R3', 'R6b', 'R24', 'R24b', 'R25b', 'R41'} <= set(S['passed_ids']) and S['failed'] >= 31 and S['no_gate'] >= 7, S)
nocause = [t['id'] for t in REG.TESTS if t['passed'] is False and (t.get('cause') not in ER.CAUSES or not t.get('why'))]
check('registry: every failed test has a known cause and a reason in words', not nocause, nocause)
check('registry: the counts by cause add up to the failed tests', sum(S['failed_by_cause'].values()) == S['failed'], S['failed_by_cause'])
bad = [r for r in ck if r['exists'] is False or r['agrees'] is False]; check('registry: every result file exists and agrees, the 9.3 files included', not bad and all(r['agrees'] for r in ck if r['id'] in ('R30', 'R33', 'R34', 'R35', 'R38', 'R39', 'R40', 'R41', 'R41x')), bad)
check('registry: passed() and the reasons reach the digest and the search', REG.passed('R41') and not REG.passed('R40') and not REG.passed('nope') and 'למה:' in REG.digest()['R33'] and 'R33' in [t['id'] for t in REG.search('באג')])

# ---- 2. the research of 9.3
R3 = os.path.join(home0, 'research_9.3'); J = lambda f: json.load(open(os.path.join(R3, f), encoding='utf-8'))
pre = open(os.path.join(R3, 'PREREG_b.md'), encoding='utf-8').read()
check('research 9.3: the pre-registration has parts g to l, and the R33 fix was written before its second run', all(f'## Part {p}' in pre for p in 'gijkl') and 'implementation fix' in pre and pre.index('implementation fix') < pre.index('## Part h'))
r33, r34 = J('r9r.json'), J('r9q.json'); r38, r39, r40, r41 = J('r9p.json'), J('r9o.json'), J('r9m.json'), J('r9n.json')
check('research: R33 (second run) failed at every step, with no minute off the grid; the buggy first run is kept', not any(r33['R33_passed'].values()) and all(v['minutes_off_grid'] == 0 for v in r33['2022+']['grid'].values())
      and os.path.isfile(os.path.join(R3, 'r9r_first_run_bug.json')))
check('research: R34 and R35 failed everywhere', not any(r34['R34_passed'].values()) and not any(r34['R35_passed'].values()) and len(r34['R35_passed']) == 16)
check('research: R38 none of 124 cases counted; R39 three passed level 1, none counted', r38['summary']['cases'] == 124 and not r38['summary']['counted'] and len(r39['summary']['level1']) == 3 and not r39['summary']['counted'])
check('research: R40 the weekly sleeve moves with V7 (0.81) and every mix is below V7', not any(r40['R40_passed'].values()) and r40['periods']['2022+']['corr_daily'] > .8 and all(v['final'] < r40['periods']['2022+']['v7']['final'] for v in r40['periods']['2022+']['mix'].values()))
check('research: R41 only C2 at 1 day passed; recalibration made 30 days much worse', r41['R41_passed'] == {'1d|C1': False, '1d|C2': True, '1d|C12': False, '7d|C1': False, '7d|C2': False, '7d|C12': False, '30d|C1': False, '30d|C2': False, '30d|C12': False}
      and r41['horizons']['30d']['2018-2021']['C1']['calib_err_pts'] > 10)
check('research: R40 V7 alone matches R35 (the same engine)', r40['periods']['2022+']['v7']['final'] == 3287.8 and r40['periods']['2018-2021']['v7']['final'] == 6601.6)

# ---- 3. the combined forecast's frame is shared without changing it
D = pd.read_csv(os.path.join(here, 'fixtures', 'v7days_2022.csv.gz'), index_col=0, parse_dates=True); cl = D.c.astype(float); core = D.target.astype(float).ffill().fillna(0) / 100
cmb = SCR.combined(cl, {}, core); fr = SCR.frame(cl, {}, core, 1)
check('selfcorr: frame() gives the combined forecast the page shows', fr is not None and round(float(fr[0]['משולב'].iloc[-1]) * 100, 1) == [x for x in cmb if x['h'] == 1][0]['p_up'])

# ---- 4. decomposition and causes
y = (rng.random(4000) < .5).astype(float); dc = ER.decompose(np.full(4000, .5), y)
check('decompose: a constant 50% has no resolution and brier = reliability + uncertainty', dc['resolution'] == 0 and abs(dc['brier'] - (dc['reliability'] + dc['uncertainty'])) < 1e-4, dc)
p = rng.uniform(.2, .8, 3000); y = (rng.random(3000) < .5).astype(float); c1 = [c['code'] for c in ER.dir_causes(ER.decompose(p, y), 1)]
check('causes: chances that do not match outcomes are "overconfident" and "no resolution"', 'overconfident' in c1 and 'no_resolution' in c1, c1)
y2 = (rng.random(3000) < .45).astype(float); c2 = [c['code'] for c in ER.dir_causes(ER.decompose(np.full(3000, .6), y2), 1)]
check('causes: saying 60% when 45% happen is "leans up"', 'bias_up' in c2, c2)
p3 = rng.uniform(.3, .7, 3000); y3 = (rng.random(3000) < p3).astype(float); c3 = [c['code'] for c in ER.dir_causes(ER.decompose(p3, y3), 1)]
check('causes: a calibrated forecast gets no cause', c3 == [], c3)

# ---- 5. forecast errors from a ledger, where they err, the future map
days = pd.date_range('2023-01-01', periods=700, freq='D'); px = pd.Series(30000 * np.exp(np.cumsum(rng.normal(0, .03, len(days)))), index=days)
hv = ER.day_context(px); hi_vol = (hv.vol == 2).values
pp = np.clip(.5 + rng.normal(0, .05, len(days)), .05, .95); yy = (rng.random(len(days)) < np.where(hi_vol, .5, pp)).astype(float)
pp2 = np.where(hi_vol, np.clip(pp + .35 * np.sign(rng.normal(size=len(days))), .05, .95), pp)
rows = [dict(key=f'dir1_{d.date()}', kind='dir', made=str(d.date()), due=str((d + pd.Timedelta(days=1)).date()), h=1, p=float(a), ref=1., outcome=float(b)) for d, a, b in zip(days, pp2, yy)]
rows += [dict(key=f'dirc2_1_{d.date()}', kind='dir', rule='c2', made=str(d.date()), due=str((d + pd.Timedelta(days=1)).date()), h=1, p=.5, ref=1., outcome=float(b)) for d, b in zip(days, yy)]
for d in days[:300]:
    for side in ('low', 'high'):
        for pr in (20, 50, 80): rows.append(dict(key=f'r{d}{side}{pr}', kind='range', made=str(d.date()), due=str(d.date()), rule='1d', set='aci', side=side, prob=pr, ref=1., outcome=float(rng.random() < (pr + (25 if side == 'low' else 0)) / 100)))
for d in days[:400]: rows.append(dict(key=f'mc{d}', kind='mc', made=str(d.date()), due=str(d.date()), h=30, prob=80, lo=.9, hi=1.1, p=1., y=1.2, ref=1., outcome=0.))
pred = pd.DataFrame(rows).reindex(columns=PLG.COLS)
fe = ER.forecast_errors(pred)
check('forecast errors: raw and corrected direction kept apart', len(fe['dir']) == 1 and len(fe['dir_c2']) == 1 and fe['dir'][0]['n'] == 700 and fe['dir_c2'][0]['mean_said'] == 50.0)
check('forecast errors: low levels touched 25 points too often = "the low side is too close"', any(c['code'] == 'side_low' for c in fe['range'][0]['causes']), fe['range'][0]['causes'])
check('forecast errors: a band that never held is "too narrow" and the misses above are "high side"', {'band_narrow', 'side_high'} <= {c['code'] for c in fe['mc'][0]['causes']}, fe['mc'][0]['causes'])
ww = ER.where_all(pred, px)
sig = [x for x in ww if x['significant']]
check('where: the high-volatility third is found as the state with larger errors, after the correction for many tests', sig and sig[0]['dim'] == 'vol' and sig[0]['value'] == 2 and sig[0]['what'] == 'כיוון ל-1 ימים', [(x['state'], x['t'], x['significant']) for x in ww[:4]])
rows_r = pd.DataFrame(dict(day=days, err=rng.random(len(days)))); none = [x for x in ER.where_wrong(rows_r, hv, 'random') if x['significant']]
check('where: pure noise gives no significant state', none == [], none)
fm = ER.fmap_errors([dict(day='2025-01-01', px=1, lo=1, hi=2, real=1.5) for _ in range(120)])
check('future map: always inside a 10%-90% band means the band is too wide', fm['inside_pct'] == 100 and any(c['code'] == 'band_wide' for c in fm['causes']), fm)
check('future map: nothing graded yet', ER.fmap_errors([])['n'] == 0)

# ---- 6. closed lots and their causes
led = pd.DataFrame([dict(time='2024-01-01 00:00', track='CORE', side='BUY', price=100., btc=1.), dict(time='2024-01-02 00:00', track='CORE', side='SELL', price=110., btc=.5),
                    dict(time='2024-01-03 00:00', track='CORE', side='SELL', price=90., btc=.5), dict(time='2024-01-04 00:00', track='SHORT', side='SELL', price=100., btc=1.),
                    dict(time='2024-01-05 00:00', track='SHORT', side='BUY', price=90., btc=1.)])
rt = ER.round_trips(led, .0025)
check('round trips: FIFO per track, a short track the other way', len(rt) == 3 and [round(g, 4) for g in rt.gross] == [.1, -.1, .1111] and rt.short.tolist() == [False, False, True], rt[['track', 'gross']].values.tolist())
bt = pd.date_range('2024-02-01', periods=40 * 288, freq='5min', tz='UTC') + pd.Timedelta(minutes=5); base = np.full(len(bt), 100.)
def seg(a, b, v): base[(bt >= pd.Timestamp(a, tz='UTC')) & (bt < pd.Timestamp(b, tz='UTC'))] = v
seg('2024-02-02 00:00', '2024-02-02 12:00', 100.2); seg('2024-02-05 00:00', '2024-02-05 12:00', 104.); seg('2024-02-05 12:00', '2024-02-06 00:00', 99.); seg('2024-02-10 00:00', '2024-02-12 00:00', 97.)
seg('2024-02-15 00:00', '2024-02-16 00:00', 103.); seg('2024-02-16 00:00', '2024-02-25 00:00', 112.)
bars = pd.DataFrame(dict(high=base * 1.0005, low=base * .9995, close=base), index=bt)
led2 = pd.DataFrame([dict(time='2024-02-01 06:00', track='A', side='BUY', price=100., btc=1.), dict(time='2024-02-02 06:00', track='A', side='SELL', price=100.2, btc=1.),       # +0.2% gross: the cost ate it
                     dict(time='2024-02-04 06:00', track='B', side='BUY', price=100., btc=1.), dict(time='2024-02-05 18:00', track='B', side='SELL', price=99., btc=1.),          # was +4%, closed at -1%: gave back
                     dict(time='2024-02-09 06:00', track='C', side='BUY', price=100., btc=1.), dict(time='2024-02-11 06:00', track='C', side='SELL', price=97., btc=1.),          # never went up: direction
                     dict(time='2024-02-14 06:00', track='D', side='BUY', price=100., btc=1.), dict(time='2024-02-15 12:00', track='D', side='SELL', price=103., btc=1.)])        # +3%, then 112: early exit
te = ER.trade_errors(led2, bars, .0025, 'בדיקה'); tg = {r['track']: r['tags'] for r in te['last']}
check('lots: the cost, gave back, direction and early exit are each found', tg == {'A': ['cost'], 'B': ['gave_back'], 'C': ['direction', 'early_entry'], 'D': ['early_exit']}, tg)
check('lots: the summary counts losses and sorts causes by dollars lost', te['n'] == 4 and te['losses'] == 3 and te['by_cause'][0]['code'] in ('direction', 'gave_back') and te['by_cause'][0]['usd'] < 0, te['by_cause'])
jr = pd.DataFrame([dict(t=1706767200, kind='core', sleeve='core', side='BUY', qty=1., price=100., usd=100., fee=.4), dict(t=1706853600, kind='core', sleeve='core', side='SELL', qty=1., price=100.2, usd=100.2, fee=.4)])
lj, paid = ER.journal_rows(jr); ex = ER.execution_errors(.0025, paid, dict(filled=50, agree_pct=60., cost={'1000': 20.}, assumed_bp=5., samples=40), None)
check('execution: the fee actually paid (0.4%) against 0.25%, the fill rule and the market cost are flagged', round(paid, 4) == .004 and {c['code'] for c in ex['causes']} == {'fee_gap', 'fill_assumption'} and len(ex['causes']) == 3, ex['causes'])

# ---- 7. the order of the high and the low inside a minute, from second bars
def rec_files(d, low_first):
    os.makedirs(f'{d}/bitstamp', exist_ok=True)
    for k in range(7):
        t0 = 1735689600 + k * 86400; rows = []
        for mi in range(120):
            for s_ in range(60):
                t = t0 + mi * 60 + s_; base_ = 100. + (.3 if s_ > 50 else 0)
                lo_s, hi_s = (10, 40) if low_first else (40, 10)
                v = base_ - .2 if s_ == lo_s else (base_ + .4 if s_ == hi_s else base_); rows.append(f'{t},{v},{v},{v},{v}')
        with gzip.open(f'{d}/bitstamp/2025-01-{k + 1:02d}_trades1s.csv.gz', 'wt') as f: f.write('t,o,h,l,c\n' + '\n'.join(rows))
d1 = tempfile.mkdtemp(); rec_files(d1, True); oc1 = ER.order_check(d1)
d2 = tempfile.mkdtemp(); rec_files(d2, False); oc2 = ER.order_check(d2)
check('order check: up minutes with the low first are 100% right; with the high first 0% and flagged', oc1['1m']['right_pct'] == 100 and oc1['causes'] == [] and oc2['1m']['right_pct'] == 0 and oc2['causes'][0]['code'] == 'order_assumption' and oc1['n_days'] == 7, (oc1.get('1m'), oc2.get('1m')))
check('order check: no recordings gives a plain message', ER.order_check(tempfile.mkdtemp())['n_days'] == 0)

# ---- 8. the corrected day forecast (R41, C2)
sh = ER.shrink_1d(cl, {}, core, research_passed=True); sh0 = ER.shrink_1d(cl, {}, core, research_passed=False)
check('day correction: it runs on the bot\'s own forecast, with factors between 0 and 1 and a 90-day record', sh['ok'] and 0 <= sh['factor_now'] <= 1 and all(0 <= v <= 1 for v in sh['factors'].values()) and sh['record']['last90']['n'] == 90, {k: sh[k] for k in ('p_raw', 'p_c2', 'factor_now')})
check('day correction: active only if the research passed and its last 90 days beat the raw forecast', sh0['active'] is False and sh['active'] == (sh['record']['last90']['brier_c2'] < sh['record']['last90']['brier_raw']) and 'בצל' in sh0['status'])
df_ = pd.DataFrame(dict(p=np.full(800, .6), y=(rng.random(800) < .5).astype(float), b=np.full(800, .5)), index=pd.date_range('2020-01-01', periods=800)); ctx_ = pd.Series(0., index=df_.index)
pc_, lu_, lam_, lg_ = ER.shrink_series(df_, ctx_, 1)
check('day correction: a forecast that only adds noise is pulled to the base rate once enough is known, never before', pc_[0] == .6 and abs(pc_[-1] - .5) < .02 and lam_[0] < .2, (pc_[0], pc_[-1], lam_))

# ---- 9. the prediction ledger keeps the corrected rows apart
h = tempfile.mkdtemp(); os.makedirs(f'{h}/state')
PLG.add(h, PLG.dir_rows('2025-01-01', 100., [dict(h=1, p_up=55.)]) + PLG.dir_c2_rows('2025-01-01', 100., dict(ok=True, p_c2=52.)))
b5 = pd.DataFrame(dict(low=[99.] * 400, high=[101.] * 400), index=pd.date_range('2025-01-01', periods=400, freq='5min', tz='UTC')); clx = pd.Series([100., 101.], index=pd.to_datetime(['2025-01-01', '2025-01-02']))
PLG.grade(h, b5, clx, pd.Series(dtype=float)); sm = PLG.summary(h)
check('prediction ledger: the raw and the corrected day forecast are graded and summarised apart', len(sm['dir']) == 1 and len(sm['dir_c2']) == 1 and sm['dir'][0]['n'] == 1 and sm['dir_c2'][0]['mean_p'] == 52.0, (sm['dir'], sm['dir_c2']))

# ---- 10. build, view, digest, ideas
h2 = tempfile.mkdtemp(); os.makedirs(f'{h2}/state')
v = ER.build(h2, pred=pred, close=px, bars=bars, ledgers={'v7': led2}, journals={'main': jr}, fill=dict(filled=5), fmap=[], tests=REG.all_(), rec_dir=d2, shrink=sh, fee=.0025, events=('2023-03-22',))
check('build: every part is there and saved', all(k in v for k in ('forecasts', 'fmap', 'where', 'trades', 'execution', 'research', 'shrink', 'ideas', 'headline', 'causes')) and os.path.isfile(f'{h2}/state/errors.json') and ER.view(h2)['made'] == v['made'])
check('build: research errors count the registry\'s failed tests by cause', v['research']['failed'] == REG.summary()['failed'] >= 31 and sum(x['n'] for x in v['research']['by_cause']) == v['research']['failed'])
check('build: the headline speaks of the day correction, the lots and the order check', any('תחזית יום' in x for x in v['headline']) and any('בדיקה' in x or 'נייר v7' in x for x in v['headline']) and any('הסדר בתוך הדקה' in x for x in v['headline']), v['headline'])
ids1 = {x['id']: x['first_seen'] for x in v['ideas']}; v2 = ER.build(h2, pred=pred, close=px, bars=bars, ledgers={'v7': led2}, tests=REG.all_(), rec_dir=d2, shrink=sh)
check('ideas: errors become waiting ideas with a proposed gate, and an idea keeps the day it was first seen', v['ideas'] and all(x['status'] == 'ממתין' and x['gate'] for x in v['ideas']) and all(ids1.get(x['id'], x['first_seen']) == x['first_seen'] for x in v2['ideas']), [x['title'] for x in v['ideas']])
dg = ER.digest(v); check('digest for the AI: short, with the headline, the states, the lots and the day forecast', set(dg) >= {'headline', 'where', 'trades', 'research_causes', 'day_forecast', 'ideas'} and len(json.dumps(dg, ensure_ascii=False)) < 6000)
check('view: before the first run it says so', 'עוד לא רץ' in ER.view(tempfile.mkdtemp())['headline'][0])

# ---- 11. the all-timeframes engine
ix = pd.date_range('2024-01-01', periods=420 * 1440, freq='1min', tz='UTC'); w = np.cumsum(rng.normal(0, .0006, len(ix))); C = 40000 * np.exp(w)
m = pd.DataFrame(dict(open=np.r_[C[0], C[:-1]], high=np.maximum(C, np.r_[C[0], C[:-1]]) * 1.0002, low=np.minimum(C, np.r_[C[0], C[:-1]]) * .9998, close=C), index=ix)
L = TF.levels(m, TF.research_board(home0)); byk = {(r['name'], r['mode']): r for r in L}
hb = m.iloc[-800 * 1440:].resample('1h', label='left', closed='left').agg(dict(high='max', low='min')).dropna()
check('levels: 9 time frames x 2 modes', len(L) == 18 and {r['name'] for r in L} == {n for n, _ in TF.TF})
check('levels: the bound hour is the last completed hour candle', abs(byk[('1h', 'bound')]['high'] - round(float(hb.high.iloc[-2]), 2)) < .01 and abs(byk[('1h', 'bound')]['low'] - round(float(hb.low.iloc[-2]), 2)) < .01)
check('levels: the free week is the max and min of the last 10,080 minutes', abs(byk[('1w', 'free')]['high'] - round(float(m.high.iloc[-10080:].max()), 2)) < .01 and abs(byk[('1w', 'free')]['low'] - round(float(m.low.iloc[-10080:].min()), 2)) < .01)
check('levels: the research beside each row: 1 minute to 4 hours do not survive the cost', all(not (byk[(n, md)].get('research') or {}).get('survives') for n in ('1m', '5m', '15m', '1h', '4h') for md in ('bound', 'free')) and byk[('1w', 'bound')]['research']['survives'])
check('momentum state: in above the band, out below, unchanged between', TF._state(np.array([.0, .02, .005, -.005, -.02, .001]), .01).tolist() == [0, 1, 1, 1, 0, 0])
H_ = np.array([100, 103, 101, 98, 99, 104, 102, 97.]); L_ = H_ - .1; piv, cur = TF._zig(H_, L_, .02)
check('zigzag: turns at 2% on a hand-made path', [(i, k) for i, _, k in piv] == [(0, -1), (1, 1), (3, -1), (5, 1)] and cur['dir'] == -1, piv)
Hb = np.array([100., 103, 103]); Lb = np.array([99.9, 99.0, 99.0]); pb, _ = TF._zig(Hb, Lb, .02)
check('zigzag: one bar never both extends the leg and turns it (the low of bar 1 does not count against its own high)', [(i, k) for i, _, k in pb] == [(0, -1), (1, 1)] and pb[1][1] == 103, pb)
zz = TF.zigzag(m); check('zigzag: nine thresholds, fewer legs as the threshold grows, a leg in progress', len(zz) == 9 and all(zz[i]['legs'] >= zz[i + 1]['legs'] for i in range(5)) and 'cur_size_pct' in zz[0])
h3 = tempfile.mkdtemp(); os.makedirs(f'{h3}/state'); g1 = TF.gap_journal(h3, m.iloc[-6 * 1440:]); g2 = TF.gap_journal(h3, m.iloc[-6 * 1440:])
check('gap journal: small legs are written once, with hour and weekday', g1['added'] > 50 and g2['added'] == 0 and g1['rows'] == g2['rows'] and {x['thr_pct'] for x in g1['by']} == {.3, .5, 1.} and all(0 <= int(hh) < 24 for x in g1['by'] for hh in x['by_hour']))
d4 = tempfile.mkdtemp(); os.makedirs(f'{d4}/bitstamp'); t0 = 1735689600
with gzip.open(f'{d4}/bitstamp/2025-01-01_trades1s.csv.gz', 'wt') as f: f.write('t,o,h,l,c\n' + '\n'.join(f'{t0 + i},{100 + (i % 7) * .01},{100 + (i % 7) * .01},{100 + (i % 7) * .01},{100 + (i % 7) * .01}' for i in range(3600)))
sc = TF.seconds(d4); check('seconds: windows of 1 to 300 seconds from the recordings', sc['ok'] and [r['sec'] for r in sc['rows']] == [1, 10, 30, 60, 300] and sc['rows'][-1]['range_pct'] > 0 and sc['rows'][0]['cover_cost_pct'] == 0)
check('seconds: no recordings gives a plain message', not TF.seconds(tempfile.mkdtemp())['ok'])

# ---- 12. the weekly lead and its forward test (F1)
v_, tr_, w_ = TF.lead_curve(D, start='2022-01-01')
check('lead: on the fixture days, from 2022: 2,984.6 on 2026-11-08 after 29 trades (pinned; R39 on minute data: 2,458.4)', round(float(v_[v_.index <= '2026-11-08'].iloc[-1]), 1) == 2984.6 and len(tr_) == 29, (float(v_.iloc[-1]), len(tr_)))
lv0 = TF.lead_view(D, str(D.index[-30].date()), D.value)
check('lead: before 90 days it is collecting; the fragility of the band is shown', 'אוסף' in lv0['verdict'] and len(lv0['fragility']['from_2022']) == 3 and lv0['v7_value'] is not None)
lv1 = TF.lead_view(D, '2025-06-01', D.value); ok1 = lv1['value'] >= lv1['v7_value'] and lv1['dd_pct'] >= lv1['v7_dd_pct'] - 2
check('lead: after 90 days the pre-registered rule gives the verdict', lv1['days_run'] >= 90 and (('עבר' in lv1['verdict'] and 'לא עבר' not in lv1['verdict']) if ok1 else 'לא עבר' in lv1['verdict']), lv1['verdict'])
check('loop: the lead is a shadow family judged after 90 days; the audit grades it D and the corrected forecast C',
      LP.FAM['mom_w']['passed'] is False and LP.FAM['mom_w']['min_days'] == 90 and {r['key']: r['grade'] for r in AUD.rank({}, {}, None, {'dir1d_c2': (25, 'x')})['rows']}.get('mom_w') == 'D'
      and {r['key']: r['grade'] for r in AUD.rank({}, {}, None, {'dir1d_c2': (25, 'x')})['rows']}.get('dir1d_c2') == 'C')

# ---- 13. AI tools, engine wiring, pages, requirements, glossary
names = [t['name'] for t in AB.TOOLS]; check('AI tools: errors and timeframes added, at least 9, names unique', 'errors' in names and 'timeframes' in names and len(names) >= 9 and len(names) == len(set(names)), names)
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
import events as EVT; evs = list(EVT.FED) if isinstance(EVT.FED, (list, tuple)) else str(EVT.FED).split()
check('engine: the Fed dates reach the error engine as dates (the live run found a .split() on a list)', "events=list(EVT.FED) if isinstance(EVT.FED,(list,tuple)) else str(EVT.FED).split()" in eng and len(evs) > 30 and all(pd.Timestamp(x) for x in evs))
check('engine: the error engine runs after grading, the day correction is graded live, the lead and the gap journal run daily, routes and tools',
      all(x in eng for x in (("PKG='BTC_Bot_Live_v9." if "PKG='BTC_Bot_Live_v9." in eng else "PKG='BTC_Bot_Live_v0.0"), "errors_job(cl,I_)", "PLG.dir_c2_rows(", "vals['mom_w']", "TFE.gap_journal(", "'/api/errors'", "'/api/timeframes'", "if name=='errors':", "if name=='timeframes':",
                                "'registry','errors','timeframes'", "errors=er_", "xl['dir1d_c2']")))
for p_ in ('errors', 'timeframes'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); ids_ = set(re.findall(r'id="([^"]+)"', s_)); used = set(re.findall(r"\$\('([^']+)'\)", s_)) | set(re.findall(r"rows\('([^']+)'", s_)) | set(re.findall(r"empty\('([^']+)'", s_))
    missing = sorted(u for u in used if u not in ids_)
    check(f'page {p_}: every element its script uses exists; the menu has both new pages; version 9.x', not missing and 'href="/errors"' in s_ and 'href="/timeframes"' in s_ and ('id="ui-ver">9.' in s_ or 'id="ui-ver">V0.' in s_), missing)
mon = open(os.path.join(app, 'monitor.html'), encoding='utf-8').read(); check('monitor: the corrected day forecast is shown under the combined forecast', 'id="cbc"' in mon and 's.shrink1d' in mon)
ids = [r_[0] for r_ in RQ.R]; check('requirements: rows 72 to 79 for 9.3, 79 in all, no duplicates', all(f'ח{i}' in ids for i in range(72, 80)) and len(ids) == len(set(ids)) >= 79 and all('test_v93.py' in r_[5] for r_ in RQ.R if r_[0] in [f'ח{i}' for i in range(72, 80)]))
G = json.load(open(os.path.join(app, 'glossary.json'), encoding='utf-8')); terms = {a for x in G['entries'] for a in [x['term']] + x.get('aliases', [])}
check('glossary 9.3: the new pages\' words are explained', str(G['version']).startswith(('9.', 'V0.')) and all(t in terms for t in ('מנוע הטעויות', 'כל טווחי הזמן', 'מקדם המשיכה', 'מרחק מהכיול', 'הזיגזג החי', 'יומן הפערים הקטנים', 'מומנטום על נר שבוע: נייר, מבחן קדימה מול V7')))
rd = open(os.path.join(home0, 'README.txt'), encoding='utf-8').read(); ch = open(os.path.join(home0, 'CHECKLIST.txt'), encoding='utf-8').read()
check('README and CHECKLIST: 9.3 with what passed, what did not, and what waits', 'גרסה 9.3' in rd and 'R41' in rd and 'R33' in rd and 'F1' in rd and '9.3.13' in ch and '[חלקי]' in ch.split('9.3.1 ')[-1])
print('\nFAILED:', len(fails)); [print(' -', f) for f in fails]; sys.exit(1 if fails else 0)
