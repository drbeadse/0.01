"""L2.N and L2.F, component C3 of batch L2 (PREREG-2 section 3): the runner of the construction-free null, D5's re-tests and the forward-plan machinery.

  python3 l2_c3_run.py prepare           writes cache/c3/ (D5's demeaned daily series, the nominal boundaries; if missing) and cache/dev/C3/READY.json
  python3 l2_c3_run.py prepare-test D     the same for a throw-away folder D (tiny world counts; outputs and register inside D)
  python3 l2_c3_run.py prepare-smoke D    the same at the smoke run's counts
  python3 l2_c3_run.py run D              the run of the folder D; started only by run_full.sh, which holds the lock of D
  python3 l2_c3_run.py compare A B        compares the outputs of two folders (the file of run times excluded); exit 0 when equal

Order: the hashes of READY.json are checked (exit 4 when a file differs or is missing, before lib and the frozen engine are loaded), the six trials are registered once (L2.N, the re-tests of D5.1, D5.4, D5.5 and D5.6,
L2.F), then the worlds run in at most 3 single-thread worker processes (C3_WORKERS=1 or 2 asks for fewer, beside another component), in three passes:
  size    worlds 0-1999 of every type: they alone decide L2.N's boundaries and give the long-run constants of the types
  retest  worlds 2000-9999: with the first ones D5's 10,000 runs per type for the re-tests; a check of the boundaries on worlds that did not set them
  plan    L2.F on its own seeds: the plan tables of every type, the five slots together, the per-order record
Every unit writes one checkpoint file and one line of progress.txt; a restart skips the finished units, and every world has its own stream, so the outputs
do not depend on the order of work or on restarts. No output of L2.C or L2.P is read. Budget 12 core-hours, the CPU time of every process of every start
(spent.json): when the next unit would exceed it, the pass is cut, the cut is written to progress.txt, cuts.json and the outputs, and the text's rules
apply by themselves: a type without its 2,000 null worlds means that no null is calibrated (L2.N: D5's construction kept, every v012 record forward-
descriptive); a power table short of 1,000 worlds uses the parametric types alone and is an estimate (L2.B rule (b)); no count is cut otherwise."""
import os, sys
START = sum(os.times()[:4])                                                    # the CPU seconds of this process before the runner's own work
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import ctypes, hashlib, io, json, math, multiprocessing as mp, signal, time, traceback
from multiprocessing.connection import wait

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import l2_c3_stats as S, l2_c3_worlds as W, l2_c3_null as N, l2_c3_plan as P
from l2_c1_run import utc, sha, write_atomic, jdump, table, failed

DEV = os.path.join(HERE, 'cache', 'dev', 'C3'); WORKERS = 3; BUDGET_H = 12.; TICK = 10.; RESERVE = .005
FULL = dict(size=2000, retest=10000, plan=2000, pool=4000, orders=4000); SMOKE = dict(size=200, retest=400, plan=60, pool=100, orders=100); TEST = dict(size=60, retest=120, plan=12, pool=20, orders=40)
UNIT = dict(null=1000, plan=250, pool=500); MIN_SIZE, MIN_POWER = 2000, 1000                                                    # worlds per unit; L2.B's minimum counts
TYPES = tuple(W.BY); RESAMPLED = W.SF + W.SYN; ORDER_GRID = [(law, d, r) for law in ('normal', 't4') for d in (1., 1.25, 1.5) for r in (.14, .28, .56)]; EFFECTS = (0., .1, .15, .2, .3)
EST_S = dict(null=.006, plan=.018, pool=.012, orders=.002)                       # CPU seconds per world before any unit has run
# the frozen engine: the registration loads it (lib.check_snapshot -> audit_raw_calls -> lib_engine -> reverse_bot_v7, and each version loads the one before it).
# No number of the run depends on it, but it is code that a start executes, so a changed or missing file is refused before it is loaded (third check of C3)
FROZEN = tuple(f'../frozen/reverse_bot_v{i}.py' for i in range(7, 1, -1))
CODE = ('l2_c3_stats.py', 'l2_c3_worlds.py', 'l2_c3_null.py', 'l2_c3_plan.py', 'l2_c3_run.py', 'l2_c1_run.py', 'l2_c1_worlds.py', 'l2_c1_stats.py', 'l2_c1_harvest.py', 'l2_c1_frames.py', 'l2_c1_gates.py', 'lib.py', 'lib_stats.py', 'lib_engine.py', *FROZEN, 'cache/dev/C3/run_full.sh')
INPUTS = ('PREREG.md', 'out/prereg.sha256', 'cache/c3/d5_series.npy', 'cache/c3/d5_series.json', 'cache/c3/boundaries.json', 'cache/fixedb_cv.json', 'cache/app_snapshot/trials.py', 'cache/app_snapshot/PROVENANCE.json', 'out/app_snapshot.sha256', 'out/env.json', 'out/v011_register.sha256')
OUT_N = ('L2N.json', 'L2N_size.csv', 'L2N_methods.csv', 'L2N_retests.csv'); OUT_F = ('L2F.json', 'L2F_power.csv', 'L2F_pools.csv', 'L2F_orders.csv'); SHAS = {'L2N.sha256': OUT_N, 'L2F.sha256': OUT_F}; RUNTIME = 'L2NF_runtime.json'
NEW = "new: the null (the block sign-flip of the pair's days and D5's synthetic correlated worlds, plants in each world's own SD at c < 1)"
TRIALS = dict(N=('L2.N construction-free null and the scaled boundaries', 'L2.N', None), F=('L2.F forward-plan machinery', 'L2.F', None))
TRIALS.update({e: (f"{e} re-test on L2.N's construction-free null: {t}", 'L2.N', e) for e, t in (('D5.1', 'group-sequential test against the size-adjusted mSPRT'), ('D5.4', 'fixed-b variance against Newey-West'), ('D5.5', 'the spending boundaries look by look'), ('D5.6', "the mSPRT's mixing scale r*"))})

# ------------------------------------------------------------------ units: (name, kind, args, worlds)
def base_units(cn):
    """{pass: units}; inside a pass the types and cells advance together, so a cut leaves them even"""
    ch = lambda a, b, n: [(x, min(x + n, b)) for x in range(a, b, n)]; null = lambda a, b: [(f'null_{t}_{x:05d}', f'null|{t}', (x, y), y - x) for x, y in ch(a, b, UNIT['null']) for t in TYPES]
    plan = [(f'plan_{t}_{x:05d}', f'plan|{t}', (x, y), y - x) for x, y in ch(0, cn['plan'], UNIT['plan']) for t in TYPES]; pool = [(f'pool_c{c}_{x:05d}', f'pool|{c}', (x, y), y - x) for x, y in ch(0, cn['pool'], UNIT['pool']) for c in range(len(P.CELLS))]
    return dict(size=null(0, cn['size']), retest=null(cn['size'], cn['retest']), plan=plan + pool + [(f'orders_{i:02d}', f'orders|{i}', (cn['orders'],), cn['orders'] * len(EFFECTS)) for i in range(len(ORDER_GRID))])

def compute(kind, args, ctx):
    k, t = kind.split('|')
    if k == 'null': return N.null_unit(t, *args)
    b = {a: np.array(v) for a, v in ctx['bounds'].items()}
    if k == 'plan': return P.plan_unit(t, *args, P.LEVELS, ctx['abc'][t], {a: b[a] for a in P.PLAN_ALPHAS}, off={a: np.array(v) for a, v in ctx['off'].items()}, cv=ctx['cv'])
    if k == 'pool': return P.pool_unit(int(t), *args)
    law, d, r = ORDER_GRID[int(t)]; return dict(rows=np.array(json.dumps([P.plan_orders(e, d, r, b[.0125], worlds=args[0], law=law) for e in EFFECTS])))

def cpu_of(pid):
    """the CPU seconds of a running process (0 when it is gone)"""
    try: f = open(f'/proc/{pid}/stat', encoding='utf-8').read().rsplit(')', 1)[1].split(); return (int(f[11]) + int(f[12])) / os.sysconf('SC_CLK_TCK')
    except (OSError, IndexError, ValueError): return 0.

def worker(conn):
    """one worker process: it dies with the run that started it, so no unit of a killed run goes on beside a restarted one"""
    try: ctypes.CDLL(None).prctl(1, signal.SIGKILL)                              # PR_SET_PDEATHSIG
    except Exception: pass
    while True:
        m = conn.recv()
        if m is None: return
        name, kind, args, ctx, path = m; t = time.process_time(); t1 = time.time()
        try: d = compute(kind, args, ctx); f = io.BytesIO(); np.savez(f, **d, cpu_secs=time.process_time() - t); write_atomic(path, f.getvalue()); conn.send((name, time.process_time() - t, time.time() - t1, None))
        except Exception: conn.send((name, 0., 0., traceback.format_exc()))

class Refused(Exception):
    def __init__(self, status, text): super().__init__(text); self.status = status

def workers_wanted():
    """the number of worker processes: 3, or fewer by C3_WORKERS; no output depends on it"""
    v = os.environ.get('C3_WORKERS', '').strip()
    if v and v not in [str(i + 1) for i in range(WORKERS)]: raise RuntimeError(f'C3_WORKERS is {v!r}: it must be 1 to {WORKERS}')
    return int(v or WORKERS)

class Run:
    workers = WORKERS
    def __init__(self, d):
        self.workers = workers_wanted()
        self.d = os.path.abspath(d); self.cfg = json.load(open(os.path.join(self.d, 'READY.json'), encoding='utf-8')); self.test = self.cfg['mode'] != 'full'; self.cn = self.cfg['counts']; self.budget = self.cfg['budget_core_hours']; self.cuts = []; self.secs = {}; self.live = []; self.before = {}; self.sid = f'{utc()} pid {os.getpid()}'
        self.ck = os.path.join(self.d, 'ckpt_' + hashlib.sha256(json.dumps(self.cfg['files'], sort_keys=True).encode()).hexdigest()[:12]); self.out = os.path.join(self.d, 'out') if self.test else os.path.join(HERE, 'out')

    def path(self, name): return os.path.join(self.ck, name + '.npz')
    def done(self, u): return os.path.exists(self.path(u[0]))
    def was_cut(self, tag): return any(c['tag'] == tag for c in self.cuts)
    def covered(self, u): return any(u[0] in c['units'] for c in self.cuts)      # by name: a unit that had started before the cut is not covered
    def load(self, u):
        """(the arrays of a unit, None) or (None, what is wrong with its file)"""
        p = self.path(u[0])
        if not os.path.exists(p): return None, f'{u[0]} is missing'
        try:
            with np.load(p) as z: x = {k: z[k] for k in z.files}
            float(x['cpu_secs']); ok = len(json.loads(str(x['rows']))) == len(EFFECTS) if u[1].startswith('orders') else x['worlds'].tolist() == list(range(*u[2]))
        except Exception as e: return None, f'{u[0]} cannot be read ({type(e).__name__}: {e}); delete {p} to have it computed again'
        return (x, None) if ok else (None, f'{u[0]} does not hold its worlds; delete {p} to have it computed again')
    def arrays(self, us):
        """{type, cell or order case: arrays, worlds in order}; a unit that no cut covers must be there and readable, or nothing is written"""
        g = {}; bad = []
        for u in us:
            if self.covered(u) and not self.done(u): continue
            x, e = self.load(u)
            if e: bad.append(e); continue
            x.pop('cpu_secs'); g.setdefault(u[1].split('|')[1], []).append((u[2][0], x))
        if bad: raise RuntimeError(f'{len(bad)} unit(s) that no cut covers are missing or unreadable, nothing is written: ' + '; '.join(bad))
        out = {}
        for k, r in g.items(): r.sort(key=lambda q: q[0]); out[k] = {q: np.concatenate([x[q] for _, x in r]) if r[0][1][q].ndim else r[0][1][q] for q in r[0][1]}
        return out
    def line(self, s):
        with open(os.path.join(self.d, 'progress.txt'), 'a', encoding='utf-8') as f: f.write(f'{utc()} UTC  {s}\n')
        print(f'[C3] {utc()} {s}', flush=True)

    def verify(self):
        bad = [f for f, h in self.cfg['files'].items() if not os.path.exists(os.path.join(HERE, f)) or sha(os.path.join(HERE, f)) != h]
        if bad: raise Refused(4, f'{len(bad)} code or input files differ from READY.json: {bad}')
        os.makedirs(self.ck, exist_ok=True)
        for f, a in (('cuts.json', 'cuts'), ('spent.json', 'before')):
            p = os.path.join(self.ck, f)
            if os.path.exists(p): setattr(self, a, json.load(open(p, encoding='utf-8')))

    def register(self):
        """six registrations before the first world, under the pinned-hash check; a restart registers only what a kill left out"""
        import lib
        lib.check_env(); lib.check_prereg(); lib.check_snapshot()
        if lib.s3_batch() is not None: raise RuntimeError('S3 is open in this process: L2.N reads no S3 row')
        if self.test: self.reg = lib.Register(os.path.join(self.d, 'trials.jsonl'))
        else: lib.check_register(); self.reg = lib.register()
        if self.test and os.path.abspath(self.reg.T.path) == os.path.abspath(lib.REGISTER): raise RuntimeError('a test run must not use the real register')
        cfg = dict(component='C3', counts=self.cn, budget_core_hours=self.budget, seeds=self.cfg['seeds'], files=self.cfg['files']); code = [os.path.join(HERE, f) for f in CODE if f.endswith('.py')]; win = "synthetic worlds; block sign-flips and lib.synthetic bootstraps of D5's demeaned daily differences of 2014-01-01..2025-12-08 (no market outcome)"; self.key = {}; new = 0
        for t, (name, block, of) in TRIALS.items():
            c = dict(cfg, prereg_section=block, **(dict(retest_of=of) if of else {})); self.key[t] = lib.Register.make_key(dict(c, family='deterministic', name=name), win, code)
            if self.reg.known(self.key[t]): continue
            k = lib.begin_run('deterministic', name, c, win, code, prereg=lib.prereg_id(block), kind='test', retest_of=of, seen=True if of else None, T=self.reg.T, mode='on').key; new += 1
            if k != self.key[t]: raise RuntimeError('the key of the registration is not the key computed beforehand')
        self.line(f'{new} of {len(TRIALS)} trials registered (family deterministic, committed= the pinned-hash check) before the first world' if new else f'registered before ({len(TRIALS)} trials): not registered again')

    # ---- the scheduler
    def est(self, u): k = u[1].split('|')[0]; s = self.secs.get(k); return u[3] * (s[0] / s[1] if s and s[1] else self.cfg['est_cpu_secs_per_world'][k])
    def spent(self):
        """the CPU seconds of this start: this process, its finished workers and the running ones"""
        return sum(os.times()[:4]) - START + sum(cpu_of(p) for p in self.live)
    def used(self):
        """core-hours of all starts: what every start spent, lost units and evaluations included; at least what the finished units took"""
        return max(sum(self.before.values()) + self.spent(), sum(s[0] for s in self.secs.values())) / 3600.
    def note_spent(self): write_atomic(os.path.join(self.ck, 'spent.json'), jdump({**self.before, self.sid: round(self.spent(), 2)}))
    def add_secs(self, u, cpu): s = self.secs.setdefault(u[1].split('|')[0], [0., 0]); s[0] += cpu; s[1] += u[3]
    def count(self, us):
        for u in us:
            if self.done(u):
                x, e = self.load(u)
                if e: raise RuntimeError(f'a finished unit of an earlier start: {e}')
                self.add_secs(u, float(x['cpu_secs']))

    def cut(self, tag, units):
        """the cut of one pass, once: what did not start, by name and in words, and the text's rule that applies"""
        if self.was_cut(tag): return
        rule, why = dict(size=('L2.N', "a type without its 2,000 null worlds: no null is calibrated, D5's construction is kept and every v012 record is forward-descriptive"), retest=('L2.B (c)', f"D5's re-tests are read at the worlds reached, with D5's bands at that count" + ("" if self.was_cut("size") else f"; the size decision, taken from the first {self.cn['size']} worlds of every type, is complete")), plan=('L2.B (b)', f'a power table short of {MIN_POWER} worlds uses the parametric types alone (the resampled types are left out) at the worlds reached and is an estimate'))[tag]; n = {}
        for u in units: x = n.setdefault(u[1].replace('|', ' '), [0, 0]); x[0] += 1; x[1] += u[3]
        what = f'the pass "{tag}" stops at {self.used():.3f} of {self.budget:g} core-hours with {len(units)} units not started: {why}. Not started: ' + ', '.join(f'{k} {a} units ({b} worlds)' for k, (a, b) in n.items())
        self.cuts.append(dict(rule=rule, tag=tag, utc=utc(), what=what, units=[u[0] for u in units])); write_atomic(os.path.join(self.ck, 'cuts.json'), jdump(self.cuts)); self.line(f'CUT, rule {rule}: {what}')

    def run_units(self, us, tag, every, ctx):
        """run the units not yet done. When the next one would exceed the budget, no further unit of this pass starts. A unit that had started before a cut and was
        lost by a kill is computed at the next start, so the worlds are those of an uninterrupted run"""
        n = len(every); fin = sum(self.done(u) for u in every); todo = [u for u in us if not self.done(u) and not self.covered(u)]; cx = mp.get_context('fork'); W_ = []; got = 0.
        for _ in range(min(self.workers, len(todo))): a, b = cx.Pipe(); p = cx.Process(target=worker, args=(b,), daemon=True); p.start(); b.close(); W_.append([a, p, None]); self.live.append(p.pid)
        flying = {}
        def next_unit():
            if not todo: return None
            ready = self.used() - max(0., sum(cpu_of(p) for p in self.live) - got) / 3600.      # without the part of the running units, whose whole estimate is added
            if not self.was_cut(tag) and ready + (sum(self.est(x) for x in flying.values()) + self.est(todo[0])) / 3600. > self.budget * (1. - RESERVE): self.cut(tag, todo); todo.clear(); return None
            return todo.pop(0)
        def give(w):
            u = next_unit(); w[2] = u
            if u is None: w[0].send(None)
            else: flying[u[0]] = u; w[0].send((*u[:3], ctx, self.path(u[0])))
        for w in W_: give(w)
        while flying:
            for c in wait([w[0] for w in W_ if w[2]], TICK):
                w = next(x for x in W_ if x[0] is c)
                try: name, cpu, wall, err = c.recv()
                except EOFError: raise RuntimeError(f'the worker of unit {w[2][0]} died')
                if err: raise RuntimeError(f'unit {name} failed:\n{err}')
                u = flying.pop(name); self.add_secs(u, cpu); got += cpu; fin += 1; self.line(f'unit {name} done: {fin} of {n} units, {self.used():.3f} core-hours used (this unit {cpu:.0f} s of CPU, {wall:.0f} s)'); give(w)
            self.note_spent()
        for w in W_:
            w[1].join(30)
            if not w[1].is_alive(): self.live.remove(w[1].pid)                     # its CPU time is now in os.times() of this process
        self.note_spent()

    # ---- the whole run
    def main(self):
        if os.path.exists(os.path.join(self.d, 'DONE.json')): print('[C3] DONE.json exists: the run is finished, nothing is started'); return 0
        try: self.verify()
        except Refused as e: print(f'[C3] refused: {e}', flush=True); return e.status
        err = os.path.join(self.d, 'ERROR.txt'); os.makedirs(self.out, exist_ok=True)
        if os.path.exists(err): os.replace(err, err + '.earlier')                 # this start continues; ERROR.txt always belongs to the last start
        try:
            if not self.test and any(os.path.exists(os.path.join(self.out, f)) for f in (*OUT_N, *OUT_F, *SHAS)) and not os.path.exists(os.path.join(self.ck, 'writing')): raise RuntimeError('outputs of L2.N or L2.F exist and are not of this run: the component runs once')
            self.register(); U = base_units(self.cn); every = [u for p in U.values() for u in p]; self.count(every); self.line(f'start: {sum(self.done(u) for u in every)} of {len(every)} units already done, {self.used():.3f} core-hours used; at most {self.workers} workers')
            self.run_units(U['size'], 'size', every, None); st = self.arrays(U['size']); self.fix(st); self.run_units(U['retest'], 'retest', every, None)
            self.run_units(U['plan'], 'plan', every, dict(bounds={a: self.cal[N.akey(a)]['final'] for a in N.ALPHAS}, abc=self.abc, off={a: (N.nominal()['off'][N.akey(a)] * self.cal[N.akey(a)]['factor']).tolist() for a in P.PLAN_ALPHAS}, cv=self.cv) if self.abc.keys() == set(TYPES) else self.cut('plan', U['plan']))
            self.write(U, every); return 0
        except Exception:
            try: self.note_spent()
            except OSError: pass
            return failed(self.d)

    def fix(self, st):
        """L2.N's decision from the worlds of the first pass alone: the final boundaries, and the long-run constants of the types that have worlds"""
        import lib_stats as LS
        self.cal, self.state = N.calibrate(st, self.cn['size'], self.cn['size']); self.cv = LS.fixedb_cv(.95, .1); self.abc = {n: W.long_run(x['mean_x'], x['mean_abs']) for n, x in st.items() if len(x['T']) > 1}
        if not self.state['calibrated']:                                           # L2.N's fall-back: D5's boundaries, unscaled
            for q in self.cal.values(): q.update(factor=1., final=q['nominal'], worst=None)

    def write(self, U, every):
        t0 = time.process_time(); st = self.arrays(U['size'] + U['retest']); pl = {}
        for k in ('plan', 'pool', 'orders'): pl[k] = self.arrays([u for u in U['plan'] if u[1].startswith(k + '|')])
        self.cal, _ = N.calibrate(st, self.cn['size'], self.cn['size']) if self.state['calibrated'] else (self.cal, None); files = {**self.tables_n(st), **self.tables_f(pl)}; own = time.process_time() - t0
        write_atomic(os.path.join(self.ck, 'writing'), utc()); rel = os.path.relpath(self.out, self.d if self.test else HERE).replace(os.sep, '/'); hs = {}
        for f, txt in files.items(): b = txt.encode('utf-8'); hs[f] = hashlib.sha256(b).hexdigest(); write_atomic(os.path.join(self.out, f), b)
        for s, fs in SHAS.items(): write_atomic(os.path.join(self.out, s), ''.join(f'{hs[f]}  {rel}/{f}\n' for f in fs))
        rows = self.reg.T.rows(); have = lambda k, *s: any(r.get('key') == k and r.get('status') in s for r in rows); nw = sum(len(x['T']) for x in st.values()); fac = ', '.join(f'{k}: {v["factor"]:.6g}' for k, v in self.cal.items())
        say = dict(N=(nw, f'L2.N: null {"calibrated" if self.state["calibrated"] else "NOT calibrated"}; common factors {fac}; cuts {len(self.cuts)}; no market outcome read; out/L2N.sha256'), F=(sum(len(x['kill']) for x in pl['plan'].values()), 'L2.F: pools, e-LOND weights, thresholds, plan tables and look 3 rule written; out/L2F.sha256'))
        for e in TRIALS:
            if e in say:
                if not have(self.key[e], 'ran'): self.reg.update(self.key[e], 'ran', n=say[e][0], note=say[e][1])
                continue
            v = self.re[e]['passed']
            if not have(self.key[e], 'ran'): self.reg.update(self.key[e], 'ran', n=sum(len(st[w]['T']) for w in self.re[e]['decision_worlds'] if w in st), note=f'{NEW}; numbers in out/L2N_retests.csv')
            if v is not None and not have(self.key[e], 'passed', 'failed'): self.reg.update(self.key[e], 'passed' if v else 'failed', note=f"by {e}'s own rule on L2.N's null; out/L2N.json")
        self.note_spent(); write_atomic(os.path.join(self.out, RUNTIME), jdump(dict(core_hours=self.used(), budget=self.budget, starts=len(self.before) + 1, finished_utc=utc(), cpu_seconds={k: dict(worlds=v[1], cpu_seconds=v[0], cpu_seconds_per_world=v[0] / max(v[1], 1)) for k, v in self.secs.items()}, evaluation_cpu_seconds=own)))
        o = {f'{rel}/{f}': sha(os.path.join(self.out, f)) for f in (*OUT_N, *OUT_F, *SHAS, RUNTIME)}
        write_atomic(os.path.join(self.d, 'DONE.json'), jdump(dict(utc=utc(), exit_status=0, core_hours=round(self.used(), 4), starts=len(self.before) + 1, units=sum(self.done(u) for u in every), units_planned=len(every), outputs=o, calibrated=self.state['calibrated'], factors={k: v['factor'] for k, v in self.cal.items()}, retests={e: r['passed'] for e, r in self.re.items()}, switch_needed=self.better, dense_worlds=self.dense['sentence'], cuts=self.cuts, register_keys=self.key)))
        self.line(f'DONE: {self.used():.3f} core-hours, {len(self.cuts)} cuts, {len(files)} outputs with {" and ".join(SHAS)}')

    # ---- the outputs
    def head(self, what): return dict(what=what, component='C3', prereg='research_V0.12/PREREG.md sections 2.10 and 3; readings D-V12-L2-23 and D-V12-L2-24, with the answers of the owner\'s session', mode=self.cfg['mode'], counts=self.cn, seeds=self.cfg['seeds'], files=self.cfg['files'], cuts=self.cuts)

    def tables_n(self, st):
        """L2N.json, L2N_size.csv, L2N_methods.csv, L2N_retests.csv"""
        self.dense = N.dense_check(st, self.cal); self.re = N.retests(st, self.cal, self.cv); bt = N.size_better(st, self.cal); self.better = {k: v['in_every_world'] for k, v in bt.items() if v['in_every_world']}; ok = self.state['calibrated']; size = []
        for k, c in self.cal.items(): size += [dict(alpha=c['alpha'], world_type=n, **{q: v for q, v in x.items()}, common_factor=c['factor'], decides='the worst type' if n == c['worst'] else '') for n, x in c['types'].items()]
        for n in W.DENSE:                                                         # the worlds without zero days: printed beside, never part of the decision
            if n in st: size += [dict(alpha=a, world_type=n, worlds=len(st[n]['T']), rate=(p := float((S.crossing(st[n]['T'][:, 0], N.nominal()['nominal'][N.akey(a)]) < S.K).mean())), se=S.se(p, len(st[n]['T'])), rate_final=float((S.crossing(st[n]['T'][:, 0], self.cal[N.akey(a)]['final']) < S.K).mean()), common_factor=self.cal[N.akey(a)]['factor'], decides='printed beside (no zero days)') for a in N.ALPHAS]
        meth = [dict(alpha=float(k), method=m, world_type=n, null_pass=v, excess=max(0., v - float(k)), better_in_every_world=m in b['in_every_world'], nowhere_worse=m in b['nowhere_worse']) for k, b in bt.items() for m, r in b['rates'].items() for n, v in r.items()]; rt = []
        for e, r in self.re.items():
            w = r['worlds']; sets = w.items() if e in ('D5.1', 'D5.4') else (('', w),)
            for lab, ws in sets: rt += [dict(retest=e, boundaries=lab, world_type=n, decision_world=n in r['decision_worlds'], quantity=q, value=v) for n, x in ws.items() for q, v in flat(x)]
        need = [n for n, x in st.items() if len(x['T']) < self.cn['retest']]
        j = dict(self.head('L2.N: the construction-free null, the boundaries of every v012 record, the re-tests of D5.1, D5.4, D5.5 and D5.6'), calibrated=ok, types_short_of_their_worlds=self.state['types_short_of_their_worlds'],
                 rule='per alpha: the nominal boundaries if no zero-inflated type passes the bare one-sided test more often than alpha in its first worlds, else one common factor on every boundary, set by the worst type', label_of_every_record='by its plan (2.10)' if ok else "forward-descriptive until an amendment, made before the first hash, validates a null; D5's construction kept",
                 dense_worlds=self.dense, look_days=S.LOOKS, boundaries=self.cal, off_grid_boundaries={k: dict(look_days=N.OFF_LOOKS, nominal=v, final=v * self.cal[k]['factor']) for k, v in N.nominal()['off'].items()}, switch=dict(condition='another boundary or variance method has less excess over alpha in every world type', methods=self.better, needs_an_amendment=bool(self.better), nowhere_worse={k: v['nowhere_worse'] for k, v in bt.items()}),
                 retests={e: dict({k: v for k, v in r.items() if k != 'worlds'}, retest_of=e, new=NEW) for e, r in self.re.items()}, retest_worlds_short=need, e_process=N.e_processes(st), demeaning=N.demeaning_check(st), types={n: dict(W.BY[n], sd=W.moments(n)[0], mean_abs=W.moments(n)[1], long_run=self.abc.get(n), long_run_over_marginal_variance=self.abc[n][0] / W.moments(n)[0] ** 2 if n in self.abc else None, largest_planted_ir=float(W.long_run_ir(n, .999999, self.abc[n])) if n in self.abc and W.moments(n)[1] is not None else None) for n in TYPES}, fixedb_cv=self.cv)
        return {'L2N.json': jdump(j), 'L2N_size.csv': table(size), 'L2N_methods.csv': table(meth), 'L2N_retests.csv': table(rt)}

    def tables_f(self, pl):
        """L2F.json, L2F_power.csv, L2F_pools.csv, L2F_orders.csv"""
        import lib_stats as LS
        ok = self.state['calibrated']; low = min(MIN_POWER, self.cn['plan']); short = {n: len(pl['plan'][n]['kill']) if n in pl['plan'] else 0 for n in TYPES if n not in pl['plan'] or len(pl['plan'][n]['kill']) < low}; left = [n for n in short if n in RESAMPLED]
        pl = dict(pl, plan={n: u for n, u in pl['plan'].items() if n not in left})   # L2.B rule (b): short of the minimum, the parametric types alone, at the worlds reached
        tb = {n: P.power_table(n, u, P.LEVELS, P.PLAN_ALPHAS, self.abc[n]) for n, u in pl['plan'].items()}; pw = []; thr = []; hvg = {}
        for n, t in tb.items():
            for a, x in t.items(): pw += [dict(alpha=a, world_type=n, estimate=n in short, **dict(flat(r))) for r in x['rows']]
            for s, a in (('HV1-M', .05), ('HVG (no slot)', .025), ('a source', .0125)):
                r = t[a]['rows']; q = P.THRESHOLD[a]; g = {'HV1-M': 'HV1-M, R 0', 'a source': 'source, R 0'}.get(s); money = t[a]['mde80']['money']; ks = ('full', 'full_with_elond') if s == 'HV1-M' else ('full',)
                both = {} if s == 'a source' else dict(with_the_return_harm_bound={sd: dict({f'{k}_{c}': P.at_ir(r, q, lambda y: y['money'][sd][k], sc) for c, sc in (('at_ir', 'ir'), ('at_ir_null', 'ir_null')) for k in ks}, mde80=m) for sd, m in money.items()})      # the full rule of a money record, per tracking SD
                thr.append(dict(record=s, alpha=a, threshold=q, world_type=n, largest_ir=t[a]['largest_ir'], **{f'{k}_{c}': P.at_ir(r, q, f, sc) for c, sc in (('at_ir', 'ir'), ('at_ir_null', 'ir_null')) for k, f in (('bare', lambda y: y['bare']), ('full', lambda y: y['full']), ('full_with_elond', lambda y: y['full_with_elond'][g]))[:3 if g else 2]}, mde80=t[a]['mde80']['full'], mde80_with_elond=t[a]['mde80']['full_with_elond'][g] if g else None, **both))
            r = t[.025]['rows']; hvg[n] = dict(power_full_at_ir_null_2=P.at_ir(r, 2., lambda y: y['full'], 'ir_null'), power_full_at_ir_2=P.at_ir(r, 2., lambda y: y['full']), power_full_at_ir_null_2_with_the_return_harm_bound={sd: P.at_ir(r, 2., lambda y: y['money'][sd]['full'], 'ir_null') for sd in t[.025]['mde80']['money']}, false_kill=next(y['kill_730'] for y in r if y['ir_null'] == 0))
        pools = [dict(dependence=P.CELLS[int(c)][0], correlation=P.CELLS[int(c)][1], estimate=r['worlds'] < min(MIN_SIZE, self.cn['pool']), **dict(flat(r))) for c, u in sorted(pl['pool'].items()) for r in P.pool_table(u, {a: np.array(self.cal[N.akey(a)]['final']) for a in N.ALPHAS})]
        orders = [r for _, u in sorted(pl['orders'].items(), key=lambda q: int(q[0])) for r in json.loads(str(u['rows']))]; z = P.LEVELS.index(0.)
        off = {n: {N.akey(a): float((u['off'][:, j] < S.K).mean()) for j, a in enumerate(P.PLAN_ALPHAS)} for n, u in pl['plan'].items()}; again = {n: {N.akey(a): float((u['bare'][:, z, j] < S.K).mean()) for j, a in enumerate(P.PLAN_ALPHAS)} for n, u in pl['plan'].items()}
        kp = {N.akey(a): dict(threshold=q, known_variance_power_at_the_threshold=float(S.known_power(q, S.ld_bounds(S.INFO, a))[-1]), known_variance_mde80=S.known_mde80(a)) for a, q in P.THRESHOLD.items()}; sl = {s: dict(q, threshold=P.THRESHOLD[q['alpha']], elond_weight=P.GAMMA[s], elond_bar_first=P.elond_bar(P.GAMMA[s], 0), elond_bar_after_one=P.elond_bar(P.GAMMA[s], 1)) for s, q in P.SLOTS.items()}; sl['TWF']['threshold'] = f"no IR: power of the full rule on its orders >= {P.ORDER_POWER} at its alpha (volatility-day floor, futility and harm kill included); a look with fewer than {P.MIN_ORDERS} orders has no test: it neither promotes nor stops for futility, and the harm kill keeps running"
        j = dict(self.head('L2.F: the forward-plan machinery of batch FW'), records_can_be_promotable=ok, pools=P.POOLS, slots=sl, planned_effect='half the in-sample effect on the long-run scale: 0.5 x fixed-b t x sqrt(365 / days)', thresholds=kp,
                 elond=dict(initial_wealth=P.WEALTH, weights=P.GAMMA, later_records='0.10 / (j (j + 1)) for the j-th slot-holding record of a later file', sum_of_the_weights=sum(P.GAMMA.values()) + P.TAIL, bar='1 / (0.05 x weight x (R + 1)), R the v012 records of both pools promoted at an earlier look in calendar time (promotions at the same look do not count)', guarantee=P.ELOND_VALID, e_value="the record's Wang-Ramdas t e-process (c 100) in the promotion direction at the look itself", bars=P.BARS, comparison={'1 / (t (t + 1))': [1 / (P.WEALTH / (t * (t + 1))) for t in range(1, 6)], '6 / (pi^2 t^2)': [1 / (P.WEALTH * 6 / (math.pi ** 2 * t * t)) for t in range(1, 6)], 'five equal weights of 0.18': [1 / (P.WEALTH * .18)] * 5}),
                 recycling=dict(rule='slot alpha x m / (m - r) from the look of the promotion on (that look included), m the made records of the pool, r its promoted ones', sources_levels={str(m): [P.recycled(.0125, m, r) for r in range(m)] for m in (1, 2, 3, 4)}), boundaries={k: v['final'] for k, v in self.cal.items()}, look_days=S.LOOKS, scale_factors={k: v['factor'] for k, v in self.cal.items()}, long_run=self.abc,
                 promotion='first look from day 196 on, after the first top-decile volatility day and not before 2027-06-27, with t at or above the boundary of the current level and the e-value at or above e-LOND\'s bar; a stop on the same day wins', harm=dict(kill_e=S.KILL_E, from_day=S.MIN_N, c=S.WR_C, return_bound_points=-1., return_bound='records scored on a return difference: HV1-M and the forward-descriptive money records (stop when 365 x (mean + critical value x its standard error) is below -1 point)', return_bound_of_a_source='not applicable: a loss differential has no points a year, so the bound cannot be formed for a source, while the harm e-process with its kill at e >= 20 applies to every record, sources included (a departure from the words of 2.10 and 12, decided by the owner\'s session on the check of C3, 2026-12-23, 19:04:03 UTC, corrected at 19:22:39 UTC). The one-sided 95% upper bound of a source\'s loss differential, mean + critical value x standard error in the loss\'s own unit a day, is stored at each look and shown to nobody before the record has its verdict; it has no consequence', critical_value=self.cv), dense_worlds=self.dense,
                 look3=dict(day=P.BLIND_DAYS, reads='two numbers of days 1-84: the mean of d^2 and the number of non-zero days; never the mean of d or its sign', rule="planned IR x (planned sigma / sigma) against the slot's threshold; fewer than 28 non-zero days: the label stays; TWF has no IR and is refused by this rule: its power again at the measured dispersion and orders a day, >= 0.8; boundaries unchanged", characteristics={n: P.look3_table(u, P.LEVELS, P.PLAN_ALPHAS) for n, u in pl['plan'].items()}),
                 at_the_thresholds=thr, HVG=dict(planned_ir=2., alpha=.025, label='forward-descriptive (unblinded; no slot)', known_variance_power=float(S.known_power(2., S.ld_bounds(S.INFO, .025))[-1]), types=hvg), null_pass_on_the_plan_worlds=again, null_pass_for_a_start_14_days_before_a_grid_date=off, power_tables_that_are_estimates=short, resampled_types_left_out=left, mde80={n: {N.akey(a): x['mde80'] for a, x in t.items()} for n, t in tb.items()})
        return {'L2F.json': jdump(j), 'L2F_power.csv': table(pw or [dict(note='no plan world: cut')]), 'L2F_pools.csv': table(pools or [dict(note='no pool world: cut')]), 'L2F_orders.csv': table(orders or [dict(note='no order world: cut')])}

def flat(x, pre=''):
    """[(name, value)] of a nested dictionary"""
    out = []
    for k, v in x.items(): out += flat(v, f'{pre}{k}|') if isinstance(v, dict) else [(f'{pre}{k}', v)]
    return out

def run(d):
    """the run of the folder d; an error before the run's own error handling (READY.json missing or unreadable) is written to ERROR.txt too"""
    try: o = Run(d)
    except Exception: return failed(os.path.abspath(d))
    return o.main()

# ------------------------------------------------------------------ READY.json
def seeds():
    f = lambda a: {'parametric worlds without zero days (type 1)': W.table_seed(a, W.W_PAR), 'block sign-flip worlds (type 2)': W.table_seed(a, W.W_SF), 'zero-inflated synthetic and parametric worlds (type 5)': W.table_seed(a, W.W_ZI)}
    return {'L2.N (a = 4)': f(W.A_NULL), 'L2.F (a = 5)': f(W.A_PLAN), 'spawn_key': '(purpose, cell, world); purposes: 0 one record, 1 five records, 2 orders (cells 0-1 the days of the orders, 2-3 their losses, 4-5 the volatility day; normal and t(4) law)'}

def ready(d, mode):
    import lib_stats as LS
    LS.fixedb_table('bartlett', .1)
    if not os.path.exists(W.SERIES): W.series_build()
    if not os.path.exists(N.BOUNDS): N.bounds_build()
    cn = dict(full=FULL, smoke=SMOKE, test=TEST)[mode]; files = {f: sha(os.path.join(HERE, f)) for f in CODE + INPUTS}; U = base_units(cn); est = {}
    for u in (u for p in U.values() for u in p): k = u[1].split('|')[0]; est[k] = est.get(k, 0.) + u[3] * EST_S[k] / 3600.
    r = dict(component='C3', what='L2.N and L2.F', mode=mode, written_utc=utc(), command=f'bash {os.path.join(DEV, "run_full.sh")}', counts=cn, units={k: len(v) for k, v in U.items()}, workers=WORKERS, budget_core_hours=BUDGET_H, est_cpu_secs_per_world=EST_S, estimate_core_hours={k: round(v, 3) for k, v in est.items()}, estimate_core_hours_total=round(sum(est.values()), 2), needs='no output of another component', seeds=seeds(), files=files)
    os.makedirs(d, exist_ok=True); write_atomic(os.path.join(d, 'READY.json'), jdump(r)); print(f"[C3] READY.json written to {d}: {sum(r['units'].values())} units, estimate {r['estimate_core_hours_total']} core-hours"); return r

def compare(a, b):
    same = {}; regs = []
    for f in (*OUT_N, *OUT_F, *SHAS):
        x, y = (os.path.join(q, 'out', f) for q in (a, b)); u, v = sha(x), sha(y)
        if f.endswith('.json') and u != v:                                        # the time stamp of a cut is the one field that may differ
            m, n = (json.load(open(q, encoding='utf-8')) for q in (x, y))
            for q in (m, n):
                for c in q['cuts']: c.pop('utc')
            same[f] = m == n
        else: same[f] = u == v
    ok = [all(l.split()[0] == sha(os.path.join(q, 'out', os.path.basename(l.split()[1]))) for s in SHAS for l in open(os.path.join(q, 'out', s), encoding='utf-8')) for q in (a, b)]; sts = lambda q: sorted((json.loads(l)['name'], json.loads(l).get('status')) for l in open(os.path.join(q, 'trials.jsonl'), encoding='utf-8')); regs = [sts(q) for q in (a, b)]
    print(f'[C3] compare: equal {same}; the hash files hold: {ok}; registrations {[sum(s == "registered" for _, s in r) for r in regs]}, the status lines {"equal" if regs[0] == regs[1] else "DIFFERENT"}'); return 0 if all(same.values()) and all(ok) and regs[0] == regs[1] and sum(s == 'registered' for _, s in regs[0]) == len(TRIALS) else 1

if __name__ == '__main__':
    m = sys.argv[1] if len(sys.argv) > 1 else ''
    if m == 'prepare': ready(DEV, 'full')
    elif m == 'prepare-test': ready(os.path.abspath(sys.argv[2]), 'test')
    elif m == 'prepare-smoke': ready(os.path.abspath(sys.argv[2]), 'smoke')
    elif m == 'run': sys.exit(run(sys.argv[2]))
    elif m == 'compare': sys.exit(compare(sys.argv[2], sys.argv[3]))
    else: print(__doc__)
