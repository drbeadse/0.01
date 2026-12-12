"""7.7: live swings (history, continuation, legs and snapshots), the swing-quality forecast and the forecast board, and research
round 13 on synthetic data with a planted answer (a fear effect, Binance leading Bitstamp by one minute, a CEX.IO gap that closes)."""
import os, sys, json, tempfile, shutil, time, math, gzip
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import numpy as np, pandas as pd
import labk as K, swings_live as SW, forecasts as FC, r13 as R13
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
rng = np.random.default_rng(11); N = 1440 * 400
idx = pd.date_range('2024-06-01', periods=N, freq='1min', tz='UTC'); cl = 60000 * np.exp(np.cumsum(rng.normal(0, .0011, N)))
m = pd.DataFrame(dict(open=cl, high=cl * 1.0002, low=cl * .9998, close=cl, volume=1.), index=idx.as_unit('s'))   # seconds, like the engine's frame
home = tempfile.mkdtemp(prefix='sw_'); os.makedirs(f'{home}/state')
class Rec:
    def window(self, ex, t0, t1): return dict(seconds=60, buy_share=.6, book_imb=.1)
fc = FC.Forecasts(home); sw = SW.Swings(home, rec=Rec(), forecasts=fc, extra=lambda: dict(sig30=.03, fng=40))
m1 = m.iloc[:N - 1440 * 20]; sw.daily(m1)
H = sw.hist
check('history: every size has legs, per year, false starts and follower numbers', all(H['sizes'][f'{t:g}']['all'] and H['sizes'][f'{t:g}']['all']['legs'] > 0 for t in SW.TH[:5]), {k: (v['all'] or {}).get('legs') for k, v in H['sizes'].items()})
a = H['sizes']['0.02']['all']
check('break-even of a 2% follower = (1.02)^2 x 1.006 - 1 = 4.67%', abs(a['breakeven_amp_pct'] - ((1.02 ** 2) * 1.006 - 1) * 100) < .01, a['breakeven_amp_pct'])
check('the confirmation comes after the turning point (median minutes > 0)', a['med_confirm_minutes'] > 0, a)
check('swing-quality walk-forward record and model table written', fc.model.get('0.02') and fc.model['0.02']['tab'], list(fc.model))
# continuation: the live zigzag after the history run plus steps = one zigzag over all minutes
for k in range(20):
    sw.step(m.iloc[N - 1440 * 20 - 3 * 1440 + k * 1440: N - 1440 * 20 + (k + 1) * 1440])
tm = SW.mins(m.index[m.index >= pd.Timestamp('2016-01-01', tz='UTC')]); c = m.close.values; ok = True; info = []
for th in SW.TH:
    st = np.zeros(7); nmax = len(c) // 5 + 100; o = [np.zeros(nmax, np.int64), np.zeros(nmax, np.int64), np.zeros(nmax), np.zeros(nmax, np.int64)]; K.k_zigzag(tm, c, th, st, *o)
    s2 = sw.st[f'{th:g}']
    same = np.allclose(st[:6], s2[:6]) and (not sw.pivots[f'{th:g}'] or sw.pivots[f'{th:g}'][-1][0] == int(o[1][int(st[6]) - 1]))
    ok &= bool(same); info.append((th, same))
check('live swings continued step by step = one run over all minutes, at all seven sizes', ok, info)
lg = list(sw.recent['0.01'])
check('legs recorded live with their three times and the follower capture formula', lg and all(x['confirmed'] >= x['start'] and x['end_confirmed'] >= x['end'] for x in lg) and abs(lg[-1]['capture_pct'] - ((1 + lg[-1]['amp'] / 100) / 1.01 ** 2 - 1 - .006) * 100) < .01, lg[-1] if lg else None)
check('snapshots of the market around legs of 1% and more (from the recording)', 'snap' in lg[-1] and lg[-1]['snap']['at_confirm']['bitstamp']['buy_share'] == .6 and lg[-1]['snap']['context']['fng'] == 40, lg[-1].get('snap'))
check('legs under 1% have no snapshot', all('snap' not in x for x in sw.recent['0.005']))
L = fc._ledger()
check('swing-quality forecasts written at each 2% and 5% confirmation, graded when the leg ends', len(L) > 3 and L.outcome.notna().sum() >= 1 and set(L.X.unique()) <= {.02, .05}, (len(L), int(L.outcome.notna().sum())))
g = L[L.outcome.notna()]
check('graded outcome = the leg reached 2.5x the size', all((r.amp >= 2.5 * r.X * 100) == (r.outcome == 1) for r in g.itertuples()), g[['X', 'amp', 'outcome']].tail(3).values.tolist())
v = sw.view(); check('view: current leg per size, recent legs, history', len(v['current']) == 7 and v['recent'] and v['hist'], [x['size'] for x in v['current']])
sw2 = SW.Swings(home, forecasts=fc); check('live state reloads (same extremes and last minute)', sw2.last_tm == sw.last_tm and np.allclose(sw2.st['0.02'], sw.st['0.02']))
# ---------------- the board on a planted ledger
P = []; t0 = pd.Timestamp('2026-01-01')
for i in range(400):
    made = t0 + pd.Timedelta(days=i * .5); o_ = float(rng.random() < .7)
    P.append(dict(key=f'd{i}', kind='dir', made=str(made), due=str(made + pd.Timedelta(days=1)), h=1, p=.7, outcome=o_))
pd.DataFrame(P).to_csv(f'{home}/state/predictions.csv', index=False)
st_ = pd.Series(np.r_[np.zeros(100), np.full(150, 3)], index=pd.date_range('2026-01-01', periods=250, freq='1D'))
B = fc.board(states=st_, now=pd.Timestamp('2026-07-20'))
d1 = B['dir'][0]; w = d1['windows']
check('board: windows of 30, 90, 365 days count only forecasts made in them', w['30']['n'] == 60 and w['90']['n'] == 180 and w['all']['n'] == 400, {k: (x or {}).get('n') for k, x in w.items()})
check('board: Brier of a constant 70% forecast when 70% happen is about 0.21; the naive forecast learns the same rate', abs(w['all']['brier'] - .21) < .02 and abs(w['all']['brier_naive'] - .21) < .03, w['all'])
check('board: calibration bin 70-80 says 70, came about 70', any(x['lo'] == 70 and abs(x['came'] - 70) < 6 for x in d1['calibration']), d1['calibration'])
check('board: by market state (two states planted)', d1['states'] and {x['state'] for x in d1['states']} == {0, 3}, d1['states'])
P2 = [dict(r, p=1. if r['outcome'] == 1 else 0.) for r in P]; pd.DataFrame(P2).to_csv(f'{home}/state/predictions.csv', index=False)
P3 = pd.DataFrame(P2); P3.loc[len(P3)] = dict(key='r1', kind='range', made='2026-07-19 16:05', due='2026-07-20 16:05', h=np.nan, p=np.nan, outcome=1.)
P3['rule'] = np.where(P3.kind == 'range', '1d', None); P3['set'] = np.where(P3.kind == 'range', 'frozen', None); P3['side'] = np.where(P3.kind == 'range', 'low', None); P3['prob'] = np.where(P3.kind == 'range', 30, np.nan)
P3.to_csv(f'{home}/state/predictions.csv', index=False); B3 = fc.board(now=pd.Timestamp('2026-07-20'))
check('board: dates written in two forms (day only, and day with time) are both read', B3['dir'][0]['windows']['30']['n'] == 60 and B3['range'] and B3['range'][0]['by_window'][0]['windows'] == 1, (B3['dir'][0]['windows']['30'], B3['range'][:1]))
pd.DataFrame(P2).to_csv(f'{home}/state/predictions.csv', index=False)
B2 = fc.board(now=pd.Timestamp('2026-07-30')); w2 = B2['dir'][0]['windows']['all']
check('board: perfect forecasts have Brier 0 and skill 100%', w2['brier'] == 0 and w2['skill_pct'] == 100., w2)
check('board: swing quality section present', isinstance(B2['swq'], list) and B2['swq'], B2['swq'][:1])
s_ = FC.climatology(np.array(['2026-01-03'], 'datetime64[s]'), np.array(['2026-01-04'], 'datetime64[s]'), np.array([1.]))
check('naive forecast with nothing resolved before = 0.5', abs(s_[0] - .5) < 1e-12, s_)
# ---------------- round 13 on planted data
h13 = tempfile.mkdtemp(prefix='r13_'); os.makedirs(f'{h13}/data/collect'); os.makedirs(f'{h13}/state')
Nd = 2500; days = pd.date_range('2018-02-01', periods=Nd, freq='1D', tz='UTC'); fg = rng.integers(25, 75, Nd).astype(float); fear = rng.random(Nd) < .08; fg[fear] = 10
ret = rng.normal(.001, .03, Nd); ret[np.where(fear)[0][np.where(fear)[0] + 7 < Nd] + 3] += .08          # a planted rise 3 days after extreme fear
px = 10000 * np.cumprod(1 + ret)
pd.DataFrame(dict(t=(days.asi8 // 10 ** 9 if days.unit == 'ns' else days.as_unit('s').asi8), value=fg.astype(int), cls='x')).to_csv(f'{h13}/data/collect/fear_greed.csv', index=False)
mi = pd.date_range('2025-01-01', periods=60000, freq='1min', tz='UTC'); rb = rng.normal(0, .001, 60000); rs = np.r_[0, rb[:-1]] * .8 + rng.normal(0, .0003, 60000)
bs = 90000 * np.exp(np.cumsum(rs)); bn = 90000 * np.exp(np.cumsum(rb))
dd = pd.DataFrame(dict(open=px, high=px, low=px, close=px, volume=1.), index=days)
mm = pd.concat([dd.resample('1min').ffill().iloc[:0], pd.DataFrame(dict(open=bs, high=bs, low=bs, close=bs, volume=1.), index=mi)])
pd.DataFrame(dict(t=mi.as_unit('s').asi8, c=bn, v=1., tb=.5)).to_csv(f'{h13}/data/collect/vision_klines_1m.csv.gz', index=False, compression='gzip')
pr = np.zeros(60000)
for i in range(1, 60000): pr[i] = .9 * pr[i - 1] + rng.normal(0, .0005)
mid = bs * (1 + pr); pd.DataFrame(dict(t=mi.as_unit('s').asi8, bid_o=mid - 5, bid_h=mid - 5, bid_l=mid - 5, bid_c=mid - 5, ask_o=mid + 5, ask_h=mid + 5, ask_l=mid + 5, ask_c=mid + 5)).to_csv(f'{h13}/data/collect/cex_quotes_1m.csv.gz', index=False, compression='gzip')
daily_m = pd.DataFrame(dict(open=px, high=px, low=px, close=px, volume=1.), index=days)
o13 = R13.run(h13, pd.concat([daily_m, mm]).sort_index())
A = o13['A']; B13 = o13['B']; C = o13['C']
check('round 13 A: the planted rise after extreme fear is found in both periods (7 days, interval above zero)', A['status'] == 'בוצע' and A['passes']['fear20_7d'], {k: v.get('fear20_7d') for k, v in A['periods'].items()})
check('round 13 A: no effect claimed after greed (none planted)', not A['passes']['greed80_7d'], A['passes'])
check('round 13 B1: Binance leads Bitstamp by one minute, most of the next minute explained', B13['B1']['status'] == 'בוצע' and B13['B1']['lead_lag'] == 1 and B13['B1']['r2_next_minute_pct'] > 50, {k: B13['B1'].get(k) for k in ('lead_lag', 'r2_next_minute_pct')})
check('round 13 B3: follow-through measured against the 0.60% cost and not passed (moves of basis points)', B13['B3']['rows'] and not any(v['passes'] for v in B13['B3']['rows'].values()), list(B13['B3']['rows'].items())[:2])
check('round 13 B2: waits for 7 days of recording', B13['B2']['status'] == 'מחכה להקלטה', B13['B2'])
check('round 13 C: CEX.IO gap half-life about 6.6 minutes (AR 0.9), spread about 11 basis points', C['status'] == 'בוצע' and 5 < C['half_life_min'] < 8.5 and abs(C['spread_bp_median'] - 10 / 90000 * 1e4) < 1 and C['C2'], {k: C.get(k) for k in ('ar1', 'half_life_min', 'spread_bp_median')})
check('round 13: the rules text is written into the result, and the file saved', 'A1' in o13['prereg'] and R13.load(h13)['A']['status'] == 'בוצע')
e13 = tempfile.mkdtemp(prefix='r13e_'); os.makedirs(f'{e13}/state'); o0 = R13.run(e13, daily_m)
check('round 13 without data: says what is missing, no error', o0['A']['status'] == 'אין נתונים' and o0['B']['B1']['status'] == 'אין נתונים' and o0['C']['status'] == 'אין נתונים')
for d in (home, h13, e13): shutil.rmtree(d, ignore_errors=True)
print('\nFAILED:' if fails else '\nALL PASSED', fails or ''); sys.exit(1 if fails else 0)
