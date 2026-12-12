"""V0.05: the profit area measured for real, where the money goes against V7, and the size of the next move.
  1. the real account gets a t against V7 without the interest it cannot earn (until V0.04 it had none: the profit area stayed at 2);
  2. the breakdown of its gap to V7 (interest, a different share of bitcoin, fees, the rest) adds up exactly, and names the costliest part;
  3. the size of the next move: no look-ahead, a clustering series is found and a flat one is not, alive only with history + vault +
     14 live forecasts, at most 2 points in the rating; the vault's verdicts as research_V0.05 recorded them;
  4. the crowd's positioning: on the board with no vote, the day before's value, the right sign;
  5. the switches and the engine's wiring."""
import os, sys, json, time, tempfile
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done
import loop as LP, authority as AUT, scorecard as SC, attrib as ATR, magnitude as MG, crowd as CRW, consensus as CNS, histstore as HS

# ---- 1. the real account against a fair benchmark
hl = tempfile.mkdtemp(); os.makedirs(os.path.join(hl, 'state')); L = LP.Loop(hl, log=lambda *a: None, notify=lambda t: None)
days = pd.date_range('2026-10-01', periods=60, freq='D'); rng = np.random.default_rng(3)
btc = 1000 * np.exp(np.cumsum(rng.normal(0, .02, 60)))
v7n = pd.Series(btc, index=days)                                            # V7 without interest (here: always in bitcoin, for simplicity)
v7 = v7n * np.exp(np.cumsum(np.full(60, .035 / 365)))                       # V7 with 3.5% a year of interest on its cash
real = v7n * np.exp(np.cumsum(rng.normal(0, .00005, 60)))                   # a real account that copies V7's decisions closely, with no interest
for i in range(60):
    L.record(str(days[i].date()), dict(v7=float(v7.iloc[i]), v7n=float(v7n.iloc[i]), real=float(real.iloc[i])))
L.evaluate(None, None, None, str(days[-1].date())); v = L.st['verdicts']['real']
t_fair = AUT.t_of(v); t_raw = (v.get('vs_bench_v7') or {}).get('t')
check('1a. the real account now has a t (until V0.04 none: the rating read None and the profit area stayed at 2 forever)', t_fair is not None and v.get('verdict') == 'מדד', v.keys())
check('1b. against V7 without interest a copy of V7 is about even; against V7 as it is the interest alone puts it far behind', abs(t_fair) < 2.5 and t_raw is not None and t_raw < -5, (t_fair, t_raw))
check('1c. the fair benchmark is named, with why', v.get('bench_of') == 'v7n' and 'ריבית' in (v.get('fair_why') or ''))
g = SC.goal_rating(dict(live_days=31, t_vs_v7=t_fair, t_vs_v7_raw=t_raw, profit_bench='v7n'))
check('1d. after 30 live days the profit area is 5 + 2.5 t against the fair benchmark (about 5 for a copy of V7); V7 as it is is shown with no points',
      abs(g['areas']['profit']['score'] - max(0., min(10., 5 + 2.5 * t_fair))) < .051 and any('להשוואה' in p['what'] and p['points'] == 0. for p in g['areas']['profit']['parts']), g['areas']['profit'])
check('1e. before 30 days it still does not count', SC.goal_rating(dict(live_days=20, t_vs_v7=3., profit_bench='v7n'))['areas']['profit']['score'] == 2.)
L.real_bench = 'v7'; L.evaluate(None, None, None, str(days[-1].date())); v2 = L.st['verdicts']['real']
check('1f. profit.bench=v7 (or an account that earns interest) measures against V7 as it is', v2.get('bench_of') == 'v7' and abs(AUT.t_of(v2) - t_raw) < 1e-9)
L.real_bench = 'v7n'

# ---- 2. where the money goes
d0, d1, d2, d3 = '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04'
p_ = os.path.join(hl, 'state', 'attrib_days.jsonl')
ATR.snapshot(p_, d0, 1000., 0., 100., v7_exposure=1.)                       # the account in cash, V7 all in bitcoin
ATR.snapshot(p_, d1, 1000., 0., 110., v7_exposure=0.)                       # bitcoin +10%; then V7 goes to cash
ATR.snapshot(p_, d2, 999., 0., 110., v7_exposure=0., fees_usd=1.)          # a quiet day: V7 earns interest, the account pays $1 of fees
ATR.snapshot(p_, d2, 999., 0., 110., v7_exposure=0., fees_usd=1.)          # written twice the same day: one row
ATR.snapshot(p_, d3, 999., 0., 110., v7_exposure=0.)
R_ = pd.Series([1000., 1000., 999., 999.], index=[d0, d1, d2, d3]); V7n_ = pd.Series([100., 110., 110., 110.], index=[d0, d1, d2, d3]); V7_ = pd.Series([100., 110., 110.011, 110.022], index=[d0, d1, d2, d3])
B = ATR.build(ATR.read(p_), R_, V7_, V7n_); r1, r2_, r3 = B['rows']
check('2a. one row a day (a second write of the same day replaces it)', len(ATR.read(p_)) == 4)
check('2b. a day V7 holds bitcoin and the account does not: the whole gap is the different share of bitcoin (-10 points), nothing left over',
      abs(r1['gap'] + 10) < 1e-9 and abs(r1['exposure'] + 10) < 1e-9 and abs(r1['rest']) < 1e-9 and abs(r1['interest']) < 1e-9, r1)
check('2c. a quiet day: V7\'s interest and the account\'s fees are named, the rest is zero', abs(r2_['interest'] - .01) < 1e-6 and abs(r2_['costs'] - .1) < 1e-9 and abs(r2_['rest']) < 1e-6, r2_)
ok_sum = all(abs(r['gap'] - (-r['interest'] + r['exposure'] - r['costs'] + r['rest'])) < 1e-9 for r in B['rows'])
w = B['windows']['all']
check('2d. the parts add up to the gap exactly, every day; the costliest part over the period is named (here the share of bitcoin)', ok_sum and w['worst'] == 'exposure' and abs(w['gap'] + 10.12) < 1e-3, w)
check('2e. one line for the weekly report', 'מול V7' in (ATR.text(B, 'all') or '') and 'הכי יקר' in ATR.text(B, 'all'))

# ---- 3. the size of the next move
def series(n, cluster, seed=5):
    r_ = np.random.default_rng(seed); s = np.empty(n); v_ = .03
    for i in range(n):
        v_ = (.0004 + .9 * v_ + .1 * abs(r_.normal(0, .03))) if cluster else .03; s[i] = v_ * np.exp(r_.normal(0, .15))
    idx = pd.date_range('2016-01-01', periods=n, freq='D', tz='UTC')
    return pd.DataFrame(dict(c=100 * np.exp(np.cumsum(r_.normal(0, .02, n))), rv=s), index=idx)
Dc = series(1400, True); Df = series(1400, False)
gc = MG.grade(MG.walk(Dc, 1), 1); gf = MG.grade(MG.walk(Df, 1), 1)
check('3a. a series whose volatility clusters is forecast well above its base rate; one whose volatility does not is not',
      gc['t'] is not None and gc['t'] > 5 and (gf['t'] is None or gf['t'] < 2), (gc, gf))
W1 = MG.walk(Dc, 7); off = Dc.index.get_loc(W1.index[0])
cut = off + MG.SPEC['min_train'] + MG.SPEC['refit_rows'] + 3         # 3 days after a refit: a fit that took labels not yet ended would see the change
D2 = Dc.copy(); D2.iloc[cut:, D2.columns.get_loc('rv')] *= 3.; W2 = MG.walk(D2, 7)
k_ = W1.index[W1.index < Dc.index[cut]]
check('3b. no look-ahead: tripling every volatility after a day changes no forecast made before it (the fit only uses labels that ended)',
      np.allclose(W1.p.reindex(k_).fillna(-1).values, W2.p.reindex(k_).fillna(-1).values, atol=0, rtol=0))
hm = tempfile.mkdtemp(); os.makedirs(os.path.join(hm, 'state')); M = MG.Magnitude(hm)
blk = (np.arange(1400) // 25) % 2; Dc = pd.DataFrame(dict(c=100., rv=np.where(blk == 1, .04, .01) * np.exp(np.random.default_rng(2).normal(0, .1, 1400))), index=Dc.index)   # calm and wild spells
vault_ok = dict(mag_1d=dict(passed=True, t=5.), mag_7d=dict(passed=True, t=3.))
o1 = M.run(Dc.iloc[:1300], vault=vault_ok)
check('3c. today\'s forecast is written once, before its outcome; no source is alive without 14 live forecasts', len(M.read()) == len(MG.SPEC['sources']) + len(getattr(MG, 'CTX_SOURCES', {})) and not o1['alive'] and M.run(Dc.iloc[:1300], vault=vault_ok) and len(M.read()) == len(MG.SPEC['sources']) + len(getattr(MG, 'CTX_SOURCES', {})))      # V0.06: and the context source
for k in range(1301, 1322): M.run(Dc.iloc[:k], vault=vault_ok)
o2 = M.run(Dc.iloc[:1322], vault=vault_ok); s1 = o2['sources']['mag_1d']
check('3d. with history + vault + 14 live forecasts that do not contradict it, mag_1d is alive', 'mag_1d' in o2['alive'] and s1['live']['n'] >= 14, (s1['live'], s1['why']))
o3 = M.run(Dc.iloc[:1322], vault={})
check('3e. without the vault nothing is alive (the vault is opened once, by the research)', not o3['alive'] and 'הכספת' in o3['sources']['mag_1d']['why'])
check('3f. the vault as research_V0.05 recorded it: mag_1d passed (t=5.59), mag_7d did not (t=1.95): it is never alive in this version',
      MG.VAULT['mag_1d']['passed'] is True and MG.VAULT['mag_7d']['passed'] is False and abs(MG.VAULT['mag_1d']['t'] - 5.59) < 1e-9)
check('3g. in the rating: a separate line, at most 2 points, apart from direction', SC.goal_rating(dict(alive_magnitude=1))['areas']['prediction']['score'] == 4.
      and SC.goal_rating(dict(alive_magnitude=5))['areas']['prediction']['score'] == 4. and SC.goal_rating(dict())['areas']['prediction']['score'] == 2.)
# the days' volatility from the store, kept by day, the same read in parts or at once
hs = tempfile.mkdtemp(); S = HS.Store(os.path.join(hs, 'btc.sqlite')); r4 = np.random.default_rng(9)
em = np.arange(20000 * 1440, 20000 * 1440 + 6 * 1440, dtype=np.int64); c = 50000 * np.exp(np.cumsum(r4.normal(0, .0005, len(em))))
S.ingest(em, c, c * 1.0002, c * .9998, c, np.full(len(em), .1), 'test')
cp = os.path.join(hs, 'rv.csv'); Da = MG.daily_rv(S, cp, today_day=20006)
lc = np.log(c); ex_ = [float(np.sqrt(np.sum(np.diff(lc[max(0, d * 1440 - 1):(d + 1) * 1440]) ** 2))) for d in range(6)]
os.remove(cp); MG.daily_rv(S, cp, today_day=20003, chunk_days=2); Db = MG.daily_rv(S, cp, today_day=20006)
check('3h. the days\' volatility from the minutes: the root of the summed squared one-minute log returns; read in parts = read at once, exactly',
      len(Da) == 6 and np.allclose(Da.rv.values, ex_, rtol=1e-12) and np.array_equal(Da.rv.values, Db.rv.values), (Da.rv.values[:2], ex_[:2]))

# ---- 4. the crowd's positioning
hc = tempfile.mkdtemp(); mp = os.path.join(hc, 'metrics_daily.csv'); nd = 200
t0 = pd.date_range('2026-05-01', periods=nd, freq='D', tz='UTC')
cr = np.r_[1.6 + .05 * np.sin(np.arange(nd - 1)), 2.4]; tp = np.r_[1.2 + .03 * np.cos(np.arange(nd - 1)), 1.2]
pd.DataFrame(dict(t=(t0 - pd.Timestamp('1970-01-01', tz='UTC')) // pd.Timedelta(milliseconds=1), oi=1., oiv=1., top=tp, taker=1., n=288, crowd=cr)).to_csv(mp, index=False)
now_ = (t0[-1] + pd.Timedelta(days=1)).timestamp(); src = {x['src']: x for x in CRW.sources(mp, now=now_)}
check('4a. the crowd unusually long: against the crowd leans down for the next 7 days; the top traders against the crowd lean down too',
      CNS.lean('prob', src['crowd_contra']['value'], src['crowd_contra']['base']) == -1 and CNS.lean('prob', src['top_vs_crowd']['value'], .5) == -1, src)
check('4b. both are on the board with no vote, for a week, graded like every part', all(x['novote'] and x['h'] == 168. for x in src.values()))
check('4c. a file that is days old gives nothing (it is never taken as today\'s)', CRW.sources(mp, now=now_ + 10 * 86400) == [])
col = open(os.path.join(APP, 'collector.py'), encoding='utf-8').read()
check('4d. the collector keeps the crowd\'s ratio and fetches older days again for it', "'count_long_short_ratio'" in col and "have = set(d.t[d.crowd.notna()]" in col)

# ---- 5. switches and wiring
cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8'))
check('5a. the settings are in config.example.json and explained', cx.get('profit', {}).get('bench') in ('v7n', 'v7ns') and cx['profit'].get('real_earns_interest') is False and cx.get('magnitude', {}).get('on') is True
      and cx.get('crowd', {}).get('on') is True and cx['engine_safety'].get('attrib') is True and all(k in cx.get('_doc_V0.05', {}) for k in ('profit.bench', 'magnitude', 'engine_safety.attrib', 'crowd')))
home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: None
src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('5b. the engine: the real account against v7n by default; the routes; the daily chain; the rating\'s inputs',
      E.LOOP.real_bench == 'v7ns' and "('/api/attrib',attrib_view)" in src_ and "('/api/magnitude',magnitude_view)" in src_ and "('magnitude',magnitude_job,'magnitude')" in src_
      and "put('alive_magnitude'" in src_ and "put('t_vs_v7_raw'" in src_)
a_ = E.attrib_daily('2026-12-11', 50000., {'v7': 60.})
check('5c. the daily breakdown runs in a home with no real account balance yet (nothing to write, no error)', a_ is None or isinstance(a_, dict))
check('5d. the brain gets the size of the next move as context; the weekly report gets the breakdown', "mk['move_size_forecast']" in src_ and 'ATR.text(attrib_view()' in src_)
pg = {p: open(os.path.join(APP, p), encoding='utf-8').read() for p in ('ready.html', 'live.html', 'forecasts.html', 'risk.html')}
check('5e. the pages: the breakdown on ready and live, the size of the move on forecasts and risk', "fetch('/api/attrib'" in pg['ready.html'] and "fetch('/api/attrib'" in pg['live.html']
      and "fetch('/api/magnitude')" in pg['forecasts.html'] and "fetch('/api/magnitude'" in pg['risk.html'])
done()
