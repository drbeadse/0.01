"""9.9.20: several coins and several tracks at once, on paper (coins.py, multi.py). No exchange, no internet: the file server here is a stand-in."""
import os, sys, time, json, tempfile, math, io, zipfile, urllib.error
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import coins as CN, multi as M, loop as LP
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')
def zipped(name, text):
    b = io.BytesIO(); z = zipfile.ZipFile(b, 'w'); z.writestr(name, text); z.close(); return b.getvalue()

# ---------------------------------------------------------------- 1. the files
t0 = 1704067200                                              # 2024-01-01
rows = '\n'.join(f'{(t0 + 3600 * i) * 1000},100,101,99,{100 + i},5,{(t0 + 3600 * i) * 1000 + 3599999},1,1,1,1,0' for i in range(48))
head = 'open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore\n'
a = CN.parse_klines(zipped('a.csv', head + rows)); b = CN.parse_klines(zipped('a.csv', rows)); c = CN.parse_klines(zipped('a.csv', rows.replace('000,100,', '000000,100,')))
check('1a. a candle file is read the same with a header line, without one, and with times in microseconds', len(a) == 48 and a.equals(b) and list(c.t) == list(a.t) and a.t.iloc[0] == t0 and a.c.iloc[-1] == 147, (len(a), len(b), c.t.iloc[0] if len(c) else None))
f = CN.parse_funding(zipped('f.csv', 'calc_time,funding_interval_hours,last_funding_rate\n' + '\n'.join(f'{(t0 + 28800 * i) * 1000 + 7},8,0.0001' for i in range(6))))
check('1b. a funding file: the payment is put on its hour (it is stamped a few milliseconds late)', len(f) == 6 and list(f.t) == [t0 + 28800 * i for i in range(6)] and abs(f.rate.sum() - .0006) < 1e-12, f.t.tolist()[:2])
check('1c. an empty file is an empty table, not a crash', len(CN.parse_klines(zipped('a.csv', head))) == 0 and len(CN.parse_funding(zipped('f.csv', 'calc_time,funding_interval_hours,last_funding_rate\n'))) == 0)

# a stand-in for the file server: AAA from 2020-01, BBB listed 2023-06, CCC never; one month of AAA broken
asked = []; NOW = pd.Timestamp('2024-03-10 12:00').timestamp()
def month_file(sym, kind, per):
    d0 = pd.Timestamp(per + '-01') if len(per) == 7 else pd.Timestamp(per); d1 = d0 + (pd.offsets.MonthBegin(1) if len(per) == 7 else pd.Timedelta(days=1))
    hrs = pd.date_range(d0, d1, freq='h', inclusive='left'); sec = (hrs - pd.Timestamp('1970-01-01')) // pd.Timedelta(seconds=1)
    if kind == '1h': return zipped('k.csv', head + '\n'.join(f'{s * 1000},1,1,1,{100 + (s % 86400) / 86400.},1,0,0,0,0,0,0' for s in sec))
    return zipped('f.csv', 'calc_time,funding_interval_hours,last_funding_rate\n' + '\n'.join(f'{s * 1000 + 3},8,0.0001' for s in sec if s % 28800 == 0))
def fetch(url):
    asked.append(url); p = url.split('/'); sym = p[-2] if 'fundingRate' in url else p[-3]; kind = 'fund' if 'fundingRate' in url else '1h'; per = p[-1].replace('.zip', '').split('-', 2)[2]
    first = dict(AAAUSDT='2020-01', BBBUSDT='2023-06').get(sym)
    if first is None or per[:7] < first or per > '2024-03-08': raise urllib.error.HTTPError(url, 404, 'nf', None, None)
    if sym == 'AAAUSDT' and per == '2021-05' and kind == '1h': raise OSError('cut off')
    return month_file(sym, kind, per)
home = tempfile.mkdtemp(); K = CN.Coins(home, fetch=fetch, fetch_json=None, base='http://x', fapi='http://y', universe=['AAAUSDT', 'BBBUSDT', 'CCCUSDT'], clock=lambda: NOW)
r1 = K.step(60, now=NOW); n1 = len(asked)
for _ in range(30):
    r = K.step(60, now=NOW)
    if not r['got']: break
Cp, Fp = K.panel()
check('1d. a coin listed later is found by halving (a few requests), not by asking every month since 2020', K.st['first'].get('BBBUSDT') == '2023-06' and sum('BBBUSDT-1h-20' in u and u.split('-1h-')[1][:7] < '2023-06' for u in asked) <= 8, K.st.get('first'))
check('1e. a coin that is not there at all is left out, and the others are fetched', 'CCCUSDT' not in Cp.columns and {'AAAUSDT', 'BBBUSDT'} <= set(Cp.columns), list(Cp.columns))
check('1f. the download resumes: a first call takes its share, later calls the rest; months, then the days of the running month', r1['asked'] <= 60 and r1['left'] > 0 and Cp.index[0] == pd.Timestamp('2020-01-01') and Cp.index[-1] >= pd.Timestamp('2024-03-08'), (r1, Cp.index[0], Cp.index[-1]))
check('1g. one broken file does not stop the others, is reported, and is asked again next time', 'AAAUSDT' in K.st['errors'] and any(w[2] == '2021-05' for w in K.wanted(NOW)) and K.view(NOW)['coins'][0]['error'], K.st['errors'])
check('1h. the funding table carries the rate at its hour and zero elsewhere', abs(float(Fp['AAAUSDT'].loc['2022-01-01':'2022-01-01'].sum()) - .0003) < 1e-12 and float(Fp['BBBUSDT'].loc[:'2023-05-31'].abs().sum()) == 0, float(Fp['AAAUSDT'].loc['2022-01-01':'2022-01-01'].sum()))
n2 = len(asked); K.step(60, now=NOW)
check('1i. when everything is there, a later run asks almost nothing (only what is still missing)', len(asked) - n2 <= 6, len(asked) - n2)

# ---------------------------------------------------------------- 2. the tracks
rng = np.random.default_rng(10); n = 24 * 900; idx = pd.date_range('2024-01-01', periods=n, freq='h'); cols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT', 'LTCUSDT']
mk = rng.normal(0, .006, n).cumsum(); C = pd.DataFrame({c: 100 * np.exp(mk + rng.normal(0.00002 * i, .004, n).cumsum()) for i, c in enumerate(cols)}, index=idx)
F = pd.DataFrame(0., index=idx, columns=cols); F.loc[idx.hour % 8 == 0] = .0003 + rng.normal(0, .00005, (int((idx.hour % 8 == 0).sum()), len(cols)))
R = M.run(C, F); J = M.judge(R['daily'], R['bench'], R['P'])
C2 = C.copy(); C2.iloc[-300:] *= np.linspace(1, 1.6, 300)[:, None]; F2 = F.copy(); F2.iloc[-300:] = .01; R2 = M.run(C2, F2)
check('2a. no track looks ahead: changing the last 300 hours of prices and funding changes nothing before them, in any of the 15 variants', R['hourly'].shape[1] == M.N_TRIED == 15 and float((R['hourly'].iloc[:-300] - R2['hourly'].iloc[:-300]).abs().max().max()) == 0.)
D = C.resample('1D').last(); Wr = M.w_rank(D, dict(look=30), M.P0); ch = (Wr.diff().abs().sum(axis=1) > 0)
check('2b. the ranking track holds the same amount long and short, never more than the account, and decides once a week', float(Wr.sum(axis=1).abs().max()) < 1e-9 and float(Wr.abs().sum(axis=1).max()) <= 1 + 1e-9 and int(ch.sum()) <= len(D) // 7 + 2 and int(ch.sum()) > 20, int(ch.sum()))
Wt = M.w_trend(D, M.VARIANTS['trend'][0], M.P0); Wl = M.w_trend(D, M.VARIANTS['trend'][3], M.P0)
check('2c. the trend track goes short as well as long; its long-only variant never does; a coin never takes more than half the account', float(Wt.min().min()) < 0 and float(Wl.min().min()) >= 0 and float(Wt.abs().max().max()) <= .5)
free = M.run(C, F, dict(fee_perp=0., fee_spot=0., slip=0.)); dear = M.run(C, F, dict(fee_perp=.002, slip=.001))
check('2d. costs are charged on every change of position: every variant earns less with them, the hourly track most of all',
      all(float(dear['hourly'][k].sum()) < float(free['hourly'][k].sum()) for k in R['hourly'].columns) and (free['hourly']['f_24_12'].sum() - R['hourly']['f_24_12'].sum()) > (free['hourly']['t_50_100_200_l'].sum() - R['hourly']['t_50_100_200_l'].sum()))
F0 = F * 0; Fn = -F
check('2e. the funding track earns the funding and nothing else: positive funding pays it, zero or negative funding keeps it out',
      float(R['hourly']['c_10_3'].sum()) > .2 and float(M.run(C, F0)['hourly']['c_10_3'].abs().sum()) == 0 and float(M.run(C, Fn)['hourly']['c_10_3'].abs().sum()) == 0, float(R['hourly']['c_10_3'].sum()))
Flong = M.run(C, F)['hourly']['t_20_60_120_l'].sum(); Fzero = M.run(C, F0)['hourly']['t_20_60_120_l'].sum()
check('2f. a long contract position pays the funding when it is positive', Fzero > Flong, (round(float(Fzero), 4), round(float(Flong), 4)))
Wf = M.w_fast(C, M.VARIANTS['fast'][0], M.P0); Cx = C.copy(); Cx.iloc[-1] *= 2
check('2g. the hourly track decides on a closed candle: the position of an hour does not depend on that hour', float((M.w_fast(Cx, M.VARIANTS['fast'][0], M.P0).iloc[-1] - Wf.iloc[-1]).abs().sum()) == 0 and float(Wf.abs().sum(axis=1).max()) <= 1 + 1e-9)

# ---------------------------------------------------------------- 3. the judge and the allocator
check('3a. the t a track needs rises with the number of variants tried (15 here), the same rule as the arena', J['t_required'] == round(math.sqrt(2 * math.log(16)) + .5, 2) and M.t_required(100) > M.t_required(15), J['t_required'])
Dl = R['daily'].copy(); Dl2 = Dl.copy(); Dl2.iloc[-180:] = Dl2.iloc[-180:].values[::-1] * 3 + .01
check('3b. the variant of each track is chosen on the FIT days only: other HOLD days do not change the choice', M.choose(Dl, R['P']) == M.choose(Dl2, R['P']), M.choose(Dl, R['P']))
di = pd.date_range('2024-01-01', periods=500, freq='D'); g = np.random.default_rng(3)
T = pd.DataFrame({'trend': g.normal(.002, .02, 500), 'rank': g.normal(.002, .01, 500), 'carry': g.normal(.0005, .0001, 500), 'fast': g.normal(-.004, .02, 500)}, index=di); w, a = M.allocate(T)
T3 = T.copy(); T3.iloc[-1] = 9.; w3, _ = M.allocate(T3)
check('3c. the allocator: weights add to one, no track gets more than half, the calmer of two equal tracks gets more, a losing track gets less, and a day is weighted from the days before it',
      abs(float(w.sum(axis=1).min()) - 1) < 1e-9 and abs(float(w.sum(axis=1).max()) - 1) < 1e-9 and float(w.max().max()) <= .5 + 1e-9 and w['rank'].iloc[-1] > w['trend'].iloc[-1] > w['fast'].iloc[-1] and w.iloc[-1].equals(w3.iloc[-1]), w.iloc[-1].round(3).to_dict())
rows = {x['track']: x for x in J['rows']}
check('3d. the report has every track, the allocator and the two holdings, each with FIT and HOLD apart', set(rows) == {'trend', 'rank', 'carry', 'fast', 'alloc', 'alloc_risk', 'hold_btc', 'hold_eq'} and all(x['fit']['n'] == 720 and x['hold']['n'] == 180 for x in J['rows']), {k: v['hold']['n'] for k, v in rows.items()})
weak = pd.Series(g.normal(.0002, .02, 900)); strong = pd.Series(g.normal(.01, .02, 900))
check('3e. a track passes only with t above the bar in HOLD and a positive FIT', M.stats(weak.iloc[-180:])['t'] < J['t_required'] < M.stats(strong.iloc[-180:])['t'], (M.stats(weak.iloc[-180:])['t'], M.stats(strong.iloc[-180:])['t']))

# ---------------------------------------------------------------- 4. the live record
h2 = tempfile.mkdtemp(); clk = [idx[-40].timestamp() + 3700]; m = M.Multi(h2, clock=lambda: clk[0])
o = m.step(C.iloc[:120], F); check('4a. with too little history it waits and says why', o['ready'] is False and 'ימים' in o['why'])
o1 = m.step(C.iloc[:-39], F); v0 = json.loads(json.dumps(m.st['live']))
check('4b. the first run starts the live record empty: the past is never counted as live', o1['ready'] and v0 == {} and all(x['live'] is None for x in o1['rows']), v0)
clk[0] = idx[-1].timestamp() + 3700; o2 = m.step(C, F); L = m.st['live']
exp = float((1 + R['hourly'][J['chosen']['trend']].iloc[-39:]).prod() - 1); got = float(np.prod([1 + v for v in L['trend'].values()]) - 1)
check('4c. later runs add exactly the hours since the last one, for every track, the allocator and holding', set(L) == {'trend', 'rank', 'carry', 'fast', 'alloc', 'alloc_risk', 'hold_btc'} and abs(exp - got) < 1e-9, (exp, got))
o3 = m.step(C, F); check('4d. running again on the same hour adds nothing', json.dumps(m.st['live'], sort_keys=True) == json.dumps(L, sort_keys=True))
m2 = M.Multi(h2, clock=lambda: clk[0]); check('4e. the record survives a restart', m2.st['live'] == L and m2.st['last_t'] == m.st['last_t'])
tr = {x['track']: x for x in o2['rows']}['trend']
check('4f. the view says what each track holds now, its share of the money, and its live value in the paper account', tr['now']['coins'] and tr['weight'] is not None and abs(tr['live']['value'] - 10000 * (1 + got)) < .02 and o2['paper_usd'] == 10000, tr['live'])
clk[0] = idx[-1].timestamp() + 600; o4 = M.Multi(tempfile.mkdtemp(), clock=lambda: clk[0]).step(C, F)
check('4g. the candle that is still running is not used', o4['at'] == str(idx[-2]), o4['at'])
small = M.Multi(tempfile.mkdtemp(), clock=lambda: idx[-1].timestamp() + 3700).step(C, F, dict(paper_usd=30.))
check('4h. with a small paper account the positions under the minimum order are counted, so the paper does not flatter a small account', sum((x['now'] or {}).get('small', 0) for x in small['rows']) > 0 and sum((x['now'] or {}).get('small', 0) for x in o2['rows']) == 0)

# ---------------------------------------------------------------- 5. in the bot
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); lh = src('learning.html')
check('5a. the engine runs the tracks once an hour in a thread of its own, hands them to the learning page and to /api/multi, and records the allocator in the loop',
      "threading.Thread(target=multi_job,name='multi',daemon=True).start()" in eng and "('multi',multi_view)" in eng and "/api/multi" in eng and "'mt_alloc'" in eng and 'mt_alloc' in LP.FAM and LP.FAM['mt_alloc']['route'] is None)
check('5b. the page shows the tracks, the download and the notes', all(k in lh for k in ('mttb', 'mtdl', 'mtnote', 'D.multi')))
check('5c. the switch and the settings are in config.example.json and explained', cx['engine_safety'].get('multi') is True and cx['multi']['paper_usd'] == 10000 and all(k in cx.get('_doc_9.9.20', {}) for k in ('engine_safety.multi', 'multi', 'multi_data')))
check('5d. the two modules cannot send an order or read a key', not any(w in src('coins.py') + src('multi.py') for w in ('api_key', 'secret', 'place_order', 'livebot', 'cexapi')))
import liveness as LV
check('5e. the liveness guard watches the tracks', any(p[0] == 'multi' for p in LV.PARTS) if hasattr(LV, 'PARTS') else "('multi'," in src('liveness.py'))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
