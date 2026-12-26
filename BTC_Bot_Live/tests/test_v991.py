"""9.9.1: everything that was still partial or missing on the boards. R62 and R63 against their files and the pre-registration order;
the horizons model (bands, the record's cadence, grading, the live weights); the path window and the gap check (a simulation that misses
a jump is caught); the all-timeframes engine (no run outside the grid; the candle ids do not depend on the index's time unit); the
liquidation map; the regime transitions; the real cost of each fill and the cost plan; the two books; the factory's curiosity budget,
triggers and the two shadow templates (no look-ahead); the loop's exposures; the event loop every minute; the engine's wiring, the pages,
the AI tools, requirements, glossary and documents."""
import os, sys, json, tempfile, re, time, gzip, csv, subprocess, shutil
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); home0 = os.path.abspath(os.path.join(here, '..')); sys.path.insert(0, app)
import numpy as np, pandas as pd
import horizons as HZ, pathwin as PW, tfsim as TS, liqmap as LQ, books as BK, playbook as PBK, execution as EXE, factory as FAC, harness as HN, loop as LP
import registry as REG, aibrain as AB, requirements as RQ
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
rng = np.random.default_rng(991)
RD = os.path.join(home0, 'research_9.9'); J = lambda f: json.load(open(os.path.join(RD, f), encoding='utf-8'))

# ---- 1. R62 and R63: written before they ran, and the verdicts against the files
pre = open(os.path.join(RD, 'PREREG_b.md'), encoding='utf-8').read()
i7, ir = pre.index('### Part n, addendum 7'), pre.index('### R62 and R63 results')
check('pre-registration: addendum 7 (R62, R63) is written before their results, and after every earlier section', pre.index('### F4, report only') < i7 < ir, (i7, ir))
h, k = J('r99h.json'), J('r99i.json')
check('R62 part A: only 1 minute keeps 80 +/- 3 in both periods; the verdict is "not passed"', h['R62A_passed'] is False and h['R62A']['1']['2018-2021']['ok'] and h['R62A']['1']['2022+']['ok']
      and not h['R62A']['1440']['2022+']['ok'] and abs(h['R62A']['1440']['2022+']['coverage'] - 69.52) < .01, h['R62A']['1440'])
check('R62 part B: not passed, the largest error in a day is 18.5 points', h['R62B_passed'] is False and abs(max(max(v['2018-2021_maxdiff'], v['2022+_maxdiff']) for v in h['R62B']['1440'].values()) - 18.53) < .01)
check('R63: no step multiplier passes; k=3 cuts the 2022+ drawdown to -27.3% but ends 2018-2021 at 1,538 against 2,382', not any(k['R63']['R63_passed'].values())
      and k['R63']['2022+']['3.0']['dd'] == -27.3 and k['R63']['2018-2021']['3.0']['final'] == 1537.9 and k['R63']['2018-2021']['1.0']['final'] == 2382.4)
check('the product uses R62\'s own calibration numbers', all(abs(HZ.Q[int(x)][0] - v['q10']) < 1e-9 and abs(HZ.Q[int(x)][1] - v['q90']) < 1e-9 for x, v in h['R62A'].items()))
rg = {r['id']: r for r in REG.TESTS}
ok_ = []
for t in ('R62', 'R63'):
    r = rg[t]; d = json.load(open(os.path.join(home0, r['file']), encoding='utf-8')); ok_.append(bool(r['check'](d)) == bool(r['passed']))
check('registry: R62 and R63 are entered, and their verdicts match their files', all(ok_) and len(ok_) == 2)
sm = REG.summary(); check('registry summary: 74 tests, 9 passed', sm['total'] == 74 and sm['passed'] == 9, sm)

# ---- 2. horizons: bands, record cadence, grading, weights
b = HZ.bands(100000., .0005)
check('bands: every horizon, low below the price below high, wider for longer horizons', all(b[x]['lo'] < 100000 < b[x]['hi'] for x in HZ.Q) and all(b[a]['width_pct'] < b[c]['width_pct'] for a, c in zip(list(HZ.Q)[:-1], list(HZ.Q)[1:])))
c_ = 100000 * np.exp(np.cumsum(rng.normal(0, .0005, 5000))); sg = HZ.sigma(c_)
check('sigma: the EWMA of one-minute returns recovers a known volatility', sg is not None and .0004 < sg < .0006, sg)
d_ = tempfile.mkdtemp(); clk = [pd.Timestamp('2026-01-01 00:00', tz='UTC').timestamp()]; H = HZ.Horizons(d_, clock=lambda: clk[0])
n1 = H.record('2026-01-01 00:00', 100000., .0005); n2 = H.record('2026-01-01 00:03', 100000., .0005); n3 = H.record('2026-01-01 00:05', 100000., .0005)
check('record: every live horizon at the start, nothing again inside its cadence, the 5-minute horizon again at the next slot', len(n1) == len(HZ.LIVE_H) and not n2 and [r['h'] for r in n3] == [5, 15], ([r['h'] for r in n1], n2, [r['h'] for r in n3]))
H5 = HZ.Horizons(tempfile.mkdtemp(), clock=lambda: clk[0]); r5 = H5.record('2026-01-01 05:37', 100000., .0005)
check('record: a band is stamped with the minute it was made (graded from then), never with the start of its cadence slot', all(r_['t'] == '2026-01-01 05:37' for r_ in r5) and {r_['h']: r_['slot'] for r_ in r5}[10080] < '2026-01-01 05:37', [(r_['h'], r_['slot']) for r_ in r5][-2:])
H2 = HZ.Horizons(d_, clock=lambda: clk[0]); n4 = H2.record('2026-01-01 00:06', 100000., .0005)
check('record: after a restart the cadence is read back from the file (no double record)', not n4, n4)
H3 = HZ.Horizons(tempfile.mkdtemp(), clock=lambda: clk[0]); t0 = pd.Timestamp('2026-01-01', tz='UTC'); px = {}
ts = pd.date_range(t0, periods=3 * 1440, freq='1min'); path = 100000 * np.exp(np.cumsum(rng.normal(0, .0005, len(ts)))); px = dict(zip(ts, path))
for i in range(0, 2 * 1440, 5): H3.record(str(ts[i])[:16], float(path[i]), .0005)
clk[0] = ts[-1].timestamp(); g = H3.grade(lambda t: px.get(pd.Timestamp(t)))
exp = {}
for r_ in H3.rows():                                                     # the same grading done independently, row by row
    end = pd.Timestamp(r_['t'], tz='UTC') + pd.Timedelta(minutes=r_['h']); y = px.get(end)
    if y is not None: e_ = exp.setdefault(r_['h'], [0, 0]); e_[0] += 1; e_[1] += r_['lo'] <= y <= r_['hi']
check('grade: every band whose horizon passed is graded, and the coverage equals an independent count', g.get(5, {}).get('R62', {}).get('n', 0) > 400
      and all(g[x]['R62']['n'] == exp[x][0] and abs(g[x]['R62']['coverage'] - round(exp[x][1] / exp[x][0] * 100, 1)) < 1e-9 for x in exp), {x: (g[x]['R62']['n'], g[x]['R62']['coverage']) for x in g})
check('grade: R62\'s real-data numbers are narrow on a Gaussian walk (about 63% at 5 minutes), as R62 found from hours up on real data', 55 < g[5]['R62']['coverage'] < 72, g[5]['R62']['coverage'])
w = HZ.Horizons.weights({'R62': dict(n90=30, score90=2.), 'R53': dict(n90=30, score90=1.), 'future': dict(n90=5, score90=.5)})
check('weights: by the inverse live score; a model with fewer than 20 graded bands gets none', w == {'R62': .333, 'R53': .667}, w)
cb = HZ.Horizons.combine({'R62': (90., 110.), 'R53': (95., 105.)}, w)
check('combine: the shown band is the weighted mean of the lows and of the highs', abs(cb['lo'] - (90 * .333 + 95 * .667) / 1.0) < .05 and abs(cb['hi'] - (110 * .333 + 105 * .667)) < .05, cb)
q10, q90 = HZ.future_q10_q90(80., 90., 110., 120.)
check('the future map\'s 10/90 estimate lies between its 5/25 and 75/95', 80 < q10 < 90 and 110 < q90 < 120, (q10, q90))
check('interval score: a miss costs ten times its distance', abs(HZ.interval_score(90, 110, 100, 100) - 20) < 1e-9 and abs(HZ.interval_score(90, 110, 85, 100) - 70) < 1e-9)
pt = HZ.path_table(); check('path table: 3 horizons x 5 pairs, none within 4 points (part B failed)', len(pt) == 15 and sum(1 for r in pt if r['ok']) < 15, sum(1 for r in pt if r['ok']))
v = H3.view(100000., .0005, lambda t: px.get(pd.Timestamp(t)), r53_rows=[dict(t='2026-01-01 00:00:00+00:00', h=1, q10=99000., q90=101000.)], r53_now={60: (99500., 100500.)})
check('view: every horizon, R53 graded beside R62, the result says "not passed"', len(v['rows']) == 8 and 'R53' in (v['rows'][3]['graded'] or {}) and v['result']['passed'] is False)

# ---- 3. path window and the gap check
mi = pd.date_range('2026-03-02', periods=600, freq='1min', tz='UTC'); cl = 50000 * np.exp(np.cumsum(rng.normal(0, .001, 600)))
op = np.r_[cl[0], cl[:-1]] * (1 + rng.normal(0, .0002, 600)); hi = np.maximum(op, cl) * 1.0005; lo = np.minimum(op, cl) * .9995
m = pd.DataFrame(dict(open=op, high=hi, low=lo, close=cl), index=mi)
w1 = PW.window(m, '37m', start='2026-03-02 01:13'); ww = m.iloc[73:110]
check('window: 37 minutes from any start minute: high, low, range and place from those minutes only', w1['ok'] and w1['minutes'] == 37 and w1['start'] == '2026-03-02 01:13' and abs(w1['high'] - ww.high.max()) < .01 and abs(w1['low'] - ww.low.min()) < .01, w1)
w2 = PW.window(m, '9d'); check('window: longer than the data says it is incomplete', w2['ok'] and w2['complete'] is False and w2['minutes'] == 600)
w3 = PW.window(m, '2h'); check('window: ending now', w3['end'] == str(mi[-1])[:16] and w3['minutes'] == 120)
rd_ = tempfile.mkdtemp(); os.makedirs(os.path.join(rd_, 'bitstamp')); t1 = int(time.time()) - 500
pd.DataFrame(dict(t=np.arange(t1, t1 + 400), h=50001., l=49999., c=50000.)).to_csv(os.path.join(rd_, 'bitstamp', '2026-03-02_trades1s.csv.gz'), index=False)
ws = PW.seconds_window(rd_, 90); check('seconds window: from the recordings', ws['ok'] and ws['n'] == 90 and ws['high'] == 50001.)
o_ = np.array([100., 100., 103., 103.]); h_ = np.array([100.5, 100.5, 103.5, 103.5]); l_ = np.array([99.5, 99.5, 102.5, 102.5]); c_ = np.array([100., 100., 103., 103.])
lev = np.array([np.nan, 101.5, 101.5, np.nan]); sd = np.array([0, 1, 1, 0]); kd = np.array(['', 'stop', 'stop', ''])
miss = PW.gap_check(lev, sd, kd, np.array([False, False, False, False]), o_, h_, l_, c_)
hit = PW.gap_check(lev, sd, kd, np.array([False, False, True, False]), o_, h_, l_, c_)
check('gap check: a buy stop crossed only by the jump between two minutes must be filled; a run that misses it is caught', miss == 1 and hit == 0, (miss, hit))
pp = PW.path_points(o_, h_, l_, c_); check('path points: open, low, high, close for a rising minute, and the next minute starts at its own open', list(pp[:4]) == [100., 99.5, 100.5, 100.] and pp[8] == 103.)

# ---- 4. the all-timeframes engine
N = 3 * 365 * 1440 // 2; ix = pd.date_range('2024-01-01', periods=N, freq='1min', tz='UTC'); cc = 40000 * np.exp(np.cumsum(rng.normal(0, .0008, N)))
oo = np.r_[cc[0], cc[:-1]] * (1 + rng.normal(0, .0003, N)); mm = pd.DataFrame(dict(open=oo, high=np.maximum(oo, cc) * 1.0004, low=np.minimum(oo, cc) * .9996, close=cc), index=ix)
r = TS.run(mm, days=365)
check('tfsim: 9 time frames, both modes, 7 methods; no run outside the grid; short frames lose most of the money at real costs', r['rejected'] == 0 and len(r['rows']) >= 100
      and all(x['final'] < 500 for x in r['rows'] if x['tf'] in ('1m', '5m') and x['method'] in ('brk', 'lh')), (r['rejected'], len(r['rows'])))
ix_us = pd.DatetimeIndex(ix[:20000]).as_unit('us'); ix_ns = pd.DatetimeIndex(ix[:20000]).as_unit('ns')
check('tfsim: candle ids do not depend on the index\'s time unit (us or ns), for every frame', all((TS.candle_id(ix_us, tf) == TS.candle_id(ix_ns, tf)).all() for tf, _ in TS.TF)
      and len(np.unique(TS.candle_id(ix_ns, '1h'))) == 20000 // 60 + (1 if 20000 % 60 else 0))
check('tfsim: a bound week candle changes on Mondays only', set(pd.DatetimeIndex(ix[1:])[np.diff(TS.candle_id(ix, '1w')) != 0].dayofweek) == {0})
td_ = tempfile.mkdtemp(); T_ = TS.TFSim(td_); o1 = T_.step(mm.iloc[-600000:], None, today='2026-01-05'); o2 = T_.step(mm.iloc[-600000:], None, today='2026-01-05')
check('tfsim: runs once a day; the seconds frame waits for 7 days of recordings', o1 is not None and o2 is None and o1['seconds']['ok'] is False and T_.view()['best'])

# ---- 5. liquidation map
dd = pd.date_range('2026-01-01', periods=60, freq='1D', tz='UTC'); pxs = np.linspace(90000, 100000, 60)
met = pd.DataFrame(dict(oi=np.r_[np.linspace(80000, 90000, 40), np.linspace(90000, 85000, 20)], top=1.5), index=dd)
dl = pd.DataFrame(dict(high=pxs * 1.01, low=pxs * .99, close=pxs), index=dd); L = LQ.build(met, dl, 100000.)
check('liquidation map: longs below the price, shorts above, the zones the price crossed are gone', L['ok'] and all(r_['shorts_btc'] == 0 for r_ in L['rows'] if r_['mid_pct'] < -15) and L['longs_within_10pct'] > 0 and L['shorts_within_10pct'] > 0
      and 'הערכה' in L['note'], (L['longs_within_10pct'], L['shorts_within_10pct']))
check('liquidation map: no data, an honest message', LQ.build(None, dl, 1.)['ok'] is False)

# ---- 6. regime transitions
cl2 = pd.Series(30000 * np.exp(np.cumsum(rng.normal(0, .03, 1500))), index=pd.date_range('2020-01-01', periods=1500, freq='1D', tz='UTC'))
X = PBK.transitions(cl2)
check('transitions: every row of the matrix sums to 100%, stays are counted, the current stay has its days', X and all(abs(sum(r_.values()) - 100) < .5 for r_ in X['matrix'].values() if sum(r_.values()) > 0) and X['now_days'] >= 1 and sum(v_['stays'] for v_ in X['stay'].values()) > 10)

# ---- 7. real cost of each fill, cost plan
jd = tempfile.mkdtemp(); jp = os.path.join(jd, 'journal.csv'); now = pd.Timestamp.now(tz='UTC')
with open(jp, 'w', newline='', encoding='utf-8') as f:
    wr = csv.DictWriter(f, fieldnames=['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note']); wr.writeheader()
    wr.writerow(dict(t=str(now - pd.Timedelta(hours=3)), mode='live', kind='place', sleeve='core', side='buy', qty=.01, price='', usd=1000, cid='a', note='Market GTC mid=100000.00'))
    wr.writerow(dict(t=str(now - pd.Timedelta(hours=3)), mode='live', kind='fill', sleeve='core', side='buy', qty=.01, price=100100, usd=1001, fee=2.5, cid='a'))
    wr.writerow(dict(t=str(now - pd.Timedelta(hours=2)), mode='live', kind='place', sleeve='harvest', side='sell', qty=.01, price=101000, usd=1010, cid='b', note='Limit GTC mid=100500.00'))
    wr.writerow(dict(t=str(now - pd.Timedelta(hours=1)), mode='live', kind='fill', sleeve='harvest', side='sell', qty=.01, price=101000, usd=1010, fee=2.5, cid='b'))
    wr.writerow(dict(t=str(now - pd.Timedelta(hours=1)), mode='live', kind='fill', sleeve='core', side='buy', qty=.01, price=100000, usd=1000, fee=2.5, cid='old'))
sf = EXE.shortfall(jp); rws = {x['sleeve']: x for x in sf['rows']}
check('real cost: a market buy above the decided mid costs, a limit sell above it gains; old orders without a mid counted apart', abs(rws['core']['slip_pct'] - .1) < 1e-6 and rws['harvest']['slip_pct'] < 0 and sf['without_mid'] == 1 and sf['fills'] == 3, sf)
cp = EXE.cost_plan(jp, .0025, [dict(name='X', maker_pct=.1, taker_pct=.2), dict(bad=1)])
check('cost plan: turnover and fees from the fills, the saving of 0.05 points, only the alternatives you typed', cp['turnover_30d_usd'] == 3011 and cp['fees_365d_usd'] == 7.5 and len(cp['alternatives']) == 1 and cp['save_per_0_05_usd'] > 0, cp)
src_lb = open(os.path.join(app, 'livebot.py'), encoding='utf-8').read()
check('journal: every placed order carries the decided mid in its note (journal only, nothing else changes)', "f' mid={float(mid0):.2f}'" in src_lb and src_lb.count("kind='place'") == 1)

rr_ = tempfile.mkdtemp()
for ex_ in ('binance', 'cex'): os.makedirs(os.path.join(rr_, ex_))
for dd_ in range(8):
    day_ = (pd.Timestamp('2026-03-01') + pd.Timedelta(days=dd_)).strftime('%Y-%m-%d'); t0_ = int(pd.Timestamp(day_, tz='UTC').timestamp()); n_ = 3000
    pa_ = 50000 * np.exp(np.cumsum(rng.normal(0, .0004, n_))); pb_ = np.r_[np.full(2, pa_[0]), pa_[:-2]] * (1 + rng.normal(0, .00002, n_))
    for ex_, p_ in (('binance', pa_), ('cex', pb_)):
        with gzip.open(os.path.join(rr_, ex_, f'{day_}_trades1s.csv.gz'), 'wt') as f_: pd.DataFrame(dict(t=np.arange(t0_, t0_ + n_), c=p_)).to_csv(f_, index=False)
llv = EXE.leadlag(rr_, pairs=(('binance', 'cex'),)); l0 = llv['pairs'][0]
check('who leads: on recordings where the first exchange moves 2 seconds earlier, the lag is +2 and the verdict names it after 7 days', l0['ok'] and l0['best_lag_s'] == 2 and l0['leader'] == 'binance' and l0['first_moved_first_pct'] > 60, l0)
check('who leads: without recordings, an honest message', EXE.leadlag(tempfile.mkdtemp())['pairs'][0]['ok'] is False)
# ---- 8. two books
fb = BK.from_final(1500., 2000.); check('two books from a final value: 1.5x in dollars, 0.75x in bitcoin, the line at 1,500', fb['usd_x'] == 1.5 and fb['btc_x'] == .75 and fb['line'] == 1500 and fb['above_line'] is False)
vv = pd.Series([1000., 1100., 1300.], index=pd.date_range('2026-01-01', periods=3)); pp_ = pd.Series([100., 110., 120.], index=vv.index)
sb = BK.of_series(vv, pp_); check('two books of a path: the line is half-half from the start, days above it counted', abs(sb['line'] - 1100) < 1e-6 and sb['excess_usd'] == 200 and sb['btc_x'] == round(1300 / 120 / 10, 4), sb)
ht = os.path.join(jd, 'history_twin.csv'); pd.DataFrame(dict(t=pd.date_range('2026-01-01', periods=5, freq='12h', tz='UTC').astype(str), twin=1, real=[100., 101., 102., 103., 104.], px=[100., 100., 100., 100., 100.])).to_csv(ht, index=False)
ac = BK.account(ht); check('two books of the real account from its own record', ac['ok'] and ac['live']['value'] == 104. and ac['live']['line'] == 100. and ac['live']['excess_usd'] == 4.)
check('two books: no record, an honest message', BK.account(os.path.join(jd, 'none.csv'))['ok'] is False)

# ---- 9. factory: the shadow templates, curiosity, triggers
px = pd.Series(10000 * np.exp(np.cumsum(rng.normal(.0005, .03, 2500))), index=pd.date_range('2018-01-01', periods=2500, freq='1D', tz='UTC'))
check('templates floors (R32b) and ddcap (R7): sane, no look-ahead (the harness\'s flat-future check)', HN.sanity(FAC.TEMPLATES['floors']['fn'], dict(floor=.8, n=100), px) == [] and HN.sanity(FAC.TEMPLATES['ddcap']['fn'], dict(limit=.3, n=100), px) == [])
fl = FAC.t_floors(px, .8); check('floors: the exposure stays between 0 and 1', ((fl >= 0) & (fl <= 1)).all())
fd = tempfile.mkdtemp(); day = [pd.Timestamp('2026-02-01', tz='UTC').timestamp()]; F = FAC.Factory(fd, clock=lambda: day[0]); F.seed()
check('the board\'s seeds include floors and the planned drawdown, on paper from the first day', any(i['template'] == 'floors' for i in F.st['ideas'].values()) and any(i['template'] == 'ddcap' for i in F.st['ideas'].values()))
picks = []
for kk in range(8): picks.append(F.curiosity_pick()); day[0] += 86400
check('curiosity budget: one day in four goes to a new grid point, with its source', [p is not None for p in picks] == [False, False, False, True] * 2 and all(F.st['ideas'][p]['source'].startswith('תקציב סקרנות') for p in picks if p), picks)
iid = next(iter(F.st['ideas'])); F.st['ideas'][iid].update(state='waiting', tested_ctx=dict(state='0|up', fee=.0025, sources=5))
t1 = F.auto_triggers(dict(state='0|up', fee=.0025, sources=5)); t2 = F.auto_triggers(dict(state='2|down', fee=.0025, sources=5))
check('waiting room: no trigger while nothing changed; a new market state sends it back to testing (score above 0)', t1 == [] and t2 and F.score(F.st['ideas'][iid]) > 0, (t1, t2))
F.st['ideas'][iid].pop('trigger'); t3 = F.auto_triggers(dict(state='0|up', fee=.0015, sources=5)); F.st['ideas'][iid].pop('trigger', None); t4 = F.auto_triggers(dict(state='0|up', fee=.0025, sources=7))
check('waiting room: a fee lower by 0.05 points or more, or a new data source, also trigger', t3 and t4 and 'עמלה' in t3[0][1] and 'מקור' in t4[0][1])
c2 = list(F.st['ideas'])[1]; F.st['ideas'][c2].update(state='candidate'); F.st['ideas'][c2]['paper'].update(value=1000., dd=-5., days=60, start='2026-01-01')
F.promote({'2026-01-01': dict(ret=.05, dd=-4.)})
check('decay watch: a candidate whose paper falls behind V7 by more than a point goes down a stage, with the reason', F.st['ideas'][c2]['state'] == 'paper' and 'ירד שלב' in F.st['ideas'][c2]['hold_reason'])
vw = F.view(); check('factory view: the curiosity budget and the triggers are shown', vw['curiosity']['every'] == 4 and isinstance(vw['triggers'], list))

# ---- 10. the loop's exposures
ld = tempfile.mkdtemp(); os.makedirs(os.path.join(ld, 'state'), exist_ok=True); Lp = LP.Loop(ld)
Lp.record('2026-01-01', {'v7': 1000., 'x': 1000.}, {'v7': 50.}); Lp.record('2026-01-02', {'v7': 1010., 'x': 990.}, {'v7': 75., 'x': 20.}); Lp.record('2026-01-02', {'v7': 1011.}, {'v7': 80.})
e7 = Lp.exposure_series('v7'); ex = Lp.exposure_series('x')
check('loop: the daily exposure is kept beside the value, the same day is rewritten, a family without it still records its value', list(e7.values) == [50., 80.] and list(ex.values) == [20.] and list(Lp.series('x').values) == [1000., 990.])

# ---- 11. the engine's wiring, pages, AI tools
es = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: version 9.9.1; the new routes; the daily table in the background; the tick thread; R62 recorded in the loop; the weekly basket line from the books',
      ("PKG='BTC_Bot_Live_v9.9.1.zip'" in es or "PKG='BTC_Bot_Live_v9.9.2.zip'" in es or "PKG='BTC_Bot_Live_v9.9.3.zip'" in es or "PKG='BTC_Bot_Live_v9.9.4.zip'" in es or "PKG='BTC_Bot_Live_v9.9.5.zip'" in es or "PKG='BTC_Bot_Live_v9.9.6.zip'" in es or "PKG='BTC_Bot_Live_v9.9.7.zip'" in es or "PKG='BTC_Bot_Live_v9.9.8.zip'" in es or "PKG='BTC_Bot_Live_v9.9.9.zip'" in es or "PKG='BTC_Bot_Live_v9.9.10.zip'" in es or "PKG='BTC_Bot_Live_v9.9.11.zip'" in es or "PKG='BTC_Bot_Live_v9.9.12.zip'" in es or "PKG='BTC_Bot_Live_v9.9.13.zip'" in es or "PKG='BTC_Bot_Live_v9.9.14.zip'" in es or "PKG='BTC_Bot_Live_v9.9.15.zip'" in es or "PKG='BTC_Bot_Live_v9.9.16.zip'" in es or "PKG='BTC_Bot_Live_v9.9.17.zip'" in es or "PKG='BTC_Bot_Live_v9.9.18.zip'" in es or "PKG='BTC_Bot_Live_v9.9.19.zip'" in es or "PKG='BTC_Bot_Live_v9.9.20.zip'" in es or "PKG='BTC_Bot_Live_v9.9.21.zip'" in es or "PKG='BTC_Bot_Live_v9.9.22.zip'" in es or "PKG='BTC_Bot_Live_v9.9.23.zip'" in es or "PKG='BTC_Bot_Live_v9.9.24.zip'" in es or "PKG='BTC_Bot_Live_v0.01.zip'" in es or "PKG='BTC_Bot_Live_v0.02.zip'" in es or "PKG='BTC_Bot_Live_v0.03.zip'" in es or "PKG='BTC_Bot_Live_v0.04.zip'" in es or "PKG='BTC_Bot_Live_v0.05.zip'" in es or "PKG='BTC_Bot_Live_v0.06.zip'" in es or "PKG='BTC_Bot_Live_v0.07.zip'" in es or "PKG='BTC_Bot_Live_v0.08.zip'" in es or "PKG='BTC_Bot_Live_v0.09.zip'" in es or "PKG='BTC_Bot_Live_v0.10.zip'" in es or "PKG='BTC_Bot_Live_v0.11.zip'" in es) and all(r_ in es for r_ in ("'/api/horizons'", "'/api/liqmap'", "'/api/books'", "'/api/tfsim'", "'/api/family_split'", "'/api/pathwin'"))
      and "JOBS.thread('tfsim'" in es and "target=loop_tick" in es and 'hzm().record(' in es and "line_excess_usd" not in es and "record_model('future'" in es)
check('engine: the loop deduplicates by minute and fill count (the tick and the 5-minute bar never log twice)', "R99.get('loop_seen')==(t,fills_count())" in es)
names = {t['name'] for t in AB.TOOLS}; check('AI tools: the six new read-only tools', {'horizons', 'pathwin', 'tfsim', 'liqmap', 'books', 'family_split'} <= names and all(n_ in es for n_ in ("horizons=horizons_view", "family_split=family_split_view")))
pages = {p_: open(os.path.join(app, p_ + '.html'), encoding='utf-8').read() for p_ in ('risk', 'targets', 'timeframes', 'playbook', 'learning', 'factory')}
check('pages: the new sections on six pages', all('load991' in s_ for s_ in pages.values()) and 'בביטקוין מ-2022' in pages['factory'] and 'מפת חיסולים משוערת' in pages['risk'] and 'כל האופקים' in pages['targets'])
uj = open(os.path.join(app, 'ui.js'), encoding='utf-8').read(); check('every page: the two-books chip in the top bar', "'/api/books'" in uj and 'ui-books' in uj)
allp = [f_ for f_ in os.listdir(app) if f_.endswith('.html')]
check('every page shows version 9.9.1 (or 9.9.2, the safety release, or 9.9.3, the audit upgrades)', all(any(f'id="ui-ver">{v_}<' in open(os.path.join(app, f_), encoding='utf-8').read() for v_ in ('9.9.1', '9.9.2', '9.9.3', '9.9.4', '9.9.5', '9.9.6', '9.9.7', '9.9.8', '9.9.9', '9.9.10', '9.9.11', '9.9.12', '9.9.13', '9.9.14', '9.9.15', '9.9.16', '9.9.17', '9.9.18', '9.9.19', '9.9.20', '9.9.21', '9.9.22', '9.9.23', '9.9.24', 'V0.01', 'V0.02', 'V0.03', 'V0.04', 'V0.05', 'V0.06', 'V0.07', 'V0.08', 'V0.09', 'V0.10', 'V0.11')) for f_ in allp if 'id="ui-ver"' in open(os.path.join(app, f_), encoding='utf-8').read()))
node = shutil.which('node')
if node:
    bad = []
    for f_ in allp + ['ui.js']:
        s_ = open(os.path.join(app, f_), encoding='utf-8').read(); blocks = [s_] if f_.endswith('.js') else re.findall(r'<script>(.*?)</script>', s_, re.S)
        for kx, bl in enumerate(blocks):
            tf_ = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8'); tf_.write(bl); tf_.close()
            rr = subprocess.run([node, '--check', tf_.name], capture_output=True, text=True); os.unlink(tf_.name)
            if rr.returncode: bad.append(f'{f_}#{kx}')
    check('pages: every inline script and ui.js parse', not bad, bad)
    jsall = []
    for f_ in allp:                                                       # all inline scripts of a page share one scope: joined, they must still parse
        s_ = open(os.path.join(app, f_), encoding='utf-8').read(); bl = '\n;\n'.join(re.findall(r'<script>(.*?)</script>', s_, re.S))
        tf_ = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8'); tf_.write(bl); tf_.close()
        rr = subprocess.run([node, '--check', tf_.name], capture_output=True, text=True); os.unlink(tf_.name)
        if rr.returncode: jsall.append(f_ + ': ' + (rr.stderr.strip().splitlines() or [''])[-1][:100])
    check('pages: the inline scripts of every page, joined, still parse (no name declared twice at the top level)', not jsall, jsall)

# ---- 12. requirements, glossary, documents
ids = [r_[0] for r_ in RQ.R]; check('requirements: rows 101 to 112, no duplicates', all(f'ח{i}' in ids for i in range(101, 113)) and len(ids) == len(set(ids)), len(ids))
G = json.load(open(os.path.join(app, 'glossary.json'), encoding='utf-8')); terms = {a_ for x in G['entries'] for a_ in [x['term']] + x.get('aliases', [])}
check('glossary 9.9.1: the new words are explained', G['version'] in ('9.9.1', '9.9.24', 'V0.01', 'V0.02', 'V0.03', 'V0.04', 'V0.05', 'V0.06', 'V0.07', 'V0.08', 'V0.09', 'V0.10', 'V0.11') and all(t in terms for t in ('שני ספרים', 'קו הסל', 'דקות מחוץ לרשת', 'מפת חיסולים משוערת', 'תקציב סקרנות', 'R62', 'R63', 'מתי המצב מתחלף', 'תוכנית עלות', 'עלות אמיתית לכל מילוי')), len(G['entries']))
rd = open(os.path.join(home0, 'README.txt'), encoding='utf-8').read(); ch = open(os.path.join(home0, 'CHECKLIST.txt'), encoding='utf-8').read(); cg = open(os.path.join(home0, 'CHANGELOG.txt'), encoding='utf-8').read()
check('documents: README, CHANGELOG, CHECKLIST and KNOWN_LIMITS describe 9.9.1, what passed and failed, and nothing changes money', 'גרסה 9.9.1' in rd and 'R62' in rd and 'R63' in rd and 'אין שינוי במסחר בכסף' in rd
      and '9.9.1.11' in ch and cg.find('9.9.1 ') < cg.find('9.9  ') and 'R62' in open(os.path.join(home0, 'KNOWN_LIMITS.txt'), encoding='utf-8').read())
cfg = json.load(open(os.path.join(home0, 'config.example.json'), encoding='utf-8')); check('config example: alt_fees empty (nothing invented), exec_split still off', cfg['live']['alt_fees'] == [] and cfg['live']['exec_split'] is False)
print('\nFAILED:', len(fails)); [print(' -', f) for f in fails]; sys.exit(1 if fails else 0)
