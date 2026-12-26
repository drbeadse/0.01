"""9.9.16: what the first export of 9.9.14 showed on the real PC (the one buffer switched itself off, no starting points, 141 seconds a
bar, a core too small to trade), and the one decision on real money with a stake it has to earn.
Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile, importlib.util
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9216/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9216/api/spot/rest'
os.environ.pop('BOT_HALT_MODE', None)
import numpy as np, pandas as pd
import barcache as BCH, consensus as CN, mock_cex as MK, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')

# ---------------------------------------------------------------- 1. the bar cache = the frozen bar builder
def frozen_bars(m, rule):          # frozen/reverse_bot_v2.py, bars(), word for word
    b = m.resample(rule, label='right', closed='right').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()
    b['fill'] = m.close.shift(-1).reindex(b.index); b['fill'] = b.fill.ffill().fillna(b.close)
    return b
fz = open(os.path.join(APP, '..', 'frozen', 'reverse_bot_v2.py'), encoding='utf-8').read()
check('1a. the reference in this test is the frozen builder itself', "b = m.resample(rule, label='right', closed='right').agg({'open':'first','high':'max','low':'min','close':'last','volume':'sum'}).dropna()" in fz
      and "b['fill'] = m.close.shift(-1).reindex(b.index); b['fill'] = b.fill.ffill().fillna(b.close)" in fz)
rng = np.random.default_rng(16); N = 75 * 1440; ix = pd.date_range('2026-01-20 00:01', periods=N, freq='1min', tz='UTC'); px = 50000 * np.exp(np.cumsum(rng.normal(0, .0005, N)))
M_ = pd.DataFrame(dict(open=px, high=px * 1.0003, low=px * .9997, close=px * 1.00005, volume=rng.random(N)), index=ix)
calls = []; C = BCH.Bars(lambda m, r: (calls.append(len(m)), frozen_bars(m, r))[1], check_every_s=1e12); bad = 0; worst = ''; n = 0
ends = sorted(set(list(range(30 * 1440, 30 * 1440 + 400, 5)) + list(range(30 * 1440 + 400, 44 * 1440, 173)) + [41 * 1440 - 1, 41 * 1440, 41 * 1440 + 1, 44 * 1440, 51 * 1440 + 7, 60 * 1440, 74 * 1440 + 3]))
for e in ends:
    m = M_.iloc[:e]
    for rule in ('5min', '1D'):
        a = C(m, rule); b = frozen_bars(m, rule); n += 1
        try: pd.testing.assert_frame_equal(a, b, check_exact=True, check_freq=False)
        except AssertionError as x: bad += 1; worst = f'end {e} {rule}: {str(x)[:160]}'
check('1b. a history that grows by 5 minutes, by hours, across midnight, across a month turn and after jumps of days (the PC was off): the cached bars are the frozen bars, to the last bit, 5-minute and daily',
      bad == 0 and n == 2 * len(ends) and C.stats['fast'] > n * .9, (bad, n, C.stats, worst))
small = [c for c in calls[4:] if c < 6 * 1440]
check('1c. ... and each call builds only the last days from their minutes, not the whole history', len(small) >= len(calls[4:]) * .9 and max(small) <= 5 * 1440 + 10, (len(small), len(calls)))
a = C(M_.iloc[:60 * 1440], '5min'); a.index = a.index - pd.Timedelta(days=1); a['x'] = 1.; b2 = C(M_.iloc[:60 * 1440 + 5], '5min')
check('1d. the caller may change the frame it got (the engine shifts the daily index and adds columns): the kept part is not touched', 'x' not in b2.columns and b2.index[-1] == frozen_bars(M_.iloc[:60 * 1440 + 5], '5min').index[-1])
sl = C(M_.iloc[5000:40 * 1440], '5min'); st0 = dict(C.stats); sh = C(M_.iloc[:5 * 1440], '5min')
check('1e. a call on a short history goes straight to the frozen builder', C.stats['fast'] == st0['fast'] and C.stats['full'] == st0['full'] and sh.equals(frozen_bars(M_.iloc[:5 * 1440], '5min')))
logs = []; Cb = BCH.Bars(frozen_bars, log=lambda *a: logs.append(a), check_every_s=0.); Cb(M_.iloc[:40 * 1440], '5min'); k = list(Cb.kept.values())[0]; k['b'].iloc[100, 0] += 1.; r = Cb(M_.iloc[:40 * 1440 + 5], '5min')
check('1f. once a day everything is built the old way and compared: a difference switches the cache off for the run, is logged, and the old result is the one returned',
      Cb.off and Cb.stats['mismatch'] == 1 and logs and r.equals(frozen_bars(M_.iloc[:40 * 1440 + 5], '5min')) and Cb(M_.iloc[:40 * 1440 + 10], '5min').equals(frozen_bars(M_.iloc[:40 * 1440 + 10], '5min')))
check('1g. the engine: its own calls go through the cache, the frozen file is not touched, and a switch turns it off', 'BARC=BCH.Bars(BARS0' in eng and "if ES('bar_cache'):" in eng and 'M.bars=BARC' in eng)

# ---------------------------------------------------------------- 2. the stake of the one decision on real money
d_up = dict(step=.25, score=.6, exposure=.75, v7=.5); d_all = dict(step=.25, score=1., exposure=.75, v7=.5); d_dn = dict(step=-.25, score=-.8); d_no = dict(step=0., score=.2)
s0 = CN.stake(d_up); s1 = CN.stake(d_all); s2 = CN.stake(d_all, t_live=2.); s3 = CN.stake(d_all, t_live=-2.); s4 = CN.stake(d_no); s5 = CN.stake(d_all, t_live=9.)
check('2a. the rule was written before any real result; with nothing proven the stake is half the step times the strength of the lean; a live record ahead of V7 raises it, behind lowers it, never above the whole step or under a quarter of the evidence',
      CN.ROUTE['written'] == '2026-12-03' and (s0['stake'], s1['stake'], s2['stake'], s3['stake'], s4['stake'], s5['stake']) == (.3, .5, 1., .25, 0., 1.), [x['stake'] for x in (s0, s1, s2, s3, s4, s5)])
r1 = CN.stake(d_all, 0., rel_dd_pts=-3.2); r2 = CN.stake(d_all, 0., rel_dd_pts=-2., stopped=True); r3 = CN.stake(d_all, 0., rel_dd_pts=-1.4, stopped=True); r4 = CN.stake(d_all, 0., rel_dd_pts=-2.9)
check('2b. risk: 3 points behind V7 from its best = stake 0, and it stays 0 until it is back within 1.5 (no flip-flop at the line)', r1['stake'] == 0 and r1['stopped'] and r2['stake'] == 0 and r2['stopped'] and r3['stake'] == .5 and not r3['stopped'] and r4['stake'] == .5, (r1['why'][:60],))
q = CN.stake(d_all, 0., rel_dd_pts=-2., vol_pct=1.); w = CN.stake(d_all, 0., rel_dd_pts=-5., vol_pct=4.); w2 = CN.stake(d_all, 0., rel_dd_pts=-6.5, vol_pct=9.)
check('2c. the limit is not one number for every market: it moves with the 30-day volatility (2% a day = 3 points), between half and double', q['stopped'] and q['cap_pts'] == 1.5 and not w['stopped'] and w['cap_pts'] == 6. and w2['stopped'] and w2['cap_pts'] == 6., (q['cap_pts'], w['cap_pts']))
check('2d. the real core target = V7 moved by stake x step, inside 0..100%', CN.route_target(.5, d_all, s1) == .625 and CN.route_target(.5, d_dn, dict(stake=1.)) == .25 and CN.route_target(1., d_all, s2) == 1. and CN.route_target(0., d_dn, s2) == 0.
      and CN.route_target(.5, d_all, r1) == .5 and CN.route_target(None, d_all, s1) is None)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); P = CN.OnePaper(home); dec = dict(exposure=.75, v7=.5, score=1., step=.25)
P.step('d1', 100., dec, v7_value=1000.); P.step('d2', 110., dec, v7_value=1050.); a_ = P.st['rel_dd_pts']; P.step('d3', 99., dec, v7_value=1000.); b_ = P.st['rel_dd_pts']
check('2e. the paper keeps how the one decision stands against V7 since its start and how far it fell from its best (the risk input)', a_ == 0. and b_ < -2. and P.st['rel_peak'] > 1.02, (a_, b_, P.st['rel']))
r = P.set_route('paper', .4, 5); r_bad = P.set_route('x'); P2 = CN.OnePaper(home)
check('2f. the user manages the route: off / paper / real, the largest stake and the points it may fall behind; kept on disk', r['ok'] and r['route']['mode'] == 'paper' and r['route']['max_stake'] == .4 and r['route']['cap_pts'] == 5. and r['route']['resume_pts'] == 2.5
      and not r_bad['ok'] and P2.view()['route']['mode'] == 'paper')
check('2g. the engine: the target goes to the real account only in mode real, only on the main account, never together with the AI brain\'s authority, and every change is said and written in the decision record',
      "if r_.get('mode')!='real': return None" in eng and "elif LVB.name=='main':" in eng and "twin.update(core_target=on_['target'],one=on_)" in eng and "one_target=tw.get('core_target') if tw.get('one') else None" in eng
      and 'tg(m_)' in eng.split('def one_route')[1].split('def research')[0] and "/api/one" in eng and 'oneSet()' in src('learning.html'))

# ---------------------------------------------------------------- 3. the starting points on a real install, and a core too small to trade
check('3a. the starting point of V7 comes from V7 over the whole history (the live V7 account begins at the install day: on the real install no family got a starting point)',
      'vf_=rt7_frame()' in eng and 'v7_days=vf_,close_d=d.close[ok_],v7_frame=vf_' in eng)
MK.serve(9216); time.sleep(.3)
with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 25., 'BTC': 0.}, foreign=[], do429=0, orders_fail=0, px_fix=59000., strict_types=True, candle_422=0, type_refused=0)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
bot = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: pushed.append(m), log=lambda *a: None)
bot.save_keys(MK.KEY, MK.SECRET, 'sub1'); bot.set_plan(dict(t='x', px=59000.)); bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None)
def steps(n=2):
    for _ in range(n): bot._bal_t = 0; bot.st['_ext_scan'] = 0; bot.step(); time.sleep(.1)
bot.set_plan(dict(t='x', px=59000., twin=dict(value=25., capital=25., core_target=.5, decision_day='d1', bid=dict(state=0)), short=dict(window=False))); steps(2)
h = bot._hv(); h.update(mode='real', budget=20., confirmed=True, real=dict(cash=20., lots=[], closed=[], budget_in=20.)); steps(2); ex = bot.explain(bot.last_quote)
told = [m for m in pushed if 'קטן מדי כדי לסחור' in m]; steps(2); told2 = [m for m in pushed if 'קטן מדי כדי לסחור' in m]
check('3b. a small account with most of its money in the harvest and less than one minimum order left for the core. The page says the core cannot trade, how much capital it needs, and that the harvest holds the rest; one message, not one every step',
      ex['state'] == 'too_small' and ex['need_usd'] > 15 and 'קציר' in ex['text'] and len(told) == 1 and len(told2) == 1, (ex['state'], ex.get('need_usd'), len(told), ex['text'][-120:]))
h.update(mode='off', budget=0., real=None); steps(2); ex2 = bot.explain(bot.last_quote)
check('3c. ... and with the harvest budget back to the core the sentence is gone', ex2['state'] != 'too_small', ex2['state'])
bot.stop = True
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('4. the settings are in config.example.json and explained', cx['engine_safety'].get('bar_cache') is True and cx['one']['mode'] == 'real' and all(k in cx.get('_doc_9.9.16', {}) for k in ('one', 'engine_safety.bar_cache')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
