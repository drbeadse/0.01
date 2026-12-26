"""V0.11 stage 1, batch F3 (speed and memory on a 4 GB PC): the field bugs FB-11..FB-14 of the owner's V0.10 run (field report B).
FB-11: the page server stalled behind heavy views (/api/x28, books, scorecard, goal, accounts 6-22 s; /api/bar 6-13 s under load, ~100 ms idle).
The server was already threaded; each heavy view was computed inside its own request, again for every request, and a browser keeps at most 6
connections to one host, so 6 heavy requests in flight queued /api/bar behind them (reproduced below with a 6-connection client). Now the
heavy views come from a stale-while-revalidate cache with one computation per view, a time budget per request and the age in every answer.
FB-12: the money path took 65-384 s a bar (forecast 226 s, live_plan 98 s). The cause, reproduced below: research threads of the same process
run numba code that keeps the interpreter lock; the frozen V4 forecast that takes a fraction of a second alone took tens of seconds beside
one such thread. Research now pauses while the money step runs (FB-13); the forecast is kept within a day (bit-identical, and the core target
of the real-money twin with it); the hourly paper short twins run after the plans are delivered; the SLO line has each stage's p50/p95, the
money step's CPU and waiting, and the share of bars whose plan an executor applied within 60 s (S0-16 'applied').
FB-13: research (lab, round 13, factory, walk-forward, x28 ...) starts only when no money step runs, pauses at its checkpoints while one runs,
keeps a CPU budget (duty), can be held to a night window, and is recorded when over its time budget; nothing it makes changes a real-money
order (the twin's target is identical with research running).
FB-14: the minute history is read straight into the one buffer (bit-identical to the frozen loader + Buf, peak memory measured before and
after in a child process), and a RAM guard defers research jobs while free memory is low (never the money step).
Each check fails on the stage-0 code and passes on the change; each switch off gives stage 0 back. A throwaway bot folder, synthetic data, mock
amounts: no internet, no keys, no real orders."""
import os, sys, json, time, threading, http.client, traceback, tempfile, subprocess, queue, re, types
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done, HOMES
import numpy as np, pandas as pd

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: None
import health as HLT, viewcache as VCH, mergebuf as MGB, livebot as LB
ES_CFG = E.conf.setdefault('engine_safety', {}); JOBS_CFG = E.conf.setdefault('jobs', {}); _OLD = {}


def sw(k, v, sec=None):
    """a config switch for the next lines (engine_safety unless sec names another section); None = back to what it was"""
    d_ = ES_CFG if sec is None else E.conf.setdefault(sec, {}); key_ = (sec, k)
    if v is None:
        if key_ in _OLD:
            o_ = _OLD.pop(key_)
            if o_ is KeyError: d_.pop(k, None)
            else: d_[k] = o_
        return
    _OLD.setdefault(key_, d_.get(k, KeyError)); d_[k] = v


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-900:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port; E.TOKEN = 'tokF3' + 'x' * 27
threading.Thread(target=srv.serve_forever, daemon=True).start()


def req(method, path, headers=None, body=None, timeout=60):
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout); k.request(method, path, body=body, headers=headers or {}); r = k.getresponse(); b = r.read(); k.close()
    return r.status, (json.loads(b) if b[:1] in (b'{', b'[') else b)


def get(path, ua=None):
    t0 = time.time(); st, o = req('GET', path, {'User-Agent': ua} if ua else None); return st, o, time.time() - t0


def browser(paths, conns=6):
    """a browser's per-host queue: at most `conns` requests in flight, the rest wait in order. Returns each path's seconds from the start."""
    q = queue.Queue(); out = {}; t0 = time.time()
    for i, p in enumerate(paths): q.put((i, p))
    def worker():
        while True:
            try: i, p = q.get_nowait()
            except queue.Empty: return
            try: req('GET', p)
            except Exception: pass
            out[(i, p)] = time.time() - t0
    th = [threading.Thread(target=worker, daemon=True) for _ in range(conns)]
    [t.start() for t in th]; [t.join(60) for t in th]
    return out


def wait_idle(s=30):
    """until the view cache has no computation running"""
    t_ = time.time() + s
    while time.time() < t_ and any(v['computing'] for v in E.VC.view()['views'].values()): time.sleep(.05)


HEAVY = ('/api/goal', '/api/books', '/api/x28', '/api/scorecard', '/api/accounts')
CALLS = {}


def slow_views(secs, tag='v'):
    """the five heavy views of the field report, each taking `secs` (counted)"""
    def mk(name):
        def fn(*a, **k):
            CALLS[name] = CALLS.get(name, 0) + 1; time.sleep(secs); return dict(ok=True, name=name, tag=tag, n=CALLS[name])
        return fn
    E.goal_view = mk('goal'); E.books_view = mk('books'); E.x28_view = mk('x28'); E.scorecard_view = mk('scorecard'); E.accounts_view = mk('accounts')


REAL = dict(goal_view=E.goal_view, books_view=E.books_view, x28_view=E.x28_view, scorecard_view=E.scorecard_view, accounts_view=E.accounts_view)
def real_views():
    for k_, v_ in REAL.items(): setattr(E, k_, v_)


# ================================================================ FB-11: the heavy views and the page server
def fb11():
    # a. the browser's 6 connections: the old code queues /api/bar behind the heavy views; with the cache it answers at once
    sw('view_cache', False); slow_views(3.)
    old = browser(list(HEAVY) + ['/api/goal', '/api/bar'])
    bar_old = old[(6, '/api/bar')]
    sw('view_cache', None); E.VC.E.clear(); sw('view_ttl', {p: .3 for p in HEAVY})
    for p in HEAVY: get(p, ua='btc-bot-export')                     # the first values (the bot's own collector waits up to 25 s)
    wait_idle(); time.sleep(.4)                                      # all of them older than their (test) age limit now
    new = browser(list(HEAVY) + ['/api/goal', '/api/bar'])
    bar_new = new[(6, '/api/bar')]; heavy_new = max(v for k, v in new.items() if k[1] != '/api/bar')
    check('FB-11a. a browser (6 connections per host) opening a page: /api/bar waits behind the heavy views in stage 0 (6 heavy requests of 3 s each: '
          f'{bar_old:.1f} s) and answers at once with the view cache ({bar_new:.2f} s); every heavy view answers at once too, stale and marked so ({heavy_new:.2f} s)',
          bar_old >= 2.8 and bar_new < 1. and heavy_new < 1., (round(bar_old, 2), round(bar_new, 2), round(heavy_new, 2)))
    wait_idle(); sw('view_ttl', None)
    # b. one computation per view: 5 requests at once of a view with no value
    E.VC.E.clear(); CALLS.clear(); slow_views(1.5)
    th = [threading.Thread(target=get, args=('/api/goal',), daemon=True) for _ in range(5)]; [t.start() for t in th]; [t.join(30) for t in th]; wait_idle()
    n_new = CALLS.get('goal', 0)
    sw('view_cache', False); CALLS.clear()
    th = [threading.Thread(target=get, args=('/api/goal',), daemon=True) for _ in range(5)]; [t.start() for t in th]; [t.join(30) for t in th]
    n_old = CALLS.get('goal', 0); sw('view_cache', None)
    check('FB-11b. five requests at once of a heavy view: computed once with the cache (single flight), five times in stage 0', n_new == 1 and n_old == 5, (n_new, n_old))
    # c. the time budget: a view with no value yet that takes 5 s; the request answers within the budget with "computing", then the value
    E.VC.E.clear(); slow_views(5.)
    st, o, dt_ = get('/api/x28'); bud = float(ES_CFG.get('view_budget_s', 2.))
    t_ = time.time()
    while time.time() - t_ < 15 and E.VC.view()['views'].get('/api/x28', {}).get('computing'): time.sleep(.1)
    st2, o2, dt2 = get('/api/x28')
    sw('view_cache', False); st3, o3, dt3 = get('/api/x28'); sw('view_cache', None)
    check(f'FB-11c. the time budget ({bud} s): the first request of a 5 s view answers within it with ok false, computing and the reason ({dt_:.2f} s); the next one gets the value, '
          f'fresh, with its age (stage 0: {dt3:.1f} s in the request)',
          dt_ < bud + .8 and o.get('computing') is True and o.get('ok') is False and o.get('why') and (o.get('_view') or {}).get('state') == 'computing'
          and o2.get('name') == 'x28' and (o2.get('_view') or {}).get('state') == 'fresh' and (o2['_view'].get('age_s') is not None) and dt2 < .5 and dt3 >= 4.8,
          (round(dt_, 2), str(o)[:200], str(o2)[:200], round(dt3, 1)))
    # d. stale-while-revalidate: older than its age limit, the last value at once, marked stale with its age, and computed again
    E.VC.E.clear(); CALLS.clear(); slow_views(.4); sw('view_ttl', {'/api/books': .5})
    st, a1, _ = get('/api/books', ua='btc-bot-export'); time.sleep(.7); n1 = CALLS.get('books', 0)
    st, a2, dt_ = get('/api/books'); wait_idle(); st, a3, _ = get('/api/books')
    check('FB-11d. older than its age limit: the last value at once (stale, its age shown) while it is computed again in the background; the next answer is the new value',
          a1.get('n') == 1 and a2.get('n') == 1 and a2['_view']['state'] == 'stale' and a2['_view']['age_s'] >= .5 and dt_ < .3 and a3.get('n') == 2 and CALLS['books'] == n1 + 1,
          (a1.get('_view'), a2.get('_view'), a3.get('n'), round(dt_, 2)))
    sw('view_ttl', None)
    # e. a POST marks the views stale: a page that changed something reads the new value (not the cached one)
    E.VC.E.clear(); TAG = ['before']
    E.accounts_view = lambda: dict(accounts=[dict(name='z', mode=TAG[0])], limit=8)
    st, b1, _ = get('/api/accounts'); TAG[0] = 'after'; st, b2, _ = get('/api/accounts')
    st_p, rp = req('POST', '/api/live/zz', {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}, b'{}')
    st, b3, _ = get('/api/accounts')
    check('FB-11e. within its age limit a view is the cached value; after any POST (here an action the bot refused) the next read is computed again and fresh',
          b1['accounts'][0]['mode'] == 'before' and b2['accounts'][0]['mode'] == 'before' and st_p == 200 and b3['accounts'][0]['mode'] == 'after' and b3['_view']['state'] == 'fresh',
          (b1.get('accounts'), b2.get('accounts'), st_p, b3))
    # f. a view that raises: stage 0's answer (and its log line); the answer is the view's own JSON with "_view" first
    E.VC.E.clear()
    def bad(): raise ValueError('mock')
    E.goal_view = bad; st, g1, _ = get('/api/goal')
    E.goal_view = lambda: dict(ok=True, total=7.5, areas={'a': 1}); st, g2, _ = get('/api/goal')
    sw('view_cache', False); st, g0, _ = get('/api/goal'); E.goal_view = bad; st, g0e, _ = get('/api/goal'); sw('view_cache', None)
    check('FB-11f. the answer is the view\'s own JSON with "_view" (age, state, the last computing time) added; a view that raises answers as in stage 0 ({"ok": false, "error": "ValueError"}); '
          'switch off: no "_view", computed in the request',
          g1.get('ok') is False and g1.get('error') == 'ValueError' and {k: v for k, v in g2.items() if k != '_view'} == g0 and set(g2['_view']) >= {'state', 'age_s', 'secs'}
          and '_view' not in g0 and g0e == {'ok': False, 'error': 'ValueError'}, (g1, g2, g0, g0e))
    # g. the routes the field report named are cached, fresh=1 still computes in the request, and the server's accept queue is 64
    E.VC.E.clear(); CALLS.clear(); slow_views(0.)
    get('/api/scorecard'); get('/api/scorecard'); get('/api/scorecard?fresh=1'); get('/api/scorecard?fresh=1')
    check('FB-11g. /api/scorecard from the cache (one computation for two reads), ?fresh=1 computed in the request each time; the server is threaded, its accept queue 64 '
          '(socketserver: 5; engine_safety.http_backlog 0 = 5)',
          CALLS.get('scorecard') == 3 and all(E.view_cached(p) for p in HEAVY) and issubclass(E.Srv, E.ThreadingHTTPServer) and E.Srv.request_queue_size == 64 and E.Srv.daemon_threads,
          (CALLS, E.Srv.request_queue_size))
    # h. the pages show the age; a computing answer is asked again
    xj = src('x28.js'); uj = src('ui.js'); sc = src('scorecard.html')
    check('FB-11h. the cards show the age: the x28 card and the books chip read "_view.age_s"; the scorecard page shows it and asks again while computing',
          "D._view && D._view.age_s != null" in xj and 'b._view && b._view.age_s != null' in uj and 'o.computing' in sc and "o._view.age_s" in sc and xj.count("fetch('/api/") == 2)
    real_views(); E.VC.E.clear()


sect('FB-11', fb11)


# ================================================================ helpers: synthetic bars
def b5_bars(days, seed=7, end=None):
    end = end or (pd.Timestamp('2026-06-01', tz='UTC'))
    ix = pd.date_range(end=end, periods=days * 288, freq='5min')
    r = np.random.default_rng(seed); c = 30000. * np.exp(np.cumsum(r.normal(0, .002, len(ix))))
    h = c * (1 + np.abs(r.normal(0, .001, len(ix)))); l = c * (1 - np.abs(r.normal(0, .001, len(ix))))
    return pd.DataFrame(dict(open=c, high=h, low=l, close=c, volume=1.), index=ix)


def same(a, b):
    try: pd.testing.assert_frame_equal(a, b, check_exact=True, check_freq=False); return True
    except AssertionError: return False


# ================================================================ FB-12: the money path
def fb12_forecast():
    B = b5_bars(800); start = len(B) - 300                       # the last 300 bars come one by one; a day turn (00:05) is among them
    E.FC1.update(key=None, F=None, off=False, n=0, stats=dict(fast=0, full=0, checks=0, mismatch=0)); sw('forecast_check_n', 0)
    ok_all = True; turns = 0; t_new = t_old = 0.
    for i in range(start, len(B), 7):
        b = B.iloc[:i]; t0 = time.time(); fa = E.forecast_1d(b); t_new += time.time() - t0; t0 = time.time(); fb = E.W4.forecast(b, '1d'); t_old += time.time() - t0
        ok_all = ok_all and same(fa, fb)
        if b.index[-1].hour == 0 and b.index[-1].minute < 35: turns += 1
    st = dict(E.FC1['stats'])
    check(f'FB-12a. the V4 range forecast kept within a day is the frozen forecast to the last bit at every bar (43 bars, day turns included); it is computed again only '
          f'when a new day\'s window starts ({st["full"]} full, {st["fast"]} reused; {t_new:.2f} s against {t_old:.2f} s)',
          ok_all and st['full'] >= 2 and st['fast'] >= 30 and st['full'] <= 5 and t_new < t_old, (ok_all, st, round(t_new, 2), round(t_old, 2)))
    # a minute corrected (a bar before today's window): computed again, still identical
    b = B.iloc[:start + 100].copy(); E.forecast_1d(b); n0 = E.FC1['stats']['full']; b.iloc[len(b) - 2000, b.columns.get_loc('high')] *= 1.01
    fa = E.forecast_1d(b); fb = E.W4.forecast(b, '1d')
    check('FB-12a2. a bar before today\'s window changed (a gap filled, a minute corrected): the forecast is computed again (the hash of its bars), identical to the frozen one',
          E.FC1['stats']['full'] == n0 + 1 and same(fa, fb), E.FC1['stats'])
    # the periodic full check: a difference switches the cache off for the run and the full forecast is used
    sw('forecast_check_n', 2); b = B.iloc[:start + 120]; E.forecast_1d(b); E.forecast_1d(B.iloc[:start + 121]); c0 = E.FC1['stats']['checks']
    E.FC1['F'].iat[-5, E.FC1['F'].columns.get_loc('Rhat')] += 1.         # a kept frame that went wrong
    f1 = E.forecast_1d(B.iloc[:start + 122]); f2 = E.forecast_1d(B.iloc[:start + 123]); off_ = E.FC1['off']
    check('FB-12a3. every forecast_check_n-th reuse is computed in full and compared; a kept frame that differs switches the cache off for the run, and the full forecast is used',
          E.FC1['stats']['checks'] == c0 + 1 and E.FC1['stats']['mismatch'] == 1 and off_ and same(f1, E.W4.forecast(B.iloc[:start + 122], '1d')) and same(f2, E.W4.forecast(B.iloc[:start + 123], '1d')),
          E.FC1['stats'])
    sw('forecast_cache', False); E.FC1.update(off=False); n0 = dict(E.FC1['stats']); E.forecast_1d(b); sw('forecast_cache', None); sw('forecast_check_n', None)
    check('FB-12a4. switch off (engine_safety.forecast_cache): the frozen forecast on every call, the cache untouched (stage 0)', E.FC1['stats'] == n0, (n0, E.FC1['stats']))
    E.FC1.update(key=None, F=None, off=False, n=0)


def fb12_core():
    """the real-money twin's core target and range buy with the kept forecast equal the frozen forecast's, bar after bar"""
    M = b5_bars(520, seed=11, end=pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(minutes=5)); E.FC1.update(key=None, F=None, off=False, n=0)
    rows = []; ok_ = True
    for k in (0, 1, 2, 3):
        m = M.iloc[:len(M) - 60 + 20 * k]; pr = E.prep(m, '2018-01-01'); I_ = E.light_I(m, pr)
        Fa = E.forecast_1d(I_['b5']); Fb = E.W4.forecast(I_['b5'], '1d'); st_ = str((m.index[-1] - pd.Timedelta(days=200)).date())
        ra = E.decide_rt(m, pr, I_, Fa, st_, 1000.); rb = E.decide_rt(m, dict(pr, rt_trips_d={}), I_, Fb, st_, 1000.)
        tg = lambda r: r['days'].target.dropna()
        ok_ = ok_ and same(Fa, Fb) and tg(ra).equals(tg(rb)) and ra['order'] == rb['order'] and same(ra['L'].reset_index(drop=True), rb['L'].reset_index(drop=True)) and ra['cash'] == rb['cash'] and ra['btc'] == rb['btc']
        rows.append((float(tg(ra).iloc[-1]), ra['order'].get('state')))
    check('FB-12b. the core target stays bit-identical: the real-money twin (frozen V7 through SIMRT) with the kept forecast and with the frozen forecast gives the same targets, '
          'the same range-buy order, the same actions, cash and BTC, on 4 bars', ok_ and len(rows) == 4, rows)


def fb12_short():
    """the hourly paper short twins leave the money step"""
    calls = []; real_rt = E.decide_rt; real_hi = E.harvest_inputs
    def stub_rt(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        calls.append((short, time.time()))
        D = pd.DataFrame(dict(target=[.5, .5]), index=pd.to_datetime(['2026-12-15', '2026-12-16']).tz_localize('UTC'))
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=D, cash=500., btc=.01 if short == 0 else .005, bid_btc=0., short_btc=.002 if short else 0.,
                    short_entry=50000. if short else None, gate=True, L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    h_ = tempfile.mkdtemp(prefix='f3sh_'); HOMES.append(h_); T = [1_800_000_000.]
    b_ = LB.LiveBot(h_, cfg=dict(poll_sec=1, sleeves=dict(core=True, bid=False, swing=False, lab=False)), notify=lambda *a: None, log=lambda *a: None, clock=lambda: T[0],
                    sim_quote=lambda: dict(bid=49999., ask=50001., last=50000.), name='f3s')
    b_.st.update(mode='shadow', started_at=T[0] - 86400 * 30, start_equity=1000.)
    M5 = b5_bars(5, end=pd.Timestamp('2026-12-16 12:00', tz='UTC')); pr_ = dict(day='2026-12-16', onchain={}, d=None); px_ = float(M5.close.iloc[-1]); bar_ = int(M5.index[-1].timestamp())
    def plan1(): E.live_plan_one(b_, M5, pr_, dict(b5=M5), None, px_, bar_, labt=[], extra=dict(cycle_id='cF3')); return dict(b_.plan or {})
    try:
        E.decide_rt = stub_rt; E.harvest_inputs = lambda pr: None; E.RTX.setdefault('acct', {}).pop('f3s', None); E.SHQ.clear()
        p1 = plan1(); in_step = [c for c in calls if c[0] > 0]; queued = 'f3s' in E.SHQ
        E.short_twins_run(); after = [c for c in calls if c[0] > 0]
        p2 = plan1(); n2 = len([c for c in calls if c[0] > 0])
        E.RTX['acct'].pop('f3s', None); calls.clear(); sw('short_twins_job', False)
        p3 = plan1(); in_step_old = [c for c in calls if c[0] > 0]; sw('short_twins_job', None)
        check('FB-12c. the two paper short twins (a full twin run each) leave the money step: the plan of the bar runs only the core twin and queues them; they run after the plans '
              'are delivered (short_twins_run, the same thread) and the next plan shows their paper values, not run again within the hour; switch off: inside the plan (stage 0)',
              not in_step and queued and len(after) == 2 and set((p2.get('short') or {}).get('paper') or {}) == {'broker', 'margin'} and n2 == 2 and len(in_step_old) == 2
              and set((p3.get('short') or {}).get('paper') or {}) == {'broker', 'margin'} and (p1.get('twin') or {}).get('core_target') == .5,
              (len(in_step), queued, len(after), (p2.get('short') or {}).get('paper'), n2, len(in_step_old)))
        es = src('engine.py'); blk = es.split("F_=forecast_1d(I_['b5'])")[1].split("tk('live_plan'); money_done=True; money_path_done(bar,money_ok)")[0]
        check('FB-12c2. nothing between the forecast and the plans for real money waits for research (no checkpoint, no money_wait), and the short twins run right after money_path_done',
              'checkpoint' not in blk and 'money_wait' not in blk and "money_path_done(bar,money_ok)\n            try: short_twins_run()" in es)
    finally: E.decide_rt = real_rt; E.harvest_inputs = real_hi; E.SHQ.clear()


def fb12_slo():
    """the stage timings, the money step's CPU and waiting, and the plan applied within 60 s, in the decision record and the SLO line"""
    E.ACCTS.clear(); E.APD.update(prev=None, days={})
    class FB_:
        def __init__(s, n, mode='live'): s.name = n; s.st = dict(mode=mode); s.plan = None
    a_ = FB_('main'); o_ = FB_('o', 'off'); E.ACCTS.update(main=a_, o=o_)
    day = '2026-12-10'; T0 = int(pd.Timestamp(day + ' 00:00', tz='UTC').timestamp()); lat_ = [10., 20., 30., 90., None, 45., 61., 5., 100., 15.]
    try:
        for i, l_ in enumerate(lat_):
            bar = T0 + 300 * i; E.cycle_start(bar); E.tk('rest'); x_ = sum(j * j for j in range(30000)); E.tk('forecast'); time.sleep(.01); E.tk('live_plan')
            E.CYC['bar'] = bar; E.money_path_done(bar, True); E.applied_open()
            if l_ is not None: a_.st['applied'] = dict(cycle=E.CYC['id'], t=bar + 60 + l_)
        E.cycle_start(T0 + 300 * 10)
        D = E.applied_days().get(day, {}); m_ = D.get('main') or {}
        ad = E.applied_day(day)['main']
        check('FB-12d. each bar\'s plan is tracked until the next bar: the seconds from the bar\'s close to the executor\'s apply (S0-16 st[applied]); a cycle never applied is a miss; '
              'only the accounts that trade (live/shadow) count; state/applied_slo.json keeps the days',
              m_.get('bars') == 10 and m_.get('applied') == 9 and m_.get('in60') == 6 and 'o' not in D and ad['pct60'] == 60.0 and ad['p95_s'] == 100. and os.path.exists(f'{home}/state/applied_slo.json'),
              (m_, ad))
        rows = []
        for i in range(12):
            st_ = dict(rest=.2, merged=1. + i * .1, forecast=.3 + i * .5, live_plan=2. + i)
            rows.append(dict(cycle_id=f'{day.replace("-", "")}T{i:04d}Z-x', bar=f'{day}T00:{i:02d}:00Z', status='ok', money_ok=True, money_s=sum(st_.values()) + 1., money_cpu_s=sum(st_.values()) * .5,
                             stages=st_, contention=dict(research=['lab_job'] if i < 3 else [])))
        os.makedirs(f'{home}/state/decisions', exist_ok=True)
        with open(f'{home}/state/decisions/{day[:7]}.jsonl', 'w', encoding='utf-8') as f_: f_.write('\n'.join(json.dumps(r_) for r_ in rows) + '\n')
        s_ = E.slo_daily(force_day=day)
        sw('slo_v2', False); s0 = E.slo_daily(force_day=day); sw('slo_v2', None)
        check('FB-12e. the daily SLO line has each stage\'s p50/p95 (the slowest first), the money step\'s CPU p95 and its waiting p95 (wall minus CPU), the bars begun beside research, '
              'and the share of bars whose plan was applied within 60 s (the main account: 60%); switch off: stage 0\'s line',
              s_ and list(s_.get('stages_p95') or ['-'])[0] == 'live_plan' and (s_.get('stages_p95') or {}).get('live_plan') == 12. and (s_.get('stages_p50') or {}).get('forecast') == 3.3
              and s_.get('money_cpu_p95_s') is not None and (s_.get('money_wait_p95_s') or 0) > 0 and s_.get('research_at_money') == 3 and s_.get('plan_applied_60s_pct') == 60.0
              and ((s_.get('plan_applied') or {}).get('main') or {}).get('bars') == 10
              and 'stages_p95' not in s0 and 'plan_applied' not in s0, (s_, s0))
        E.cycle_start(T0 + 300 * 11); HLT.money_begin(); E.tk('forecast'); E.money_path_done(T0 + 300 * 11, True); E.cycle_end('ok')
        last = E.DLOG[0].read(1)[-1] if E.DLOG[0] else {}
        cs = src('control.html')
        check('FB-12f. the decision record of a bar carries each stage\'s CPU, the money step\'s CPU, what research did meanwhile and the free memory; the control page\'s SLO table shows '
              'the plan applied within 60 s, the slowest stages and the waiting',
              isinstance(last.get('cpu'), dict) and 'forecast' in last['cpu'] and last.get('money_cpu_s') is not None and isinstance(last.get('contention'), dict) and 'applied_s' in last
              and 'r.plan_applied_60s_pct' in cs and 'r.stages_p95' in cs and 'r.money_wait_p95_s' in cs, {k: last.get(k) for k in ('cpu', 'money_cpu_s', 'contention', 'free_mb', 'applied_s')})
    finally: E.ACCTS.clear(); E.APD.update(prev=None)


sect('FB-12 forecast', fb12_forecast)
sect('FB-12 core', fb12_core)
sect('FB-12 short', fb12_short)
sect('FB-12 slo', fb12_slo)


# ================================================================ FB-13: research never beside the money step
from numba import njit


@njit(cache=False)
def burn(k):
    s = 0.
    for i in range(k): s += np.sqrt(i * 1.)
    return s


burn(10)
_K = [50_000_000]
def _calib():
    t0 = time.time(); burn(_K[0]); d = time.time() - t0
    if d > 0: _K[0] = max(1_000_000, int(_K[0] * .04 / d))      # about 40 ms per call, with the interpreter lock held


def gate(mode='idle', duty=0., budget_s=0., night=(1, 6), ram_mb=0., ram_max_h=6.):
    HLT.configure(dict(research_gate=mode, research_duty=duty, research_budget_s=budget_s, night_hours=list(night), ram_guard_mb=ram_mb, ram_guard_max_h=ram_max_h))


def money_work(B):
    t0 = time.time()
    for _ in range(3): E.W4.forecast(B, '1d')
    return time.time() - t0


def fb13_cause():
    _calib(); B = b5_bars(800, seed=3); alone = min(money_work(B) for _ in range(3)); stop = [False]; it = [0]
    def research():
        while not stop[0]: HLT.checkpoint(); burn(_K[0]); it[0] += 1
    res = {}; tries = 0
    def one(mode):
        gate(mode); stop[0] = False; it[0] = 0; th = threading.Thread(target=research, daemon=True); th.start(); t_ = time.time()
        while it[0] < 3 and time.time() - t_ < 10: time.sleep(.01)          # the research thread is running
        i0 = it[0]; HLT.money_begin(); res[mode] = money_work(B); res[mode + '_units'] = it[0] - i0; c_ = HLT.money_end(); stop[0] = True; th.join(10); res[mode + '_c'] = c_
    while tries < 4 and (not tries or res['off'] < 1.5 * alone): one('off'); alone = min(alone, money_work(B)); tries += 1
    one('idle')
    # with the gate the research thread finishes at most the unit it was in when the money step began (one numba call), then waits.
    # The slowdown of the old way is asked for as a ratio, half as long again as alone, in one of four tries: a fixed half a second failed on a crowded
    # machine, where the units of the research are smaller (12 units: 0.67 s against 0.31 s alone). What the gate does is asked for once, without a second try
    check(f'FB-13a. the cause of FB-12, reproduced: the money step\'s work (the frozen V4 forecast three times, {alone:.2f} s alone) beside one research thread running numba code '
          f'that holds the interpreter lock: {res["off"]:.1f} s in stage 0 (the research gate off; {res["off_units"]} research units ran during it); {res["idle"]:.2f} s with the gate '
          f'({res["idle_units"]} unit: the research waits at its checkpoint while the money step runs)',
          res['off'] >= 1.5 * alone and res['off_units'] >= 3 and res['idle_units'] <= 1 and res['idle'] <= 3 * alone + .8 and (res['off_c'] or {}).get('passed', 0) >= 1,
          (round(alone, 2), {k: (round(v, 2) if isinstance(v, float) else v) for k, v in res.items()}))


def fb13_jobs():
    gate('idle'); J = HLT.Heavy(tempfile.mkdtemp(prefix='f3j_'), full_size=True, mem_fn=lambda: dict(free_mb=8000., commit_free_mb=8000., proc_mb=100.)); HOMES.append(J.home)
    started = {}
    def job(n): started[n] = time.time()
    HLT.money_begin(); t0 = time.time()
    ths = [J.thread('measure28', job, 'measure28', wait=30), J.thread('ruletest', job, 'ruletest', exclusive=False, wait=30), J.thread('reconcile', job, 'reconcile', wait=30, exclusive=False)]
    time.sleep(1.); during = dict(started); HLT.money_end(); [t.join(10) for t in ths]
    check('FB-13b. a research job (exclusive or not) asked during the money step starts only when it ends; a job that feeds the books (reconcile) is not held',
          'measure28' not in during and 'ruletest' not in during and 'reconcile' in during and started.get('measure28', 0) >= t0 + .9 and started.get('ruletest', 0) >= t0 + .9, (during, started, t0))
    # the money step's own thread never waits; another thread does
    out = {}
    def money_thread():
        HLT.money_begin(); t_ = time.time(); HLT.checkpoint(); out['money'] = time.time() - t_; time.sleep(1.2); HLT.money_end()
    def other():
        time.sleep(.2); t_ = time.time(); HLT.checkpoint(); out['other'] = time.time() - t_
    a = threading.Thread(target=money_thread); b = threading.Thread(target=other); a.start(); b.start(); a.join(10); b.join(10)
    check('FB-13c. a checkpoint in the money step\'s own thread returns at once; in another thread it waits until the money step ended', out.get('money', 9) < .05 and out.get('other', 0) >= .8, out)
    # raw research threads (arena, multi, replay, super)
    ran = {}
    def fn(): ran['t'] = time.time()
    HLT.money_begin(); t1 = time.time(); th = threading.Thread(target=HLT.research_thread('arena', fn)); th.start(); time.sleep(.8); before_ = dict(ran); HLT.money_end(); th.join(5)
    check('FB-13d. the hourly research threads (arena, multi, replay, super) start when no money step runs; the engine\'s four are wrapped',
          not before_ and ran.get('t', 0) >= t1 + .7 and all(getattr(getattr(E, n_), '__qualname__', '').startswith('research_thread') for n_ in ('arena_job', 'multi_job', 'super_job', 'replay_job')),
          (before_, ran, t1))
    # the night window
    h_ = time.localtime().tm_hour; gate('night', night=((h_ + 2) % 24, (h_ + 3) % 24)); started.clear()
    r_ = J.run('learn28', job, 'learn28'); rec_ = dict(J.jobs.get('learn28') or {}); deferred_ = 'learn28' not in started; J.pending.discard('learn28')
    gate('night', night=(h_, (h_ + 1) % 24)); J.run('learn28', job, 'learn28'); inside_ = 'learn28' in started
    gate('night', night=((h_ + 2) % 24, (h_ + 3) % 24)); J.run('reconcile', job, 'reconcile'); rec_ok_ = 'reconcile' in started
    check('FB-13e. jobs.research_gate night: a research job outside jobs.night_hours waits for the window (recorded, started again then); inside it runs; a non-research job runs any time',
          r_ is None and deferred_ and rec_.get('deferred_night') == 1 and inside_ and rec_ok_, (r_, rec_.get('deferred_night'), started))
    # the CPU budget (duty) and the time budget. V0.11 stage 2: on a machine that exists only in this clock. The first version measured a real thread for
    # 2.5 s, and on a crowded computer the other programs decided the result (the thread got less than its budget, so there was nothing to sleep for)
    class Clock:
        """a machine that gives the thread `share` of a processor: work costs CPU time and, divided by the share, wall time; a sleep costs only wall time"""
        def __init__(self, share): self.c = 0.; self.w = 5000.; self.share = share; self.slept = 0.; self.t0 = time.time()
        def work(self, cpu): self.c += cpu; self.w += cpu / self.share
        def thread_time(self): return self.c
        def monotonic(self): return self.w
        def time(self): return self.t0 + self.w - 5000.
        def sleep(self, s): self.w += s; self.slept += s
        def __getattr__(self, k): return getattr(time, k)
    def budget(mode, share):
        """2.5 s of research work in units of 10 ms beside the heavy slot: (the share of the wall clock it used, the seconds it slept, the job's record)"""
        gate(mode, duty=.4, budget_s=.5); J2 = HLT.Heavy(tempfile.mkdtemp(prefix='f3k_'), full_size=True, mem_fn=lambda: dict(free_mb=8000., commit_free_mb=8000., proc_mb=100.)); HOMES.append(J2.home)
        k = Clock(share); used = {}
        def work():
            w0 = k.w
            for _ in range(250): HLT.checkpoint(); k.work(.01)
            used['u'] = 2.5 / (k.w - w0)
        real = HLT.time; HLT.time = k
        try: J2.run('learn28', work, exclusive=False)      # F3 fix round: the budget applies beside the heavy slot (test_v011_f3_fix.py FX-2)
        finally: HLT.time = real
        return round(used.get('u', 9), 3), round(k.slept, 2), dict(J2.jobs.get('learn28') or {})
    free_, busy_, off_ = budget('idle', 1.), budget('idle', .3), budget('off', 1.)
    check(f'FB-13f. the CPU budget: 2.5 s of research work (beside the heavy slot) under jobs.research_duty 0.4 use {free_[0]:.2f} of the wall clock on a free machine, sleeping {free_[1]:.1f} s at its '
          f'checkpoints (recorded); on a crowded machine that gives it {busy_[0]:.2f} there is nothing to sleep for; stage 0 (the gate off): {off_[0]:.2f}, no sleep. A run over '
          'jobs.research_budget_s is recorded as over budget (nothing is cut)',
          .35 <= free_[0] <= .45 and free_[1] > 3. and abs((free_[2].get('duty_s') or 0) - free_[1]) < .2 and free_[2].get('over_budget') == 1 and busy_[:2] == (.3, 0.) and not busy_[2].get('duty_s')
          and off_[:2] == (1., 0.) and not off_[2].get('duty_s') and not off_[2].get('over_budget'), [(x[0], x[1], {k: x[2].get(k) for k in ('over_budget', 'duty_s', 'last_over_s', 'error')}) for x in (free_, busy_, off_)])
    gate('off'); J3 = HLT.Heavy(tempfile.mkdtemp(prefix='f3l_'), full_size=True, mem_fn=lambda: dict(free_mb=8000., commit_free_mb=8000., proc_mb=100.)); HOMES.append(J3.home)
    HLT.money_begin(); started.clear(); th = J3.thread('measure28', job, 'measure28', exclusive=False); th.join(3); HLT.money_end()
    t_ = time.time(); w_ = HLT.checkpoint(); g_ = HLT.gate_view()
    check('FB-13g. jobs.research_gate off = stage 0: a non-exclusive research job starts during the money step, a checkpoint never waits; the overlap is counted for the record',
          'measure28' in started and w_ == 0. and time.time() - t_ < .05 and g_['mode'] == 'off', (started, w_, g_.get('passed')))
    gate('idle')


def fb13_safety():
    keep = {'reconcile', 'verify', 'snap', 'auto_backup', 'onchain_check', 'expect', 'brain', 'loop', 'swing', 'lab_step', 'lessons28', 'hist28', 'hist28_build', 'aisuper'}
    check('FB-13h. the research set holds none of the jobs that feed the plan for real money or the books (the daily brain, the loop, the swing model, the lab\'s per-bar step, the lessons, '
          'the on-chain check, the account check, the store\'s hourly minutes); it holds the lab, the factory\'s inputs, x28\'s research, the walk-forward builds and the hourly research threads',
          not (keep & set(HLT.RESEARCH)) and {'lab_job', 'opps', 'measure28', 'learn28', 'research28', 'allhz_build', 'arena', 'replay'} <= set(HLT.RESEARCH), sorted(keep & set(HLT.RESEARCH)))
    # nothing research makes changes a real-money order: the twin's target and order with research running beside, gated, equal those without
    M = b5_bars(450, seed=5, end=pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(minutes=5)); pr = E.prep(M, '2018-01-01'); I_ = E.light_I(M, pr); F_ = E.W4.forecast(I_['b5'], '1d')
    st_ = str((M.index[-1] - pd.Timedelta(days=200)).date()); r0 = E.decide_rt(M, pr, I_, F_, st_, 1000.)
    gate('idle'); stop = [False]
    def research():
        while not stop[0]: HLT.checkpoint(); burn(_K[0])
    th = threading.Thread(target=research, daemon=True); th.start(); time.sleep(.2)
    HLT.money_begin(); r1 = E.decide_rt(M, pr, I_, F_, st_, 1000.); HLT.money_end(); stop[0] = True; th.join(10)
    check('FB-13i. research running beside the money step changes nothing in it: the real-money twin\'s targets, order, cash and BTC are identical with and without it',
          r0['days'].target.dropna().equals(r1['days'].target.dropna()) and r0['order'] == r1['order'] and r0['cash'] == r1['cash'] and r0['btc'] == r1['btc'])
    cp_ = {f: src(f).count('_checkpoint()') for f in ('lablive.py', 'r13.py', 'measure.py', 'learn28.py', 'candlex.py', 'allhz.py', 'factory.py')}
    es = src('engine.py')
    check('FB-13j. the long research loops call the checkpoint between their units: the lab per rule, round 13 per part, measure/learn28/candle research per frame, all-horizons per horizon, '
          'the factory per idea, the missed-opportunity audit between its parts; the money step begins and ends the gate',
          all(v >= 2 for v in cp_.values()) and "if r['fam'] == 'ext': continue\n                _checkpoint()" in src('lablive.py') and es.count('HLT.checkpoint()') >= 4
          and 'cycle_start(bar); money_done=False; HLT.money_begin()' in es and 'c_=HLT.money_end(applied_fn=' in es, cp_)      # F3 fix round: it holds research until the plans are applied


sect('FB-13 cause', fb13_cause)
sect('FB-13 jobs', fb13_jobs)
sect('FB-13 safety', fb13_safety)


# ================================================================ FB-14: memory
import importlib.util
_sp = importlib.util.spec_from_file_location('frozen2f3', os.path.join(home, 'frozen', 'reverse_bot_v2.py')); FM = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(FM)


def mk_files(d, n, seed=1, dup=True, gaps=True, t_end=None):
    r = np.random.default_rng(seed); t0 = (1_600_000_000 if t_end is None else int(t_end) - 60 * n); t0 -= t0 % 60; ts = t0 + 60 * np.arange(n, dtype=np.int64)
    if gaps: k = r.random(n) > .003; k[0] = True; ts = ts[k]
    c = 30000. * np.exp(np.cumsum(r.normal(0, .0005, len(ts)))); o = np.r_[c[0], c[:-1]]
    df = pd.DataFrame(dict(timestamp=ts, open=o, high=np.maximum(o, c) * 1.0002, low=np.minimum(o, c) * .9998, close=c, volume=np.round(r.random(len(ts)) * 3, 4)))
    cut = len(df) - max(50, len(df) // 20); h = df.iloc[:cut]
    if dup: h = pd.concat([h.iloc[:200], h.iloc[100:110].assign(close=lambda x: x.close * 1.01), h.iloc[200:]])     # a minute twice in the old file: the later row wins
    os.makedirs(d, exist_ok=True); h.to_csv(f'{d}/h.csv.gz', index=False)
    u = df.iloc[cut - 30:].copy(); u.loc[u.index[:5], 'close'] *= 1.001; u.to_csv(f'{d}/latest.csv', index=False)      # overlap with changed values: the newer file wins
    return f'{d}/h.csv.gz', f'{d}/latest.csv', int(ts[-1])


def same_buf(a, b):
    return (a.ok and b.ok and a.t0 == b.t0 and a.nb == b.nb and a.unit == b.unit and a.st == b.st and np.array_equal(a.gaps, b.gaps)
            and np.array_equal(a.arr[:a.nb].view('u8'), b.arr[:b.nb].view('u8')) and a.frame.index[:a.nb].equals(b.frame.index[:b.nb]) and same(a.base, b.base))


def fb14_stream():
    d = tempfile.mkdtemp(prefix='f3m_'); HOMES.append(d); h, u, last = mk_files(d, 60000)
    old = MGB.Buf(FM.load(types.SimpleNamespace(hist=h, latest=u, cut=None))); new = MGB.stream([h, u], now_s=last + 3600, chunk=7000)
    rows = [(last + 60 * i, 1., 2., .5, 1.5, 3.) for i in range(1, 30)]; U = pd.Timestamp(last + 60 * 31, unit='s', tz='UTC')
    mo = old.merged(rows, U) if old.ok else None; mn = new.merged(rows, U) if new.ok else None
    check('FB-14a. the streamed buffer is the frozen loader + Buf to the last bit (chunks of 7,000 rows; a minute twice in the old file, the newer file overlapping with other values, '
          'missing minutes filled the same way), and a bar merged on it is the same frame', same_buf(old, new) and mo is not None and mn is not None and same(mo[0], mn[0]) and mo[1] == mn[1],
          (old.ok, new.ok, new.why, old.nb, getattr(new, 'nb', None), len(old.gaps)))
    bad = {}
    for nm, f in (('nan', lambda x: x.assign(close=np.where(np.arange(len(x)) == 50, np.nan, x.close))), ('grid', lambda x: x.assign(timestamp=np.where(np.arange(len(x)) == 70, x.timestamp + 7, x.timestamp))),
                  ('cols', lambda x: x.drop(columns=['volume']))):
        dd = tempfile.mkdtemp(prefix='f3b_'); HOMES.append(dd); x = pd.read_csv(h); f(x).to_csv(f'{dd}/h.csv', index=False); pd.read_csv(u).to_csv(f'{dd}/u.csv', index=False)
        try: ob = MGB.Buf(FM.load(types.SimpleNamespace(hist=f'{dd}/h.csv', latest=f'{dd}/u.csv', cut=None))).ok
        except Exception: ob = 'raised'
        bad[nm] = (MGB.stream([f'{dd}/h.csv', f'{dd}/u.csv'], now_s=last + 3600).ok, ob)
    check('FB-14b. a file the stream cannot read exactly (an empty price, a time off the minute grid, a missing column) gives ok False, and the engine takes the old way '
          '(where the old way has no buffer either, or raises as before)', all(v[0] is False for v in bad.values()), bad)


MEMSCRIPT = r'''
import sys, os, time, importlib.util, types, threading
sys.path.insert(0, sys.argv[1])
import numpy as np, pandas as pd, mergebuf as MGB
sp = importlib.util.spec_from_file_location('f2', sys.argv[2]); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
def rss(k): return int([l for l in open('/proc/self/status') if l.startswith(k)][0].split()[1]) / 1024.
# the peak from here on: the kernel's high-water mark reset (clear_refs 5) after the imports; else sampled every 2 ms
try: open('/proc/self/clear_refs', 'w').write('5'); hw = True
except Exception: hw = False
r0 = rss('VmRSS'); mx = [r0]; stop = [False]
def smp():
    while not stop[0]: mx[0] = max(mx[0], rss('VmRSS')); time.sleep(.002)
if not hw: th = threading.Thread(target=smp, daemon=True); th.start()
if sys.argv[3] == 'old':
    m0 = M.load(types.SimpleNamespace(hist=sys.argv[4], latest=sys.argv[5], cut=None)); b = MGB.Buf(m0); base = b.base; del m0
else: b = MGB.stream([sys.argv[4], sys.argv[5]], now_s=float(sys.argv[6]))
stop[0] = True; pk = rss('VmHWM') if hw else mx[0]
print(b.ok, round(pk - r0), round(b.arr.nbytes / 2**20))
'''


def fb14_memory():
    try: import resource
    except ImportError: check('FB-14c. (peak memory: measured on Linux only)', True); return
    d = tempfile.mkdtemp(prefix='f3p_'); HOMES.append(d); h, u, last = mk_files(d, 1_200_000, dup=False); sp = os.path.join(d, 'mem.py'); open(sp, 'w').write(MEMSCRIPT)
    out = {}
    for mode in ('old', 'new'):
        r = subprocess.run([sys.executable, sp, os.path.join(home, 'app'), os.path.join(home, 'frozen', 'reverse_bot_v2.py'), mode, h, u, str(last + 3600)], capture_output=True, text=True, timeout=600)
        p_ = (r.stdout.strip().splitlines() or ['x 0 0'])[-1].split(); out[mode] = (p_[0] == 'True', int(p_[1]), int(p_[2]))
    print('FB-14 peak memory of the start (1.2 million minutes): old', out['old'][1], 'MB, new', out['new'][1], 'MB (the buffer', out['new'][2], 'MB)', flush=True)
    check(f'FB-14c. the peak memory of loading the history, measured in a child process (1.2 million minutes): the frozen loader + Buf {out["old"][1]} MB above the start, '
          f'the stream {out["new"][1]} MB (the buffer itself {out["new"][2]} MB): less than 60%',
          out['old'][0] and out['new'][0] and out['new'][1] < .6 * out['old'][1], out)


def fb14_engine():
    # the engine's start: data/historical + data/updates of the bot folder, streamed into the buffer; the same base as the old way
    d = f'{home}/data'; h, u, last = mk_files(d + '/tmpf3', 30000, t_end=time.time() - 7200); os.makedirs(f'{d}/historical', exist_ok=True); os.makedirs(f'{d}/updates', exist_ok=True)
    os.replace(h, f'{d}/historical/btc_1m.csv.gz'); os.replace(u, f'{d}/updates/btc_latest.csv')
    b0 = E.MBUF.get('buf'); old_base = E.merge_base(E.load_base()); ob = E.MBUF['buf']; E.MBUF['buf'] = None
    nb = E.stream_base(); bn = E.MBUF.get('buf')
    sw('stream_load', False); es_ = src('engine.py'); sw('stream_load', None)
    check('FB-14d. the engine\'s start streams data/historical and data/updates into the one buffer: the same base as merge_base(load_base()), and merged() serves the bar from it; '
          'switch off (engine_safety.stream_load): the old line runs', nb is not None and bn is not None and nb is bn.base and same_buf(ob, bn) and E.SLD.get('ok') is True
          and "m0=stream_base() if ES('stream_load',True) else None" in es_ and "if m0 is None: m0=load_base(); log('loaded',len(m0)); m0=merge_base(m0)" in es_, (E.SLD, getattr(bn, 'why', None)))
    E.MBUF['buf'] = b0


def fb14_ram():
    gate('idle', ram_mb=700., ram_max_h=6.); free = [300.]
    J = HLT.Heavy(tempfile.mkdtemp(prefix='f3r_'), full_size=True, mem_fn=lambda: dict(free_mb=free[0], commit_free_mb=9000., proc_mb=100.)); HOMES.append(J.home)
    ran = []
    r1 = J.run('learn28', lambda: ran.append('learn28') or 1); rec = dict(J.jobs.get('learn28') or {}); J.pending.discard('learn28')
    r2 = J.run('reconcile', lambda: ran.append('reconcile') or 1, need_mb=10)
    J.jobs['learn28']['ram_since'] = time.time() - 7 * 3600; r3 = J.run('learn28', lambda: ran.append('learn28b') or 1, need_mb=10)
    free[0] = 2000.; J.jobs['measure28'] = dict(ram_since=time.time() - 100); r4 = J.run('measure28', lambda: ran.append('measure28') or 1, need_mb=10)
    gate('idle', ram_mb=0.); free[0] = 300.; r5 = J.run('learn28', lambda: ran.append('learn28c') or 1, need_mb=10)
    check('FB-14e. the RAM guard: with 300 MB free (under jobs.ram_guard_mb 700) a research job waits (recorded, started again later) instead of running from the page file; '
          'a job that feeds the books still runs; after jobs.ram_guard_max_h it runs anyway; with memory back it runs and its wait ends; ram_guard_mb 0 = stage 0 (it runs)',
          r1 is None and rec.get('deferred_ram') == 1 and rec.get('ram_since') and ran == ['reconcile', 'learn28b', 'measure28', 'learn28c'] and not (J.jobs['measure28'] or {}).get('ram_since'),
          (r1, rec.get('deferred_ram'), ran))
    gate('idle')


sect('FB-14 stream', fb14_stream)
sect('FB-14 memory', fb14_memory)
sect('FB-14 engine', fb14_engine)
sect('FB-14 ram', fb14_ram)


# ================================================================ the switches
def switches():
    cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}
    SW_ = ('view_cache', 'forecast_cache', 'short_twins_job', 'slo_v2', 'stream_load')
    j_ = cx_.get('jobs') or {}
    check('F3. the new switches: engine_safety ' + ', '.join(SW_) + ' (on, on the safety page ENGINE_V006, explained in _doc_V0.11) and http_backlog 64; jobs research_gate idle, '
          'research_duty, research_budget_s, night_hours, ram_guard_mb (explained in the section and in _doc_V0.11)',
          all(cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv_ for k_ in SW_) and cx_['engine_safety'].get('http_backlog') == 64
          and 'engine_safety.http_backlog' in dv_ and j_.get('research_gate') == 'idle' and j_.get('research_duty') == .5 and j_.get('ram_guard_mb') == 700 and j_.get('_doc')
          and all(('jobs.' + k_) in dv_ for k_ in ('research_gate', 'research_duty', 'research_budget_s', 'ram_guard_mb')),
          [k_ for k_ in SW_ if not (cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv_)])


sect('switches', switches)
gate('off')
done()
