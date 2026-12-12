"""9.9.4: the faults found in a real install's export (BTC_Bot_for_Claude_20261121_1336.zip) and the all-horizons view.
  1  pandas 3: a fractional time (time.time()) looked up in the minute index raised 'Cannot losslessly convert units', so the brains'
     hourly grading failed every hour and nothing after it ran (no conditional plans, no hourly decision, no lesson)
  2  each brain step runs on its own: one failing step does not stop the others
  3  the readiness page: the real venue has has_keys() on its API client (AttributeError in 9.9.3)
  4  the ranking page: ledger rows with three fields (ValueError in audit.capture, the whole page empty)
  5  a fee the exchange did not report is 'unknown', not 'paid 0.000%'
  6  the merge of the minute history: one copy, the same frame as 9.9.3 to the last bit
  7  Windows: os.replace retried on PermissionError only
  8  the live drawdown and the scorecard's value per 100 without deposits and withdrawals
  9  the connection test with no free dollars: a sell at twice the price instead of a failure
  10 allhz.py: every horizon, the walk-forward check, the forward record; the local brain's calibration, lessons and views"""
import os, sys, json, time, tempfile, shutil, math, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9114/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9114/api/spot/rest'
from eng993 import check, make_home, import_engine, done, PKG
from types import SimpleNamespace as NS
import numpy as np, pandas as pd
home = make_home(dict(telegram_token='T', telegram_chat_id='1'))
E = import_engine(home)
E.tg = lambda t: None; E.tg_send = lambda t: None
import audit as AUD, errors as ER, atomicio as AIO, livebot as LB, localbrain as LBR, allhz as AH
rng = np.random.default_rng(7)

def minute_frame(n, t0=1795000000, vol=.0008):
    t0 -= t0 % 60; ix = pd.DatetimeIndex(pd.to_datetime(pd.Series(t0 + np.arange(n) * 60), unit='s', utc=True))
    c = 60000 * np.exp(np.cumsum(rng.normal(0, vol, n))); o = np.r_[c[0], c[:-1]]
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 3, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 3, n)))
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, volume=1.), index=ix)

# ---- 1. pandas 3 and fractional times
m = minute_frame(3000); E.CUR['m'] = m
check('1 the minute index is in seconds (pandas 3), as on the real install', m.index.unit == 's', m.index.unit)
tf = float(m.index[1500].timestamp()) + .5942926
try: pd.Timestamp(tf, unit='s', tz='UTC') and m.index.searchsorted(pd.Timestamp(tf, unit='s', tz='UTC')); old_ok = True
except ValueError: old_ok = False
check('1 the 9.9.3 lookup fails on this index (the fault is reproduced)', old_ok is False)
p = E.px_at_m(tf)
check('1 px_at_m with a fractional time: the price of that minute', p is not None and abs(p - float(m.close.iloc[1500])) < 1e-9 or abs(p - float(m.close.iloc[1501])) < 1e-9, p)
t_dec = float(m.index[100].timestamp()) + .37
E.AIB.st['decisions'].append(dict(id='t1', t=t_dec, when='x', px=float(m.close.iloc[100]), exposure=.25, short=0., harvest='on', why='test', expect=dict(dir='up', p=.4, h=4, move_pct=.5)))
E.AIB.clock = lambda: float(m.index[-1].timestamp()) + 30.3
n = E.AIB.grade(E.px_at_m)
check('1 the brain grades an expectation made at a fractional time (9.9.3: ValueError every hour)', n == 1 and E.AIB.st['decisions'][-1].get('outcome') is not None, E.AIB.st['decisions'][-1].get('outcome'))
r = E.ahz_path(t_dec, t_dec + 3600.9)
check('1 the all-horizons path lookup works with fractional times too', r is not None and len(r) == 3 and r[1] <= r[0] <= r[2], r)

# ---- 2. each brain step on its own
calls = []
g0, d0, d1, due0, due1 = E.AIB.grade, E.ai_decide, E.ail_decide, E.AIB.due, E.AIL.due
def boom(*a, **k): raise ValueError('Cannot losslessly convert units')
E.AIB.grade = boom; E.AIB.due = lambda: True; E.AIL.due = lambda: True
E.ai_decide = lambda: calls.append('ai'); E.ail_decide = lambda: calls.append('local')
gl = []; g1 = E.AIL.grade; E.AIL.grade = lambda f: gl.append(1) or 0
bad = E.brains_hourly(float(m.close.iloc[-1]))
check('2 the main brain\'s grading fails: the local brain is still graded, and both still decide', bad == ['ai grade'] and gl == [1] and calls == ['ai', 'local'], (bad, gl, calls))
E.AIB.grade, E.ai_decide, E.ail_decide, E.AIB.due, E.AIL.due, E.AIL.grade = g0, d0, d1, due0, due1, g1

# ---- 3. the readiness page's key check
check('3 the real venue: has_keys on its API client', E.venue_has_keys('main', NS(venue=NS(api=NS(has_keys=lambda: True)))) is True)
check('3 a venue with its own has_keys', E.venue_has_keys('main', NS(venue=NS(has_keys=lambda: False))) is False)
check('3 no venue: the key file decides', E.venue_has_keys('sub9', NS(venue=None)) is False)
open(f'{home}/secrets/cex_keys_sub9.json', 'w').write('{}')
check('3 ... and with the file there', E.venue_has_keys('sub9', NS(venue=None)) is True)

# ---- 4. the ranking page: ledger rows of three fields
cap = AUD.capture({'hold': [['2026-11-19', 100., None], ['2026-11-20', 95., None], ['2026-11-21', 99., None]], 'v7': [['2026-11-19', 1000., .25], ['2026-11-20', 990., .25], ['2026-11-21', 1001., .25]]})
check('4 capture reads [day, value, exposure] rows (9.9.3: ValueError, the page empty)', len(cap) == 1 and cap[0]['family'] == 'v7' and cap[0]['days'] == 3, cap)
check('4 ... and still the old two-field rows', len(AUD.capture({'hold': [['a', 1.], ['b', 2.]], 'x': [['a', 1.], ['b', 1.5]]})) == 1)

# ---- 5. a fee the exchange did not report
jr = pd.DataFrame(dict(t=[1, 2, 3], kind='fill', sleeve='harvest', side=['buy', 'buy', 'sell'], qty=.0002, price=[57840., 56477., 57716.], usd=[12.86, 12.96, 13.37], fee=0.))
led, paid = ER.journal_rows(jr)
check('5 every fill with fee 0: unknown, with the number of fills', paid == dict(unreported=3), paid)
ex = ER.execution_errors(.0025, paid)
check('5 the headline says unknown, not "paid 0.000%"', ex['fee_paid_pct'] is None and ex['fee_unreported_fills'] == 3 and 'לא ידועה' in json.dumps(ex['causes'], ensure_ascii=False)
      and 'שולם 0.000%' not in json.dumps(ex['causes'], ensure_ascii=False), ex['causes'])
jr2 = jr.copy(); jr2['fee'] = [.032, .032, .033]; _, paid2 = ER.journal_rows(jr2)
check('5 reported fees are still measured', isinstance(paid2, float) and abs(paid2 - .097 / 39.19) < 1e-9, paid2)

# ---- 6. the merge: one copy, the same frame
bad6 = 0; n6 = 0
for case in range(120):
    N = int(rng.integers(50, 2500)); t0 = 1_700_000_000 - (1_700_000_000 % 60); ts = t0 + np.arange(N) * 60
    if case % 5 == 1: ts = np.delete(ts, rng.choice(N, size=int(rng.integers(1, 20)), replace=False))
    m0 = pd.DataFrame(rng.random((len(ts), 5)), columns=['open', 'high', 'low', 'close', 'volume'], index=pd.DatetimeIndex(pd.to_datetime(pd.Series(ts), unit='s', utc=True)))
    last = int(ts[-1]); st = last - 60 * int(rng.integers(-5, 40)); E.live.clear()
    for k in range(st, st + 60 * int(rng.integers(0, 200)), 60):
        if case % 3 == 2 and rng.random() < .1: continue
        E.live[k] = (k, *rng.random(5))
    until = int(st + 60 * int(rng.integers(-20, 250))) if E.live else last + 60 * int(rng.integers(-30, 30))
    E.MFL[0] = -1; a = E.merged_full(m0, until); ga = E.MFL[0]; E.MFL[0] = -1; b = E.merged(m0, until); gb = E.MFL[0]; n6 += 1
    try: pd.testing.assert_frame_equal(a, b, check_exact=True, check_freq=True); assert ga == gb and a.index.unit == b.index.unit
    except AssertionError: bad6 += 1
check(f'6 the fast merge equals the 9.9.3 merge to the last bit ({n6} random cases: overlap, gaps, cut before the end)', bad6 == 0, bad6)
E.conf.setdefault('engine_safety', {})['merge_fast'] = False; E.live.clear(); E.live[last + 60] = (last + 60, 1., 2., .5, 1.5, 3.)
check('6 merge_fast off: the 9.9.3 merge', E.merged(m0, last + 120).equals(E.merged_full(m0, last + 120)))
E.conf['engine_safety']['merge_fast'] = True; E.live.clear()

# ---- 7. Windows: os.replace retried on PermissionError only
seen = []
def fake(src, dst):
    seen.append(1)
    if len(seen) < 3: raise PermissionError(5, 'Access is denied')
    return 'ok'
r0 = AIO._REPLACE0; AIO._REPLACE0 = fake
check('7 two PermissionErrors, then it works', AIO.replace_retry('a', 'b', sleep=lambda s: None) == 'ok' and len(seen) == 3)
def fake2(src, dst): raise PermissionError(5, 'Access is denied')
AIO._REPLACE0 = fake2
try: AIO.replace_retry('a', 'b', sleep=lambda s: None); r7 = False
except PermissionError: r7 = True
check('7 always denied: the error is raised in the end', r7)
def fake3(src, dst): seen.append(9); raise FileNotFoundError('x')
AIO._REPLACE0 = fake3; seen.clear()
try: AIO.replace_retry('a', 'b', sleep=lambda s: None); r7b = False
except FileNotFoundError: r7b = len(seen) == 1
check('7 another error: raised at once, no retry', r7b)
AIO._REPLACE0 = r0
check('7 install and restore', AIO.install_replace_retry(True) and os.replace is AIO.replace_retry and not AIO.install_replace_retry(False) and os.replace is r0)

# ---- 8. the live drawdown without deposits and withdrawals
h8 = tempfile.mkdtemp(); os.makedirs(f'{h8}/state')
b8 = LB.LiveBot(h8, cfg=dict(poll_sec=1), log=lambda *a: None, clock=lambda: 1795260000., sim_quote=lambda: dict(bid=58000., ask=58001., last=58000.))
b8.st.update(started_at=1795200000., start_equity=167.5, start_price=58000., flows=[dict(t=1795241805, usd=-8.83, eq_before=164.73), dict(t=1795252758, usd=-13.31, eq_before=158.88), dict(t=1795256523, usd=-20., eq_before=145.76)])
os.makedirs(b8.dir, exist_ok=True)
with open(f'{b8.dir}/equity.csv', 'w') as f:
    f.write('t,equity,usd,btc,price,start_equity\n')
    for t_, e_ in ((1795200000, 167.5), (1795230000, 166.), (1795241900, 157.1), (1795252800, 145.6), (1795256600, 125.7), (1795259000, 125.9)): f.write(f'{t_},{e_},0,0,58000,167.5\n')
dd8 = b8.stats()['total']['max_dd_pct']
check('8 withdrawals of a quarter of the account are not a drawdown (9.9.3: -25.07%)', dd8 is not None and dd8 > -1.5, dd8)
b8.cfg['safety'] = dict(dd_flow_adjusted=False); dd8b = b8.stats()['total']['max_dd_pct']
check('8 ... with the switch off, the 9.9.3 number', dd8b is not None and dd8b < -20, dd8b)
check('8 the value per 100 the scorecard uses: perf_ratio, without the flows', abs(b8.perf_ratio(125.9) * 100 - 100) < 2, b8.perf_ratio(125.9))

# ---- 9. the connection test with no free dollars
import mock_cex as MK
MK.serve(9114); time.sleep(.3)
def bot9(usd, btc):
    with MK.LK: MK.ST.update(expire='fix', orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, exp_shift=0, do429=0)
    h_ = tempfile.mkdtemp(); os.makedirs(f'{h_}/state'); b_ = LB.LiveBot(h_, cfg=dict(poll_sec=1), notify=lambda m: None, log=lambda *a: None); b_.save_keys(MK.KEY, MK.SECRET, 'sub1'); return b_
r9 = bot9(0., .01).test_connection(trade=True); st9 = next((x for x in r9['steps'] if x['step'].startswith('פקודת בדיקה')), {})
open9 = [o for o in MK.ST['orders'].values() if o['status'] in ('NEW', 'PARTIALLY_FILLED')]
check('9 no free dollars, BTC there: the test sells at twice the price, and passes (9.9.3: failed)', r9['ok'] and 'במכירה' in st9.get('step', '') and st9.get('ok') is True, [(x['step'][:20], x['ok'], str(x['detail'])[:60]) for x in r9['steps']])
sell9 = [o for o in MK.ST['orders'].values() if str(o.get('clientOrderId', '')).startswith('bltest') and o.get('side') == 'SELL']
check('9 ... the sell was at about twice the price and nothing is left open', not open9 and sell9 and float(sell9[0]['price']) > 1.9 * MK.px(), [(o.get('side'), o.get('price'), o.get('status')) for o in MK.ST['orders'].values()][-3:])
r9b = bot9(0., 0.).test_connection(trade=True)
check('9 no dollars and no BTC: it fails, and says both', not r9b['ok'] and 'ביטקוין' in (r9b.get('error') or ''), r9b.get('error'))
r9c = bot9(100., 0.).test_connection(trade=True); st9c = next((x for x in r9c['steps'] if x['step'].startswith('פקודת בדיקה')), {})
check('9 with dollars: the 9.9.3 buy at half the price', r9c['ok'] and 'מחצית' in st9c.get('step', ''), st9c)

# ---- 10. every horizon
mm = minute_frame(int(800 * 1440), t0=1795000000 - 800 * 86400, vol=.0007)
b5 = mm.resample('5min', label='right', closed='left').agg(dict(open='first', high='max', low='min', close='last', volume='sum')).dropna()
d1 = mm.resample('1D').agg(dict(open='first', high='max', low='min', close='last', volume='sum')).dropna()
hz = AH.AllHz(tempfile.mkdtemp()); os.makedirs(hz.home + '/state', exist_ok=True); hz.path = hz.home + '/state/allhz.json'
AH.CHECK_FROM = str((mm.index[-1] - pd.Timedelta(days=250)).date())
r10 = hz.build(mm[['high', 'low', 'close']], b5, d1[d1.index + pd.Timedelta(days=1) <= mm.index[-1]])
ck = hz.st['check']
check('10 the model: every horizon the history allows', r10['ok'] and r10['horizons'] >= 14, r10)
short_ok = [ck[str(h)]['inside80'] for h in (1, 15, 60, 240, 1440) if ck.get(str(h), {}).get('n')]
check('10 on a random walk the walk-forward 80% band holds about 80% (minutes to a day)', len(short_ok) == 5 and all(70 <= x <= 90 for x in short_ok), short_ok)
check('10 ... and the 50% touch levels are touched about half the time', all(35 <= ck[str(h)]['touch_dn50'] <= 65 for h in (15, 240)), {h: ck[str(h)].get('touch_dn50') for h in (15, 240)})
px = float(mm.close.iloc[-1]); v10 = hz.now(px, mm.iloc[-5000:], b5, d1[d1.index + pd.Timedelta(days=1) <= mm.index[-1]], now_t=mm.index[-1].timestamp())
R = {r['h']: r for r in v10['rows']}
check('10 the view: a band and touch levels for each horizon, wider as the horizon grows', v10['ok'] and R[60]['band']['q90'] - R[60]['band']['q10'] < R[1440]['band']['q90'] - R[1440]['band']['q10'] < R[10080]['band']['q90'] - R[10080]['band']['q10'])
bad10 = [(r['name'], r['band']['q10'], px, r['band']['q90'], r['touch']['down']['p50'], r['touch']['up']['p50']) for r in v10['rows'] if r['scaled'] and not (r['band']['q10'] < px < r['band']['q90'] and r['touch']['down']['p50'] <= px <= r['touch']['up']['p50'])]
check('10 horizons up to 3 months (scaled by volatility): the band contains the price, the touch levels are on both sides of it', not bad10, bad10)
check('10 from 3 months on: raw past moves, marked as such (they carry the history\'s own trend)', all((r['h'] >= AH.LONG_H) == (r['scaled'] is False) for r in v10['rows']))
check('10 who acts: nothing below a day, V7 over weeks', R[60]['who'] == 'מדידה בלבד' and R[10080]['who'] == 'ליבת V7')
check('10 the chance of a move above a round trip grows with the horizon', R[1]['p_beyond_cost'] <= R[60]['p_beyond_cost'] <= R[1440]['p_beyond_cost'], [R[h]['p_beyond_cost'] for h in (1, 60, 1440)])
t_now = int(mm.index[-1].timestamp()) - 3 * 86400
def path(t0, t1):
    a_, b_ = mm.index.searchsorted(pd.Timestamp(int(t0), unit='s', tz='UTC'), side='right'), mm.index.searchsorted(pd.Timestamp(int(t1), unit='s', tz='UTC'), side='right')
    w = mm.iloc[a_:b_]; return (float(w.close.iloc[-1]), float(w.low.min()), float(w.high.max())) if len(w) else None
nrec = hz.record(v10, now_t=t_now); ng = hz.grade(path, now_t=int(mm.index[-1].timestamp()))
check('10 the forward record: each horizon up to 30 days, graded when due', nrec >= 10 and ng >= 8 and hz.st['fwd'].get('60', {}).get('n') == 1, (nrec, ng, list(hz.st['fwd'])[:5]))
check('10 ... a second record within the cadence is skipped', hz.record(v10, now_t=t_now + 60) == 0)
dg = AH.AllHz.digest(v10); sl = AH.AllHz.summary_lines(v10)
check('10 the digest for the brain is short, one row per horizon', dg and len(dg['rows']) == len(v10['rows']) and len(json.dumps(dg, ensure_ascii=False)) < 6000, len(json.dumps(dg, ensure_ascii=False)))
check('10 four lines for the local brain', sl and set(sl) == {'trend', 'meanrev', 'vol', 'risk'} and all(sl.values()), sl)
check('10 nothing here can move money: no exposure or order in the view', 'exposure' not in json.dumps(v10) and 'order' not in json.dumps(v10))

# ---- 11. the local brain: calibration, lessons, views
class FB:
    st = dict(paper=dict(exposure=.25), cfg=dict(every_h=4))
    def calibration(self): return dict(n=40, table=[dict(said='0-50%', n=30, happened_pct=20.), dict(said='50-60%', n=10, happened_pct=50.)])
    def record(self): return dict(n=37, hit_pct=21.6, mean_p_pct=38.2, skill=-4.1)
ctx = dict(market=dict(v7_core_target=.25, v7_short_frac=.4722, dd_from_ath_pct=-53.7, ret_30d_pct=-28.9, ma200_dist_pct=-20.4, pos90=-.04, vol30_daily_pct=2.43),
           plan=dict(core=dict(target=.25)), engine9=dict(now=dict(flat4=.3, plans=[]), skill=dict(dir0e=dict(now_pct=47.1, base_pct=51.6, trust=1.))),
           account=dict(halts=[]), horizons_lines=sl)
d11 = LBR.decide(ctx, FB())
check('11 the share of BTC is still V7\'s', d11['exposure'] == .25 and d11['short'] == round(.5 * .4722, 4), (d11['exposure'], d11['short']))
check('11 its chance is corrected by its own record (30 graded at 0-50%: 20% happened)', d11['expect'] and d11['expect']['p'] < .37 and 'תוקן לפי הכיול' in d11['why'], (d11['expect'], d11['why'][-160:]))
check('11 a lesson from its own record', d11['lessons'] and 'אחרי 30 ציפיות' in d11['lessons'][0], d11['lessons'])
check('11 the four views come from every horizon', d11['views']['trend'] == sl['trend'] and d11['views']['meanrev'] == sl['meanrev'], d11['views'])
ctx.pop('horizons_lines'); d11b = LBR.decide(ctx, FB())
check('11 without the view: the 9.9.3 lines', 'מיקום בטווח 90 יום' in d11b['views']['meanrev'], d11b['views'])

# ---- 10b. the walk-forward quantiles are exact, expanding and rolling
bad10b = 0
for case in range(80):
    n_ = int(rng.integers(5, 300)); vals = rng.normal(size=n_); end = np.sort(rng.integers(0, 800, n_)); J = np.sort(rng.integers(0, 900, 25)); w = int(rng.integers(0, 300)) if case % 2 else 0
    Q = AH.walk_forward_q(vals, end, J, (.1, .5, .9), 3, w)
    for c_, j in enumerate(J):
        msk = (end <= j) & ((end > j - w) if w > 0 else True)
        bad10b += not (np.all(np.isnan(Q[c_])) if msk.sum() < 3 else np.allclose(Q[c_], np.quantile(vals[msk], (.1, .5, .9)), atol=1e-12))
check('10b the walk-forward quantiles equal numpy\'s over the windows that had ended (80 random cases, expanding and rolling)', bad10b == 0, bad10b)
check('10b the window rule: two years for a minute to two weeks, all history from a month', AH.window_days(1) == 730 and AH.window_days(20160) == 730 and AH.window_days(43200) == 0 and AH.window_days(525600) == 0)
check('10b every window and every check point: no sample cap and no check-point cap left in the module', not hasattr(AH, 'MAX_SAMPLES') and not hasattr(AH, 'CHECK_POINTS'))

# ---- 13. heavy jobs at full size: the computer decides when and in which order (the user's rule)
import health as HLT
J1 = HLT.Heavy(tempfile.mkdtemp(), mem_fn=lambda: dict(free_mb=180, commit_free_mb=600, proc_mb=100), full_size=True)
os.makedirs(J1.home + '/state', exist_ok=True)
ok13, why13, mode13 = J1.allow('learner', 1200.)
check('13 180 MB free, a 1200 MB job: it waits for memory at full size (8.2 ran it at a quarter)', not ok13 and mode13 == 'wait' and J1._scale == 1. and 'בגודל מלא' in why13, (ok13, why13, mode13))
J1.run('learner', lambda: 1, retry_s=3600); J1.run('learner', lambda: 1, retry_s=3600)
check('13 a second call while it waits only counts: one waiting chain', J1.pending == {'learner'} and J1.jobs['learner']['postponed'] == 2, (J1.pending, J1.jobs['learner'].get('postponed')))
J1.jobs['learner'] = dict(waiting_since=time.time() - 4 * 3600)
J1b = HLT.Heavy(J1.home, mem_fn=lambda: dict(free_mb=180, commit_free_mb=2000, proc_mb=100), full_size=True); J1b.jobs = J1.jobs
ok13b, why13b, mode13b = J1b.allow('learner', 1200.)
check('13 after 3 hours of waiting it runs at full size from the page file when the commit covers it', ok13b and mode13b == 'paged' and J1b._scale == 1., (why13b, mode13b))
seen13 = []
def hungry():
    seen13.append(HLT.scale()); raise MemoryError('Unable to allocate 11.9 MiB')
J2 = HLT.Heavy(J1.home, mem_fn=lambda: dict(free_mb=3000, commit_free_mb=5000, proc_mb=100), full_size=True)
r13 = J2.run('lab', hungry, tries=0)
check('13 a MemoryError: no smaller retry, the same full size later', r13 is None and seen13 == [1.] and J2.jobs['lab'].get('retried_later') == 1 and not J2.jobs['lab'].get('retried_smaller'), (seen13, J2.jobs['lab']))
busy = [True]; order = []
J3 = HLT.Heavy(J1.home, mem_fn=lambda: dict(free_mb=3000, commit_free_mb=5000, proc_mb=100), full_size=True, busy_fn=lambda: busy[0])
J3.sem = threading.BoundedSemaphore(1)
import threading as _th
ths = [_th.Thread(target=J3.run, args=(nm, (lambda nm=nm: order.append(nm))), kwargs=dict(wait=30)) for nm in ('eth', 'lab_job', 'reconcile')]
for t_ in ths: t_.start(); time.sleep(.15)
time.sleep(.6); before = list(order); busy[0] = False
for t_ in ths: t_.join(20)
check('13 while the money path runs no heavy job starts; then the most important first (books, research, ETH last)', before == [] and order == ['reconcile', 'lab_job', 'eth'], (before, order))
check('13 the engine runs its jobs this way by default', E.JOBS.full_size is True and E.JOBS.busy_fn is not None)

# ---- 14. margin: the answers of the real account (getPositions exists, openPosition 404, closePosition 422)
import margin as MG, cexapi as CX
class FakeMargin:
    def positions(self, pair=None): return []
    def prv(self, action, params=None):
        if action in ('getPositions', 'getOpenPositions', 'getPositionsHistory', 'getOrders'): return []
        if action == 'closePosition': raise CX.CexError(f'{action}: HTTP 422 None', http=422, action=action)
        raise CX.CexError(f'{action}: HTTP 404 None', http=404, action=action)
h14 = tempfile.mkdtemp(); os.makedirs(f'{h14}/state'); os.makedirs(f'{h14}/secrets')
json.dump(dict(margin_key='k', margin_secret='s'), open(f'{h14}/secrets/m.json', 'w'))
mg = MG.MarginBot(h14, name='mar', cfg=dict(paper_usd=100.), api_factory=lambda k, s: FakeMargin(), keys_file=f'{h14}/secrets/m.json')
d14 = mg.discover(MG.DISCOVER_CONFIRM, names=['getPositions', 'getOpenPositions', 'openPosition', 'closePosition'], sleep=0)
check('14 discovery: a read action is never suggested to open (9.9.3 suggested getOpenPositions)', d14['ok'] and d14['suggestion']['open'] == '' and d14['suggestion']['close'] == '', d14.get('suggestion'))
check('14 ... and it names the action that exists but needs parameters (HTTP 422)', d14.get('needs_params') == ['closePosition'], d14.get('needs_params'))
mg.set_actions(open_='openPosition', close='closePosition')
t14 = mg.test_position(MG.CONFIRM_MARGIN, px=58000.)
check('14 the test position says why it failed (9.9.3: "None" in the log, 14 times)', t14['ok'] is False and 'openPosition' in (t14.get('error') or '') and 'לא קיימת בשרת' in t14['error'], t14.get('error'))

# ---- 12. the brain prompt carries the horizons and the ranking
dg12 = E.AIB.digest(dict(horizons=dg, ranking=[dict(part='x', grade='A')]))
check('12 the prompt has the horizons and the ranking', dg12.get('horizons') == dg and dg12.get('ranking') == [dict(part='x', grade='A')])
check('12 the system prompt explains them as ranges, not direction', 'horizons' in E.AB.SYSTEM and 'לא כיוון' in E.AB.SYSTEM)
done()
