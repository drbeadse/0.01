"""V0.03: what was never built and now is (9.0.5, 9.1.7/9.2.20, 9.9.3.C5.12, 9.9.17, 9.9.18.5, 9.9.19.6).
  - a new forecasting model (gbm28) and a second version of similar states (analog2): walk-forward, no peek, graded against the base rate,
    on the board as rows without a vote;
  - the arena: four filters that read something other than the price, and rules it generates by itself;
  - the news, read from free feeds, sorted, kept once, context only (an entity bomb is not parsed);
  - one planner that decides: two sleeves crossing the book in opposite directions in one cycle: the later order is held;
  - the authority turns on the allocator's and the market state's enforcement while the allocator is a loop candidate;
  - the real fills reach the experience store."""
import os, sys, json, time, tempfile, shutil
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import gbm28 as GB, analog2 as AN2, arena as AR, news as NW, authority as AUT
from hx993 import Env, check, done, HOMES

# ---- 1. the two models, on a synthetic daily series with a small known pattern (after two down days, up more often)
rng = np.random.default_rng(3); n = 365 * 9; r = rng.normal(0, .02, n)
for i in range(2, n):
    if r[i - 1] < 0 and r[i - 2] < 0: r[i] += .006
c = 20000 * np.exp(np.cumsum(r)); idx = pd.date_range('2016-01-01', periods=n, freq='D', tz='UTC')
d = pd.DataFrame(dict(o=np.r_[c[0], c[:-1]], h=c * 1.01, l=c * .99, c=c), index=idx)
g = GB.run(d); a = AN2.run(d)
check('1a. gbm28: a record year by year, each year\'s model fitted only on the years before it; the hold and fit scores against the base rate',
      g['ok'] and len(g['years']) >= 4 and all(v['n'] > 300 for v in g['years'].values()) and g['hold'] and g['fit'] and g['bar'] == GB.t_required(1), {k: g.get(k) for k in ('years', 'hold')})
check('1b. analog2: the same record by the 100 nearest earlier days', a['ok'] and len(a['years']) >= 4 and a['hold'] and a['k'] == 100)
first = sorted(g['years'])[0]; mid_ = d.index.year == int(sorted(g['years'])[-2])        # a later year that is inside the training range (not the vault)
d2 = d.copy(); d2.loc[mid_, ['o', 'h', 'l', 'c']] *= np.linspace(1., 1.8, int(mid_.sum()))[:, None]
g2 = GB.run(d2); a2 = AN2.run(d2)
check('1c. no peek: changing a later year changes no earlier year of either record (each year learns only from the years before it)',
      g2['years'][first] == g['years'][first] and a2['years'][first] == a['years'][first] and g2['years'] != g['years'], (first, g['years'][first], g2['years'][first]))
check('1d. a verdict by the registered gate, and today\'s forecast as a chance', g['verdict'] in ('חי', 'לא חי') and 0 < g['today']['p_up'] < 1 and 0 < a['today']['p_up'] < 1)
src = GB.sources(g, now=pd.Timestamp(g['today']['day'], tz='UTC').timestamp() + 3600) + AN2.sources(a, now=pd.Timestamp(a['today']['day'], tz='UTC').timestamp() + 3600)
check('1e. both go to the board as graded rows WITHOUT a vote', [x['src'] for x in src] == ['gbm28', 'analog2'] and all(x['novote'] and x['kind'] == 'prob' and x['h'] == 24. for x in src), src)
check('1f. a forecast about a day long gone is not on the board', GB.sources(g, now=time.time() + 30 * 86400) == [])
check('1g. too few days: said, not guessed', not GB.run(d.iloc[:500])['ok'] and not AN2.run(d.iloc[:500])['ok'])

# ---- 2. the arena
H = pd.DataFrame(dict(close=60000 * np.exp(np.cumsum(rng.normal(0, .004, 24 * 900)))), index=pd.date_range('2023-01-01', periods=24 * 900, freq='h', tz='UTC'))
M = AR.Market(H)
check('2a. the four new filters need their series; without one a filter lets nothing through (the account does nothing and is culled)',
      set(AR.FILT_NEEDS) == {'fear_zone', 'greed_zone', 'crowd_calm', 'risk_on'} and all(f in AR.GRID['compose']['filt'] and f in AR.FILT_HE for f in AR.FILT_NEEDS)
      and not AR._filter(M, 'fear_zone', 1).any())
M.x['fng'] = np.where(np.arange(M.T) % 100 < 20, -2., 0.); M.have = set(M.x)
check('2b. with the series, the filter follows it (fear above normal = z under -1, known at that hour)', AR._filter(M, 'fear_zone', 1).sum() == int((np.arange(M.T) % 100 < 20).sum()))
gs = [AR.random_genome(np.random.default_rng(i), 'compose', AR.Market(H)) for i in range(60)]
check('2c. a composed account never draws a filter whose series is not there', not any(x['p']['filt'] in AR.FILT_NEEDS for x in gs), [x['p']['filt'] for x in gs if x['p']['filt'] in AR.FILT_NEEDS])
gen = dict(kind='gen', p=dict(p1='z', n1=24, t1=.5, join='and', p2='pos', n2=168, t2=0., hold=24, short=1))
pos = AR.position(M, gen)
check('2d. a generated rule (two primitives, and/or, a hold) gives a position in [-1, 1], long and short, flat in the warm-up', pos.min() < 0 < pos.max() and np.abs(pos).max() <= 1 and not pos[:800].any())
H2 = H.copy(); H2.iloc[-300:, 0] *= 1.3; pos2 = AR.position(AR.Market(H2), gen)
check('2e. no peek: changing the last 300 hours changes no earlier position of a generated rule', np.array_equal(pos[:len(H) - 320], pos2[:len(H) - 320]))
check('2f. the generator is a kind the arena draws and describes, and every one goes through the same judge and trial count', 'gen' in AR.GRID and 'gen' in AR.Market(H).kinds() and AR.describe(gen).startswith('כלל מחולל'))
eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('2g. the CEX.IO order book: the arena says how many days are recorded and that it waits for 60 (not judged on days)', 'book=arena_book_status()' in eng and "f'לא מספיק היסטוריה: {len(days_)} ימי הקלטה של ספר הפקודות מתוך {need_days}'" in eng)

# ---- 3. the news
RSS = b'''<?xml version="1.0"?><rss><channel>
<item><title>Exchange X halts withdrawals after hack, bitcoin slides</title><link>https://n/1</link><pubDate>Fri, 12 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Fed signals rate cut in March</title><link>https://n/2</link></item>
<item><title>Bitcoin ETF inflows reach a record</title><link>https://n/3</link></item>
<item><title>Celebrity buys a new house</title><link>https://n/4</link></item></channel></rss>'''
h = tempfile.mkdtemp(); HOMES.append(h); sent = []
N = NW.News(h, cfg=dict(feeds=['https://feed.example/rss']), fetch=lambda u: RSS, notify=sent.append)
new = N.poll()
check('3a. headlines are sorted by kind and severity; one that is not about crypto or rates is left out', [x['kind'] for x in new] == ['hack', 'macro', 'etf'] and new[0]['severity'] == 3, new)
check('3b. a severe one is sent as a message, said to be context only', len(sent) == 1 and 'הקשר בלבד' in sent[0])
check('3c. each headline is kept once', N.poll() == [] and len(N.rows()) == 3 and len(NW.News(h, cfg=dict(feeds=['x']), fetch=lambda u: RSS).poll()) == 0)
bomb = b'<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol">]><rss><channel><item><title>&lol; bitcoin hack</title></item></channel></rss>'
check('3d. a feed that declares an entity (a possible bomb) or is too large is not parsed', NW.parse(bomb) == [] and NW.parse(b'x' * (NW.MAX_BYTES + 1)) == [])
N2 = NW.News(tempfile.mkdtemp(), cfg=dict(feeds=['https://down.example']), fetch=lambda u: (_ for _ in ()).throw(OSError('down')))
check('3e. a feed that fails is reported, nothing breaks', N2.poll() == [] and 'down' in N2.err['https://down.example'])
check('3f. the news reach the events page and the AI brain\'s digest, as context; the reader runs in its own thread', "news=NEWS.view()" in eng and "d99['news']=" in eng and "SUP.keep('news',news_loop)" in eng)

# ---- 4. one planner that decides
E = Env(usd=1000., btc=.01, px=70000.); b = E.bot; b.mode = 'live'; E.step(1)
q = b.last_quote or {}
r1 = b._place('core', 'sell', .001, float(q.get('bid') or 70000) * .99)
r2 = b._place('swing', 'buy', .001, float(q.get('ask') or 70000) * 1.01)
ev = [e for e in b.st.get('events') or [] if 'הוחזקה' in str(e.get('text'))]
check('4a. two sleeves crossing the book in opposite directions in the same cycle: the later one is held, with its gate code', r1 is not None and r2 is None and ev and b.st.get('net_held') == 1, (r1, r2, ev[-1:]))
r3 = b._place('swing', 'buy', .001, float(q.get('bid') or 70000) * .98)
check('4b. a resting order is never held (it does not pay the taker fee)', r3 is not None)
E2 = Env(usd=1000., btc=.01, px=70000., safety=dict(net_orders=False)); b2 = E2.bot; E2.step(1); q2 = b2.last_quote or {}
check('4c. switch off: both go, as in V0.02', b2._place('core', 'sell', .001, float(q2.get('bid')) * .99) is not None and b2._place('swing', 'buy', .001, float(q2.get('ask')) * 1.01) is not None)

# ---- 5. the authority: the allocator's and the market state's enforcement
import loop as LP
hl = tempfile.mkdtemp(); HOMES.append(hl); os.makedirs(os.path.join(hl, 'state'))
L = LP.Loop(hl, log=lambda *a: None, notify=lambda t: None); L.st['verdicts'] = dict(alloc=dict(verdict='מועמד לקידום'))
calls = []; A = AUT.Authority(L, notify=lambda t: None, log=lambda *a: None)
A.A.update(on=True); acts = A._connect(L.st['verdicts'], '2026-12-12', dict(gates=lambda on: (calls.append(on), dict(ok=True))[1]), False, True)
check('5a. the allocator a loop candidate: the authority turns its enforcement on (it only shrinks or blocks entries)', calls == [True] and A.A.get('gates') and any(x.get('action') == 'gates_on' for x in acts), (calls, acts))
L.st['verdicts'] = {}; calls.clear()
for i in range(14): A._connect({}, f'2026-12-{13 + i}', dict(gates=lambda on: (calls.append(on), dict(ok=True))[1]), False, True)
check('5b. no longer a candidate for 14 days: it goes off', calls[-1] is False and not A.A.get('gates'))
A.A.update(gates=dict(since='x', off=0), on=False); calls.clear(); A.daily({}, '2026-12-30', routes=dict(gates=lambda on: (calls.append(on), dict(ok=True))[1]))
check('5c. the authority turned off: the enforcement it turned on goes off too', calls == [False] and not A.A.get('gates'))
check('5d. the engine\'s route sets the allocator\'s and the market state\'s own switches', "ALLOC.cfg['enforce']=bool(on_); SMC.cfg['enforce']=bool(on_)" in eng)

# ---- 6. the experience store
check('6a. every new real fill goes to the experience store once, as kind "real_order" (the first run only marks what is there)',
      "P9.xp('real_order'," in eng and 'def xp_real_fills():' in eng and 'xp_real_fills()' in eng.split('def xp_real_fills():')[0])
done()
