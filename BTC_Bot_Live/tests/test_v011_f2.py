"""V0.11 stage 1, batch F2 (truthful status and panels): the field bugs FB-5..FB-10 of the owner's V0.10 run (field report A5-A7, B, C).
FB-5: the lessons' statistics. L23's text said the closed lots lose on average while the page showed a mean of +3.41% and t 24.36; L18
showed t=-62.35 on n=3. Here: the evidence counts independent cases (the lots one sale closed are one case; every day's cumulative mean of one
measured window is one case; the blocks of one gate in one hour are one case), t needs 5 cases, the spread has a floor, t is never stronger
than the naive t (so no lesson passes that did not pass before), and the text of a size lesson is written from the same numbers.
FB-6: /control showed the swing sleeve "on" in real money while /missed said paper only. The money path (livebot._swing) is the truth: it sends
a real order only with safety.swing_real AND the approval. Every page reads livebot.swing_state, and it is checked against the money path.
FB-7: the system block said the learning layer had not run while the self-check said it ran: both read engine.learning_record now.
FB-8: the "keys only in secrets/" check flagged the collector's row-key registry (data/collect/_seen/*.keys.json); it judges by content now,
and a real key file placed in the same folder is still flagged.
FB-9: empty panels (market state, HAR, swing model, strategy portfolio; /learning and /perf tables with headers only): the daily brain
publishes the market part at once and keeps it on disk; a failure is kept with its cause; every empty panel says why and when it fills.
FB-10: /ready's "live price" was the decision frame's age (488 s), the collector ran every source in one thread (the minute sources waited
behind long downloads and the point-in-time scan ran after every job), and the uptime counted beats, not minutes, with no cause for a gap.
Each check fails on the stage-0 code and passes on the change; each switch off gives stage 0 back (checked too). Throwaway bot folders,
synthetic data, mock amounts: no internet, no keys, no real orders.
Fix round (the verifier's findings; the checks marked "fix round" fail on the first F2 round and pass now): /perf showed none of its reasons
(rows() always added "אין עדיין"; the pages are run in node with a small DOM here); /learning wrote one generic line with the engine's part
names in every table; a restored market state hid today's failure, and a restart during the portfolio's wait read "computed now"; the live
page offered the phrase while safety.swing_real was off; the key-file check failed open on unknown field names and short values; /ready
passed with a decision frame hours old; the uptime read a normal restart as a sleep (the start was recorded after the history load, after
the first beat) and left the minutes of short gaps and of a window opening inside an outage without a cause."""
import os, sys, json, time, tempfile, random, math, re, threading, traceback, shutil, subprocess
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done, HOMES
import numpy as np, pandas as pd

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: None
import lessons as LS, livebot as LB, ready as RDY, ops as OPS, collector as CL, selfcheck as SC
import hx993 as HX
ES_CFG = E.conf.setdefault('engine_safety', {}); _OLD = {}
DAY = 86400.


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


# ================================================================ FB-5: the lessons' statistics
def loop(**cfg):
    T = [1_800_000_000.]; L = LS.Loop(tempfile.mkdtemp(), cfg=cfg, clock=lambda: T[0]); HOMES.append(L.home); return L, T


def lots(n_sales, per_sale, net, noise=.001, seed=1, track='SWING'):
    """closed lots of one track: per_sale lots closed by each sale (the same exit minute t1), each with its own entry"""
    r = random.Random(seed); out = []
    for s in range(n_sales):
        t1 = f'2026-11-{1 + s:02d} 18:00'
        for k in range(per_sale): out.append(dict(track=track, t0=f'2026-10-{1 + (s + k) % 28:02d} {10 + k % 10:02d}:00', t1=t1, net_pct=round(net + r.uniform(-noise, noise), 4)))
    return dict(trades=dict(real_main=dict(label='אמיתי', by_cause=[dict(title='העלות אכלה את הרווח')], last=out)))


def agrees(x):
    """the words of an errors lesson and its numbers say the same thing: lose <=> mean benefit > 0, gain <=> mean benefit < 0"""
    m = (x.get('evidence') or {}).get('mean'); t_ = x['text']
    if m is None: return False
    return ('מפסידות' in t_ and m > 0 and 'מרוויחות' not in t_) or ('מרוויחות' in t_ and m < 0 and 'מפסידות' not in t_)


def fb5():
    # a. lots that GAIN on average: stage 0 wrote "lose on average" whatever the lots did
    L, T = loop(); L.feed_errors(lots(12, 1, +3.41)); v = L.cycle(); x = next(y for y in v['lessons'] if y['key'] == 'errors:real_main:swing')
    check('FB-5a. closed lots that gain on average: the lesson says they GAIN (stage 0: "lose on average"), and its mean benefit is negative', agrees(x) and 'מרוויחות בממוצע 3.41%' in x['text'] and x['evidence']['mean'] < 0, (x['text'], x['evidence']))
    L, T = loop(); L.feed_errors(lots(12, 1, -3.41)); x = next(y for y in L.cycle()['lessons'] if y['key'] == 'errors:real_main:swing')
    check('FB-5a2. ... and lots that lose: "lose on average 3.41%", a positive mean benefit, the cause kept', agrees(x) and 'מפסידות בממוצע 3.41%' in x['text'] and 'העלות אכלה' in x['text'], (x['text'], x['evidence']))
    # b. L23: many lots closed by a few sales, nearly equal results: stage 0 counted each lot (t 24)
    L, T = loop(); L.feed_errors(lots(8, 5, -3.41, noise=.002)); x = next(y for y in L.cycle()['lessons'] if y['key'] == 'errors:real_main:swing'); ev = x['evidence']
    Lo, To = loop(t_cases=False); Lo.feed_errors(lots(8, 5, -3.41, noise=.002)); xo = next(y for y in Lo.cycle()['lessons'] if y['key'] == 'errors:real_main:swing')['evidence']
    check('FB-5b. L23: 40 lots closed by 8 sales are 8 independent cases (n=8 of 40), and t is at most 2*sqrt(8) (the floor) where stage 0 gave a t far above 20',
          ev['n'] == 8 and ev['n_samples'] == 40 and ev['t'] is not None and 0 < ev['t'] <= 2 * math.sqrt(8) + .01 and xo['n'] == 40 and xo['t'] > 20 and agrees(x), (ev, xo))
    # c. L18: a measured percent re-measured each day over the same window (the cumulative mean), 3 days
    L, T = loop(); Lo, To = loop(t_cases=False)
    for d, mn in enumerate((.31, .311, .3105)):
        g = dict(since='2026-12-01', rows=[dict(tf='1d', usd=100., p=2.1, n=14 + d, mean_net=mn, promised=.4, holds=False)])
        L.feed_measure(g); Lo.feed_measure(g); T[0] += DAY; To[0] += DAY
    e18 = next(y for y in L.cycle()['lessons'] if y['src'] == 'measure')['evidence']; o18 = next(y for y in Lo.cycle()['lessons'] if y['src'] == 'measure')['evidence']
    check('FB-5c. L18: three daily re-measurements of one window are one case: no t (stage 0: n=3 and a t below -50)', e18['n'] == 1 and e18['t'] is None and o18['n'] == 3 and o18['t'] is not None and o18['t'] < -50, (e18, o18))
    # d. a small n of truly independent cases: no t under 5
    L, T = loop(); Lo, To = loop(t_cases=False)
    for Q in (L, Lo): Q.observe('twin', 'twin:target:swing', 'target', 'swing', 'swing', 'יעד נמדד', samples=[('a', T[0] - 9e4, .0101), ('b', T[0] - 5e4, .0102), ('c', T[0] - 1e4, .0100)])
    e3 = L.cycle()['lessons'][0]['evidence']; o3 = Lo.cycle()['lessons'][0]['evidence']
    check('FB-5d. three independent cases: no t (fewer than lessons.t_min_n = 5); stage 0 gave t above 50', e3['n'] == 3 and e3['t'] is None and o3['t'] is not None and o3['t'] > 50, (e3, o3))
    # e. the standard error floor
    L, T = loop(); Lo, To = loop(t_cases=False); smp = [(f'e{i}', T[0] - i * 7200., .02 + .0001 * (i % 2)) for i in range(12)]
    for Q in (L, Lo): Q.observe('twin', 'twin:target:swing', 'target', 'swing', 'swing', 'יעד נמדד', samples=smp)
    e12 = L.cycle()['lessons'][0]['evidence']; o12 = Lo.cycle()['lessons'][0]['evidence']
    check('FB-5e. twelve nearly equal outcomes: t is held at 2*sqrt(12) by the floor (stage 0: hundreds)', e12['n'] == 12 and abs(e12['t'] - 2 * math.sqrt(12)) < .01 and o12['t'] > 100, (e12, o12))
    # f. a property over random lessons: never stronger than stage 0's t, the same sign as the mean, never a pass stage 0 would not give
    rng = random.Random(7); bad = []
    for k in range(300):
        srcs = ('errors', 'measure', 'gap', 'twin'); s_ = srcs[k % 4]; n_ = rng.randint(1, 80); base = rng.uniform(-.02, .02); sp = rng.choice((0., .0005, .005, .03))
        if s_ == 'errors': smp = [(f"real:SW:2026-10-{1 + i % 28:02d} 10:{i % 60:02d}:2026-11-{1 + (i // rng.randint(1, 6)) % 28:02d} 18:00", 1.8e9 - (n_ - i) * 3600., base + rng.gauss(0, sp)) for i in range(n_)]
        elif s_ == 'measure': smp = [(f"1d:100:2026-11-{1 + (i // 7) % 28:02d}:{i}", 1.8e9 - (n_ - i) * DAY, base + rng.gauss(0, sp)) for i in range(n_)]
        else: smp = [(f"x{i}", 1.8e9 - (n_ - i) * rng.choice((60., 600., 3600., 7200.)), base + rng.gauss(0, sp)) for i in range(n_)]
        key = {'errors': 'errors:real:swing', 'measure': 'measure:1d:100', 'gap': 'gap:rule_a2_cap', 'twin': 'twin:target:swing'}[s_]
        eff = {'errors': ('size_mult', .5), 'measure': ('min_edge', 0.), 'gap': ('gate_relax', 'rule_a2_cap'), 'twin': ('target', 'swing')}[s_]
        L, T = loop(); Lo, To = loop(t_cases=False)
        for Q in (L, Lo): Q.observe(s_, key, eff[0], eff[1], 'swing' if s_ in ('errors', 'twin') else '*', 'x', samples=smp)
        a = L.cycle()['lessons'][0]; b = Lo.cycle()['lessons'][0]; ea, eb = a['evidence'], b['evidence']
        if ea['t'] is not None and (eb['t'] is None or abs(ea['t']) > abs(eb['t']) + 1e-9 or (ea['mean'] is not None and ea['t'] * ea['mean'] < 0)): bad.append(('t', s_, ea, eb))
        if a.get('passed') and not b.get('passed'): bad.append(('pass', s_, ea, eb))
        if a['status'] != 'proposed' and b['status'] == 'proposed': bad.append(('status', s_, a['status'], b['status']))
    check('FB-5f. 300 random lessons of every source: the honest t is never stronger than stage 0\'s, carries the sign of the mean, and no lesson passes or moves on that stage 0 kept back', not bad, bad[:3])
    # g. switch off: stage 0 exactly (the evidence and the words)
    Lo, To = loop(t_cases=False); Lo.feed_errors(lots(12, 1, +3.41)); xo = next(y for y in Lo.cycle()['lessons'] if y['key'] == 'errors:real_main:swing')
    sm_ = [b for t, b in Lo.st['lessons'][xo['id']]['samples'].values()]; s0 = LS.stats(sm_)
    check('FB-5g. switch lessons.t_cases off: stage 0 (each lot an event: n, mean and t of stats(); the text "lose on average" whatever the lots did; no say record)',
          xo['evidence']['n'] == 12 and xo['evidence']['t'] == round(s0['t'], 2) and 'מפסידות בממוצע' in xo['text'] and 'say' not in Lo.st['lessons'][xo['id']] and 'n_samples' not in xo['evidence'], xo)
    # h. the page and the digest read the same numbers
    L, T = loop(); L.feed_errors(lots(8, 5, -3.41, noise=.002)); v = L.cycle(); dg = LS.digest(v); x = v['lessons'][0]
    H = src('lessons.html')
    check('FB-5h. the digest shows the lesson\'s own n and t; the page calls the column "תועלת ממוצעת" and explains the cases and the floor',
          any(f"n={x['evidence']['n']}, t={x['evidence']['t']}" in l_ for l_ in dg) and 'תועלת ממוצעת' in H and "$('evnote')" in H and v['cfg']['t_cases'] is True, (dg[:2], x['evidence']))


sect('FB-5', fb5)


# ================================================================ FB-6: is the swing sleeve in real money?
SWC = dict(sleeves=dict(core=False, bid=False, swing=True, lab=False))


def fb6():
    # a. the money path is the truth: a real swing entry order is sent exactly when swing_state says real
    rows = []
    for swr, appr, sleeve in ((False, True, True), (True, True, True), (True, False, True), (False, False, True), (True, True, False)):
        cfg = dict(sleeves=dict(core=False, bid=False, swing=sleeve, lab=False)); e = HX.Env(cfg=cfg, safety=dict(swing_real=swr))
        if appr: e.bot.set_swing(True, LB.SWING_CONFIRM)
        st_ = e.bot.swing_state(); e.plan['swing'] = dict(p=.8, at=HX.iso(e.T[0]), theta=.65); e.step(2)
        sent = [c for c in e.bot.venue.ords if c.startswith('blsw')]; pub = (e.bot.status.get('safety') or {}).get('swing_state') or {}
        rows.append((swr, appr, sleeve, st_['real'], bool(sent), pub.get('real')))
    check('FB-6a. the money path: a real swing order is sent exactly when swing_state() says real money (safety.swing_real AND the approval AND the sleeve), and the status publishes that record',
          all(r[3] == r[4] == r[5] for r in rows) and [r[3] for r in rows] == [False, True, False, False, False], rows)
    # b. the pages: /control, the missed report and the status read the same record (the field case: approved, swing_real off, live)
    b_ = E.LVB; keep = (dict(b_.st), dict(b_.cfg.get('safety') or {}))
    try:
        b_.st['mode'] = 'live'; b_.st['swing_ok'] = dict(on=True, t='2026-12-10 10:00'); b_.cfg.setdefault('safety', {})['swing_real'] = False
        cv = E.control_view()['state']['swing']; sg = E.swing_gates(); ss = b_.swing_state()
        check('FB-6b. the field case (approved, safety.swing_real off, live): /control says it is NOT real money (paper only, why), the missed report\'s gates and the money-path record agree (stage 0: "on")',
              cv.get('on') is True and cv.get('real') is False and cv.get('paper') is True and 'safety.swing_real' in (cv.get('why') or '') and 'נייר' in cv.get('why', '') and sg.get('real') is False and sg.get('swing_ok') is True
              and sg.get('he') == cv.get('why') == ss['he'] and ss['real'] is False, (cv, sg))
        b_.cfg['safety']['swing_real'] = True; cv2 = E.control_view()['state']['swing']; sg2 = E.swing_gates()
        b_.st['swing_ok'] = dict(on=False); cv3 = E.control_view()['state']['swing']; sg3 = E.swing_gates()
        check('FB-6c. swing_real on and approved: real money on every page; swing_real on and not approved: waiting for the approval on every page',
              cv2['real'] is True and sg2['real'] is True and 'בכסף אמיתי' in cv2['why'] and cv3['real'] is False and sg3['real'] is False and 'ממתינה לאישור' in cv3['why'] and cv3['on'] is False, (cv2, cv3))
        H = src('control.html'); Lh = src('live.html')
        check('FB-6d. the control page shows the record\'s words for the swing row, and the live page reads swing_state for its line', "if(k=='swing'&&s.why!=null)" in H and 'sf.swing_state.he' in Lh)
        b_.cfg['safety']['swing_real'] = False; b_.st['swing_ok'] = dict(on=True, t='2026-12-10 10:00')
        sw('swing_truth', False); cv0 = E.control_view()['state']['swing']; sg0 = E.swing_gates(); sw('swing_truth', None)
        e0 = HX.Env(cfg=SWC, safety=dict(swing_real=False, swing_truth=False)); e0.bot.set_swing(True, LB.SWING_CONFIRM); e0.plan['swing'] = dict(p=.8, at=HX.iso(e0.T[0]), theta=.65); e0.step(2)
        pub0 = (e0.bot.status.get('safety') or {})
        check('FB-6e. switches engine_safety.swing_truth and live.safety.swing_truth off: stage 0 (the control row is the approval alone; no record in the gates or the status)',
              cv0 == dict(on=True) and 'real' not in sg0 and 'he' not in sg0 and 'swing_state' not in pub0, (cv0, sg0, list(pub0)[:6]))
    finally:
        b_.st.clear(); b_.st.update(keep[0]); b_.cfg['safety'] = keep[1]


sect('FB-6', fb6)


# ================================================================ FB-7: one record of the learning layer
def fb7():
    lf = f'{home}/learn/latest.json'
    E.set_(learning_status=None, market=dict(regime='טווח'))
    json.dump(dict(asof_close='2026-12-15', market=dict(regime='טווח')), open(lf, 'w', encoding='utf-8'))
    y = E.sysinfo(); sc = E.selfcheck_now(); c = next(x for x in sc['checks'] if x['name'] == 'שכבה לומדת')
    check('FB-7a. after a restart (latest.json from an earlier run, nothing in this process): the system block and the self-check say the same thing, that it ran (stage 0: "has not run" beside "ran")',
          y['learning'] == c['detail'] and 'רצה בהצלחה' in y['learning'] and '2026-12-15' in y['learning'] and c['ok'] is True, (y['learning'], c))
    E.set_(learning_status='נכשלה ב-2026-12-16 01:00: חסר זיכרון במחשב · MemoryError')
    y = E.sysinfo(); c = next(x for x in E.selfcheck_now()['checks'] if x['name'] == 'שכבה לומדת')
    check('FB-7b. a failure in this process: both say it failed (the self-check marks it failed)', y['learning'] == c['detail'] and y['learning'].startswith('נכשלה') and c['ok'] is False, (y['learning'], c))
    E.set_(learning_status=None); old = time.time() - 4 * DAY; os.utime(lf, (old, old))
    y = E.sysinfo(); c = next(x for x in E.selfcheck_now()['checks'] if x['name'] == 'שכבה לומדת')
    check('FB-7c. the last run is 4 days old: both say so, and the self-check fails it (stage 0: "ran", because a market state was loaded)', y['learning'] == c['detail'] and 'לפני 4 ימים' in y['learning'] and c['ok'] is False, (y['learning'], c))
    os.remove(lf); E.set_(market=None); y = E.sysinfo(); c = next(x for x in E.selfcheck_now()['checks'] if x['name'] == 'שכבה לומדת')
    check('FB-7d. it never ran: both say "has not run yet" and when it will', y['learning'] == c['detail'] and 'עדיין לא רצה' in y['learning'], (y['learning'], c))
    json.dump(dict(asof_close='2026-12-15'), open(lf, 'w', encoding='utf-8')); E.set_(market=dict(regime='x'))
    sw('learning_one_record', False); y0 = E.sysinfo(); c0 = next(x for x in E.selfcheck_now()['checks'] if x['name'] == 'שכבה לומדת'); sw('learning_one_record', None)
    check('FB-7e. switch engine_safety.learning_one_record off: stage 0 (the system block has nothing, the self-check says "ran" from the market state)', y0['learning'] is None and c0['detail'] == 'רצה' and c0['ok'] is True, (y0['learning'], c0))


sect('FB-7', fb7)


# ================================================================ FB-8: the key-file check
def fb8():
    d = f'{home}/data/collect'; os.makedirs(d, exist_ok=True)
    with open(f'{d}/oi_1min.csv', 'w', encoding='utf-8') as f:
        f.write('t,ex,oi\n')
        for i in range(400): f.write(f'{1700000000 + 60 * i},binance,{80000 + i}\n')
    CL.seen_scan(d); reg = [x for x in os.listdir(f'{d}/_seen') if x.endswith('.keys.json')]
    def leaks(ctx): return next(x for x in RDY.check(home, ctx)['checks'] if x['name'] == 'מפתחות רק ב-secrets')
    a = leaks(dict(keys_by_content=True)); a0 = leaks({})
    check('FB-8a. the collector\'s row-key registry (written by seen_scan itself) is not a key file outside secrets/ (stage 0: flagged)', reg == ['oi_1min.csv.keys.json'] and a['ok'] is True and a0['ok'] is False and 'oi_1min.csv.keys.json' in (a0['todo'] or ''), (reg, a, a0))
    json.dump(dict(key='mock-key-0000aaaa', secret='mock-secret-0000bbbb'), open(f'{d}/_seen/cex_keys.json', 'w'))
    b = leaks(dict(keys_by_content=True))
    check('FB-8b. a real key file placed in the same folder is still flagged, and only it', b['ok'] is False and 'cex_keys.json' in b['todo'] and 'oi_1min' not in b['todo'], b)
    os.remove(f'{d}/_seen/cex_keys.json')
    json.dump({'main': {'apiKey': 'mock-key-1111cccc'}}, open(f'{d}/_seen/x.csv.keys.json', 'w')); c1 = leaks(dict(keys_by_content=True)); os.remove(f'{d}/_seen/x.csv.keys.json')
    big = {str(1700000000 + i): '%016x' % i for i in range(40000)}; big['zz'] = {'secret': 'mock-secret-2222dddd'}; json.dump(big, open(f'{d}/_seen/y.csv.keys.json', 'w'))
    c2 = leaks(dict(keys_by_content=True)); os.remove(f'{d}/_seen/y.csv.keys.json')
    open(f'{d}/_seen/z.keys.json', 'w').write('not json at all'); c3 = leaks(dict(keys_by_content=True)); os.remove(f'{d}/_seen/z.keys.json')
    check('FB-8c. a key file named like the registry, a nested credential, one deep inside a large file, and an unreadable non-JSON *key*.json are all still flagged (fail closed)',
          not c1['ok'] and not c2['ok'] and not c3['ok'], (c1['todo'], c2['todo'], c3['todo']))
    E.R99['t'].pop('ready', None); r = next(x for x in E.ready_view()['checks'] if x['name'] == 'מפתחות רק ב-secrets')
    sw('keyscan_content', False); E.R99['t'].pop('ready', None); r0 = next(x for x in E.ready_view()['checks'] if x['name'] == 'מפתחות רק ב-secrets'); sw('keyscan_content', None); E.R99['t'].pop('ready', None)
    check('FB-8d. /ready itself: no alarm for the registry; switch engine_safety.keyscan_content off: stage 0 (the alarm)', r['ok'] is True and r0['ok'] is False, (r, r0))


sect('FB-8', fb8)


# ================================================================ FB-10: live price, the collector's lanes, the uptime
def fb10_ready():
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(seconds=480), periods=50, freq='1min')
    keep_m = E.CUR.get('m'); E.CUR['m'] = pd.DataFrame(dict(close=np.full(50, 30000.)), index=ix); E.S['last_trade_rx'] = time.time() - 4; E.S['ws'] = 'מחובר'
    c = CL.Collector(home, {}); now = time.time()
    c.status = {'binance_now': dict(ok=True, last_ok=now - 900, rows=5, err=None), 'okx': dict(ok=True, last_ok=now - 30, rows=5, err=None), 'onchain_now': dict(ok=False, last_ok=now - 4000, err='URLError: timed out')}
    c.lanes = dict(fast=threading.current_thread(), slow=threading.current_thread()); c.running = dict(fast=('okx', now - 240)); keep_c = E.C[0]; E.C[0] = c
    try:
        E.R99['t'].pop('ready', None); R = {x['name']: x for x in E.ready_view()['checks']}
        sw('ready_live_truth', False); E.R99['t'].pop('ready', None); R0 = {x['name']: x for x in E.ready_view()['checks']}; sw('ready_live_truth', None); E.R99['t'].pop('ready', None)
    finally: E.C[0] = keep_c; E.CUR['m'] = keep_m
    lp = R['מחיר חי']; st = R.get('מקורות נתונים מאחרים') or {}
    check('FB-10a. "live price" is the live feed (a trade 4 s ago: fine), and the decision frame\'s age (about 540 s) is shown beside it; stage 0 called the frame the live price and failed it',
          lp['ok'] is True and 'לפני 4 שניות' in lp['detail'] and 'מסגרת ההחלטה' in lp['detail'] and R0['מחיר חי']['ok'] is False and 'מקורות נתונים מאחרים' not in R0, (lp, R0['מחיר חי']))
    check('FB-10b. the late sources are on /ready with their cause: waiting behind okx (4 minutes), the network error kept (not swallowed)',
          st.get('ok') is False and 'binance_now' in st['detail'] and 'ממתין מאחורי okx' in st['detail'] and 'onchain_now' in st['detail'] and 'timed out' in st['detail'] and 'okx: ' not in st['detail'], st)


def fb10_lanes():
    keep_seen = CL.seen_scan
    def run(lanes):
        calls = dict(fast=0, slow=0, seen=0)          # each run its own counters (the collector of the run before goes on in its daemon threads)
        def fast(): calls['fast'] += 1; return 1
        def slow(): calls['slow'] += 1; time.sleep(4.); return 1
        def seen(d, now=None): calls['seen'] += 1; return {}
        CL.seen_scan = seen; CL.SAFE['lanes'] = lanes; CL.SAFE['seen_s'] = 600
        h = tempfile.mkdtemp(prefix='f2c_'); HOMES.append(h); os.makedirs(f'{h}/data/collect', exist_ok=True); c = CL.Collector(h, {})
        c.jobs = [('vision_klines', slow, 43200), ('binance_now', fast, 1)]; c.next = {n: 0 for n, _, _ in c.jobs}; c.period = {n: p for n, _, p in c.jobs}
        c.start(); time.sleep(2.5); snap = c.snapshot(); time.sleep(1.); mid = dict(calls); time.sleep(3.5); return mid, dict(calls), snap
    try:
        on, on7, snap = run(True); off, off7, snap0 = run(False)
    finally: CL.seen_scan = keep_seen; CL.SAFE.update(lanes=True, seen_s=600)
    rv = {r['name']: r for r in snap['sources']}
    check('FB-10c. a long download (4 s here) no longer holds the minute source: it ran again and again during it (stage 0: not once until the download ended)', on['fast'] >= 3 and off['fast'] == 0, (on, off))
    check('FB-10d. the point-in-time scan runs once per collect_seen_s in the slow lane, not after every job that succeeded (stage 0: after each one)', on7['seen'] == 1 and off7['seen'] >= 2, (on7, off7))
    check('FB-10e. a source that waits says why (the long job runs now, and for how long)', 'רץ עכשיו' in (rv.get('vision_klines') or {}).get('why', '') and 'why' not in {r['name']: r for r in snap0['sources']}.get('vision_klines', {}), (rv, snap0['sources']))
    # a row another lane is still writing is not registered half-written (stage 0 in two lanes: a false revision)
    for lanes in (True, False):
        CL.SAFE['lanes'] = lanes; d = tempfile.mkdtemp(prefix='f2s_'); HOMES.append(d)
        open(f'{d}/x.csv', 'w').write('t,v\n1,a\n2,b'); CL.seen_scan(d, now=1.); open(f'{d}/x.csv', 'w').write('t,v\n1,a\n2,bc\n'); os.utime(f'{d}/x.csv', (5, 5)); CL.seen_scan(d, now=2.)
        rv_ = [json.loads(l) for l in open(f'{d}/_seen/x.csv.jsonl')]
        if lanes: rev_on = sum(1 for r in rv_ if r.get('revised'))
        else: rev_off = sum(1 for r in rv_ if r.get('revised'))
    CL.SAFE['lanes'] = True
    check('FB-10f. the scan skips a last row without its newline (being written by the other lane): no false revision (with lanes off, stage 0: one)', rev_on == 0 and rev_off == 1, (rev_on, rev_off))
    E.conf.setdefault('data', {})
    check('FB-10g. the engine sets the lanes from config data.collect_lanes / data.collect_seen_s (on, 600 s by default)', CL.SAFE['lanes'] is True and float(CL.SAFE['seen_s']) == 600. and "CLM.SAFE.update(lanes=bool(cfgv('data','collect_lanes',True))" in src('engine.py'))


def fb10_uptime():
    h = tempfile.mkdtemp(prefix='f2u_'); HOMES.append(h); os.makedirs(f'{h}/state'); now = 1_800_000_000; nm = now // 60
    beats = []
    for m in range(nm - 30 * 1440, nm + 1):
        k = (nm - m) // 1440
        if k % 2 == 0: beats += [m * 60, m * 60 + 30]       # two beats in the same minute (an older install's unfloored beat merged in)
    gap_closed = range(nm - 3 * 1440 + 100, nm - 3 * 1440 + 160); gap_sleep = range(nm - 2 * 1440 + 200, nm - 2 * 1440 + 320)
    beats = [b for b in beats if b // 60 not in gap_closed and b // 60 not in gap_sleep] + [m * 60 for m in range(nm - 3 * 1440, nm - 2 * 1440) if m not in gap_closed and m not in gap_sleep]
    open(f'{h}/state/heartbeat.csv', 'w').write('\n'.join(str(b) for b in sorted(beats)) + '\n')
    open(f'{h}/state/engine_starts.csv', 'w').write(f'{(nm - 40 * 1440) * 60}\n{(gap_closed[-1] + 1) * 60 + 30}\n')
    keep_t = OPS.time.time; OPS.time.time = lambda: float(now)
    try:
        OPS.SAFE['uptime_v2'] = True; u = OPS.uptime(h); OPS.SAFE['uptime_v2'] = False; u0 = OPS.uptime(h)
    finally: OPS.time.time = keep_t; OPS.SAFE['uptime_v2'] = True
    a, a0 = u['30'], u0['30']; tops = {g['cause'] for g in u['7']['top']}
    check('FB-10h. the uptime counts minutes, not beats: half the days with two beats a minute are about 50% (stage 0: 100%, each extra beat counted)', 45 < a['pct'] < 57 and a0['pct'] >= 99., (a['pct'], a0['pct']))
    check('FB-10i. every long gap is told by its cause: one ended by an engine start (not running, 60 min) and one inside a run (asleep or frozen, 120 min)',
          u['7']['down_closed_min'] >= 60 and u['7']['down_asleep_min'] >= 120 and {'closed', 'asleep'} <= tops and 'down_closed_min' not in u0['7'], (u['7'], tops))
    check('FB-10j. the engine writes one line per start (mainloop) and reads the switch engine_safety.uptime_v2; the monitor and perf pages show the split',
          "if ES('uptime_v2',True): OPS.mark_start(HOME,now=STARTED)" in src('engine.py') and 'down_asleep_min' in src('monitor.html') and 'down_asleep_min' in src('perf.html'))


sect('FB-10 ready', fb10_ready)
sect('FB-10 lanes', fb10_lanes)
sect('FB-10 uptime', fb10_uptime)


# ================================================================ FB-9: empty panels
def fb9():
    keep = dict(live=E.BR.live, cd=E.complete_days, lf=E.W7.load_funding, cf=E.V.confirm, d7=E.decide_v7, swl=E.SWG.live, rv=E.replay_view)
    O = dict(now=dict(name='שקט', state=2, since='2026-12-01', features=dict(r30=.01, vol30=.4, dd365=-.1)), har={1: dict(vol_ann_pct=40., move_pct=2.1, ewma_ann_pct=41., mse=dict(har=1., ewma=1.2, avg20=1.3))}, states=None, made='2026-12-16 00:10')
    def boom(*a, **k): raise MemoryError('Unable to allocate 600 MiB')
    try:
        E.BR.live = lambda *a, **k: json.loads(json.dumps(O)); E.complete_days = lambda pr, I_: pd.DataFrame(dict(close=[1., 2.])); E.W7.load_funding = lambda **k: None; E.V.confirm = lambda *a, **k: None
        E.decide_v7 = boom
        E.set_(brain=None, v7n=dict(cash=1.), v7v=dict(cash=1.), s1=dict(cash=1.), swing=dict(hist_exits=[]))
        if os.path.exists(E.BRAINF): os.remove(E.BRAINF)
        E.brain_job(None, None, dict(b5=None, E0=None), None)
        b = E.S.get('brain') or {}; P = E.snapshot().get('panels') or {}
        check('FB-9a. the portfolio part fails (memory): the market state and HAR are on the page anyway, and the portfolio panel says it failed, why and when it is tried again (stage 0: nothing at all, the error only in the log)',
              b.get('now', {}).get('name') == 'שקט' and b.get('har') and P['market']['ok'] and P['har']['ok'] and not P['pf']['ok'] and 'נכשל' in P['pf']['why'] and 'זיכרון' in P['pf']['why']
              and E.PANEL_ERR['brain']['stage'] == 'portfolio', (b.keys(), P))
        sv = E.rjson(E.BRAINF) or {}
        E.set_(brain=None); r_ = E.brain_restore(); b2 = E.S.get('brain') or {}
        check('FB-9b. the market part is kept on disk and comes back at the next start (marked as loaded, with when it was computed)', sv.get('now', {}).get('name') == 'שקט' and r_ and b2.get('loaded') and E.panel_status()['market'].get('note'), (sv.keys(), b2.keys()))
        E.BR.live = boom; E.set_(brain=None); E.PANEL_ERR.clear(); E.brain_job(None, None, dict(b5=None, E0=None), None); P = E.panel_status()
        check('FB-9c. the market part itself fails: the market and HAR panels say the calculation failed, the cause and when it runs again', not P['market']['ok'] and 'נכשל' in P['market']['why'] and 'זיכרון' in P['market']['why'] and 'נכשל' in P['har']['why'], P)
        E.SWG.live = boom; E.set_(swing=None); E.swing_job(dict(b5=None, E0=None), 30000.); P = E.panel_status()
        check('FB-9d. the swing model\'s job fails: its panel says so with the cause (stage 0: an empty table)', not P['swing']['ok'] and 'נכשל' in P['swing']['why'] and E.PANEL_ERR.get('swing'), P['swing'])
        E.PANEL_ERR.clear(); E.set_(swing=None, s1=None, brain=dict(O)); P = E.panel_status()
        check('FB-9e. a job that has not run yet, and a missing paper sleeve, are said as such (not "failed")', 'עוד לא רץ' in P['swing']['why'] and 'חסרים עכשיו' in P['pf']['why'] and P['market']['ok'], P)
        E.replay_view = boom; lv = E.learning_view()
        check('FB-9f. /learning: a part that fails to build is kept with its cause (_why) for the page (stage 0: None, the table showed its headers only)', 'replay' in lv.get('_why', {}) and 'זיכרון' in lv['_why']['replay'] and lv.get('replay') is None, lv.get('_why'))
        E.PERF_C.clear(); pf = E.perf()
        check('FB-9g. /perf: each empty table has its reason (no real trades yet, the history check not built yet, live forecasts not due yet)', 'parts' in pf.get('why', {}) and 'pdir' in pf['why'] and 'plive' in pf['why'], pf.get('why'))
        Hm, Hl, Hp = src('monitor.html'), src('learning.html'), src('perf.html')
        check('FB-9h. the pages show the reasons: the monitor\'s HAR, portfolio and swing tables and the market line; every empty table of /learning and /perf',
              all(x in Hm for x in ("pwhy('bht','har')", "pwhy('bpr','pf')", "pwhy('swt0','swing')", 'panels||{}).market')) and 'fillEmpty()' in Hl and 'emptyWhy(b.id)' in Hl and 'const w=WHY[id]' in Hp)
        # switch off: stage 0
        sw('panels_truth', False); E.BR.live = lambda *a, **k: json.loads(json.dumps(O)); E.decide_v7 = boom; E.set_(brain=None, v7n=dict(cash=1.), v7v=dict(cash=1.), s1=dict(cash=1.), swing=dict(hist_exits=[])); E.PANEL_ERR.clear()
        E.brain_job(None, None, dict(b5=None, E0=None), None); s0 = E.snapshot(); lv0 = E.learning_view(); E.PERF_C.clear(); pf0 = E.perf(); sw('panels_truth', None)
        check('FB-9i. switch engine_safety.panels_truth off: stage 0 (nothing published when the portfolio part fails, no panels, no _why, no reasons on /perf)',
              s0.get('brain') is None and 'panels' not in s0 and '_why' not in lv0 and 'why' not in pf0 and not E.PANEL_ERR, (s0.get('brain'), list(lv0)[:3]))
    finally:
        E.BR.live = keep['live']; E.complete_days = keep['cd']; E.W7.load_funding = keep['lf']; E.V.confirm = keep['cf']; E.decide_v7 = keep['d7']; E.SWG.live = keep['swl']; E.replay_view = keep['rv']


sect('FB-9', fb9)


# ================================================================ fix round: the verifier's findings on the first F2 round
NODE = shutil.which('node') or shutil.which('nodejs')
PAGEDOM = r"""// a page's inline scripts with a small DOM; argv: page.html, cfg.json ({routes:{substring: payload | {"__throw": message}}, ids:[...]})
const fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');const C=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const scr=[...html.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n;\n');
class El{constructor(tag,id){this.tagName=tag;this.id=id||'';this.children=[];this.style={};this.className='';this._t='';this.dataset={};this.value='';this.colSpan=1}
 get textContent(){return this._t+this.children.map(c=>c.textContent).join('')} set textContent(v){this._t=String(v);this.children=[]}
 set innerHTML(v){this._t='';this.children=[new El('div'),new El('div')]} get innerHTML(){return ''} get firstChild(){return this.children[0]} get lastChild(){return this.children[this.children.length-1]}
 append(...c){this.children.push(...c)} appendChild(c){this.children.push(c);return c} replaceChildren(...c){this.children=[...c]} setAttribute(){} addEventListener(){} querySelectorAll(){return []} querySelector(){return null} remove(){}
 get classList(){return {add:()=>{},remove:()=>{},toggle:()=>{},contains:()=>false}}}
const E={};for(const m of html.matchAll(/<(\w+)[^>]*\sid="([A-Za-z0-9_]+)"/g))E[m[2]]=new El(m[1].toLowerCase(),m[2]);
global.document={getElementById:i=>E[i]||(E[i]=new El('div',i)),createElement:t=>new El(t),createElementNS:(n,t)=>new El(t),querySelectorAll:s=>s=='tbody'?Object.values(E).filter(e=>e.tagName=='tbody'):[],querySelector:()=>null,hidden:false,addEventListener(){}};
global.window={addEventListener(){}};global.location={hash:'',search:'',pathname:'/'};global.setInterval=()=>0;global.setTimeout=()=>0;global.localStorage={getItem:()=>null,setItem(){}};
global.fetch=async(u)=>{const k=Object.keys(C.routes).find(k=>String(u).includes(k));const v=k?C.routes[k]:{};if(v&&v.__throw)throw new Error(v.__throw);return {status:200,ok:true,json:async()=>v}};
process.on('unhandledRejection',e=>{console.log(JSON.stringify({unhandled:String(e)}));process.exit(3)});
try{(0,eval)(scr)}catch(e){console.log(JSON.stringify({evalerr:String(e)}));process.exit(2)}
(async()=>{for(let i=0;i<8;i++)await new Promise(r=>setImmediate(r));const o={};for(const k of C.ids)o[k]=E[k]?E[k].textContent:null;o._lwhy_display=E.lwhy?E.lwhy.style.display:null;console.log(JSON.stringify(o))})();
"""


def page_dom(page, routes, ids):
    """the page's inline scripts run in node with a small DOM, fed by these answers: the text of each element (None without node)"""
    d = tempfile.mkdtemp(prefix='f2dom_'); HOMES.append(d); js = os.path.join(d, 'dom.js'); cf = os.path.join(d, 'cfg.json')
    open(js, 'w', encoding='utf-8').write(PAGEDOM); json.dump(dict(routes=E.jclean(routes), ids=ids), open(cf, 'w', encoding='utf-8'), ensure_ascii=False, default=str)
    r = subprocess.run([NODE, js, os.path.join(APP, page), cf], capture_output=True, text=True, encoding='utf-8', timeout=120)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return dict(_error=(r.stdout + r.stderr)[-400:])


def fix_perf():
    # the engine: a part of perf() that raises is kept with its cause; the rest of the page is built (the first round: the whole of /api/perf failed)
    keep_pq = E.TL.prediction_quality
    def boom(*a, **k): raise MemoryError('Unable to allocate 300 MiB')
    try:
        E.TL.prediction_quality = boom; E.PERF_C.clear(); pf = E.perf()
        sw('panels_truth', False); E.PERF_C.clear()
        try: E.perf(); raised0 = False
        except MemoryError: raised0 = True
        sw('panels_truth', None)
    finally: E.TL.prediction_quality = keep_pq; E.PERF_C.clear()
    check('FB-9k (fix round). /perf in the engine: a part that fails (the live forecasts, out of memory) is kept with its cause and the rest of the page is built, '
          'with how long it took and its four slowest parts (instrumentation for the field\'s "headers only", not traced here); the first round: perf() raised and the page got {"error"}; '
          'switch panels_truth off: it raises as before',
          pf.get('predictions_live') == [] and 'plive' in (pf.get('errors') or {}) and 'זיכרון' in (pf.get('why') or {}).get('plive', '') and isinstance(pf.get('build_s'), (int, float))
          and len(pf.get('build_parts') or []) == 4 and all(isinstance(x_[1], float) for x_ in pf['build_parts'])
          and pf.get('accounts') is not None and raised0, (pf.get('errors'), (pf.get('why') or {}).get('plive'), raised0))


def fix_perf_page():
    if not NODE: print('NOTE: node is not installed: FB-9j (the /perf page in a DOM) not run'); return
    E.PERF_C.clear(); P = E.perf(); W = P.get('why') or {}
    o1 = page_dom('perf.html', {'/api/perf': P}, ['parts', 'pdir', 'prange', 'plive', 'sys', 'err'])
    P2 = json.loads(json.dumps(E.jclean(P), default=str)); P2['research'] = [dict(name='R-mock', status=None, result='x')]       # a row the page cannot draw (status null)
    o2 = page_dom('perf.html', {'/api/perf': P2}, ['res', 'pdir', 'sys', 'err'])
    o3 = page_dom('perf.html', {'/api/perf': {'__throw': 'Failed to fetch'}}, ['parts', 'sys', 'err'])
    sw('panels_truth', False); E.PERF_C.clear(); P0 = E.perf(); sw('panels_truth', None); E.PERF_C.clear()
    o0 = page_dom('perf.html', {'/api/perf': P0}, ['parts', 'pdir', 'plive', 'err'])
    ok1 = all(W.get(k) and o1.get(k) == W[k] for k in ('parts', 'pdir', 'prange', 'plive')) and 'גרסה' in (o1.get('sys') or '')
    ok2 = 'לא הוצג' in (o2.get('res') or '') and o2.get('pdir') == W.get('pdir') and 'גרסה' in (o2.get('sys') or '') and not (o2.get('err') or '')
    ok3 = all('לא קיבל את הנתונים' in (o3.get(k) or '') for k in ('parts', 'sys'))
    ok0 = o0.get('parts') == o0.get('pdir') == o0.get('plive') == 'אין עדיין'
    check('FB-9j (fix round). the /perf page itself (its script run in a DOM, fed by perf()): every empty table shows its reason (the first round: "אין עדיין" in each, its filler skipped '
          'every table); a section the page cannot draw says so in its table and the others are drawn (the first round: the error box, the tables after it empty); a load that fails '
          'says so in every table; switch panels_truth off: "אין עדיין" (stage 0)', ok1 and ok2 and ok3 and ok0, dict(o1=o1, o2=o2, o3=o3, o0=o0))


def fix_learning():
    if not NODE: print('NOTE: node is not installed: FB-9l (the /learning page in a DOM) not run'); return
    keep_rv = E.replay_view
    def boom(*a, **k): raise MemoryError('Unable to allocate 600 MiB')
    try:
        E.replay_view = boom; lv = E.learning_view()
        sw('panels_truth', False); lv0 = E.learning_view(); sw('panels_truth', None)
    finally: E.replay_view = keep_rv
    ids = ['rpgt', 'rpat', 'mttb', 'db', 'xltb', 'lwhy']
    o = page_dom('learning.html', {'/api/learning': lv, '/api/family_split': {}}, ids); o0 = page_dom('learning.html', {'/api/learning': lv0, '/api/family_split': {}}, ids)
    mw = (lv.get('multi') or {}).get('why') or ''; tx = ' '.join(str(o.get(k) or '') for k in ids)
    check('FB-9l (fix round). /learning (its script run in a DOM): each empty table says why in its own words: the replay tables name the time machine and its cause (out of memory), '
          'the coin tracks give their own reason, the failed part is listed once under the cards, and no internal part key (replay, multi, super) is in the text (the first round: the '
          'same line in every table, "replay (...)"); switch panels_truth off: headers only (stage 0)',
          'מכונת הזמן' in (o.get('rpgt') or '') and 'זיכרון' in (o.get('rpgt') or '') and mw and mw in (o.get('mttb') or '') and 'מסלולי המטבעות' in (o.get('mttb') or '')
          and 'מכונת הזמן' in (o.get('lwhy') or '') and o.get('_lwhy_display') == 'block' and not re.search(r'\b(replay|multi|super|consensus) \(', tx)
          and o.get('db') and o0.get('rpgt') == '' and o0.get('mttb') == '', dict(o=o, o0=o0))


def fix_restore():
    keep = dict(live=E.BR.live, cd=E.complete_days, lf=E.W7.load_funding, cf=E.V.confirm, d7=E.decide_v7)
    O = dict(now=dict(name='שקט', state=2, since='2026-12-01', features=dict(r30=.01, vol30=.4, dd365=-.1)), har={1: dict(vol_ann_pct=40., move_pct=2.1, ewma_ann_pct=41., mse=dict(har=1., ewma=1.2, avg20=1.3))}, states=None, made='2026-12-16 00:10')
    def boom(*a, **k): raise MemoryError('Unable to allocate 600 MiB')
    class Died(BaseException): pass                                  # the process ends here (closed, restarted): not caught by brain_job
    def died(*a, **k): raise Died()
    try:
        E.complete_days = lambda pr, I_: pd.DataFrame(dict(close=[1., 2.])); E.W7.load_funding = lambda **k: None; E.V.confirm = lambda *a, **k: None
        E.set_(v7n=dict(cash=1.), v7v=dict(cash=1.), s1=dict(cash=1.), swing=dict(hist_exits=[]))
        # a. a market state restored from disk, and today's calculation fails: the page keeps the restored state and says today's failed, with its cause
        E.PANEL_ERR.clear(); E.brain_save(dict(O)); E.set_(brain=None); r_ = E.brain_restore()
        E.BR.live = boom; E.brain_job(None, None, dict(b5=None, E0=None), None); P = E.panel_status()
        note = P['market'].get('note') or ''
        # b. the process ended while the portfolio part waited: at the next start the portfolio is not "computed now"
        E.PANEL_ERR.clear(); E.BR.live = lambda *a, **k: json.loads(json.dumps(O)); E.decide_v7 = died; E.set_(brain=None)
        try: E.brain_job(None, None, dict(b5=None, E0=None), None)
        except Died: pass
        E.set_(brain=None); E.brain_restore(); P2 = E.panel_status(); pw = P2['pf'].get('why') or ''
    finally:
        E.BR.live = keep['live']; E.complete_days = keep['cd']; E.W7.load_funding = keep['lf']; E.V.confirm = keep['cf']; E.decide_v7 = keep['d7']; E.PANEL_ERR.clear(); E.set_(brain=None)
    check('FB-9m (fix round). a market state restored at the start stays on the page when today\'s calculation fails, and its note says today\'s failed, with the cause '
          '(the first round: "a new calculation runs today"); after a restart during the portfolio\'s wait the portfolio is not "computed now" but "did not finish"',
          r_ and P['market']['ok'] and 'נכשל' in note and 'זיכרון' in note and 'חישוב חדש רץ היום' not in note and P['har'].get('note') == note
          and 'מחושב עכשיו' not in pw and 'לא הסתיים' in pw, dict(note=note, pf=pw))


def fix_live():
    if not NODE: print('NOTE: node is not installed: FB-6f (the live page\'s swing line) not run'); return
    ln = next(l_ for l_ in src('live.html').split('\n') if "$('swok').textContent=" in l_).strip()
    code = ln[4:] if ln.startswith('try{') else ln
    b_ = E.LVB; keep = (dict(b_.st), dict(b_.cfg.get('safety') or {}), dict(b_.cfg.get('sleeves') or {}))
    cases = []
    try:
        for mode, swr, appr, sleeve in (('live', False, False, True), ('live', False, True, True), ('live', True, False, True), ('live', True, True, True), ('off', True, False, True), ('live', True, False, False)):
            b_.st['mode'] = mode; b_.st['swing_ok'] = dict(on=True, t='2026-12-10 10:00') if appr else dict(on=False); b_.cfg.setdefault('safety', {})['swing_real'] = swr
            b_.cfg.setdefault('sleeves', {})['swing'] = sleeve
            cases.append(dict(safety=dict(swing_state=b_.swing_state(), swing_ok=b_.st['swing_ok'], swing_confirm=LB.SWING_CONFIRM)))
    finally:
        b_.st.clear(); b_.st.update(keep[0]); b_.cfg['safety'] = keep[1]; b_.cfg['sleeves'] = keep[2]
    cases.append(dict(safety=dict(swing_ok=dict(on=False), swing_confirm=LB.SWING_CONFIRM)))          # no record (live.safety.swing_truth off): stage 0's line
    d = tempfile.mkdtemp(prefix='f2live_'); HOMES.append(d); js = os.path.join(d, 'sw.js')
    open(js, 'w', encoding='utf-8').write('const E={};const $=id=>E[id]||(E[id]={textContent:""});const C=' + json.dumps(cases, ensure_ascii=False) + ';const out=[];\n'
                                         'for(const s of C){E.swok={textContent:""};(function(s){' + code + '})(s);out.push(E.swok.textContent)}\nconsole.log(JSON.stringify(out))')
    r = subprocess.run([NODE, js], capture_output=True, text=True, encoding='utf-8', timeout=60)
    try: out = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: out = [r.stdout[-200:] + r.stderr[-300:]]
    ph = [('נדרש המשפט' in x) for x in out]
    check('FB-6f (fix round). the live page offers the phrase only where it can help: the switch safety.swing_real and the sleeve on, no approval yet (also on an account not yet live, '
          'where the approval waits for it); never while the switch or the sleeve is off (the first round: "paper only: the switch is off (the phrase is required)"); stage 0\'s line without the record',
          ph == [False, False, True, False, True, False, True] and out[0].startswith('נייר בלבד'), out)


def fix_keys():
    h = tempfile.mkdtemp(prefix='f2k_'); HOMES.append(h); d = f'{h}/data/collect'; os.makedirs(d)
    with open(f'{d}/oi_1min.csv', 'w', encoding='utf-8') as f:
        f.write('t,ex,oi\n')
        for i in range(70000): f.write(f'{1700000000 + 60 * i},binance,{80000 + i % 997}\n')
    CL.seen_scan(d); reg = f'{d}/_seen/oi_1min.csv.keys.json'; big = os.path.getsize(reg)
    def put(name, obj, where=f'{d}/_seen'):
        p_ = os.path.join(where, name); open(p_, 'w', encoding='utf-8').write(obj if isinstance(obj, str) else json.dumps(obj)); return p_
    flag = {n_: RDY.key_like(put(n_ + '_keys.json', o_, f'{h}/data')) for n_, o_ in (
        ('camel', dict(accessKey='mockAAAA1111', secretAccessKey='mockBBBB2222')), ('apisecret', dict(apiSecret='mockCCCC3333')), ('short', dict(key='abc12', secret='xyz12')),
        ('list', [dict(key='mockDDDD4444', secret='mockEEEE5555')]), ('escaped', '{"key": "mo\\"ck1234", "secret": "mo\\"ck5678"}'), ('keyslist', dict(keys=['mockFFFF6666', 'mockGGGG7777'])),
        ('othernames', dict(api='mockHHHH8888', sec='mockIIII9999')))}
    flag['registry_name_wrong_content'] = RDY.key_like(put('zz.csv.keys.json', dict(api='mockHHHH8888', sec='mockIIII9999')))
    flag['registry_content_wrong_place'] = RDY.key_like(put('cex_keys.json', {'1700000000': '0123456789abcdef'}, f'{h}/data'))
    flag['registry_with_secret_row'] = RDY.key_like(put('s.csv.keys.json', {'1700000000': '0123456789abcdef', 'secret': '0123456789abcdef'}))
    flag['registry_escaped_name'] = RDY.key_like(put('u.csv.keys.json', '{"1700000000": "0123456789abcdef", "\\u006bey": "0123456789abcdef"}'))
    K = json.load(open(reg, encoding='utf-8')); K['1700000060'] = 'not-a-16-hex-hash'; flag['big_registry_one_value_not_hex'] = RDY.key_like(put('b.csv.keys.json', K))
    ok_reg = RDY.key_like(reg)
    leaks = next(x for x in RDY.check(h, dict(keys_by_content=True))['checks'] if x['name'] == 'מפתחות רק ב-secrets')
    check('FB-8e (fix round). fail closed: every *key*.json outside secrets/ is flagged except the collector\'s registry in its exact form: camelCase names, a short value, a list, escaped '
          'quotes, other field names, the registry\'s name with other content, its content in another place, a hex value under a credential name (also escaped: \\u006bey), one non-hex value in a large registry '
          '(the first round let most of these through)', all(flag.values()), [k_ for k_, v_ in flag.items() if not v_])
    check('FB-8f (fix round). a registry over 256 KB (about 2 MB here, written by seen_scan itself: the field case after a few weeks of oi_1min.csv) is not flagged, and /ready lists '
          'only the real key files', big > 1_500_000 and ok_reg is False and 'oi_1min.csv.keys.json' not in (leaks.get('todo') or ''), (big, ok_reg, leaks.get('todo')))


def fix_frame():
    c = dict(live_age_s=3., frame_age_s=3 * 3600., ws='מחובר')
    r1 = RDY.check(home, c); F1 = {x['name']: x for x in r1['checks']}
    r2 = RDY.check(home, dict(c, frame_age_s=540.)); F2 = {x['name']: x for x in r2['checks']}
    r0 = RDY.check(home, dict(last_minute_age_s=100.)); F0 = {x['name']: x for x in r0['checks']}
    fr = F1.get('מסגרת ההחלטה') or {}
    check('FB-10k (fix round). /ready: a decision frame 3 hours old fails its own "must" check (מסגרת ההחלטה) and /ready is not ready, while trades still arrive (the first round: only a note '
          'past 900 s, still ready); a frame of 540 s (a bar and a slow step) passes; stage 0 (ready_live_truth off) has no such check',
          fr.get('ok') is False and fr.get('level') == 'must' and F1['מחיר חי']['ok'] is True and r1['ready'] is False and fr.get('todo')
          and (F2.get('מסגרת ההחלטה') or {}).get('ok') is True and 'מסגרת ההחלטה' not in F0, (fr, F2.get('מסגרת ההחלטה')))


def fix_uptime():
    # l. the engine records the process's start (STARTED) before the pulse writes the run's first beat: a restart whose history load takes minutes is "not running"
    st_p = f'{home}/state/engine_starts.csv'; hb_p = f'{home}/state/heartbeat.csv'; keep_s = E.STARTED
    for p_ in (st_p, hb_p):
        if os.path.exists(p_): os.remove(p_)
    now = int(time.time()); nm = now // 60; b = nm - 1440; a = b - 180
    open(hb_p, 'w').write('\n'.join(str(m * 60) for m in range(nm - 3 * 1440, nm + 1) if not (a < m < b)) + '\n')
    try:
        E.STARTED = float(nm - 3 * 1440) * 60 - 30; E.mark_run_start()              # the run before
        E.STARTED = b * 60 - 50.; E.mark_run_start()                                  # this run: started 50 s before its first beat (the pulse), the history load came after
        lines = open(st_p).read().split(); u = OPS.uptime_v2(home, now=now)['7']
    finally:
        E.STARTED = keep_s
        for p_ in (st_p, hb_p):
            if os.path.exists(p_): os.remove(p_)
    eng = src('engine.py'); main_ = eng[eng.rindex("\nif __name__=='__main__':"):]; ml_ = eng[eng.index('\ndef mainloop():'):eng.index('\ndef ', eng.index('\ndef mainloop():') + 5)]
    check('FB-10l (fix round). the start of a run is the process\'s start (STARTED), written in main() before the pulse thread; a restart that loads its history for minutes is '
          '"not running" for the whole gap (the first round wrote the time mainloop reached after the load, after the first beats, and read it as a sleep)',
          lines[-1] == str(int(b * 60 - 50)) and [(g['min'], g['cause']) for g in u['top']] == [(179, 'closed')] and u['down_asleep_min'] == 0
          and '\n    mark_run_start()' in main_ and main_.index('\n    mark_run_start()') < main_.index("('pulse',pulse_loop)") and 'mark_start' not in ml_, (lines, u.get('top')))


def fix_uptime_causes():
    # m. every missing minute has a cause: a window that opens during an outage, short gaps, and the sparse beats of V0.10 (a beat per heartbeat_loop pass)
    h = tempfile.mkdtemp(prefix='f2u2_'); HOMES.append(h); os.makedirs(f'{h}/state'); now = 1_800_000_000; nm = now // 60
    beats = [m * 60 for m in range(nm - 40 * 1440, nm - 35 * 1440)] + [m * 60 for m in range(nm - 10 * 1440, nm + 1)]
    open(f'{h}/state/heartbeat.csv', 'w').write('\n'.join(map(str, beats)) + '\n')
    open(f'{h}/state/engine_starts.csv', 'w').write(f'{(nm - 40 * 1440) * 60}\n{(nm - 10 * 1440) * 60 + 20}\n')
    w30 = OPS.uptime_v2(h, now=now)['30']
    t0 = (nm - 7 * 1440) * 60; v10 = sorted({(t0 + int(k * 95)) // 60 * 60 for k in range(int(4 * 86400 / 95))})          # V0.10: a beat, 60 s, then the pass's network tasks (~35 s)
    v11 = [m * 60 for m in range(nm - 3 * 1440, nm + 1) if not (nm - 1440 <= m < nm - 1440 + 5) and not (nm - 720 <= m < nm - 720 + 30)]
    open(f'{h}/state/heartbeat.csv', 'w').write('\n'.join(map(str, v10 + v11)) + '\n'); open(f'{h}/state/engine_starts.csv', 'w').write(f'{(nm - 3 * 1440) * 60 - 20}\n')
    w7 = OPS.uptime_v2(h, now=now)['7']
    def tot(w): return sum(int(w.get(k_) or 0) for k_ in ('down_closed_min', 'down_asleep_min', 'down_unknown_min', 'down_short_min', 'down_short_old_min'))
    check('FB-10m (fix round). every missing minute has one cause, and the causes add up to the missing minutes: a 30-day window that opens during an outage counts it as "not running" '
          '(the first round: 33% with 0 gaps and no cause); gaps under 10 minutes are "short"; the sparse beats of V0.10 (one per pass of the background loop) are "sparse before V0.11", not outages',
          tot(w30) == w30['span_min'] - w30['beats'] and w30['down_closed_min'] == 20 * 1440 and w30['gaps'] == 1
          and tot(w7) == w7['span_min'] - w7['beats'] and w7.get('down_short_min') == 5 and w7.get('down_asleep_min') == 30 and (w7.get('down_short_old_min') or 0) > 1000 and w7['gaps'] == 1,
          (w30, {k_: w7.get(k_) for k_ in ('pct', 'gaps', 'span_min', 'beats', 'down_closed_min', 'down_asleep_min', 'down_unknown_min', 'down_short_min', 'down_short_old_min')}))


for n_, f_ in (('FB-9 perf (fix round)', fix_perf), ('FB-9 perf page (fix round)', fix_perf_page), ('FB-9 learning (fix round)', fix_learning), ('FB-9 restore (fix round)', fix_restore), ('FB-6 live (fix round)', fix_live),
               ('FB-8 keys (fix round)', fix_keys), ('FB-10 frame (fix round)', fix_frame), ('FB-10 uptime (fix round)', fix_uptime), ('FB-10 uptime causes (fix round)', fix_uptime_causes)):
    sect(n_, f_)


# ================================================================ the switches: declared, on, explained
def switches():
    cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}
    SW_ = ('swing_truth', 'learning_one_record', 'keyscan_content', 'ready_live_truth', 'uptime_v2', 'panels_truth')
    check('F2. the new switches: engine_safety ' + ', '.join(SW_) + ' (on, on the safety page ENGINE_V006, explained in _doc_V0.11); live.safety.swing_truth (V006_SAFE); lessons.t_cases, data.collect_lanes (on, explained in their section and in _doc_V0.11)',
          all(cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv_ for k_ in SW_)
          and cx_['live']['safety'].get('swing_truth') is True and LB.V006_SAFE.get('swing_truth', (None,))[0] is True and 'live.safety.swing_truth' in dv_
          and cx_['lessons'].get('t_cases') is True and cx_['lessons'].get('t_min_n') == 5 and cx_['lessons'].get('sd_floor_rel') == .5 and 't_cases' in cx_['lessons']['_doc'] and 'lessons.t_cases' in dv_
          and LS.DEF['t_cases'] is True and cx_['data'].get('collect_lanes') is True and cx_['data'].get('collect_seen_s') == 600 and 'collect_lanes' in cx_['data']['_doc'] and 'data.collect_lanes' in dv_,
          [k_ for k_ in SW_ if not (cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv_)])


sect('switches', switches)
done()
