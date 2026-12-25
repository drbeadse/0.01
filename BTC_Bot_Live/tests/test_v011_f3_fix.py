"""V0.11 stage 1, batch F3 fix round (speed and memory on a 4 GB PC): the verifier's findings on FB-11, FB-13 and FB-14.
FX-1  (FB-11, serious) a view that raised after a POST spun: a dirty value and a failed computation made the view cache start a new
      computation at once, again and again, until the request's budget was used (thousands of computations and log lines per request).
FX-2  (FB-13) the CPU budget (research_duty) slept inside a research job that held the one heavy slot, so a job that feeds the books whose
      wait was shorter than the doubled hold was skipped; the lab's daily kept the per-bar lab step idle twice as long.
FX-3  (FB-13) research went on when the plans were delivered, while the executors were still applying them.
FX-4  (FB-13) many research jobs had no checkpoint inside (hist_all, missed, models28, magnitude, gap28, unified28, hist28_verify, ruletest,
      brain_shadow, analog, path9_train, obmodel, tfsim, arena/multi/replay/super), and round 13 checked once per part.
FX-5  (FB-14) a job held by the RAM guard ran later with the arguments of its first request (an hourly job on data up to 6 h old).
FX-6  (FB-14) x28's daily chain went on while measure/learn were held: gap and lessons ran on the previous day's inputs.
FX-7  (FB-11) pages that read the cached views did not handle the 'computing' answer (the daily-report box unchecked, empty lists).
FX-8  (FB-11) /api/bar beside CPU-bound views and research: the cache keeps CPU-bound views out of /api/bar; a thread that holds the
      interpreter lock cannot be fixed by the cache, so the bot now records the lag and what ran (shown with a GIL-holding numba thread).
FX-9  (FB-11) engine_safety.view_cache_routes is documented for the views' loop only; a listed route it cannot cache is reported.
Each check fails on the code before the fix round and passes after it. A throwaway bot folder, mock values, no internet, no keys."""
import os, sys, json, time, threading, http.client, traceback, tempfile, queue
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done, HOMES
import numpy as np, pandas as pd

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: None
import health as HLT, viewcache as VCH
ES_CFG = E.conf.setdefault('engine_safety', {}); _OLD = {}
RECHECK0 = HLT.WAIT_RECHECK_S


def sw(k, v, sec=None):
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


def gate(mode='idle', duty=0., ram_mb=0., ram_max_h=6., hold=0.):
    HLT.configure(dict(research_gate=mode, research_duty=duty, research_budget_s=0, night_hours=[1, 6], ram_guard_mb=ram_mb, ram_guard_max_h=ram_max_h, research_hold_apply_s=hold))


def heavy(free=None, slots=1):
    fr = free if free is not None else [8000.]
    J = HLT.Heavy(tempfile.mkdtemp(prefix='f3x_'), full_size=True, mem_fn=lambda: dict(free_mb=fr[0], commit_free_mb=9000., proc_mb=100.)); HOMES.append(J.home)
    J.sem = threading.BoundedSemaphore(slots); return J


srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port; E.TOKEN = 'tokF3x' + 'x' * 26
threading.Thread(target=srv.serve_forever, daemon=True).start()


def req(method, path, headers=None, body=None, timeout=60):
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout); k.request(method, path, body=body, headers=headers or {}); r = k.getresponse(); b = r.read(); k.close()
    return r.status, (json.loads(b) if b[:1] in (b'{', b'[') else b)


def get(path, ua=None):
    t0 = time.time(); st, o = req('GET', path, {'User-Agent': ua} if ua else None); return st, o, time.time() - t0


def post_refused():
    return req('POST', '/api/live/zz', {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}, b'{}')[0]


def wait_idle(s=30):
    t_ = time.time() + s
    while time.time() < t_ and any(v['computing'] for v in E.VC.view()['views'].values()): time.sleep(.05)


REAL = dict(goal_view=E.goal_view, books_view=E.books_view, x28_view=E.x28_view, scorecard_view=E.scorecard_view, accounts_view=E.accounts_view)
def real_views():
    for k_, v_ in REAL.items(): setattr(E, k_, v_)


# ================================================================ FX-1: the view cache never spins
def fx1():
    # a. the cache alone (the verifier's harness): a cached value, a POST, then the view raises
    logs = []; n = [0]; mode = ['ok']
    def fn():
        n[0] += 1
        if mode[0] == 'raise': raise ValueError('mock')
        return b'{"a":1}'
    VC = VCH.ViewCache(log=lambda *a: logs.append(a), workers=2); VC.get('/api/x', fn, 60., 2.)
    res = {}
    for bud, eb in ((2., None), (25., lambda e: b'{"ok":false,"error":"ValueError"}')):
        mode[0] = 'raise'; VC.invalidate(); n0, l0 = n[0], len(logs); t0 = time.time(); b_, m_ = VC.get('/api/x', fn, 60., bud, err_body=eb)
        res[bud] = (round(time.time() - t0, 2), n[0] - n0, len(logs) - l0, m_['state'], b_)
    check('FX-1a. after a POST a view that raises is computed once and the request answers at once: with no error answer the last value marked stale (and the error), with the '
          'view\'s error answer that one (stage 0); one log line (the code before the fix round: thousands of computations and log lines until the 2 s / 25 s budget ended)',
          all(r_[0] < .5 and r_[1] == 1 and r_[2] == 1 for r_ in res.values()) and res[2.][3] == 'stale' and res[2.][4] == b'{"a":1}' and res[25.][3] == 'error' and b'ValueError' in res[25.][4], res)
    # b. the engine: /api/x28 cached, a POST, then x28_view raises; three page reads
    E.VC.E.clear(); calls = [0]; lines = []; real_log = E.log
    E.x28_view = lambda: (calls.__setitem__(0, calls[0] + 1), dict(ok=True, v=1))[1]; get('/api/x28'); wait_idle()
    def bad(): calls[0] += 1; raise ValueError('mock')
    E.x28_view = bad; st_p = post_refused(); out = []
    E.log = lambda *a: (lines.append(a), real_log(*a))
    try:
        for _ in range(3):
            c0 = calls[0]; l0 = len(lines); st, o, dt_ = get('/api/x28'); out.append((round(dt_, 2), calls[0] - c0, len(lines) - l0, o.get('ok'), o.get('error')))
    finally: E.log = real_log
    check('FX-1b. the engine: /api/x28 cached, a POST, then the view raises: three reads each answer at once as stage 0 ({"ok": false, "error": "ValueError"}), one computation and one '
          'log line each (the verifier saw 2.00 s and about 4,500 engine.log lines per read)',
          st_p == 200 and all(x[0] < .6 and x[1] == 1 and x[2] <= 1 and x[3] is False and x[4] == 'ValueError' for x in out), out)
    # c. a POST during every computation: at most MAX_ROUNDS computations, then the last value marked stale
    n2 = [0]; VC2 = VCH.ViewCache(workers=2)
    def busy():
        n2[0] += 1; VC2.invalidate(); time.sleep(.05); return b'{"b":%d}' % n2[0]
    VC2.get('/api/y', lambda: b'{"b":0}', 60., 2.); VC2.invalidate(); n2[0] = 0; t0 = time.time(); b_, m_ = VC2.get('/api/y', busy, 60., 2.); dt_ = time.time() - t0
    check(f'FX-1c. a view changed again during each of its computations (a POST each time): the request starts at most {VCH.MAX_ROUNDS} computations and answers the last value marked stale '
          f'({n2[0]} computations, {dt_:.2f} s), not one computation after another until the budget ends', n2[0] <= VCH.MAX_ROUNDS and dt_ < 1. and m_['state'] == 'stale', (n2[0], round(dt_, 2), m_))
    # d. the answer says when the value is from before a change (a POST): the page marks it and asks again
    E.VC.E.clear(); TAG = ['before']
    def slow_acc(): time.sleep(3.); return dict(accounts=[dict(name='z', mode=TAG[0])], limit=8)
    E.accounts_view = lambda: dict(accounts=[dict(name='z', mode=TAG[0])], limit=8); st, a1, _ = get('/api/accounts', ua='btc-bot-export'); wait_idle()
    E.accounts_view = slow_acc; TAG[0] = 'after'; post_refused(); st, a2, dt2 = get('/api/accounts'); wait_idle(); st, a3, _ = get('/api/accounts')
    check('FX-1d. after a POST, a value whose new computation is not ready within the budget comes marked "_view.dirty" (the value from before the change); the next one is the new value, not dirty',
          a1['_view'].get('dirty') is False and a2['_view'].get('dirty') is True and a2['accounts'][0]['mode'] == 'before' and a3['accounts'][0]['mode'] == 'after' and a3['_view'].get('dirty') is False,
          (a1.get('_view'), a2.get('_view'), a3.get('_view')))
    real_views(); E.VC.E.clear()


sect('FX-1', fx1)


# ================================================================ FX-2: the CPU budget never holds the heavy slot longer
_U = [200_000]
def units(k):
    for _ in range(k):
        HLT.checkpoint(); x = 0
        for i in range(_U[0]): x += i


def fx2():
    gate('off'); c0 = time.thread_time(); units(5); d_ = (time.thread_time() - c0) / 5; _U[0] = max(10_000, int(_U[0] * .04 / max(d_, 1e-4)))      # about 40 ms of processor time a unit
    t0 = time.time(); c0 = time.thread_time(); units(40); cpu = time.thread_time() - c0; alone = time.time() - t0; w_ = 3. * alone + 1.      # with the sleep the slot was held 5 times as long as alone
    gate('idle', duty=.2); J = heavy(); got = {}
    t0 = time.time(); a = J.thread('measure28', units, 40); time.sleep(.2)
    b = J.thread('reconcile', lambda: got.setdefault('reconcile', round(time.time() - t0, 2)), wait=w_, tries=0); a.join(120); b.join(120)
    rec = dict(J.jobs.get('measure28') or {})
    own = {}
    def metered(k): c_ = time.thread_time(); units(k); HLT.checkpoint(); own['cpu'] = time.thread_time() - c_      # a last look: without it a burst of processor time in the last unit is counted here and never slept off
    J2 = heavy(); J2.run('ruletest', metered, 40, exclusive=False); rec2 = dict(J2.jobs.get('ruletest') or {}); cpu = own['cpu']      # its own processor time: on a crowded machine the same work costs a run up to half as much again as another
    check(f'FX-2. jobs.research_duty 0.2 with one heavy slot: a research job in the slot runs as fast as alone ({rec.get("last_s")} s, alone {alone:.2f} s; no sleep) and the job that feeds the books '
          f'waiting {w_:.1f} s runs (the code before: it slept about 4/5 of the time in the slot and the books\' job was skipped); research beside the slot keeps the budget '
          f'({rec2.get("last_s")} s for {cpu:.2f} s of processor time, slept {rec2.get("duty_s")} s)',
          'reconcile' in got and not (J.jobs.get('reconcile') or {}).get('skipped_busy') and not rec.get('duty_s') and (rec2.get('last_s') or 0) >= 4.9 * cpu - .1,      # a share of 0.2: the job lasts 5 times its processor time, whatever else runs (a rest of up to 0.05 s is not slept)
          (got, {k: rec.get(k) for k in ('last_s', 'duty_s')}, (J.jobs.get('reconcile') or {}).get('skipped_busy'), rec2.get('duty_s'), round(alone, 2), round(cpu, 2)))
    # the same rule on a clock of its own: a crowded machine stretches the wall clock and would hide a budget that does not hold
    import types
    ck = types.SimpleNamespace(cpu=0., wall=0., slept=0.); real_ = HLT.time
    class Clock:
        def __getattr__(self, k): return getattr(real_, k)
        def thread_time(self): return ck.cpu
        def monotonic(self): return ck.wall
        def sleep(self, s_): ck.wall += s_; ck.slept += s_
    def fake(k):
        for _ in range(k): HLT.checkpoint(); ck.cpu += .04; ck.wall += .05
        HLT.checkpoint()
    gate('idle', duty=.2); HLT.time = Clock()
    try: heavy().run('ruletest', fake, 40, exclusive=False)
    finally: HLT.time = real_
    check(f'FX-2b. the same on a simulated clock: {ck.cpu:.2f} s of processor time at a share of 0.2 take {ck.wall:.2f} s (8.00 s, of which {ck.slept:.2f} s asleep)', abs(ck.cpu - 1.6) < 1e-6 and 7.95 <= ck.wall <= 8.05, vars(ck))
    gate('idle')


sect('FX-2', fx2)


# ================================================================ FX-3: research waits for the executors' apply
class FB_:
    def __init__(s, n, mode='live'): s.name = n; s.st = dict(mode=mode); s.plan = None; s.stop = False


def fx3():
    gate('idle', hold=2.); ok = [False]; out = {}
    def res(k):
        time.sleep(.2); t_ = time.time(); HLT.checkpoint(); out[k] = round(time.time() - t_, 2)
    HLT.money_begin(); th = threading.Thread(target=res, args=('applied',)); th.start(); time.sleep(.5)
    c_ = HLT.money_end(lambda: ok[0]); time.sleep(.6); busy_mid = HLT.money_busy_now(); t_ = time.time(); vw_ = HLT.money_wait(30, step_only=True); vw_ = time.time() - t_
    ok[0] = True; th.join(10)
    HLT.money_begin(); th = threading.Thread(target=res, args=('never',)); th.start(); time.sleep(.5); HLT.money_end(lambda: False); th.join(10)
    gate('idle', hold=0.); HLT.money_begin(); th = threading.Thread(target=res, args=('off',)); th.start(); time.sleep(.5); HLT.money_end(lambda: False); th.join(10)
    check('FX-3a. after the money step research stays paused until the executors applied the plans (here 0.6 s after the step: it waited '
          f'{out.get("applied")} s), at most jobs.research_hold_apply_s (never applied: {out.get("never")} s of 2); 0 = it goes on at once ({out.get("off")} s); a view\'s computation does not wait for it',
          .8 <= (out.get('applied') or 0) < 1.8 and 2.0 <= (out.get('never') or 0) < 2.9 and out.get('off', 9) < .7 and busy_mid and vw_ < .1 and (c_ or {}).get('hold_max_s') == 2.,
          (out, busy_mid, round(vw_, 3), c_))
    # b. the engine: plans_applied, and money_path_done keeps research paused until the account applied this cycle's plan
    gate('idle', hold=5.); E.ACCTS.clear(); a_ = FB_('main'); o_ = FB_('o', 'off'); x_ = FB_('x'); E.ACCTS.update(main=a_, o=o_, x=x_)
    try:
        bar = int(time.time()) // 300 * 300 - 300; E.cycle_start(bar); HLT.money_begin(); cid = E.CYC['id']
        a_.plan = dict(cycle_id=cid); o_.plan = dict(cycle_id=cid); x_.plan = dict(cycle_id='older')
        st_ = FB_('st'); st_.stop = True; st_.plan = dict(cycle_id=cid); E.ACCTS['st'] = st_                 # a stopped executor is not waited for
        p0 = E.plans_applied(cid); E.money_path_done(bar, True); time.sleep(.4); held = HLT.money_busy_now() and HLT.gate_view()['holding']
        # c. a view with no value computes during the hold (the views wait for the money step only)
        E.VC.E.clear(); E.goal_view = lambda: dict(ok=True, total=1.5); st, g_, dtg = get('/api/goal')
        a_.st['applied'] = dict(cycle=cid, t=time.time()); time.sleep(.5); released = not HLT.money_busy_now(); p1 = E.plans_applied(cid)
        last = HLT.gate_view().get('last') or {}
        check('FX-3b. the engine: money_path_done keeps research paused while a trading account has this bar\'s plan and has not applied it (an account that is off, stopped, or holds another '
              'cycle\'s plan, is not waited for); it goes on once the executor applied it',
              p0 is False and held and released and p1 is True and last.get('applied') is True and (last.get('held_s') or 0) >= .35, (p0, held, released, p1, last))
        check('FX-3c. during that wait a page\'s view with no value is computed within the request\'s budget (the views wait for the money step itself, not for the executors\' apply)',
              g_.get('total') == 1.5 and (g_.get('_view') or {}).get('state') == 'fresh' and dtg < 1.5, (g_, round(dtg, 2)))
        E.cycle_end('ok')
    finally: E.ACCTS.clear(); real_views(); E.VC.E.clear(); gate('idle')
    # e. the lab's daily keeps the per-bar lab step idle while it runs: it waits for the money step itself, never for the executors' apply after it
    import lablive as LL
    gate('idle', hold=3.); o3 = {}
    def cp(k, fn): t_ = time.time(); fn(); o3[k] = round(time.time() - t_, 2)
    HLT.money_begin(); t1 = threading.Thread(target=cp, args=('lab_step', LL._checkpoint)); t1.start(); time.sleep(.5); HLT.money_end(lambda: False)
    t2 = threading.Thread(target=cp, args=('lab_hold', LL._checkpoint)); t3 = threading.Thread(target=cp, args=('other_hold', HLT.checkpoint)); t2.start(); t3.start()
    t1.join(10); t2.join(10); t3.join(10); gate('idle')
    check('FX-3e. the lab\'s daily (which keeps the per-bar lab step idle, and with it the lab sleeve\'s exits once you approved lab rules) waits at its checkpoints for the money step '
          f'itself ({o3.get("lab_step")} s) and not for the executors\' apply after it ({o3.get("lab_hold")} s), while other research waits for both ({o3.get("other_hold")} s of 3)',
          .4 <= (o3.get('lab_step') or 0) < 1.2 and o3.get('lab_hold', 9) < .15 and (o3.get('other_hold') or 0) >= 2.5, o3)
    es = src('engine.py')
    check('FX-3d. jobs.research_hold_apply_s and research_chain_wait are in config.example.json (jobs and _doc_V0.11)',
          all(k in (json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')).get('_doc_V0.11') or {}) for k in ('jobs.research_hold_apply_s', 'jobs.research_chain_wait'))
          and json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))['jobs'].get('research_hold_apply_s') == 60 and 'applied_fn=(lambda: plans_applied(cid_))' in es)


sect('FX-3', fx3)


# ================================================================ FX-4: checkpoints inside the research jobs
def fx4():
    gate('idle'); out = {}
    def plain():
        t_ = time.time(); HLT.research_checkpoint(); out['plain'] = time.time() - t_
    HLT.money_begin(); th = threading.Thread(target=plain); th.start(); th.join(5); HLT.money_end()
    # a module loop (obmodel: one exchange at a time) inside a research job that began before the money step
    import obmodel as OBM
    J = heavy(); started = threading.Event(); fin = {}
    def job():
        started.set(); time.sleep(.4); OBM.run(J.home); fin['t'] = time.time()
    th = J.thread('obmodel', job, exclusive=False); started.wait(5); HLT.money_begin(); t_m = time.time(); time.sleep(1.2); during = dict(fin); t_end = time.time(); HLT.money_end(); th.join(10)
    check('FX-4a. research_checkpoint waits only in a research job\'s thread: a page or another job passes at once; the book-order model (obmodel) inside its research job pauses at its '
          'loop while a money step runs (the code before: it ran through it)', out.get('plain', 9) < .05 and not during and fin.get('t', 0) >= t_end, (out, during, fin, t_m, t_end))
    # round 13 pauses inside a part (the bootstrap: every 100 draws)
    import r13 as R13
    ix = pd.date_range('2018-01-01', periods=2000, freq='D', tz='UTC'); x_all = pd.Series(np.random.default_rng(1).normal(0, .02, len(ix)), index=ix); x_sel = x_all.iloc[::7]
    t0 = time.time(); R13._boot_diff(x_sel, x_all, n=300); alone = time.time() - t0; r_ = {}
    def boot(): r_['v'] = R13._boot_diff(x_sel, x_all, n=300); r_['t'] = time.time()
    HLT.money_begin(); th = threading.Thread(target=boot); th.start(); time.sleep(max(.6, 2 * alone)); during = dict(r_); t_end = time.time(); HLT.money_end(); th.join(30)
    check(f'FX-4b. round 13 pauses inside its parts too (the bootstrap every 100 draws, each cell of B and C): a bootstrap ({alone:.2f} s alone) begun during a money step waits for its end',
          not during and r_.get('t', 0) >= t_end and r_.get('v') is not None, (during, r_.get('t'), t_end))
    es = src('engine.py')
    def body(fn_):
        a_ = es.index('def ' + fn_ + '('); b_ = es.index('\ndef ', a_ + 5); return es[a_:b_]
    jobs_ = ('hist_all_build', 'missed_job', 'models28_job', 'magnitude_job', 'gap28_job', 'unified_job', 'hist28_verify_job', 'ruletest_job', 'brain_shadow_job', 'multi_job', 'super_job',
             'path9_train_job', 'analog_job')
    miss = [f_ for f_ in jobs_ if 'HLT.research_checkpoint()' not in body(f_)]
    mods = {f_: src(f_).count('_rcheck()') - 1 for f_ in ('tfsim.py', 'analog.py', 'pathmodel.py', 'arena.py', 'replay.py', 'obmodel.py')}
    check('FX-4c. the research jobs the verifier listed call a checkpoint between their parts or in their loops: ' + ', '.join(jobs_) + '; the module loops of tfsim, analog, pathmodel (one model), '
          'arena (one genome), replay (one day), obmodel (one exchange); round 13 has 6 or more', not miss and all(v >= 1 for v in mods.values()) and src('r13.py').count('_checkpoint()') >= 6,
          (miss, mods, src('r13.py').count('_checkpoint()')))


sect('FX-4', fx4)


# ================================================================ FX-5: a held job runs with its latest request
def fx5():
    gate('idle', ram_mb=700.); HLT.WAIT_RECHECK_S = .3; free = [300.]; J = heavy(free); got = []
    try:
        r1 = J.run('brain_shadow', lambda x: got.append(x), 'first', tries=0, exclusive=False); r2 = J.run('brain_shadow', lambda x: got.append(x), 'second', tries=0, exclusive=False)
        free[0] = 2000.; t_ = time.time()
        while not got and time.time() - t_ < 5: time.sleep(.05)
        time.sleep(.5); free[0] = 300.
        r3 = J.run('measure28', lambda: got.append('m'), _rerun=False); pend = 'measure28' in J.pending
        check('FX-5. a job the RAM guard held runs later with the arguments of its latest request (an hourly job asked again an hour later runs on the new data; the code before: the first '
              'request\'s, up to 6 h old), once; a caller that keeps its own order (_rerun=False) gets DEFERRED and no run is scheduled',
              r1 is None and r2 is None and got == ['second'] and r3 is HLT.DEFERRED and not pend, (got, r3, pend))
    finally: HLT.WAIT_RECHECK_S = RECHECK0; gate('idle')


sect('FX-5', fx5)


# ================================================================ FX-6: x28's daily chain keeps its order
def fx6():
    gate('idle', ram_mb=700.); HLT.WAIT_RECHECK_S = .3; free = [300.]; order = []
    keep = dict(mem=E.JOBS.mem_fn, **{k: getattr(E, k) for k in ('measure28_job', 'learn28_job', 'models28_job', 'magnitude_job', 'gap28_job', 'lessons28_job', 'unified_job')})
    for sec_ in ('measure28', 'learn28', 'models28', 'magnitude', 'gap28', 'lessons', 'unified'): E.conf.setdefault(sec_, {})['on'] = True
    def mk(n): return lambda: order.append(n) or dict(ok=True)
    try:
        E.JOBS.mem_fn = lambda: dict(free_mb=free[0], commit_free_mb=9000., proc_mb=100.)
        for f_, n_ in (('measure28_job', 'measure28'), ('learn28_job', 'learn28'), ('models28_job', 'models28'), ('magnitude_job', 'magnitude'), ('gap28_job', 'gap28'),
                       ('lessons28_job', 'lessons28'), ('unified_job', 'unified28')): setattr(E, f_, mk(n_))
        for k in ('measure28', 'learn28', 'models28', 'magnitude', 'gap28', 'lessons28', 'unified28'): (E.JOBS.jobs.get(k) or {}).pop('ram_since', None)
        th = threading.Thread(target=E.x28_daily, daemon=True); th.start(); time.sleep(1.2); before = list(order); w_ = dict(E.X28C['wait'] or {})
        t2 = threading.Thread(target=E.x28_daily, name='x28_daily_ask', daemon=True); t2.start(); t2.join(5); asked = not t2.is_alive() and E.X28C.get('again') is True
        free[0] = 2000.; th.join(30); t_ = time.time()
        while len(order) < 14 and time.time() - t_ < 30: time.sleep(.1)
        full = ['measure28', 'learn28', 'models28', 'magnitude', 'gap28', 'lessons28', 'unified28']
        check('FX-6. x28\'s daily chain with the RAM guard holding measure28: the parts after it wait (nothing ran, the wait is shown), then all run in their order once memory is back '
              '(the code before: lessons ran at once on the previous day\'s gap, and the held parts ran alone later); one chain at a time: the owner\'s click (or a fee change) while it '
              'waits runs the whole chain again after it', before == [] and w_.get('part') == 'measure28' and asked and order == full + full,
              (before, w_, asked, order))
        time.sleep(.3)
        # switch off: F3 (the chain goes on)
        order.clear(); free[0] = 300.; sw('research_chain_wait', False, 'jobs')
        for k in full: (E.JOBS.jobs.get(k) or {}).pop('ram_since', None)
        E.x28_daily(); off_ = list(order); sw('research_chain_wait', None, 'jobs')
        check('FX-6b. jobs.research_chain_wait false: the chain goes on past a held part (F3): the lessons ran while measure was held', off_ == ['lessons28'], off_)
    finally:
        free[0] = 2000.; time.sleep(1.); E.JOBS.mem_fn = keep.pop('mem'); [setattr(E, k, v) for k, v in keep.items()]; HLT.WAIT_RECHECK_S = RECHECK0; E.JOBS.pending.clear(); gate('idle')


sect('FX-6', fx6)


# ================================================================ FX-7: the pages handle the 'computing' answer
def fx7():
    t_ = src('tools.html'); tm = src('timemachine.html'); lv = src('live.html'); xj = src('x28.js'); uj = src('ui.js'); ix = src('index.html'); rd = src('ready.html'); sc = src('scorecard.html')
    c = {'tools: asked again, the form not touched': "if(o.computing){$('tgst').textContent=o.why||'';setTimeout(rload,3000);return}if(o.error){" in t_,
         'tools: Save only after the form was read': "async function rsave(){if(!RLD){" in t_ and 'RLD=true' in t_,
         'timemachine: the accounts list asked again': "if(a&&a.computing){setTimeout(accts,3000);return}" in tm,
         'live: the account bar and the page kind kept, asked again': "if(!a||a.computing){setTimeout(accts,3000);return}" in lv,
         'live: a value from before a change marked and asked again': "if(a._view&&a._view.dirty){" in lv,
         'x28 card asked again': "if (D && D.computing) {" in xj and xj.count("fetch('/api/") == 2,
         'books chip asked again': "if (b && b.computing) {" in uj,
         'home scorecard chip asked again': "if(o.computing){setTimeout(scb,3000);return}" in ix,
         'goal cards asked again (ready, scorecard)': all("if(D&&D.computing){setTimeout(goalLoad,3000);return}" in x for x in (rd, sc))}
    check('FX-7. every page that reads a cached view handles the "computing" answer: ' + '; '.join(c), all(c.values()), [k for k, v in c.items() if not v])


sect('FX-7', fx7)


# ================================================================ FX-8: /api/bar beside CPU-bound views, and the lag record
def browser(paths, conns=6):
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
    [t.start() for t in th]; [t.join(120) for t in th]
    return out


HEAVY = ('/api/goal', '/api/books', '/api/x28', '/api/scorecard', '/api/accounts')
_N = [2_000_000]
def _cal():
    c0 = time.thread_time(); x = 0
    for i in range(_N[0]): x += i
    d = time.thread_time() - c0; _N[0] = max(100_000, int(_N[0] * .8 / max(d, 1e-3)))      # about 0.8 s of pure Python, in processor time: a busy machine does not make the views short


def cpu_views():
    def mk(name):
        def fn(*a, **k):
            x = 0
            for i in range(_N[0]): x += i
            return dict(ok=True, name=name, x=x)
        return fn
    E.goal_view = mk('goal'); E.books_view = mk('books'); E.x28_view = mk('x28'); E.scorecard_view = mk('scorecard'); E.accounts_view = mk('accounts')


def fx8():
    _cal(); cpu_views()
    sw('view_cache', False); old = browser(list(HEAVY) + ['/api/goal', '/api/bar']); bar_old = old[(6, '/api/bar')]; sw('view_cache', None)
    E.VC.E.clear(); sw('view_ttl', {p: .3 for p in HEAVY})
    for p in HEAVY: get(p, ua='btc-bot-export')
    wait_idle(60); time.sleep(.4)
    bars = []; bg = [0]
    def bar_loop():
        for _ in range(8): t_ = time.time(); req('GET', '/api/bar'); bars.append(time.time() - t_); bg[0] = max(bg[0], sum(1 for v in E.VC.view()['views'].values() if v['computing'])); time.sleep(.1)
    tb = threading.Thread(target=bar_loop); tb.start(); new = browser(list(HEAVY) + ['/api/goal', '/api/bar']); bar_new = new[(6, '/api/bar')]; tb.join(60); wait_idle(60)      # the same page as before, with the same six connections
    lim = max(1., .5 * bar_old)                                  # one second, or on a machine so busy that the queued answer took longer than two seconds, half of that answer
    check(f'FX-8a. CPU-bound views (pure Python, about 0.8 s each, the interpreter lock passed every 5 ms): stage 0 queues /api/bar behind them ({bar_old:.1f} s); with the cache the same page gets /api/bar after '
          f'{bar_new:.2f} s, while {bg[0]} of them compute in the background (asked alone 8 times, the slowest {max(bars):.2f} s; allowed {lim:.1f} s)', bar_old >= 1. and bar_new < lim and max(bars) < lim and bg[0] >= 1,
          (round(bar_old, 2), round(bar_new, 2), bg[0], [round(b, 2) for b in bars]))
    sw('view_ttl', None); real_views(); E.VC.E.clear()
    bl = (E.sysinfo() or {}).get('bar_latency') or {}
    check('FX-8b. each /api/bar answer is recorded from the accepted connection to the answer (sysinfo bar_latency: p50, p95, the slowest and what ran then)',
          (bl.get('n') or 0) >= 8 and bl.get('p95_s') is not None and isinstance(bl.get('slowest'), dict) and 'research' in bl['slowest'], bl)
    # c. a research thread that holds the interpreter lock (numba without nogil): the lag monitor records it and names the job
    from numba import njit
    @njit(cache=False)
    def burn(k):
        s = 0.
        for i in range(k): s += np.sqrt(i * 1.)
        return s
    burn(10); K = [50_000_000]; t0 = time.thread_time(); burn(K[0]); d = time.thread_time() - t0; K[0] = max(1_000_000, int(K[0] * .7 / max(d, 1e-3)))
    gate('idle'); M = HLT.LagMonitor(every=.1).start(); time.sleep(.5); durs = []
    def rfn():
        for _ in range(3): t_ = time.time(); burn(K[0]); durs.append(time.time() - t_)
        time.sleep(.4)                                           # still registered as research while the monitor notes the last lag
    th = threading.Thread(target=HLT.research_thread('arena', rfn)); th.start(); th.join(30); time.sleep(.2); M.stop = True; v = M.view()
    check(f'FX-8c. a research thread holding the interpreter lock in calls of about {max(durs or [0]):.2f} s (numba without nogil): the lag monitor records how late a thread woke '
          f'({(v.get("worst") or {}).get("s")} s) and what ran then (the research job "arena"); the engine has one, in sysinfo "lag"',
          max(durs or [0]) >= .25 and ((v.get('worst') or {}).get('s') or 0) >= .6 * max(durs) and 'arena' in ((v.get('worst') or {}).get('research') or []) and isinstance(E.LAGM, HLT.LagMonitor) and 'lag' in (E.sysinfo() or {}), v)


sect('FX-8', fx8)


# ================================================================ FX-9: view_cache_routes
def fx9():
    sw('view_cache_routes', ['/api/policy', '/api/orders', '/api/x28']); ig = E.view_cache_ignored(); si = (E.sysinfo() or {}).get('view_cache_ignored'); vc_ = E.view_cached('/api/policy')
    sw('view_cache_routes', None)
    d_ = (json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')).get('_doc_V0.11') or {}).get('engine_safety.view_cache') or ''
    check('FX-9. engine_safety.view_cache_routes caches the routes of the views\' loop (/api/policy: 60 s); a listed route outside it (/api/orders) stays computed in its request and is reported '
          '(sysinfo view_cache_ignored, the log at start); the documentation says so', ig == ['/api/orders'] and si == ['/api/orders'] and vc_ == 60. and 'view_cache_ignored' in d_, (ig, si, vc_))


sect('FX-9', fx9)
gate('off')
done()
