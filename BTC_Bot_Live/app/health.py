"""8.2: heavy jobs are never postponed: they run at the size the memory allows (see Heavy.allow), threads are supervised,
and the profile of the computer decides how many jobs and threads run at once.
8.0: the machine's health as the bot sees it: memory (this process and the whole computer, on Windows and Linux), one heavy job
at a time, jobs postponed when memory is short (with the reason on the page), other copies of the bot running on this computer,
and the cause of the last failure of each job in plain Hebrew.

Why: in 7.9 on the user's PC the learning layer failed with ArrayMemoryError (11.9 MiB), the account reconciliation with 298 MiB,
the lab and the swing model too, and the main loop had 5 step errors, while the bot could not even say how much memory it used
(7.9 measured it with a ctypes call whose process handle was cut to 32 bits on 64-bit Windows, so it always answered None)."""
import os, sys, time, threading, traceback, json, hashlib, gc, shutil

RESERVE_MB = 700.          # a heavy job starts at once if this much physical memory stays free after its own estimate
LOW_MB = 900.              # below this much free memory on the computer: warning on the page and in Telegram
# 8.1: on the user's 4 GB PC 8.0 found 350-1050 MB free all day, so the daily brain, the swing model, the learning layer and the daily lab
# never ran (opps was postponed 284 times in 4 hours) although Windows had about 6 GB of commit (page file) free. Physical memory is not the
# limit that makes an allocation fail: the commit limit is. So a job may also start when the commit headroom covers it with a margin and at
# least PHYS_FLOOR_MB of physical memory is free (it runs slower, part of it in the page file), and a job that has waited STARVE_H hours
# runs anyway when the commit headroom allows. A job that would exceed the commit limit still waits.
COMMIT_MARGIN_MB = 1000.
PHYS_FLOOR_MB = 250.
STARVE_H = 3.
# 9.9.4 (the user's rule: never cut what the bot does because of the computer; adapt the order and the time instead). With full_size on
# (config.json "jobs", the engine's default) a heavy job always runs at its full size (scale 1). The computer decides WHEN and IN WHICH ORDER:
#   timing    a heavy job does not start while the 5-minute money path runs (busy_fn), and starts when it ends;
#   priority  when several heavy jobs wait for the slot, the most important goes first (PRIO: the account's books, then the daily
#             decisions and models, then research), and among equals the one that came first;
#   memory    enough physical memory: in RAM; enough commit headroom: full size from the page file, at low priority (slower, the same
#             result); neither: it waits for memory (rechecked every WAIT_RECHECK_S) and after STARVE_H runs from the page file if the
#             commit headroom covers it; a MemoryError is retried later at the same full size, never smaller.
# full_size off = the 8.2 policy (smaller sizes instead of waiting), kept for the tests and as a switch.
PRIO = {'reconcile': 0, 'verify': 1, 'snap': 1, 'brain': 2, 'expect': 2, 'learner': 3, 'path9_train': 3, 'loop': 3, 'swing': 4, 'opps': 4,
        'missed': 5, 'hist_all': 5, 'lab_job': 6, 'lab': 6, 'lab_step': 6, 'allhz_build': 6, 'ruletest': 7, 'obmodel': 7, 'eth': 8,
        'hist28': 4, 'hist28_build': 4, 'lessons28': 5, 'gap28': 6, 'measure28': 6, 'learn28': 7, 'models28': 7, 'magnitude': 7, 'unified28': 8, 'hist28_verify': 8, 'research28': 8,      # 9.9.24
        'auto_backup': 7, 'markouts': 6, 'aisuper': 8, 'venue_agg': 7}      # V0.06
WAIT_RECHECK_S = 120.
MONEY_WAIT_MAX_S = 600.

# V0.11 stage 1, batch F3 (FB-12, FB-13, FB-14 of the owner's V0.10 run: the money path 65-384 s a bar, forecast 226 s and live_plan 98 s;
# the lab 406 rules in 1395 s and 'round 13 in 1553.6 s'; 356 MB free of 4 GB).
# The cause found in the code: research runs in threads of the engine's own process, and its inner loops are numba functions compiled without
# nogil (lablive, measure, learn28) and long C calls (pandas, sorting, json). Such a call keeps the interpreter lock for its whole length, so the
# money step's thread runs one 5 ms slice between two of them. The frozen V4 forecast that takes 0.3 s alone took 50 s beside one numba thread
# in the test harness (tests/test_v011_f3.py, FB-13a): the money step was waiting, not computing. 9.9.4's busy_fn only kept a job from STARTING
# during the money step; a job that started before it (the lab's 23 minutes) ran through every money step after.
# Now (jobs.research_gate, default 'idle'): a research job (RESEARCH below: the products reach real money only through the owner's approval,
# never by themselves) starts only when no money step runs, and its loops call checkpoint() between units of work (a rule, a frame, a part),
# which waits while a money step runs; the money step itself never waits for anything here (checkpoint and money_wait return at once in its
# thread). jobs.research_duty (default 0.5): a research thread uses at most that share of the wall clock (it sleeps at its checkpoints when it
# used more), so a 2-core PC keeps a core for the money step and the pages. jobs.research_gate 'night': research starts only in
# jobs.night_hours (local time). jobs.research_budget_s: a run longer than that is recorded as over budget (a record: nothing is cut, the
# owner's 9.9.4 rule). jobs.ram_guard_mb (FB-14): a research job waits while the computer's free physical memory is below it (instead of
# running from the page file, which pushed the money step's memory out), at most jobs.ram_guard_max_h hours. 'off' = stage 0 exactly.
RESEARCH = frozenset(('lab_job', 'opps', 'allhz_build', 'path9_train', 'ruletest', 'obmodel', 'analog', 'brain_shadow', 'rc99_hourly', 'tfsim',
                      'models28', 'learn28', 'research28', 'hist28_verify', 'measure28', 'gap28', 'magnitude', 'unified28', 'eth', 'missed',
                      'hist_all', 'markouts', 'venue_agg', 'learner', 'arena', 'multi', 'replay', 'super'))
# never in RESEARCH (they feed the plan for real money, or the books): reconcile, verify, snap, auto_backup, onchain_check, expect, brain, loop,
# swing, lab_step, lessons28, hist28, hist28_build, aisuper, the views' refreshes (tests/test_v011_f3.py FB-13g holds it)
# F3 fix round (the verifier's findings):
#   - the CPU budget (research_duty) slept inside a research job that held the one heavy slot, so the slot was held about twice as long and
#     a job that feeds the books (reconcile, swing, auto_backup, onchain_check) whose wait was shorter was skipped; the lab's daily (inside
#     'opps') kept the per-bar lab step idle twice as long. The budget now applies only to research that does not hold the slot (the hourly
#     research threads, the jobs that run beside the slot): a job in the slot runs as fast as in stage 0;
#   - research went on as soon as the plans were delivered, while the executors were still applying them (the apply that S0-16's 60 s
#     measures). jobs.research_hold_apply_s (60): after the money step research stays paused until every trading account applied this bar's
#     plan, at most that many seconds (0 = it goes on when the plans are delivered);
#   - research_checkpoint(): the checkpoint for code that is also called outside a research job (pages, tests, other jobs): it waits only in
#     a research job's thread;
#   - a job held by the night window or the RAM guard runs again with the arguments of its LATEST request (an hourly job ran on the data of
#     its first request, up to ram_guard_max_h old); a caller that keeps an order (x28's daily chain) asks with _rerun=False and gets
#     DEFERRED back instead of a run of that one job later.
GATE = dict(mode='off', duty=0., budget_s=0., night=(1, 6), ram_mb=0., ram_max_h=6., hold_apply_s=0., money_thread=None, since=None, bars=0, waits=0, wait_s=0.,
            duty_s=0., passed=0, step_waits=0, step_passed=0, at_begin=[], active={}, waiting=set(), last=None, hold=None, holds=0, hold_s=0., hold_timeouts=0)
DEFERRED = type('Deferred', (), {'__repr__': lambda self: 'DEFERRED', '__bool__': lambda self: False})()      # Heavy.run(_rerun=False): held, not run
MONEY_IDLE = threading.Event(); MONEY_IDLE.set()
STEP_IDLE = threading.Event(); STEP_IDLE.set()          # F3 fix round: the step itself (MONEY_IDLE also covers the executors' apply after it)
_GL = threading.Lock()


def configure(jobs_cfg):
    """the engine's config.json "jobs" section: research_gate ('off' | 'idle' | 'night'), research_duty, research_budget_s, night_hours,
    ram_guard_mb, ram_guard_max_h"""
    c = jobs_cfg or {}
    m = str(c.get('research_gate', 'idle') or 'off').lower(); GATE['mode'] = m if m in ('off', 'idle', 'night') else 'idle'
    try: GATE['duty'] = min(1., max(0., float(c.get('research_duty', .5) or 0.)))
    except Exception: GATE['duty'] = .5
    try: GATE['budget_s'] = max(0., float(c.get('research_budget_s', 3600) or 0.))
    except Exception: GATE['budget_s'] = 3600.
    try: h = c.get('night_hours') or [1, 6]; GATE['night'] = (int(h[0]) % 24, int(h[1]) % 24)
    except Exception: GATE['night'] = (1, 6)
    try: GATE['ram_mb'] = max(0., float(c.get('ram_guard_mb', 700) or 0.))
    except Exception: GATE['ram_mb'] = 700.
    try: GATE['ram_max_h'] = max(0., float(c.get('ram_guard_max_h', 6) or 0.))
    except Exception: GATE['ram_max_h'] = 6.
    try: GATE['hold_apply_s'] = max(0., float(c.get('research_hold_apply_s', 60) or 0.))      # F3 fix round
    except Exception: GATE['hold_apply_s'] = 60.
    return dict(GATE)


def _busy_until():
    """the time until which research waits: the money step (at most MONEY_WAIT_MAX_S from its start), or after it the executors' apply
    (jobs.research_hold_apply_s); 0 = not busy"""
    if MONEY_IDLE.is_set(): return 0.
    s = GATE.get('since'); h = GATE.get('hold')
    if s is not None: return float(s) + MONEY_WAIT_MAX_S
    if h is not None: return float(h[1])
    return 0.


def money_busy_now():
    """a money step runs now (cleared by money_end; one that never ended counts as over after MONEY_WAIT_MAX_S), or its plans are still
    being applied by the executors (F3 fix round: jobs.research_hold_apply_s)"""
    return time.time() < _busy_until()


def money_begin():
    """the engine's money step starts (cycle_start): research waits at its checkpoints until money_end"""
    with _GL:
        GATE.update(money_thread=threading.current_thread(), since=time.time(), step_waits=0, step_passed=0, bars=GATE['bars'] + 1, hold=None,
                    at_begin=sorted(n for i, n in GATE['active'].items() if i not in GATE['waiting']))
        MONEY_IDLE.clear(); STEP_IDLE.clear()


def money_end(applied_fn=None, hold_s=None):
    """the money step ended (its plans were delivered, or the bar failed): research goes on. Returns what research did meanwhile: the
    research jobs that were running when the step began, how many checkpoints waited, and how many were passed during the step (only
    with the gate off: that is the overlap that slowed the step).
    F3 fix round: applied_fn (the engine: every trading account applied this bar's plan) keeps research paused after the step until it
    answers True, at most hold_s seconds (default jobs.research_hold_apply_s; 0 or the gate off: research goes on at once, as before)."""
    hs = GATE['hold_apply_s'] if hold_s is None else max(0., float(hold_s or 0.))
    with _GL:
        if GATE.get('since') is None: return None
        out = dict(research=list(GATE['at_begin']), paused=GATE['step_waits'], passed=GATE['step_passed'], gate=GATE['mode'],
                   secs=round(time.time() - GATE['since'], 2))
        STEP_IDLE.set()
        hold = applied_fn is not None and hs > 0 and GATE['mode'] != 'off'
        if hold:
            h = (applied_fn, time.time() + hs, time.time()); GATE.update(since=None, last=out, hold=h, holds=GATE['holds'] + 1); out['hold_max_s'] = hs
        else: GATE.update(since=None, last=out, hold=None); MONEY_IDLE.set()
    if hold: threading.Thread(target=_hold_watch, args=(h,), name='research_hold', daemon=True).start()
    return out


def _hold_watch(h):
    """F3 fix round: research stays paused until the executors applied the bar's plans (h[0]() True), or h[1] passes, or a new step began"""
    fn, t_end, t0 = h; done = False
    while time.time() < t_end and GATE.get('hold') is h:
        try: done = bool(fn())
        except Exception: done = True
        if done: break
        time.sleep(.1)
    with _GL:
        if GATE.get('hold') is h:
            GATE['hold'] = None; GATE['hold_s'] = round(GATE['hold_s'] + time.time() - t0, 1)
            if not done: GATE['hold_timeouts'] += 1
            if isinstance(GATE.get('last'), dict): GATE['last']['held_s'] = round(time.time() - t0, 2); GATE['last']['applied'] = done
            MONEY_IDLE.set()


def money_wait(max_s=None, step_only=False):
    """any thread but the money step's: wait while a money step runs (at most max_s, default MONEY_WAIT_MAX_S). Seconds waited.
    step_only (F3 fix round; the views' computations): only the step itself, not the executors' apply after it."""
    if threading.current_thread() is GATE.get('money_thread') or not money_busy_now(): return 0.
    if step_only:
        s = GATE.get('since')
        if s is None: return 0.
        t0 = time.time(); w = min(float(MONEY_WAIT_MAX_S if max_s is None else max_s), max(0., float(s) + MONEY_WAIT_MAX_S - t0))
        STEP_IDLE.wait(w); return time.time() - t0
    t0 = time.time(); left = _busy_until() - t0; w = min(float(MONEY_WAIT_MAX_S if max_s is None else max_s), max(0., left))
    MONEY_IDLE.wait(w); return time.time() - t0


def checkpoint(name=None, step_only=False):
    """research loops call this between two units of work (a rule, a frame, a part). Returns at once when no money step runs (and the
    research gate is off: stage 0); otherwise waits until the money step ended. In a research job's thread it also keeps the CPU budget
    (jobs.research_duty). Never waits in the money step's own thread. Seconds waited or slept.
    step_only (F3 fix round; the lab's daily, which keeps the per-bar lab step idle while it runs): it waits for the money step itself, not
    for the executors' apply after it (jobs.research_hold_apply_s), so the hold never lengthens that pause."""
    if GATE['mode'] == 'off':
        if money_busy_now() and threading.current_thread() is not GATE.get('money_thread'):
            with _GL: GATE['passed'] += 1; GATE['step_passed'] += 1
        return 0.
    me = threading.current_thread()
    if me is GATE.get('money_thread') and money_busy_now(): return 0.
    waited = 0.
    if money_busy_now() and not (step_only and GATE.get('since') is None):
        i = threading.get_ident()
        with _GL: GATE['waiting'].add(i); GATE['waits'] += 1; GATE['step_waits'] += 1
        try: waited = money_wait(step_only=step_only)
        finally:
            with _GL: GATE['waiting'].discard(i); GATE['wait_s'] += waited
        _job_add('money_waits', 1, 'money_wait_s', waited)
    if GATE['duty'] > 0 and GATE['duty'] < 1 and getattr(CTX, 'research', False) and not getattr(CTX, 'slot', False):      # F3 fix round: not in the heavy slot
        c = time.thread_time(); w = time.monotonic(); win = getattr(CTX, 'win', None)
        if win is None or waited > 0 or w - win[1] > 60: CTX.win = (c, w)
        else:
            need = (c - win[0]) / GATE['duty'] - (w - win[1])
            if need > .05:
                s = min(need, 30.); time.sleep(s); waited += s
                with _GL: GATE['duty_s'] += s
                _job_add('duty_s', s)
    return waited


def research_checkpoint():
    """F3 fix round: the checkpoint for code that is also called outside a research job (a page, a test, a job that feeds the books): it
    waits only in a research job's thread (Heavy.run of a RESEARCH job, or research_thread) and returns at once elsewhere. With the gate
    off it counts the overlap as checkpoint() does."""
    if GATE['mode'] == 'off' or getattr(CTX, 'research', False): return checkpoint()
    return 0.


def _job_add(*kv):
    """adds to the running research job's own record (Heavy.jobs) through the thread's context"""
    h = getattr(CTX, 'heavy', None); n = getattr(CTX, 'job', None)
    if h is None or not n: return
    try:
        with h.lock:
            j = h.jobs.setdefault(n, dict(name=n, label=h.NAMES.get(n, n), runs=0, fails=0, postponed=0))
            for k, v in zip(kv[::2], kv[1::2]): j[k] = round(float(j.get(k) or 0) + float(v), 2)
    except Exception: pass


def in_night(now=None):
    """jobs.night_hours [from, to) in the computer's local time (a window over midnight wraps)"""
    h0, h1 = GATE['night']; h = time.localtime(time.time() if now is None else now).tm_hour
    return (h0 <= h < h1) if h0 <= h1 else (h >= h0 or h < h1)


def to_night(now=None):
    """seconds until the next night window opens"""
    now = time.time() if now is None else now; lt = time.localtime(now); h0 = GATE['night'][0]
    s = ((h0 - lt.tm_hour) % 24) * 3600 - lt.tm_min * 60 - lt.tm_sec
    return float(s if s > 0 else s + 86400)


def research_thread(name, fn):
    """a raw research thread of the engine (arena, multi, replay, super): it starts only when no money step runs, and its checkpoints keep
    the budget. Returns the function to give threading.Thread."""
    def run(*a, **k):
        if GATE['mode'] != 'off' and name in RESEARCH: money_wait()
        CTX.research = GATE['mode'] != 'off' and name in RESEARCH; CTX.win = None; i = threading.get_ident()
        with _GL: GATE['active'][i] = name
        try: return fn(*a, **k)
        finally:
            CTX.research = False
            with _GL: GATE['active'].pop(i, None)
    return run


def gate_view():
    with _GL:
        g = {k: v for k, v in GATE.items() if k not in ('money_thread', 'active', 'waiting', 'hold')}
        g['holding'] = GATE.get('hold') is not None
        g['running'] = sorted(GATE['active'].values()); g['busy'] = money_busy_now(); g['waiting_n'] = len(GATE['waiting'])
    g['night'] = list(g['night']); g['research'] = sorted(RESEARCH); g['wait_s'] = round(g['wait_s'], 1); g['duty_s'] = round(g['duty_s'], 1)
    return g


class LagMonitor:
    """V0.11 F3 fix round (FB-11, engine_safety.slo_v2): how long the process could not run a thread on time. A thread sleeps `every`
    seconds and records how late it woke. A late wake means another thread held the interpreter lock in one long call (a numba function
    compiled without nogil, a long pandas, sorting or json call), which holds every thread of the process: the page server's /api/bar, the
    money step, the executors. The field saw /api/bar take 6-13 s; this cannot be reproduced here, so the bot records it: the worst lag of
    the day, when, and what ran then (the research jobs, the money step), and the share of wakes later than 1 s."""
    def __init__(self, every=.25, log=None, ctx_fn=None):
        self.every = float(every); self.log = log or (lambda *a: None); self.ctx_fn = ctx_fn; self.lags = __import__('collections').deque(maxlen=2400)
        self.worst = None; self.n = 0; self.late1 = 0; self.logged = 0.; self._t = None; self.stop = False

    def start(self):
        if self._t is None or not self._t.is_alive():
            self._t = threading.Thread(target=self._loop, name='lag_monitor', daemon=True); self._t.start()
        return self

    def _loop(self):
        while not self.stop:
            t0 = time.monotonic(); time.sleep(self.every); lag = max(0., time.monotonic() - t0 - self.every)
            try: self.note(lag)
            except Exception: pass

    def note(self, lag):
        self.n += 1; self.lags.append(round(lag, 3))
        if lag >= 1.: self.late1 += 1
        w = self.worst
        if w is None or lag >= w['s'] or time.time() - w['t'] > 86400:
            g = gate_view(); c = {}
            try: c = (self.ctx_fn() or {}) if self.ctx_fn else {}
            except Exception: c = {}
            self.worst = dict(s=round(lag, 3), t=round(time.time()), at=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), research=g.get('running'), money=bool(g.get('busy')), **c)
        if lag >= 2. and time.time() - self.logged > 600:
            self.logged = time.time(); self.log('interpreter lag', round(lag, 2), 's; research', gate_view().get('running'))

    def view(self):
        L = sorted(self.lags)
        if not L: return dict(n=0, worst=self.worst)
        q = lambda p: L[min(len(L) - 1, int(p * (len(L) - 1) + .5))]
        return dict(n=self.n, p50_s=q(.5), p95_s=q(.95), max_s=L[-1], late_1s=self.late1, worst=self.worst, every_s=self.every)


def _win_mem():
    import ctypes, ctypes.wintypes as w
    class MSX(ctypes.Structure):
        _fields_ = [('dwLength', w.DWORD), ('dwMemoryLoad', w.DWORD), ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong), ('ullTotalVirtual', ctypes.c_ulonglong),
                    ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
    class PMC(ctypes.Structure):
        _fields_ = [('cb', w.DWORD), ('PageFaultCount', w.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    m = MSX(); m.dwLength = ctypes.sizeof(MSX)
    k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MSX)]; k32.GlobalMemoryStatusEx.restype = w.BOOL
    out = {}
    if k32.GlobalMemoryStatusEx(ctypes.byref(m)):
        out.update(total_mb=m.ullTotalPhys / 1048576., free_mb=m.ullAvailPhys / 1048576., load_pct=float(m.dwMemoryLoad),
                   commit_free_mb=m.ullAvailPageFile / 1048576.)
    # the process handle is pointer-sized: without restype/argtypes ctypes passes a 32-bit int and the call fails on 64-bit Windows
    k32.GetCurrentProcess.restype = w.HANDLE
    fn = getattr(k32, 'K32GetProcessMemoryInfo', None)
    if fn is None: fn = ctypes.WinDLL('psapi').GetProcessMemoryInfo
    fn.argtypes = [w.HANDLE, ctypes.POINTER(PMC), w.DWORD]; fn.restype = w.BOOL
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    if fn(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        out.update(proc_mb=c.WorkingSetSize / 1048576., proc_peak_mb=c.PeakWorkingSetSize / 1048576., proc_commit_mb=c.PagefileUsage / 1048576.)
    return out


def _linux_mem():
    out = {}
    try:
        d = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo') if l.split(':')[0] in ('MemTotal', 'MemAvailable', 'CommitLimit', 'Committed_AS')}
        out.update(total_mb=d['MemTotal'] / 1024., free_mb=d.get('MemAvailable', 0) / 1024.)
        if 'CommitLimit' in d and 'Committed_AS' in d: out['commit_free_mb'] = max(0., (d['CommitLimit'] - d['Committed_AS']) / 1024.)
        out['load_pct'] = round((1 - out['free_mb'] / out['total_mb']) * 100, 1) if out['total_mb'] else None
    except Exception: pass
    try:
        d = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/self/status') if l.startswith(('VmRSS', 'VmHWM'))}
        out.update(proc_mb=d['VmRSS'] / 1024., proc_peak_mb=d['VmHWM'] / 1024.)
    except Exception: pass
    return out


def memory():
    """{proc_mb, proc_peak_mb, total_mb, free_mb, load_pct, ok, source} - every number in MB; None where the system did not answer."""
    try: r = _win_mem() if os.name == 'nt' else _linux_mem()
    except Exception as e: r = dict(error=f'{type(e).__name__}: {e}'[:120])
    over = os.environ.get('BOT_TEST_FREE_MB')                        # tests: pretend the computer has this much free memory
    if over: r['free_mb'] = float(over); r['load_pct'] = 97.
    oc = os.environ.get('BOT_TEST_COMMIT_MB')                        # tests: pretend this much commit (page file) headroom
    if oc: r['commit_free_mb'] = float(oc)
    for k in list(r):
        if isinstance(r[k], float): r[k] = round(r[k])
    r['source'] = 'Windows' if os.name == 'nt' else 'Linux'
    r['ok'] = r.get('free_mb') is not None
    return r


class Heavy:
    """One heavy job at a time, and none when memory is short. Each job's last run, duration, memory change, postponement and failure
    (with a Hebrew cause) are kept for the page."""
    NAMES = {'learner': 'השכבה הלומדת', 'reconcile': 'התאמת החשבון היומית', 'lab': 'מעבדת הכללים', 'lab_step': 'צעד המעבדה', 'swing': 'מודל התנודות',
             'opps': 'ספירת ההזדמנויות', 'expect': 'הציפייה היומית', 'brain': 'המוח היומי', 'eth': 'נתוני ETH', 'lab_job': 'המעבדה היומית',
             'verify': 'בדיקת הנתונים', 'missed': 'דוח הפספוסים', 'snap': 'תמונות המצב', 'hist_all': 'היסטוריה של כל החשבונות', 'loop': 'המעגל הסגור', 'brain_shadow': 'המוח הרציף (צל)', 'ruletest': 'בדיקת כלל חדש', 'path9_train': 'אימון מנוע הניבוי', 'obmodel': 'ניתוח ספר הפקודות המוקלט', 'allhz_build': 'כל הטווחים (בנייה יומית)',
             'models28': 'שני מודלי הניבוי החדשים (עצים ומצבים דומים 2)', 'magnitude': 'חיזוי גודל התנועה (HAR על התנודתיות)', 'hist28': 'המאגר המלא: דקות חדשות ו-28 הטווחים', 'hist28_build': 'המאגר המלא: בנייה ראשונה', 'hist28_verify': 'המאגר המלא: בדיקה שבועית', 'measure28': 'ברוטו, נטו ובר-מימוש (28 טווחים)', 'learn28': 'הלומד על 28 הטווחים',
             'gap28': 'פער הזדמנות מול ביצוע', 'lessons28': 'מעגל הטעויות', 'research28': 'מבנה הנרות (שבועי)', 'unified28': 'תמונת מערכת מאוחדת', 'auto_backup': 'הגיבוי האוטומטי', 'markouts': 'תנועת המחיר אחרי כל מילוי', 'aisuper': 'המפקח (Claude)', 'venue_agg': 'אגרגטים של הספר'}
    EST_MB = {'learner': 1200., 'reconcile': 600., 'lab': 500., 'lab_job': 500., 'swing': 400., 'opps': 400., 'expect': 300., 'brain': 400., 'eth': 150.,
              'lab_step': 150., 'verify': 150., 'missed': 200., 'snap': 50., 'hist_all': 500., 'loop': 150., 'brain_shadow': 250., 'ruletest': 150., 'path9_train': 400., 'obmodel': 300., 'allhz_build': 700.,
              'hist28': 250., 'hist28_build': 600., 'hist28_verify': 500., 'measure28': 900., 'learn28': 500., 'models28': 300., 'magnitude': 120., 'gap28': 300., 'lessons28': 100., 'research28': 800., 'unified28': 200., 'auto_backup': 150., 'markouts': 300., 'aisuper': 80., 'venue_agg': 200.}

    def __init__(self, home, log=None, mem_fn=memory, full_size=False, busy_fn=None, aging=True):
        self.home = home; self.log = log or (lambda *a: None); self.mem_fn = mem_fn
        self.full_size = bool(full_size); self.aging = bool(aging); self.busy_fn = busy_fn; self.cond = threading.Condition(); self.waiting = {}; self._seq = 0; self.pending = set(); self.latest = {}
        self.prof = machine_profile(); self._scale = 1.
        self.sem = threading.BoundedSemaphore(self.prof['heavy_slots']); self.lock = threading.Lock(); self.jobs = {}; self.running = None; self._last_logged = {}
        self.path = os.path.join(home, 'state', 'jobs.json')
        try: self.jobs = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.jobs = {}

    def save(self):
        try:
            with self.lock: s = json.dumps(self.jobs, ensure_ascii=False, default=str)
            open(self.path + '.tmp', 'w', encoding='utf-8').write(s); os.replace(self.path + '.tmp', self.path)
        except Exception: pass

    @staticmethod
    def cause(e):
        """The failure in words a user can act on."""
        n = type(e).__name__; t = str(e)
        if isinstance(e, MemoryError) or 'MemoryError' in n or 'Unable to allocate' in t or 'ArrayMemoryError' in t or 'MemoryError' in t:
            return 'חסר זיכרון במחשב (סגור תוכנות או בוטים אחרים; הריצה תנוסה שוב כשיתפנה זיכרון)'
        if 'Timeout' in n or 'timed out' in t: return 'פסק זמן ברשת (ינוסה שוב)'
        if 'Permission' in n or 'denied' in t.lower(): return 'אין הרשאה לקובץ (אולי תוכנה אחרת פתחה אותו)'
        if 'No space' in t or 'disk' in t.lower(): return 'אין מקום בדיסק'
        return f'שגיאה: {n}'

    def _rec(self, name, **k):
        with self.lock:
            j = self.jobs.setdefault(name, dict(name=name, label=self.NAMES.get(name, name), runs=0, fails=0, postponed=0))
            j.update(k)

    def need(self, name, default=None):
        """8.2: the memory a job needs, learned from its own past runs (peak minus start, measured every second while it ran), with the
        fixed estimate only until a job has run. Bounded so one odd run cannot block or overcommit."""
        j = self.jobs.get(name, {}); est = float(default if default is not None else self.EST_MB.get(name, 300.))
        lm = j.get('learned_mb')
        # the growth of the whole process while the job ran is an upper bound (the trading loop and light jobs run at the same time),
        # so the learned value moves the estimate between half and two and a half times the fixed one
        return float(min(est * 2.5, max(est * .5, lm * 1.3, 50.))) if lm else est

    def allow(self, name, need, m=None):
        """(ok, why, mode). 8.2: never postpones. mode and scale say HOW the job runs:
        'ram'   enough physical memory: full speed, scale 1;
        'paged' enough commit headroom (part in the page file): scale 1, low priority;
        'lite'  physical memory short or commit tight: scale 0.5 (jobs that support it do less at once), low priority, memory freed first;
        'tight' almost nothing free: scale 0.25, low priority. A MemoryError is retried at once at half the scale, then again later.
        The reason is kept for the page, so it shows how the job ran instead of 'postponed'."""
        m = m if m is not None else self.mem_fn(); free = m.get('free_mb'); cf = m.get('commit_free_mb')
        if free is None: self._scale = 1.; return True, '', 'unknown'
        if free >= need + RESERVE_MB: self._scale = 1.; return True, '', 'ram'
        if cf is not None and cf >= need + COMMIT_MARGIN_MB and free >= PHYS_FLOOR_MB: self._scale = 1.; return True, f'רץ חלקית מקובץ הדפדוף ({free:.0f}MB פנויים)', 'paged'
        if self.full_size:                             # 9.9.4: the full size, at another time; after STARVE_H from the page file if it fits
            self._scale = 1.; ws = (self.jobs.get(name) or {}).get('waiting_since')
            if ws and time.time() - float(ws) >= STARVE_H * 3600 and (cf is None or cf >= need + 300):
                return True, f'רץ בגודל מלא מקובץ הדפדוף אחרי {STARVE_H:.0f} שעות המתנה ({free:.0f}MB פנויים)', 'paged'
            return False, f'ממתין לזיכרון כדי לרוץ בגודל מלא: {free:.0f}MB פנויים, הערכה {need:.0f}MB' + (f', {cf:.0f}MB במקום הכולל' if cf is not None else ''), 'wait'
        if free >= PHYS_FLOOR_MB and (cf is None or cf >= need * .5 + 300):
            self._scale = .5; return True, f'רץ בגודל מופחת: {free:.0f}MB פנויים, הערכה {need:.0f}MB', 'lite'
        self._scale = .25; return True, f'רץ בגודל מינימלי: {free:.0f}MB פנויים' + (f', {cf:.0f}MB במקום הכולל' if cf is not None else ''), 'tight'

    def _sample(self, name, stop, out):
        """Peak memory of this process and the lowest free memory of the computer while the job runs (every second)."""
        while not stop.is_set():
            try:
                m = self.mem_fn() or {}; p = m.get('proc_mb'); f = m.get('free_mb')
                if p is not None: out['peak'] = max(out.get('peak', p), p)
                if f is not None: out['minfree'] = min(out.get('minfree', f), f)
            except Exception: pass
            stop.wait(1.)

    def run(self, name, fn, *a, wait=0., need_mb=None, retry_s=600, tries=-1, exclusive=True, _scale=None, _rerun=True, **kw):
        """8.2: runs fn(*a, **kw); never postponed for memory. wait: seconds to wait for the other heavy job (0 = skip when busy, it runs
        on the next bar). A job that fails on memory is retried at once at half the scale (down to 1/8), then again after retry_s
        (doubling up to an hour) for as long as tries allows (-1 = until it succeeds). HLT.scale() tells a job its scale; a child process
        gets it as BOT_SCALE with fewer threads."""
        rs_ = GATE['mode'] != 'off' and name in RESEARCH          # V0.11 F3 (jobs.research_gate): a research job (see RESEARCH above)
        if rs_ and GATE['mode'] == 'night' and self._research_defer(name, fn, a, kw, wait, need_mb, retry_s, tries, exclusive, 'night', rerun=_rerun): return None if _rerun else DEFERRED
        need = self.need(name, need_mb)
        m = self.mem_fn(); ok, why, mode = self.allow(name, need, m); sc = float(_scale if _scale is not None else self._scale)
        if self.full_size and not ok:                    # 9.9.4: waits for memory at full size (never smaller), rechecked soon
            j0 = self.jobs.get(name, {})
            self._rec(name, postponed=j0.get('postponed', 0) + 1, waiting_since=j0.get('waiting_since') or time.time(), last_how=why, last_mode=mode)
            if not _rerun: self.save(); return DEFERRED      # F3 fix round: the caller keeps its own order (x28's chain) and asks again
            if tries != 0 and name not in self.pending:      # one waiting chain per job: a new call while it waits only counts
                self.pending.add(name)
                def again():
                    self.pending.discard(name)
                    self.run(name, fn, *a, wait=wait, need_mb=need_mb, retry_s=retry_s, tries=tries - 1 if tries > 0 else tries, exclusive=exclusive, **kw)
                t_ = threading.Timer(min(retry_s, WAIT_RECHECK_S), again); t_.daemon = True; t_.start()
            self.save(); return None
        # V0.11 F3 (FB-14, jobs.ram_guard_mb): where the 9.9.4 policy would run a research job from the page file, it waits for physical memory
        if rs_ and self._research_defer(name, fn, a, kw, wait, need_mb, retry_s, tries, exclusive, 'ram', m, rerun=_rerun): return None if _rerun else DEFERRED
        if rs_: money_wait()                                     # it starts when no money step runs (also the jobs that do not take the slot)
        if mode in ('lite', 'tight'): gc.collect()
        got = False
        if exclusive:
            got = self._acquire(name, wait) if self.full_size else (self.sem.acquire(timeout=wait) if wait else self.sem.acquire(blocking=False))
        if exclusive and not got:
            self._rec(name, skipped_busy=self.jobs.get(name, {}).get('skipped_busy', 0) + 1, busy_with=self.running)
            if tries != 0 and wait: threading.Timer(retry_s, lambda: self.run(name, fn, *a, wait=wait, need_mb=need_mb, retry_s=retry_s, tries=tries - 1, exclusive=exclusive, **kw)).start()
            return None
        if exclusive: self.running = name
        t0 = time.time(); m0 = (m or {}).get('proc_mb'); stop = threading.Event(); smp = {}
        th = threading.Thread(target=self._sample, args=(name, stop, smp), daemon=True); th.start()
        prev = getattr(CTX, 'scale', 1.); CTX.scale = sc; CTX.mode = mode; low = mode != 'ram' and _low_priority(True)
        prv_ = (getattr(CTX, 'research', False), getattr(CTX, 'heavy', None), getattr(CTX, 'job', None)); tid_ = threading.get_ident()
        prv_slot = getattr(CTX, 'slot', False); CTX.slot = bool(got)          # F3 fix round: the duty never sleeps while this thread holds the heavy slot
        if rs_:                                                  # V0.11 F3: its checkpoints keep the budget and count into its record
            CTX.research = True; CTX.win = None; CTX.heavy = self; CTX.job = name; low = _low_priority(True) or low
            with _GL: GATE['active'][tid_] = name
        try:
            r = fn(*a, **kw)
            if rs_ and GATE['budget_s'] > 0 and time.time() - t0 > GATE['budget_s']:      # V0.11 F3: a record (nothing is cut)
                j1_ = self.jobs.get(name, {}); self._rec(name, over_budget=j1_.get('over_budget', 0) + 1, last_over_s=round(time.time() - t0, 1))
                self.log('job over its time budget', name, round(time.time() - t0), 's', 'budget', GATE['budget_s'])
            j0 = self.jobs.get(name, {}); used = None if (m0 is None or smp.get('peak') is None) else max(0., smp['peak'] - m0)
            lm = j0.get('learned_mb'); lm2 = used if lm is None and used is not None else (lm if used is None else round(.7 * lm + .3 * used, 1))
            self._rec(name, runs=j0.get('runs', 0) + 1, last_ok=time.strftime('%Y-%m-%d %H:%M'), last_s=round(time.time() - t0, 1),
                      mem_delta_mb=None if used is None else round(used), learned_mb=lm2, min_free_mb=smp.get('minfree'), error=None, cause=None,
                      last_mode=mode, last_scale=sc, last_how=why or 'רץ בזיכרון הפיזי', waiting_since=None, degraded=(j0.get('degraded', 0) + (1 if sc < 1 else 0)))
            return r
        except BaseException as e:
            c = self.cause(e); j0 = self.jobs.get(name, {})
            self._rec(name, fails=j0.get('fails', 0) + 1, last_fail=time.strftime('%Y-%m-%d %H:%M'), error=f'{type(e).__name__}: {str(e)[:160]}', cause=c,
                      trace=traceback.format_exc()[-600:], last_mode=mode, last_scale=sc)
            self.log('job failed', name, c)
            if isinstance(e, (KeyboardInterrupt, SystemExit)): raise
            mem = 'זיכרון' in c
            if mem and self.full_size:                  # 9.9.4: later, at the same full size, after freeing memory
                stop.set(); gc.collect(); d_ = max(retry_s, WAIT_RECHECK_S); nxt = min(3600, d_ * 2)
                self._rec(name, retried_later=j0.get('retried_later', 0) + 1, waiting_since=time.time(), next_try=time.strftime('%H:%M', time.localtime(time.time() + d_)))
                if tries != 0:
                    t_ = threading.Timer(d_, lambda: self.run(name, fn, *a, wait=wait, need_mb=need_mb, retry_s=nxt, tries=tries - 1 if tries > 0 else tries, exclusive=exclusive, **kw)); t_.daemon = True; t_.start()
                return None
            if mem and sc > .125:                       # at once, at half the size, after freeing memory
                stop.set(); gc.collect()
                if got: self.running = None; self.sem.release(); got = False
                self._rec(name, retried_smaller=j0.get('retried_smaller', 0) + 1)
                return self.run(name, fn, *a, wait=wait, need_mb=need_mb, retry_s=retry_s, tries=tries, exclusive=exclusive, _scale=sc / 2, **kw)
            if tries != 0 and (mem or wait):
                nxt = min(3600, retry_s * (2 if mem else 1))
                self._rec(name, next_try=time.strftime('%H:%M', time.localtime(time.time() + retry_s)))
                threading.Timer(retry_s, lambda: self.run(name, fn, *a, wait=wait, need_mb=need_mb, retry_s=nxt, tries=tries - 1, exclusive=exclusive, **kw)).start()
            return None
        finally:
            stop.set(); CTX.scale = prev; CTX.slot = prv_slot
            if rs_:
                CTX.research, CTX.heavy, CTX.job = prv_
                with _GL: GATE['active'].pop(tid_, None)
            if low: _low_priority(False)
            if got:
                self.running = None; self.sem.release()
                with self.cond: self.cond.notify_all()
            self.save()

    def _research_defer(self, name, fn, a, kw, wait, need_mb, retry_s, tries, exclusive, kind='night', m=None, rerun=True):
        """V0.11 F3: a research job outside the night window (jobs.research_gate 'night'), or while the computer's free physical memory is
        below jobs.ram_guard_mb (FB-14; for at most jobs.ram_guard_max_h hours from its first wait), starts again later. True = deferred.
        The deferral uses none of the job's tries; one waiting chain per job. F3 fix round: the run later takes the arguments of the latest
        request (a new request while it waits replaces them; an hourly job ran on the data of its first request); rerun=False: no run later
        (the caller asks again in its own order)."""
        now = time.time(); j0 = self.jobs.get(name, {}); why = None; d = WAIT_RECHECK_S
        if kind == 'night':
            if GATE['mode'] == 'night' and not in_night(now): why = 'night'; d = to_night(now) + 5.
            else: return False
        elif GATE['ram_mb'] > 0:
            try: free = (m if m is not None else (self.mem_fn() or {})).get('free_mb')
            except Exception: free = None
            ws = j0.get('ram_since')
            if free is not None and float(free) < GATE['ram_mb'] and not (ws and now - float(ws) >= GATE['ram_max_h'] * 3600): why = 'ram'
        if why is None:
            if j0.get('ram_since'): self._rec(name, ram_since=None)
            return False
        if why == 'ram':
            self._rec(name, deferred_ram=j0.get('deferred_ram', 0) + 1, ram_since=j0.get('ram_since') or now,
                      last_how=f'ממתין לזיכרון פיזי פנוי (שומר הזיכרון: פחות מ-{GATE["ram_mb"]:.0f}MB פנויים), כדי לא לדחוק את נתיב הכסף לקובץ הדפדוף')
        else: self._rec(name, deferred_night=j0.get('deferred_night', 0) + 1, last_how='ממתין לחלון הלילה של המחקר (jobs.night_hours)')
        if not rerun: self.save(); return True
        self.latest[name] = (fn, a, kw)                          # F3 fix round: the latest request's arguments
        if name not in self.pending:
            self.pending.add(name)
            def again():
                self.pending.discard(name); fn_, a_, kw_ = self.latest.pop(name, (fn, a, kw))
                self.run(name, fn_, *a_, wait=wait, need_mb=need_mb, retry_s=retry_s, tries=tries, exclusive=exclusive, **kw_)
            t_ = threading.Timer(d, again); t_.daemon = True; t_.start()
        self.save(); return True

    def prio(self, name, now=None):
        """9.9.11: the job's place in the line. Its fixed priority, moved up by one for every full day since it last finished (or since
        it began waiting, for a job that never ran), up to 3 steps, and never ahead of the daily account check (priority 0). On a
        computer with one heavy slot the low-priority learning jobs were passed again and again by the frequent ones (real PC: the
        opportunity count was postponed 187 times in 6 days); with aging each one gets its turn within days. jobs.aging off = fixed."""
        p = PRIO.get(name, 5)
        if not self.aging or p <= 0: return p
        j = self.jobs.get(name) or {}; now = time.time() if now is None else now; ref = None
        try:
            if j.get('last_ok'): ref = time.mktime(time.strptime(j['last_ok'], '%Y-%m-%d %H:%M'))
            elif j.get('waiting_since'): ref = float(j['waiting_since'])
            elif j.get('first_asked'): ref = float(j['first_asked'])
        except Exception: ref = None
        if ref is None:
            self._rec(name, first_asked=now); return p
        return max(1, p - min(3, int(max(0., now - ref) // 86400)))

    def _acquire(self, name, wait):
        """9.9.4: the heavy slot, by priority and time: not while the money path runs (up to MONEY_WAIT_MAX_S), and not before a more
        important job that is already waiting (lower PRIO, then earlier arrival). wait: how long to try (0 = once, now)."""
        with self.cond: self._seq += 1; me = (self.prio(name), self._seq); self.waiting[name] = me
        t_end = time.time() + float(wait or 0); t_money = time.time() + MONEY_WAIT_MAX_S
        try:
            while True:
                try: busy = bool(self.busy_fn and self.busy_fn()) and time.time() < t_money and threading.current_thread() is not threading.main_thread()
                except Exception: busy = False
                with self.cond:
                    first = min(self.waiting.values()) == me
                    if not busy and first and self.sem.acquire(blocking=False): return True
                    if not busy and time.time() >= t_end: return False
                    self.cond.wait(.5)
        finally:
            with self.cond:
                self.waiting.pop(name, None); self.cond.notify_all()

    def thread(self, name, fn, *a, **kw):
        t = threading.Thread(target=self.run, args=(name, fn) + tuple(a), kwargs=kw, name='job_' + name, daemon=True); t.start(); return t

    def view(self):
        with self.lock: j = {k: {kk: vv for kk, vv in v.items() if kk != 'trace'} for k, v in self.jobs.items()}
        return dict(jobs=j, running=self.running, memory=self.mem_fn(), reserve_mb=RESERVE_MB, commit_margin_mb=COMMIT_MARGIN_MB, phys_floor_mb=PHYS_FLOOR_MB,
                    starve_h=STARVE_H, profile=self.prof, never_postponed=True, gate=gate_view())


class _Ctx(threading.local):
    scale = 1.; mode = 'ram'; research = False; win = None; heavy = None; job = None; slot = False      # V0.11 F3: a research job's thread, its CPU window, its record, the heavy slot
CTX = _Ctx()


def scale():
    """8.2: the scale the current heavy job runs at (1 = full; 0.5 / 0.25 / 0.125 when memory is short). Jobs that can do less at once read it."""
    return float(getattr(CTX, 'scale', 1.))


def child_env(env=None):
    """Environment for a heavy child process (the learning layer): its scale and a thread count that fits this computer and its memory now."""
    e = dict(env or os.environ); sc = scale(); p = machine_profile()
    th = p['threads'] if sc >= 1 else 1
    e.update(BOT_SCALE=str(sc), OMP_NUM_THREADS=str(th), OPENBLAS_NUM_THREADS=str(th), MKL_NUM_THREADS=str(th))
    return e


def _low_priority(on):
    """Lower (or restore) the priority of the calling thread, so a heavy job never slows the trading loop or the page."""
    try:
        if os.name == 'nt':
            import ctypes
            k = ctypes.WinDLL('kernel32'); k.GetCurrentThread.restype = ctypes.c_void_p; k.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]
            return bool(k.SetThreadPriority(k.GetCurrentThread(), -1 if on else 0))
        tid = threading.get_native_id()
        if on: os.setpriority(os.PRIO_PROCESS, tid, min(19, os.getpriority(os.PRIO_PROCESS, tid) + 5)); return True
        return False                                                   # raising priority back needs rights on Linux; the thread ends soon anyway
    except Exception: return False


_PROF = {}
def machine_profile(home=None, refresh=False):
    """8.2: what this computer has, and how the bot uses it: processor threads, memory, disk, how many heavy jobs at once and how many
    threads each. Measured once at start (and when asked again)."""
    if _PROF and not refresh: return dict(_PROF)
    cpus = os.cpu_count() or 1; m = memory(); tot = m.get('total_mb') or 0
    try: disk = shutil.disk_usage(home or os.getcwd()).free / 1048576.
    except Exception: disk = None
    slots = 2 if (tot >= 12000 and cpus >= 4) else 1
    threads = max(1, min(4, cpus - 1)) if tot >= 6000 else max(1, min(2, cpus - 1))
    tier = 'חזק' if slots == 2 else ('בינוני' if tot >= 6000 else 'חלש')
    _PROF.clear(); _PROF.update(cpus=cpus, total_mb=tot or None, disk_free_mb=None if disk is None else round(disk), heavy_slots=slots, threads=threads, tier=tier,
                                os='Windows' if os.name == 'nt' else 'Linux', python=sys.version.split()[0])
    return dict(_PROF)


class Supervisor:
    """8.2: keeps the bot's background threads alive. Each one is checked every 30 seconds; a thread that died (an error it did not catch)
    is started again and the restart is counted for the page. A thread asked to stop (alive() says no) is left stopped."""
    def __init__(self, log=None):
        self.items = {}; self.log = log or (lambda *a: None); self.lock = threading.Lock(); self._t = None
        # V0.11 stage 2 (S2A, M3 / D9.2): on_restart(name) is told of each restart (the account's restart budget counts it); each watcher is
        # called once a check (the restart budget's hang check, run outside the supervised loops). None / empty = stage 1.
        self.on_restart = None; self.watchers = []

    def keep(self, name, target, args=(), want=lambda: True):
        th = threading.Thread(target=target, args=args, name=name, daemon=True); th.start()
        with self.lock: self.items[name] = dict(th=th, target=target, args=args, want=want, restarts=0, since=time.time(), last_restart=None)
        if self._t is None: self._t = threading.Thread(target=self._loop, name='supervisor', daemon=True); self._t.start()
        return th

    def check(self):
        out = []
        with self.lock: items = list(self.items.items())
        for n, it in items:
            try: want = it['want']()
            except Exception: want = True
            if not it['th'].is_alive() and want:
                th = threading.Thread(target=it['target'], args=it['args'], name=n, daemon=True); th.start()
                it.update(th=th, restarts=it['restarts'] + 1, last_restart=time.strftime('%Y-%m-%d %H:%M')); self.log('supervisor', 'restarted', n); out.append(n)
                if self.on_restart is not None:
                    try: self.on_restart(n)
                    except Exception: pass
        for w in list(self.watchers):
            try: w()
            except Exception: pass
        return out

    def _loop(self):
        while True:
            time.sleep(30)
            try: self.check()
            except Exception: pass

    def view(self):
        with self.lock:
            return {n: dict(alive=it['th'].is_alive(), restarts=it['restarts'], last_restart=it['last_restart']) for n, it in self.items.items()}


def home_id(home):
    """A short id of a bot folder, so two copies can be told apart without showing the full path."""
    return hashlib.sha1(os.path.abspath(home).lower().encode('utf-8', 'replace')).hexdigest()[:10]


def other_bots(my_home, ports=range(8765, 8800), timeout=.6):
    """Every other copy of the bot that answers on this computer: [{port, version, folder, id}]. A copy with another folder id is
    another bot: two bots on one computer share its memory and, with keys in both, would trade the same account."""
    import http.client, socket
    me = home_id(my_home); out = []
    for p in ports:
        try: socket.create_connection(('127.0.0.1', p), timeout=.25).close()
        except OSError: continue
        try:
            c = http.client.HTTPConnection('127.0.0.1', p, timeout=timeout); c.request('GET', '/api/ping'); r = c.getresponse(); b = r.read(20000); c.close()
            if r.status != 200 or b'BTC_Bot_Live' not in b: continue
            d = json.loads(b.decode('utf-8', 'replace'))
            if d.get('home_id') == me: continue
            out.append(dict(port=p, version=str(d.get('version') or '?').replace('BTC_Bot_Live_v', '').replace('.zip', ''), folder=str(d.get('folder') or '?').replace('\\', '/').rstrip('/').rsplit('/', 1)[-1] or '?', id=d.get('home_id') or '?'))
        except Exception: continue
    return out
