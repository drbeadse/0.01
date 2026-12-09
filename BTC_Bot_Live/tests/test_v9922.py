"""9.9.22: the engine above the studies (superaudit.py) and what feeds it: what was known then (pit.py), the cost of an order from the
recordings (execmodel.py), the state of the market against its past (regime.py), the arena's accounts on every coin (arenax.py), the
futures TEST network (futx.py), ideas from a language model (ideas.py), and one risk rule for the whole portfolio (multi.py).
No exchange, no internet: every outside call here is a stand-in."""
import os, sys, time, json, tempfile, math, gzip, io, hmac, hashlib, urllib.parse, urllib.error
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np, pandas as pd
import superaudit as SA, pit as PIT, execmodel as EX, regime as RG, arenax as AX, futx as FX, ideas as ID, multi as M, arena as AR, loop as LP
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py'); rng = np.random.default_rng(22)

# ---------------------------------------------------------------- 1. the grid: a window against every holding time
n = 24 * 365 * 6; idx = pd.date_range('2019-01-01', periods=n, freq='h'); e = rng.normal(0, .004, n)
# planted: after a strong hour the next hour gives a little back (a loss for "with the signal" at one hour), and the following day continues (a gain at one day)
r = e.copy()
for i in range(1, n - 30):
    if abs(e[i - 1]) > .009: r[i] -= .25 * e[i - 1]; r[i + 1:i + 25] += 2. * e[i - 1] / 24            # rare, so that one case does not sit inside the day of another
c = pd.Series(30000 * np.exp(np.cumsum(r)), index=idx); bars = {60: c, 240: c.resample('4h').last(), 1440: c.resample('1D').last()}
g = SA.grid(bars, dict(vault_days=365, q=.012)); allc = g['all']
check('1a. every candle is tested against every holding time that is not shorter than it, with and against the signal', g['cells'] == len(allc) > 80 and {x['H'] for x in allc if x['tf'] == 60} >= {60, 240, 1440, 10080} and all(x['H'] >= x['tf'] for x in allc), g['cells'])
check('1b. the bar rises with the number of questions asked', g['t_required'] == SA.t_required(g['cells']) > SA.t_required(10))
one = [x for x in allc if x['tf'] == 60 and x['w'] == 1 and x['sig'] == 'mom' and x['side'] == 'עם האות']; byH = {x['H']: x for x in one}
check('1c. the case in point: the same signal loses when held one hour and earns when held one day, and the engine finds it', byH[60]['perp']['net_hold_bp'] < 0 < byH[1440]['perp']['net_hold_bp'] and byH[1440]['perp']['verdict'] in ('חי', 'מעניין') and byH[1440]['perp']['t_hold'] > 3, (byH[60]['perp'], byH[1440]['perp']))
check('1d. ... and lists it under "the same signal, another holding time"', any('חלון שעה' in w['text'] and 'עם האות' in w['text'] and w['same_bp'] < 0 < w['best_bp'] for w in g['wider']), g['wider'][:2])
check('1e. the same question can live at a futures cost and be dead at the CEX.IO cost', any(x['perp']['verdict'] in ('חי', 'מעניין') and x['cex']['net_hold_bp'] < x['perp']['net_hold_bp'] for x in allc) and g['venues']['cex']['round_trip_pct'] == .6 and g['venues']['perp']['round_trip_pct'] == .14)
last = c.index[-1] - pd.Timedelta(days=365); c2 = c.copy(); c2[c2.index > last] *= np.linspace(1, 3, int((c2.index > last).sum())); g2 = SA.grid({60: c2, 240: c2.resample('4h').last(), 1440: c2.resample('1D').last()}, dict(vault_days=365, q=.012))
check('1f. the vault days are not read: changing them changes no verdict', [(x['n_hold'], x['perp']) for x in g2['all']] == [(x['n_hold'], x['perp']) for x in allc])
short = c.iloc[:24 * 600]; g3 = SA.grid({1440: short.resample('1D').last()}, dict(vault_days=30, hold_days=120, min_n=30))
small = SA.grid({60: c.iloc[-24 * 500:]}, dict(vault_days=30, hold_days=60, min_n=10 ** 6))
und = small['all']
check('1g. too few cases is "not decided", never "dead" and never "alive"', len(und) > 0 and all(x['perp']['verdict'] == 'לא הוכרע' and x['cex']['verdict'] == 'לא הוכרע' for x in und), len(und))
fl = {f['H']: f for f in g['floor']}
check('1h. the floor: the usual move of each holding time against the cost; longer is easier; CEX.IO needs longer than futures', fl[60]['median_move_pct'] < fl[1440]['median_move_pct'] and fl[60]['perp']['ratio'] > fl[60]['cex']['ratio'] and fl[60]['cex']['possible'] is False and fl[10080]['cex']['possible'] is True, fl[60])
noise = pd.Series(30000 * np.exp(np.cumsum(rng.normal(0, .004, n))), index=idx); gn = SA.grid({60: noise, 240: noise.resample('4h').last(), 1440: noise.resample('1D').last()})
check('1i. on prices with nothing in them, nothing is found alive', all(x['perp']['verdict'] != 'חי' and x['cex']['verdict'] != 'חי' for x in gn['all']), gn['venues']['perp']['counts'])
sig = SA._signals(c.values[:500], 4); sig2 = SA._signals(np.r_[c.values[:400], c.values[400:500] * 2], 4)
check('1j. a signal at a candle reads that candle and the ones before it only', all(np.allclose(sig[k][:400], sig2[k][:400], equal_nan=True) for k in sig))
ch_ = c.copy(); ch_[ch_.index > c.index[-1] - pd.Timedelta(days=720)] *= 1.7; gh = SA.grid({60: ch_}, dict(vault_days=365)); g1 = SA.grid({60: c}, dict(vault_days=365))
check('1l. the thresholds of a signal come from FIT only: changing the judged days changes no FIT case', [x['n_fit'] for x in gh['all']] == [x['n_fit'] for x in g1['all']] and [x['perp']['net_fit_bp'] for x in gh['all']] == [x['perp']['net_fit_bp'] for x in g1['all']])
check('1k. cases that share a holding time are not counted twice', list(SA._pick(np.array([1, 2, 3, 10, 11, 30]), 5)) == [1, 10, 30])

# ---------------------------------------------------------------- 2. the cards
R = dict(round1=[dict(name='מומנטום שעתי', status='נבדק, נדחה', result='לא נמצא יתרון'), dict(name='שורט במרג\'ין', status='נדחה', result='מ-2016 עד 2021 וגם מ-2022, נר יום ונר שעה, כולל שורט, בעלויות CEX.IO: לא עבר'),
                  dict(name='מצבי שוק', status='עבר: מוצג', result='מ-2022 המצבים שונים')], fees=[1, 2], tested='2026-11-12')
cs = SA.cards(R, {'x': dict(label='משפחה', test='R1: לא עזר על ההיסטוריה', passed=False), 'real': dict(label='אמיתי', test='—', passed=True)})
names = {c_['name']: c_ for c_ in cs['reopen']}
check('2a. a negative study whose text names one horizon, no period, one side and no costs is marked "closed too early"', cs['n'] == 4 and cs['negative'] == 3 and 'מומנטום שעתי' in names and len(names['מומנטום שעתי']['flags']) == 4, cs['by_flag'])
check('2b. a negative study that names horizons, periods, the short side and costs is not marked; a study that passed is never marked', 'שורט במרג\'ין' not in names and 'מצבי שוק' not in names)

# ---------------------------------------------------------------- 3. the forecasts at every horizon
t0 = 1.75e9; px = lambda t: 100 * (1 + .001 * ((t - t0) / 3600) if t - t0 <= 6 * 3600 else 1 + .006 - .001 * ((t - t0 - 6 * 3600) / 3600))      # up for six hours, then down for good
boards = [dict(t=t0, px=100., rows=[dict(src='a', label='חלק א', lean=1., group='short'), dict(src='b', label='חלק ב', lean=-1., group='short'), dict(src='z', label='אפס', lean=0., group='short')])]
fc = SA.forecasts(boards, px, t0 + 200 * 3600); P = {p['src']: p for p in fc['parts']}
check('3a. a lean that was right before its horizon and wrong at it is "right too early", not "wrong direction"', P['a']['timing_early'] == 1 and P['a']['wrong_dir'] == 0 and P['b']['right'] == 1 and 'z' not in P, P.get('a'))
check('3b. every lean is graded at all the horizons that passed', P['a']['right_pct_by_h'].keys() == {'שעה', '4 שעות', 'יום', '3 ימים', 'שבוע'} and fc['cases'] == 2, P['a']['right_pct_by_h'])
check('3c. a horizon that has not passed is not graded', SA.forecasts(boards, px, t0 + 5 * 3600)['cases'] == 0)

# ---------------------------------------------------------------- 4. what was known then
home = tempfile.mkdtemp(); d = pd.date_range('2026-01-01', periods=60, freq='D'); s1 = pd.Series(np.arange(60.), index=d)
check('4a. the day\'s values are written once a day', PIT.snapshot(home, dict(a=s1, b=s1 * 2), day='2026-03-01') is True and PIT.snapshot(home, dict(a=s1 * 9), day='2026-03-01') is False)
s2 = s1.copy(); s2.iloc[50] = 99.; s2.loc[pd.Timestamp('2026-03-02')] = 60.; PIT.snapshot(home, dict(a=s2, b=s1 * 2), day='2026-03-02'); rv = PIT.revisions(home); A = {x['series']: x for x in rv['series']}
check('4b. a value the source changed afterwards is found, and the copy of the day is kept', A['a']['revised'] == 1 and A['b']['revised'] == 0 and A['a']['last_day'] == '2026-02-20' and json.load(open(f'{home}/data/pit/2026-03-01.json'))['series']['a']['2026-02-20'] == 50., A['a'])

# ---------------------------------------------------------------- 5. the cost of an order, from the recordings
os.makedirs(f'{home}/data/record/binance'); cols = ['t', 'bid', 'ask', 'spread_bp', 'bid_d10', 'ask_d10', 'bid_d50', 'ask_d50', 'bid_d100', 'ask_d100', 'imb50'] + [f'b{i}' for i in range(1, 6)] + [f'bq{i}' for i in range(1, 6)] + [f'a{i}' for i in range(1, 6)] + [f'aq{i}' for i in range(1, 6)]
rows = [[1.77e9 + 10 * i, 99990., 100010., 2., 3., 3., 9., 9., 20., 20., 0.] + [99990. - 10 * j for j in range(5)] + [.002] * 5 + [100010. + 10 * j for j in range(5)] + [.002] * 5 for i in range(400)]
with gzip.open(f'{home}/data/record/binance/2026-02-01_book10s.csv.gz', 'wt') as f: f.write(','.join(cols) + '\n' + '\n'.join(','.join(str(x) for x in r_) for r_ in rows))
em = EX.build(home); S = {s['usd']: s for s in em['exchanges'][0]['sizes']}
check('5a. a small order pays half the spread; a larger one walks the levels and pays more', abs(S[10.]['median_bp'] - 1.) < .05 and S[1000.]['median_bp'] > S[100.]['median_bp'] >= S[10.]['median_bp'], {k: v['median_bp'] for k, v in S.items()})
check('5b. an order past the five recorded levels is placed by the recorded depth, not invented', S[10000.]['median_bp'] in (10., 50., 100.) and abs(EX._walk([100010., 100020.], [.01, .01], 1500., 100000., 1.) - 1.33) < .05 and EX._walk([100010.], [.001], 1000., 100000., 1.) is None, S[10000.])
check('5c. with no recordings it says so', EX.build(tempfile.mkdtemp())['ok'] is False)

# ---------------------------------------------------------------- 6. the market against its own past
nh = 24 * 1000; hi = pd.date_range('2024-01-01', periods=nh, freq='h'); calm = rng.normal(0, .004, nh); wild = calm.copy(); wild[-24 * 30:] = rng.normal(0, .02, 24 * 30) + .004
pc = pd.Series(100 * np.exp(np.cumsum(calm)), index=hi); pw = pd.Series(100 * np.exp(np.cumsum(wild)), index=hi)
a = RG.now(pc); b = RG.now(pw); zb = {m['measure']: m for m in b['measures']}
check('6a. a month like the two years before it is usual; a month five times wilder and one-directional is unusual', a['ok'] and a['unusual'] is False and b['unusual'] is True and zb['vol']['far'] and zb['vol']['z'] > 2.5, (a['far'], b['far'], zb['vol']))
check('6e. the usual range comes from the days before the month that is measured: a wild month does not move its own scale', [m['usual'] for m in a['measures']] == [m['usual'] for m in b['measures']] and len(a['measures']) == 3, ([m['usual'] for m in a['measures']], [m['usual'] for m in b['measures']]))
pw2 = pw.copy(); pw2.iloc[-24 * 5:] *= 3; Da = RG.measures(pw); Db = RG.measures(pw2)
check('6b. each day is measured from hours up to that day only', np.allclose(Da.iloc[:-6].values, Db.iloc[:-6].values, equal_nan=True))
coins = pd.DataFrame({f'c{i}': 100 * np.exp(np.cumsum(calm * .5 + rng.normal(0, .004, nh))) for i in range(5)}, index=hi); same = pd.DataFrame({f'c{i}': pc.values for i in range(5)}, index=hi)
t1 = RG.measures(pc, coins)['together'].dropna(); t2 = RG.measures(pc, same)['together'].dropna()
check('6c. "the coins move together" is near one when they are the same coin and lower when they are not', abs(float(t2.iloc[-1]) - 1) < .02 and .05 < float(t1.iloc[-1]) < .6, (float(t1.iloc[-1]), float(t2.iloc[-1])))
rg = RG.Regime(home, clock=lambda: 1.8e9); rg.step(pw); rg.step(pw); v = rg.view()
check('6d. the state is written down once a day', v['logged_days'] == 1 and v['unusual_days'] == 1 and v['unusual'] is True)

# ---------------------------------------------------------------- 7. the arena's accounts on every coin
def frame(seed, drift):
    g_ = np.random.default_rng(seed); k = 24 * 700; r_ = g_.normal(drift, .006, k); cl = 100 * np.exp(np.cumsum(r_)); t = (np.arange(k) * 3600 + 1.7e9).astype(int)
    return AX.coin_frame(pd.DataFrame(dict(t=t, o=np.r_[cl[0], cl[:-1]], h=cl * 1.002, l=cl * .998, c=cl, v=1.)))
frames = {f'C{i}USDT': frame(i, .00002 * i) for i in range(4)}; M0 = AR.Market(frames['C0USDT'].iloc[-24 * AR.HIST_DAYS:], None); pr = np.random.default_rng(5)
pop = [AR.random_genome(pr, k, M0) for k in M0.kinds()[:6]] + [dict(kind='value', p=dict(a=1, short=0)), dict(kind='compose', p=dict(entry='fear', n=24, th=1., filt='any', exit='time', hold=24, short=0))]
ax = AX.run(frames, pop, 500)
check('7a. each account is run unchanged on every coin and judged on the average of the coins, against the arena\'s own bar', ax['ok'] and ax['accounts'] == 6 and all(r_['coins'] == 4 for r_ in ax['rows']) and ax['t_required'] == AR.t_required(500), (ax.get('accounts'), ax.get('why')))
check('7b. accounts that read data which is only bitcoin\'s are left out, and counted', ax['skipped'] == 2 and not any(r_['kind'] == 'value' for r_ in ax['rows']))
check('7c. with too few coins it says so', AX.run({'A': frames['C0USDT']}, pop, 500)['ok'] is False)

# ---------------------------------------------------------------- 8. the futures TEST network
class Srv:
    def __init__(self): self.calls = []; self.pos = {'ETHUSDT': 1.0}; self.fail = set()
    def __call__(self, req, timeout=20):
        u = urllib.parse.urlparse(req.full_url); q = dict(urllib.parse.parse_qsl((req.data or b'').decode() or u.query)); self.calls.append((req.get_method(), u.path, q, dict(req.header_items())))
        if u.path.endswith('exchangeInfo'): j = dict(symbols=[dict(symbol=s, filters=[dict(filterType='LOT_SIZE', stepSize='0.001', minQty='0.001'), dict(filterType='MIN_NOTIONAL', notional='5')]) for s in ('BTCUSDT', 'ETHUSDT', 'SOLUSDT')])
        elif u.path.endswith('balance'): j = [dict(asset='USDT', balance='10000')]
        elif u.path.endswith('positionRisk'): j = [dict(symbol=s, positionAmt=str(a)) for s, a in self.pos.items()]
        elif u.path.endswith('/order'):
            if q['symbol'] in self.fail: raise urllib.error.HTTPError(req.full_url, 400, 'bad', None, io.BytesIO(b'{"code":-2019,"msg":"Margin is insufficient. key=KEY123 SECRET456"}'))
            j = dict(orderId=len(self.calls), status='NEW')
        else: j = {}
        return io.BytesIO(json.dumps(j).encode())
fh = tempfile.mkdtemp(); os.makedirs(fh + '/secrets'); json.dump(dict(key='KEY123', secret='SECRET456'), open(fh + '/secrets/futures_test_keys.json', 'w')); S1 = Srv(); F = FX.Fut(fh, None, opener=S1, clock=lambda: 1.8e9)
W = dict(BTCUSDT=.2, ETHUSDT=-.1, SOLUSDT=.0005, XXXUSDT=.1); PX = dict(BTCUSDT=50000., ETHUSDT=2000., SOLUSDT=100., XXXUSDT=1.)
check('8a. off by default: nothing is sent, not even a question', F.run(W, PX, enabled=False)['sent'] == [] and S1.calls == [])
r_ = F.run(W, PX, enabled=True); sent = {o['sym']: o for o in r_['sent']}
check('8b. targets become orders: the difference from the position held, rounded down to the venue\'s step, long and short', sent['BTCUSDT']['side'] == 'BUY' and abs(sent['BTCUSDT']['qty'] - .04) < 1e-9 and sent['ETHUSDT']['side'] == 'SELL' and abs(sent['ETHUSDT']['qty'] - 1.0) < 1e-9, sent)
check('8c. a change under the minimum and a coin the venue does not have are skipped and said', 'SOLUSDT' not in sent and 'XXXUSDT' not in sent and any(s['sym'] == 'XXXUSDT' for s in r_['skipped']), r_['skipped'])
od = [c_ for c_ in S1.calls if c_[1].endswith('/order')][0]; qs = urllib.parse.urlencode({k: v for k, v in od[2].items() if k != 'signature'})
check('8d. every private request is signed with the secret and carries the key in its header, never in the address', od[2]['signature'] == hmac.new(b'SECRET456', qs.encode(), hashlib.sha256).hexdigest() and any(v == 'KEY123' for v in od[3].values()) and od[2]['type'] == 'MARKET' and all('SECRET456' not in json.dumps(c_[2]) for c_ in S1.calls))
S1.fail = {'BTCUSDT'}; r2 = F.run(dict(BTCUSDT=.5), PX, enabled=True)
check('8e. a rejected order is recorded with the venue\'s reason, and the key and the secret are cut out of it', len(r2['rejected']) == 1 and 'Margin' in r2['rejected'][0]['error'] and 'KEY123' not in json.dumps(r2) and 'SECRET456' not in json.dumps(r2) and 'KEY123' not in open(fh + '/state/futx.json').read(), r2['rejected'])
S2 = Srv(); real = FX.Fut(fh, dict(base='https://fapi.binance.com'), opener=S2); rr = real.run(W, PX, enabled=True)
check('8f. a real-money address is refused before any request leaves', rr['sent'] == [] and 'רשת ניסוי' in rr['why'] and S2.calls == [] and real.view(True)['test_only'] is False, rr.get('why'))
big = FX.Fut(fh, dict(max_order_usd=500., max_gross_usd=3000.), opener=Srv(), clock=lambda: 1.8e9); o1, _ = big.plan(dict(BTCUSDT=.2), PX, 10000., {}); o2, sk2 = big.plan(dict(BTCUSDT=.2, ETHUSDT=.2), PX, 10000., {})
check('8g. the caps hold: one order is cut to its cap, and a whole position above its cap sends nothing', abs(o1[0]['usd'] - 500.) < 1 and o2 == [] and 'תקרה' in sk2[0]['why'], (o1, sk2))
nk = FX.Fut(tempfile.mkdtemp(), None, opener=Srv()); check('8h. without a test key nothing is sent and it says what is missing', 'מפתח' in nk.run(W, PX, enabled=True)['why'])
check('8i. the module has no real-money host in it at all', 'fapi.binance.com' not in src('futx.py').replace('demo-fapi.binance.com', '') and all('test' in h or 'demo' in h for h in FX.TEST_HOSTS))

# ---------------------------------------------------------------- 9. ideas from a language model
G = AR.GRID['compose']; good = dict(entry='mom', n=24, th=1.0, filt='any', exit='time', hold=24, short=0, why='x')
ok, bad = ID.validate([good, dict(good), dict(good, entry='magic'), dict(good, n=25), dict(entry='mom'), dict(good, hold='72', short='1')], G)
check('9a. an idea is kept only when every part of it is one of the arena\'s own values; the same idea twice is one', len(ok) == 2 and bad == 3 and ok[1]['p']['hold'] == 72 and ok[1]['p']['short'] == 1 and all(o['kind'] == 'compose' for o in ok), (len(ok), bad))
ih = tempfile.mkdtemp(); I = ID.Ideas(ih, opener=lambda req, timeout=90: (_ for _ in ()).throw(AssertionError('called without a key')))
check('9b. without a key it does nothing', I.due() is False and I.ask(G, {})['ok'] is False and I.view()['has_key'] is False)
os.makedirs(ih + '/secrets'); json.dump(dict(key='sk-TEST'), open(ih + '/secrets/anthropic_key.json', 'w')); seen = {}
def op(req, timeout=90): seen['h'] = dict(req.header_items()); seen['b'] = json.loads(req.data); return io.BytesIO(json.dumps(dict(content=[dict(type='text', text='here: ' + json.dumps(dict(accounts=[good, dict(good, entry='nope')])))])).encode())
I2 = ID.Ideas(ih, opener=op, clock=lambda: 1.8e9); a_ = I2.ask(G, dict(top=['x']))
check('9c. with a key: the model is shown the allowed values, its answer is checked, and what is kept waits for the arena', a_ == dict(ok=True, kept=1, dropped=1) and 'Allowed values' in seen['b']['messages'][0]['content'] and I2.due() is False and len(I2.st['pending']) == 1)
def boom(req, timeout=90): raise RuntimeError('bad key sk-TEST')
I3 = ID.Ideas(ih, opener=boom, clock=lambda: 1.9e9); e_ = I3.ask(G, {}); check('9d. a failed call never shows the key', e_['ok'] is False and 'sk-TEST' not in json.dumps(e_) and 'sk-TEST' not in open(ih + '/state/ideas.json').read())
ah = tempfile.mkdtemp(); os.makedirs(ah + '/state'); A_ = AR.Arena(ah); A_.inject(I2.take() + [dict(kind='nonsense', p={})]); h_ = frames['C1USDT']; o_ = A_.step(h_)
check('9e. the kept ideas enter the arena at the next breeding as ordinary accounts, are counted as tries, and meet the same judge', any(g_.get('parent') == 'הצעה של מודל השפה' for g_ in A_.st['pop']) and not A_.st.get('inbox') and I2.st['pending'] == [] and o_['tested'] >= len(A_.st['pop']))

A2 = AR.Arena(tempfile.mkdtemp()); A2.st['inbox'] = [dict(kind='nonsense', p={}), dict(kind='compose', p=dict(ok[0]['p']))]; A2.step(h_)
check('9f. the arena checks again at the door: an account of a kind that does not exist never enters, even when it was put in the inbox directly', all(g_['kind'] != 'nonsense' for g_ in A2.st['pop']) and any(g_.get('parent') == 'הצעה של מודל השפה' for g_ in A2.st['pop']) and not A2.st.get('inbox'))

# ---------------------------------------------------------------- 10. one risk rule for the whole portfolio
di = pd.date_range('2024-01-01', periods=400, freq='D'); calm_ = pd.Series(rng.normal(.0005, .004, 400), index=di); sc, rr_ = M.risk_overlay(calm_)
check('10a. a calm portfolio is left alone', float(sc.min()) == 1. and rr_.equals(calm_))
wild_ = pd.Series(rng.normal(.0005, .03, 400), index=di); sw, _ = M.risk_overlay(wild_)
check('10b. a portfolio wilder than the target is made smaller, from the days before only', float(sw.iloc[60:].max()) < .6 and float(sw.iloc[:15].min()) == 1.)
w3 = wild_.copy(); w3.iloc[-1] = -.5; check('10c. ... today\'s result does not change today\'s size', M.risk_overlay(w3)[0].iloc[-1] == sw.iloc[-1])
fall = pd.Series([.001] * 100 + [-.02] * 8 + [.001] * 60 + [.01] * 12 + [.001] * 20, index=pd.date_range('2024-01-01', periods=200, freq='D')); sf, rf = M.risk_overlay(fall, dict(vol_target=9.))
check('10d. after a 10% fall from the peak the size is halved, and it comes back when the fall is under 5%', sf.iloc[105] == 1. and sf.iloc[110] == .5 and sf.iloc[150] == .5 and sf.iloc[-1] == 1., (sf.iloc[105], sf.iloc[110], sf.iloc[150], sf.iloc[-1]))
check('10e. the rule is one more try for the judge', M.N_JUDGED == M.N_TRIED + 1)

# ---------------------------------------------------------------- 11. in the bot
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); lh = src('learning.html')
check('11a. the engine runs it in its own thread, hands it to the learning page and to /api/super, and feeds its questions to the research that runs by itself',
      "threading.Thread(target=super_job,name='super',daemon=True).start()" in eng and "('super',super_view)" in eng and "/api/super" in eng and "research().add('super'" in eng)
check('11b. the test network runs only when the user turned it on in the settings', "if fc_.get('enabled') and MTX['m'] is not None" in eng and cx['futures_test']['enabled'] is False and cx['futures_test']['base'] in FX.TEST_HOSTS)
check('11c. the page shows every part', all(k in lh for k in ('sufl', 'sugt', 'suwd', 'suct', 'suft', 'surg', 'supt', 'suet', 'suat', 'sufu', 'suid', 'sumu', 'D.super')))
check('11d. the switch and the settings are in config.example.json and explained', cx['engine_safety'].get('super') is True and all(k in cx.get('_doc_9.9.22', {}) for k in ('engine_safety.super', 'futures_test', 'ideas')))
mods = ''.join(src(f) for f in ('superaudit.py', 'pit.py', 'execmodel.py', 'regime.py', 'arenax.py'))
check('11e. the audit modules cannot send an order or read a key', not any(w in mods for w in ('api_key', 'secret', 'place_order', 'livebot', 'cexapi', 'urllib')))
mr = json.load(open(os.path.join(APP, 'mutation_report.json'), encoding='utf-8')) if os.path.exists(os.path.join(APP, 'mutation_report.json')) else {}
check('11f. the tests were tested: the code was broken on purpose in a list of places, and the report of what the tests caught is in the package', mr.get('n', 0) >= 12 and mr.get('caught', 0) + len(mr.get('missed', [])) == mr['n'], {k: mr.get(k) for k in ('n', 'caught')})
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
