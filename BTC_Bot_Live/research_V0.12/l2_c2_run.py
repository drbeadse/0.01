"""L2.P, component C2 of batch L2 (PREREG-2 section 3): the runner of the power table and the power gate.

  python3 l2_c2_run.py prepare           writes cache/c2/sr_*.npy (if missing) and cache/dev/C2/READY.json (hashes of every code and input file, counts)
  python3 l2_c2_run.py prepare-test D     the same for a throw-away folder D (tiny world counts; outputs and register inside D; L2.C's smoke outputs)
  python3 l2_c2_run.py prepare-smoke D    the same at the smoke run's counts
  python3 l2_c2_run.py run D              the run of the folder D; started only by run_full.sh, which holds the lock of D
  python3 l2_c2_run.py compare A B        compares the outputs of two folders (rows with run times excluded); exit 0 when equal

Order: the hashes of READY.json (exit 4 when one differs) and L2.C's finished outputs (exit 5 when C1 has not finished; exit 4 when they are not the
files C1 wrote) are checked, every value of L2.C that the evaluation needs is read once, the run is registered once, then the worlds run in at most 3
single-thread worker processes: the harvest arms, CMQ, CMR, TFB, TFR, each at its minimum number of worlds; then rounds of 400 more in the cells within
2 SE of 0.5 while an arm's binding power is (L2.B), until no cell asks for more (at 2,000 worlds a cell asks no more). Every unit writes one checkpoint
file and one line of progress.txt; a restart skips the finished units, and the cells of every added round are stored, so the outputs do not depend on
the order of work or on restarts. A throw-away or smoke folder uses 2 workers. Budget 30 core-hours: when the next unit would exceed it, L2.B's rule (b)
applies by itself and is written to progress.txt, cuts.json (with the names of the units that did not start) and the table; after a cut of the minimum
pass no world is added anywhere, and the run ends with what was reached. The budget counts the CPU time of every process of every start (spent.json, written
every ten seconds), so the work that a kill threw away is counted too; 0.5% of it is kept for the evaluation after the last unit."""
import os, sys
START = sum(os.times()[:4])                                                    # the CPU seconds of this process before the runner's own work
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import csv, ctypes, hashlib, io, itertools, json, multiprocessing as mp, signal, time, traceback
from multiprocessing.connection import wait

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import l2_c1_run as C1, l2_c1_worlds as W, l2_c1_gates as G, l2_c2_worlds as P, l2_c2_harvest as H, l2_c2_frames as FR, l2_c2_gates as K, l2_c2_tables as T
from l2_c1_run import utc, sha, write_atomic, jdump, table

DEV = os.path.join(HERE, 'cache', 'dev', 'C2'); NAME = 'L2.P power table and power gate'; WORKERS = 3; BUDGET_H = 30.
TICK = 10.; RESERVE = .005; KEYS = H.ARMS + ('CMQ', 'CMR', 'TFB', 'TFR')                                    # the order of work; the slowest family last
def minimum(n, hw, w0): return {k: {t: hw if t == 'HW' else (w0 if (k, t) == ('TFB', 'W0') else n) for t in K.SETS[k]} for k in KEYS}
FULL = dict(worlds=minimum(400, 1000, 1000), step=400, cap=2000, twf=20000)      # worlds per cell. 400: minute-level replays; 1,000: daily statistics without one (HW) and TFB's W0
SMOKE = dict(worlds=minimum(24, 24, 24), step=24, cap=48, twf=2000); SMOKE['worlds']['TFR'] = dict(PW=8, HW=24)
TEST = dict(worlds=minimum(2, 2, 2), step=2, cap=4, twf=200, forced_rounds=[dict(TFB=[('PW', 0, 2, 4), ('PW', 7, 2, 4), ('W0', 0, 2, 4)], HV1=[('PW', 3, 2, 4), ('SR', 0, 2, 4)]), dict(TFB=[('PW', 4, 2, 4)], HV1=[('PW', 5, 2, 4)], MV1=[('PW', 1, 2, 4)])])
EST_S = {**{f'{a}|{t}': v for a in H.ARMS for t, v in (('PW', .33), ('SR', .20))}, 'CMQ|PW': .45, 'CMQ|SR': .27, 'CMQ|W0': .82, 'CMR|PW': .54, 'CMR|SR': .42, 'CMR|W0': .90, 'TFB|PW': .32, 'TFB|W0': .62, 'TFR|PW': 3.4, 'TFR|HW': 1.0, 'TWF|draws': .001}      # CPU seconds per world before any unit has run
# the frozen engine: lib_engine loads reverse_bot_v7, and each version loads the one before it (third check of C3; decision of the owner's session of 20:51 UTC)
FROZEN = tuple(f'../frozen/reverse_bot_v{i}.py' for i in range(7, 1, -1))
CODE = ('l2_c2_worlds.py', 'l2_c2_harvest.py', 'l2_c2_frames.py', 'l2_c2_gates.py', 'l2_c2_tables.py', 'l2_c2_run.py', 'l2_c1_worlds.py', 'l2_c1_stats.py', 'l2_c1_harvest.py', 'l2_c1_frames.py', 'l2_c1_gates.py', 'l2_c1_run.py', 'l2_c0_var_sr.py', 'l2_inventory.py', 'lib.py', 'lib_stats.py', 'lib_engine.py', 'lib_power.py', *FROZEN, 'cache/dev/C2/run_full.sh')
INPUTS = ('PREREG.md', 'out/prereg.sha256', 'out/var_sr.csv', 'out/var_sr.json', 'out/var_sr.sha256', 'cache/c1/levels.json', 'cache/fixedb_cv.json', 'cache/c2/sr_abs.npy', 'cache/c2/sr_traded.npy', 'cache/app_snapshot/trials.py', 'out/app_snapshot.sha256', 'out/env.json', 'out/v011_register.sha256')
OUTFILES = ('power.csv',); SHAFILE = 'power.sha256'
def key(k, t): return f'{k}|{t}'

# ------------------------------------------------------------------ units
def chunks(k, t, todo, secs, tag=''):
    """units of about `secs` seconds of CPU from the list of (cell, world)"""
    n = max(1, int(secs / EST_S[key(k, t)])); n = max(12, n - n % 12) if t == 'PW' and n >= 12 else n; return [(f'{k}_{t}{tag}_{a:05d}', key(k, t), tuple(todo[a:a + n]), len(todo[a:a + n])) for a in range(0, len(todo), n)]

def base_units(cn, secs):
    """the minimum number of worlds of every arm or family: the cells of PW advance together, so a cut leaves them even"""
    out = [('TWF_draws', 'TWF|draws', (cn['twf'],), cn['twf'])]
    for k in KEYS:
        for t in T.pw_first(K.SETS[k]): out += chunks(k, t, [(c, w) for w in range(cn['worlds'][k][t]) for c in K.cells_of(t)], secs)
    return out

def round_units(r, plan, secs):
    """the units of round r of added worlds; plan: {key: [(type, cell, from, to)]}"""
    out = []
    for k in KEYS:
        for t in T.pw_first(K.SETS[k]):
            q = [x for x in plan.get(k, ()) if x[0] == t]; m = sorted((w, c) for _, c, a, b in q for w in range(a, b)); out += chunks(k, t, [(c, w) for w, c in m], secs, f'_more{r}')
    return out

def compute(kind, args, ctx):
    k, t = kind.split('|')
    if k == 'TWF': return dict(rows=np.array(json.dumps(K.twf_power(args[0]))))
    ty = K.TY[t]; cw = dict(cells=np.array([c for c, _ in args]), worlds=np.array([w for _, w in args]))
    if k in H.ARMS: mn = W.levels(); r = [H.world(k, ty, c, w, mn) for c, w in args]; X = np.array([x[0] for x in r]); G.finite(f'{k}, {t}: statistics', X); return dict(cw, X=X, cl=np.array([x[1] for x in r]))
    r = [FR.world(k, ty, c, w, ctx['noise']) for c, w in args]; A = dict({q: np.array([x[q] for x in r]) for q in r[0]}, **cw); K.check_unit(k, t, A); return A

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

def c1_outputs(d, test):
    """L2.C's outputs: the folder and {file: hash}. Refused (5) while C1 has not finished, (4) when a file is not the one C1 wrote"""
    done = os.path.join(d, 'DONE.json'); out = os.path.join(d, 'out') if test else os.path.join(HERE, 'out')
    if not os.path.exists(done): raise Refused(5, f'component C1 has not finished ({done} does not exist): L2.P is computed after L2.C')
    q = json.load(open(done, encoding='utf-8'))
    if q.get('exit_status') != 0: raise Refused(5, 'the exit status in the DONE.json of C1 is not 0')
    hs = {os.path.basename(f): h for f, h in q['outputs'].items()}; bad = [f for f in C1.OUTFILES if f not in hs or not os.path.exists(os.path.join(out, f)) or sha(os.path.join(out, f)) != hs[f]]
    if bad: raise Refused(4, f'outputs of C1 are missing or differ from its DONE.json: {bad}')
    return out, {f: hs[f] for f in C1.OUTFILES}

class Run:
    def __init__(self, d):
        self.d = os.path.abspath(d); self.cfg = json.load(open(os.path.join(self.d, 'READY.json'), encoding='utf-8')); self.test = self.cfg['mode'] != 'full'; self.cn = self.cfg['counts']; self.us = self.cfg['unit_seconds']; self.budget = self.cfg['budget_core_hours']; self.nw = min(WORKERS, int(self.cfg['workers'])); self.cuts = []; self.secs = {}; self.own = 0.; self.live = []; self.before = {}; self.sid = f'{utc()} pid {os.getpid()}'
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
            float(x['cpu_secs']); n = u[3] if u[1] == 'TWF|draws' else len(x['worlds']); same = u[1] == 'TWF|draws' or [tuple(q) for q in zip(x['cells'].tolist(), x['worlds'].tolist())] == [tuple(q) for q in u[2]]
        except Exception as e: return None, f'{u[0]} cannot be read ({type(e).__name__}: {e}); delete {p} to have it computed again'
        return (x, None) if n == u[3] and same else (None, f'{u[0]} does not hold its {u[3]} worlds; delete {p} to have it computed again')
    def arrays(self, us):
        """[(unit, arrays)]; a unit that no cut covers must be there, and every file that is there must be readable (owner's session, second check of C1)"""
        out = []; bad = []
        for u in us:
            if self.covered(u) and not self.done(u): continue
            x, e = self.load(u); out += [(u, x)] if e is None else []; bad += [e] if e else []
        if bad: raise RuntimeError(f'{len(bad)} unit(s) that no cut covers are missing or unreadable, nothing is written: ' + '; '.join(bad))
        return out
    def line(self, s):
        with open(os.path.join(self.d, 'progress.txt'), 'a', encoding='utf-8') as f: f.write(f'{utc()} UTC  {s}\n')
        print(f'[C2] {utc()} {s}', flush=True)

    def verify(self):
        """every hash of READY.json, L2.C's finished outputs, and that they are the ones of this run's first start"""
        bad = [f for f, h in self.cfg['files'].items() if not os.path.exists(os.path.join(HERE, f)) or sha(os.path.join(HERE, f)) != h]
        if bad: raise Refused(4, f'{len(bad)} code or input files differ from READY.json: {bad}')
        o, hs = c1_outputs(self.cfg['c1_dir'], self.test); os.makedirs(self.ck, exist_ok=True); p = os.path.join(self.ck, 'c1_pin.json')
        if os.path.exists(p) and json.load(open(p, encoding='utf-8')) != hs: raise Refused(4, 'the outputs of C1 are not the ones this run started with')
        if not os.path.exists(p): write_atomic(p, jdump(hs))
        self.c1h = hs; self.c1 = json.load(open(os.path.join(o, 'L2C.json'), encoding='utf-8'))
        with open(os.path.join(o, 'L2C_harvest_mu0.csv'), encoding='utf-8') as f: self.mu0 = list(csv.DictReader(f))
        p = os.path.join(self.ck, 'cuts.json')
        if os.path.exists(p): self.cuts = json.load(open(p, encoding='utf-8'))
        p = os.path.join(self.ck, 'spent.json')
        if os.path.exists(p): self.before = json.load(open(p, encoding='utf-8'))

    def register(self):
        """one registration before the first world, under the pinned-hash check; a restart finds its key and registers nothing"""
        import lib
        lib.check_env(); lib.check_prereg(); lib.check_snapshot()
        if lib.s3_batch() is not None: raise RuntimeError('S3 is open in this process: L2.P reads no S3 row')
        if self.test: self.reg = lib.Register(os.path.join(self.d, 'trials.jsonl'))
        else: lib.check_register(); self.reg = lib.register()
        if self.test and os.path.abspath(self.reg.T.path) == os.path.abspath(lib.REGISTER): raise RuntimeError('a test run must not use the real register')
        cfg = dict(component='C2', prereg_section='L2.P', counts=self.cn, budget_core_hours=self.budget, seeds=self.cfg['seeds'], files=self.cfg['files'], c1_outputs=self.c1h); code = [os.path.join(HERE, f) for f in CODE if f.endswith('.py')]; win = 'synthetic worlds and sign-randomized |r| of 2014-01-01..2025-12-08 (no market outcome)'
        self.key = lib.Register.make_key(dict(cfg, family='deterministic', name=NAME), win, code)
        if self.reg.known(self.key): self.line(f'registered before as {self.key[:16]}: not registered again'); return
        k = lib.begin_run('deterministic', NAME, cfg, win, code, prereg=lib.prereg_id('L2.P'), kind='test', T=self.reg.T, mode='on').key
        if k != self.key: raise RuntimeError('the key of the registration is not the key computed beforehand')
        self.line(f'registered as {k[:16]} (family deterministic, committed= the pinned-hash check) before the first world')

    # ---- the scheduler
    def est(self, u): s = self.secs.get(u[1]); return u[3] * (s[0] / s[1] if s and s[1] else self.cfg['est_cpu_secs_per_world'][u[1]])
    def spent(self):
        """the CPU seconds of this start: this process, its finished workers and the running ones"""
        return sum(os.times()[:4]) - START + sum(cpu_of(p) for p in self.live)
    def used(self):
        """core-hours of all starts: what every start spent, lost units and evaluations included; at least what the finished units took"""
        return max(sum(self.before.values()) + self.spent(), sum(s[0] for s in self.secs.values())) / 3600.
    def note_spent(self): write_atomic(os.path.join(self.ck, 'spent.json'), jdump({**self.before, self.sid: round(self.spent(), 2)}))
    def count(self, us):
        for u in us:
            if self.done(u):
                x, e = self.load(u)
                if e: raise RuntimeError(f'a finished unit of an earlier start: {e}')
                s = self.secs.setdefault(u[1], [0., 0]); s[0] += float(x['cpu_secs']); s[1] += u[3]

    def cut(self, tag, what, units):
        """the cut of one pass, once: what did not start, by name and in words"""
        if self.was_cut(tag): return
        n = {}
        for u in units: x = n.setdefault(u[1].replace('|', ' on '), [0, 0]); x[0] += 1; x[1] += u[3]
        what += '. Not started: ' + ', '.join(f'{k} {a} units ({b} worlds)' for k, (a, b) in n.items())
        self.cuts.append(dict(rule='b', tag=tag, utc=utc(), what=what, units=[u[0] for u in units])); write_atomic(os.path.join(self.ck, 'cuts.json'), jdump(self.cuts)); self.line(f'CUT, L2.B rule (b): {what}')

    def run_units(self, us, tag, earlier=()):
        """run the units not yet done. When the next one would exceed the budget, no further unit of this pass starts. A unit that had started before a cut and was
        lost by a kill is computed at the next start, so the worlds are those of an uninterrupted run"""
        every = [*earlier, *us]; n = len(every); fin = sum(self.done(u) for u in every); todo = [u for u in us if not self.done(u) and not self.covered(u)]; cx = mp.get_context('fork'); ctx = dict(noise=self.c1['hw_noise']['sd']); W_ = []; got = 0.
        for _ in range(min(self.nw, len(todo))): a, b = cx.Pipe(); p = cx.Process(target=worker, args=(b,), daemon=True); p.start(); b.close(); W_.append([a, p, None]); self.live.append(p.pid)
        flying = {}
        def next_unit():
            if not todo: return None
            ready = self.used() - max(0., sum(cpu_of(p) for p in self.live) - got) / 3600.      # without the part of the running units, whose whole estimate is added
            if not self.was_cut(tag) and ready + (sum(self.est(x) for x in flying.values()) + self.est(todo[0])) / 3600. > self.budget * (1. - RESERVE):
                self.cut(tag, f'the {"added" if tag == "more" else "minimum"} worlds stop at {self.used():.3f} of {self.budget:g} core-hours with {len(todo)} units not started: ' + ('an arm whose binding power is still within 2 SE of 0.5 is an estimate' if tag == 'more' else 'an arm short of its minimum uses the parametric grid alone at the worlds reached, and is an estimate if its power is then within 2 SE of 0.5 or if a cell of the grid has no world; no world is added to any arm'), todo); todo.clear(); return None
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
                u = flying.pop(name); s = self.secs.setdefault(u[1], [0., 0]); s[0] += cpu; s[1] += u[3]; got += cpu; fin += 1; self.line(f'unit {name} done: {fin} of {n} units, {self.used():.3f} core-hours used (this unit {cpu:.0f} s of CPU, {wall:.0f} s)'); give(w)
            self.note_spent()
        for w in W_:
            w[1].join(30)
            if not w[1].is_alive(): self.live.remove(w[1].pid)                     # its CPU time is now in os.times() of this process
        self.note_spent()

    def store(self, us):
        """{(arm or family, world type): arrays of the finished units}, sorted by cell and world, so that they do not depend on the order of work"""
        g = {}; twf = None
        for u, x in self.arrays(us):
            if u[1] == 'TWF|draws': twf = json.loads(str(x['rows'])); continue
            g.setdefault(tuple(u[1].split('|')), []).append({k: v for k, v in x.items() if k != 'cpu_secs'})
        out = {}
        for k, r in g.items(): a = {q: np.concatenate([x[q] for x in r]) for q in r[0]}; o = np.lexsort((a['worlds'], a['cells'])); out[k] = {q: v[o] for q, v in a.items()}
        return out, twf

    # ---- the whole run
    def main(self):
        if os.path.exists(os.path.join(self.d, 'DONE.json')): print('[C2] DONE.json exists: the run is finished, nothing is started'); return 0
        try: self.verify()
        except Refused as e: print(f'[C2] refused: {e}', flush=True); return e.status
        err = os.path.join(self.d, 'ERROR.txt'); os.makedirs(self.out, exist_ok=True)
        if os.path.exists(err): os.replace(err, err + '.earlier')                 # this start continues; ERROR.txt always belongs to the last start
        try:
            if not self.test and any(os.path.exists(os.path.join(self.out, f)) for f in OUTFILES + (SHAFILE,)) and not os.path.exists(os.path.join(self.ck, 'writing')): raise RuntimeError('out/power.csv exists and is not of this run: L2.P runs once')
            self.inputs(); self.register(); us = base_units(self.cn, self.us); self.count(us); self.line(f'start: {sum(self.done(u) for u in us)} of {len(us)} units already done, {self.used():.3f} core-hours used; at most {self.nw} workers'); self.run_units(us, 'minimum')
            self.write(self.added(us)); return 0
        except Exception:
            try: self.note_spent()
            except OSError: pass
            return C1.failed(self.d)

    def inputs(self):
        """what the evaluation needs beside the worlds, read before the first world: a value that L2.C's result lacks stops the run here and not after its last world"""
        import l2_c0_var_sr as C0
        C0.bars(); self.inp = T.Inputs(self.c1, K.bars_table()); self.inp.check(self.mu0); self.lots = H.lot_table(W.levels())

    def added(self, us):
        """the rounds of added worlds (L2.B): each asks which cells need 400 more, after the worlds of the round before, and the first round that asks for none is the last. Every
        round adds worlds below the cap of 2,000, so the loop ends by itself; a cut of the budget ends it earlier. Returns the units of all passes"""
        self.rounds = []
        if self.was_cut('minimum'): self.line('the minimum pass was cut: no world is added to any arm'); return us
        for r in itertools.count(1):
            p = os.path.join(self.ck, f'round_{r}.json')
            if os.path.exists(p): plan = json.load(open(p, encoding='utf-8'))
            else:
                plan = T.more(self.analyse(us, False)[0], None, self.cn['step'], self.cn['cap'])
                if self.cfg['mode'] == 'test' and r <= len(self.cn['forced_rounds']): plan = {**plan, **self.cn['forced_rounds'][r - 1]}      # the restart test must pass through two rounds of added worlds
                write_atomic(p, jdump(plan))
            self.rounds.append(plan)
            if not plan: return us
            q = round_units(r, plan, self.us); self.count(q); self.line(f'round {r} of added worlds: {", ".join(f"{k} ({len(v)} cells)" for k, v in plan.items())}; {len(q)} units'); self.run_units(q, 'more', us); us = us + q
            if any(self.covered(u) for u in q): return us                           # the round that the cut ended, also at a restart: the rounds before it stay in

    def analyse(self, us, full, capped=()):
        t = time.process_time(); s, twf = self.store(us); o = T.analyse(s, self.inp, self.cn['worlds'], twf, self.lots, full, capped, self.was_cut('minimum'), self.cn['cap']); self.own += time.process_time() - t; self.note_spent(); return o, s

    def write(self, us):
        capped = tuple(T.more(self.analyse(us, False)[0], None, self.cn['step'], self.cn['cap'])) if self.cuts else (); o, s = self.analyse(us, True, capped); t = time.process_time(); reads = T.readings(s, self.inp, o); rel = os.path.relpath(self.out, self.d if self.test else HERE).replace(os.sep, '/')
        extra = [dict(kind='input', statistic=f, sha256=h) for f, h in {**{f'out/{f}': h for f, h in self.c1h.items()}, **self.cfg['files']}.items()] + [dict(kind='seed', statistic=k, note=json.dumps(v)) for k, v in self.cfg['seeds'].items()]
        extra += [dict(kind='count', arm=k, world_type=y, worlds=0, worlds_per_cell_min=0, worlds_per_cell_max=0, minimum=self.cn['worlds'][k][y], note='no world: L2.B cut rule (b)') for k in KEYS for y in K.SETS[k] if (k, y) not in s]
        for (k, y), a in s.items(): n = np.bincount(a['cells'], minlength=len(K.cells_of(y))); extra.append(dict(kind='count', arm=k, world_type=y, worlds=int(n.sum()), worlds_per_cell_min=int(n.min()), worlds_per_cell_max=int(n.max()), minimum=self.cn['worlds'][k][y], note=f'cells with added worlds: {int((n > self.cn["worlds"][k][y]).sum())}'))
        extra += [dict(kind='cut', statistic=c['tag'], reason=f"L2.B rule ({c['rule']})", note=c['what']) for c in self.cuts]; self.own += time.process_time() - t
        extra += [dict(kind='runtime', statistic=k, worlds=v[1], cpu_seconds=round(v[0], 1), cpu_seconds_per_world=round(v[0] / max(v[1], 1), 4)) for k, v in self.secs.items()] + [dict(kind='runtime', statistic='evaluation of the rules (this start)', cpu_seconds=round(self.own, 1)), dict(kind='runtime', statistic='together', cpu_seconds=round(self.used() * 3600, 1), note=f'{self.used():.3f} of {self.budget:g} core-hours in {len(self.before) + 1} starts, lost units included; finished {utc()} UTC')]
        text = table(T.rows(o, s, self.c1, self.mu0, reads, extra)); ok, ch = T.k9(text, self.mu0, self.c1, self.inp.bars); bad = [k for k, v in ch.items() if not v]
        if bad: raise RuntimeError(f'power.csv does not pass the checks of K9: {bad}')
        write_atomic(os.path.join(self.ck, 'writing'), utc()); b = text.encode('utf-8'); h = hashlib.sha256(b).hexdigest(); write_atomic(os.path.join(self.out, 'power.csv'), b); write_atomic(os.path.join(self.out, SHAFILE), f'{h}  {rel}/power.csv\n'); lab = {a: r['label'] for a, r in o.arm.items()}
        if not any(r.get('key') == self.key and r.get('status') == 'ran' for r in self.reg.T.rows()): self.reg.update(self.key, 'ran', n=sum(v[1] for k, v in self.secs.items() if k != 'TWF|draws'), note=f'L2.P: {sum(self.done(u) for u in us)} units, cuts {len(self.cuts)}; labels in out/power.csv; no market outcome read; out/{SHAFILE}')
        self.note_spent(); write_atomic(os.path.join(self.d, 'DONE.json'), jdump(dict(utc=utc(), exit_status=0, core_hours=round(self.used(), 4), starts=len(self.before) + 1, units=sum(self.done(u) for u in us), units_planned=len(us), rounds_of_added_worlds=sum(bool(x) for x in self.rounds), outputs={f'{rel}/power.csv': h, f'{rel}/{SHAFILE}': sha(os.path.join(self.out, SHAFILE))}, k9=ch, labels=lab, cuts=self.cuts, register_key=self.key))); self.line(f'DONE: {self.used():.3f} core-hours, {len(self.cuts)} cuts, {rel}/power.csv with {SHAFILE}')

def run(d):
    """the run of the folder d; an error before the run's own error handling (READY.json missing or unreadable) is written to ERROR.txt too"""
    try: o = Run(d)
    except Exception: return C1.failed(os.path.abspath(d))
    return o.main()

# ------------------------------------------------------------------ READY.json
def seeds():
    out = {k: {t: P.seed(k, K.TY[t]) for t in K.SETS[k]} for k in KEYS}; out['TFR']['HW members (type 9)'] = [W.table_seed(P.idx('TFR', j), P.W_HW + 5) for j in range(5)]; out['TWF'] = {'per-fill draws (type 1)': P.seed('TWF', P.W_PW)}; out['spawn_key'] = '(purpose, cell, world)'; return out

def ready(d, mode):
    import lib_stats as LS
    LS.fixedb_table('bartlett', .1); W.levels()
    if not all(os.path.exists(p) for p in (P.SR_ABS, P.SR_TR)): P.sr_build()
    cn = dict(full=FULL, smoke=SMOKE, test=TEST)[mode]; secs = dict(full=100., smoke=40., test=1.)[mode]; files = {f: sha(os.path.join(HERE, f)) for f in CODE + INPUTS}; c1 = C1.DEV if mode == 'full' else os.path.join(C1.DEV, 'smoke'); us = base_units(cn, secs); est = {}
    for u in us: est[u[1]] = est.get(u[1], 0.) + u[3] * EST_S[u[1]] / 3600.
    r = dict(component='C2', what=NAME, mode=mode, written_utc=utc(), command=f'bash {os.path.join(DEV, "run_full.sh")}', counts=cn, unit_seconds=secs, units=len(us), workers=WORKERS if mode == 'full' else 2, budget_core_hours=BUDGET_H, est_cpu_secs_per_world=EST_S, estimate_core_hours={k: round(v, 3) for k, v in est.items()}, estimate_core_hours_total=round(sum(est.values()), 2), c1_dir=c1, needs='the DONE.json of C1 with exit status 0; its outputs are checked against the hashes in it and pinned at the first start', seeds=seeds(), files=files)
    os.makedirs(d, exist_ok=True); write_atomic(os.path.join(d, 'READY.json'), jdump(r)); print(f"[C2] READY.json written to {d}: {len(us)} units, estimate {r['estimate_core_hours_total']} core-hours at the minimum counts"); return r

def body(p):
    """power.csv without the rows that hold run times"""
    with open(p, encoding='utf-8') as f: return [r for r in csv.reader(f) if r[0] != 'runtime']

def compare(a, b):
    x, y = (os.path.join(q, 'out', 'power.csv') for q in (a, b)); u, v = body(x), body(y); same = u == v; hs = [open(os.path.join(q, 'out', SHAFILE), encoding='utf-8').read().split()[0] == sha(os.path.join(q, 'out', 'power.csv')) for q in (a, b)]; r = [sum(1 for l in open(os.path.join(q, 'trials.jsonl'), encoding='utf-8') if json.loads(l).get('status') == 'registered') for q in (a, b)]
    print(f'[C2] compare: power.csv {"equal" if same else "DIFFERENT"} in {len(u)} rows (the rows with run times are excluded); its hash matches power.sha256: {hs}; registrations {r}'); return 0 if same and all(hs) and r == [1, 1] else 1

if __name__ == '__main__':
    m = sys.argv[1] if len(sys.argv) > 1 else ''
    if m == 'prepare': ready(DEV, 'full')
    elif m == 'prepare-test': ready(os.path.abspath(sys.argv[2]), 'test')
    elif m == 'prepare-smoke': ready(os.path.abspath(sys.argv[2]), 'smoke')
    elif m == 'run': sys.exit(run(sys.argv[2]))
    elif m == 'compare': sys.exit(compare(sys.argv[2], sys.argv[3]))
    else: print(__doc__)
