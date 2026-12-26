"""L2.C, component C1 of batch L2 (PREREG-2 section 3): the runner of the calibration and size studies.

  python3 l2_c1_run.py prepare           writes cache/c1/levels.json and cache/dev/C1/READY.json (hashes of every code and input file, world counts)
  python3 l2_c1_run.py prepare-test D     the same for a throw-away folder D (tiny world counts, outputs and register inside D)
  python3 l2_c1_run.py prepare-smoke D    the same at the smoke run's counts
  python3 l2_c1_run.py run D              the run of the folder D; started only by run_full.sh, which holds the lock of D
  python3 l2_c1_run.py compare A B        compares the outputs of two folders (the runtime file excluded); exit 0 when equal

Order: the hashes of READY.json are checked (exit 4 when one differs), the run is registered once (before its first world), then the units run
in at most 3 single-thread worker processes: the harvest worlds (a = 3), the contamination discount (a = 1), the frame worlds (a = 2) and, from their
stored statistics, the program worlds (a = 1). Every unit writes one checkpoint file (temporary name, then rename) and one line of
progress.txt; a restart skips the finished units. The final step reads every unit again and stops (ERROR.txt, exit 1, no DONE.json) if one that no
cut covers is missing or unreadable. A unit's worlds depend on their own indices only (l2_c1_worlds.stream), so the
outputs do not depend on the order of work or on restarts. Budget 30 core-hours (L2.B): when the next unit would exceed it, the frame study is cut
first (rule (a): Holm), then the harvest study (rule (d): the arms become estimates); the cut is written to progress.txt, cuts.json and the outputs."""
import os, sys
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import csv, ctypes, glob, hashlib, io, json, math, multiprocessing as mp, signal, time, traceback
from multiprocessing.connection import wait

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_harvest as HV, l2_c1_frames as F, l2_c1_gates as G

DEV = os.path.join(HERE, 'cache', 'dev', 'C1'); NAME = 'L2.C calibration and size studies'
WORKERS = 3; BUDGET_H = 30.
FULL = dict(harvest_driftless=2000, harvest_drift=2000, frames_pw_per_cell=167, frames_w0=2000, frames_hw=2000, program=2000, discount=10000, need=2000)
TEST = dict(harvest_driftless=6, harvest_drift=4, frames_pw_per_cell=1, frames_w0=4, frames_hw=4, program=40, discount=40, need=4)
SMOKE = dict(harvest_driftless=100, harvest_drift=100, frames_pw_per_cell=10, frames_w0=100, frames_hw=100, program=1000, discount=1000, need=100)
SIZE = dict(harvest_driftless=125, harvest_drift=400, frames_pw=36, frames_w0=125, frames_hw=125, program=500, discount=500)      # worlds per unit: about 2 minutes of CPU, so that a unit stays near 5 minutes beside other jobs
SIZE_S = dict(harvest_driftless=25, harvest_drift=50, frames_pw=12, frames_w0=25, frames_hw=25, program=500, discount=500)
SIZE_T = dict(harvest_driftless=2, harvest_drift=2, frames_pw=4, frames_w0=2, frames_hw=2, program=20, discount=20)
EST_S = dict(harvest_driftless=1.00, harvest_drift=.30, frames_pw=3.8, frames_w0=.95, frames_hw=.90, program=.009, discount=.008)           # CPU seconds per world before any unit has run
CODE = ('l2_c1_worlds.py', 'l2_c1_stats.py', 'l2_c1_harvest.py', 'l2_c1_frames.py', 'l2_c1_gates.py', 'l2_c1_run.py', 'l2_c0_var_sr.py', 'lib.py', 'lib_stats.py', 'lib_engine.py', 'lib_power.py', 'cache/dev/C1/run_full.sh')
INPUTS = ('PREREG.md', 'out/prereg.sha256', 'out/var_sr.csv', 'out/var_sr.json', 'out/var_sr.sha256', 'out/L2_accept.json', 'cache/c1/levels.json', 'cache/fixedb_cv.json', 'cache/app_snapshot/trials.py', 'out/env.json', 'out/v011_register.sha256')
WORLDS_OF = dict(harvest='stats', discount='best', frames='cells', program='X')                                             # per kind of unit the array that holds one row per world
OUTFILES = ('L2C_harvest_mu0.csv', 'L2C_harvest_cv.csv', 'L2C_harvest_te.csv', 'L2C_frames.csv', 'L2C_single_tests.csv', 'L2C_null_means.csv', 'L2C_program.csv', 'L2C_discount.json', 'L2C.json', 'L2C_runtime.json')

def utc(): return time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
def sha(p):
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()
def write_atomic(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'wb') as f: f.write(data if isinstance(data, bytes) else data.encode('utf-8')); f.flush(); os.fsync(f.fileno())
    os.replace(p + '.tmp', p)
def clean(x):
    """JSON values: finite numbers rounded to 10 significant digits, NaN as null"""
    if isinstance(x, dict): return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [clean(v) for v in x]
    if isinstance(x, np.ndarray): return clean(x.tolist())
    if isinstance(x, (bool, np.bool_)): return bool(x)
    if isinstance(x, (int, np.integer)): return int(x)
    if isinstance(x, (float, np.floating)): return float(f'{float(x):.10g}') if math.isfinite(x) else None
    return x
def jdump(x): return json.dumps(clean(x), indent=1, ensure_ascii=False) + '\n'
def table(rows):
    cols = []
    for r in rows: cols += [c for c in r if c not in cols]
    f = io.StringIO(); w = csv.writer(f, lineterminator='\n'); w.writerow(cols)
    for r in rows: w.writerow(['' if (v := clean(r.get(c))) is None else ('|'.join(map(str, v)) if isinstance(v, list) else v) for c in cols])
    return f.getvalue()

# ------------------------------------------------------------------ units
def units(cn, sz):
    """[(name, kind, args, worlds)]: the harvest first (rule (d) would cost arms their tests), then the discount, then the frame study"""
    out = []; ch = lambda n, k: [(a, min(a + k, n)) for a in range(0, n, k)]
    for c in range(len(W.CELLS)):
        k = 'harvest_driftless' if c in W.DRIFTLESS else 'harvest_drift'; out += [(f'{k}_c{c:02d}_{a:05d}', k, (c, a, b), b - a) for a, b in ch(cn[k], sz[k])]
    for r in range(len(G.RHOS)): out += [(f'discount_r{r}_{a:05d}', 'discount', (r, a, b), b - a) for a, b in ch(cn['discount'], sz['discount'])]
    pw = [(c, w) for w in range(cn['frames_pw_per_cell']) for c in range(len(W.CELLS))]
    out += [(f'frames_pw_{a:05d}', 'frames_pw', tuple(pw[a:b]), b - a) for a, b in ch(len(pw), sz['frames_pw'])]
    out += [(f'frames_w0_{a:05d}', 'frames_w0', tuple((0, w) for w in range(a, b)), b - a) for a, b in ch(cn['frames_w0'], sz['frames_w0'])]
    out += [(f'frames_hw_{a:05d}', 'frames_hw', tuple((0, w) for w in range(a, b)), b - a) for a, b in ch(cn['frames_hw'], sz['frames_hw'])]; return out

def program_units(cn, sz): return [(f'program_{"null" if k == 0 else "planted"}_{a:05d}', 'program', (k, a, min(a + sz['program'], cn['program'])), min(a + sz['program'], cn['program']) - a) for k in (0, 1) for a in range(0, cn['program'], sz['program'])]

def compute(kind, args, ctx):
    """the arrays of one unit"""
    if kind.startswith('harvest'):
        c, a, b = args; mn = W.levels(); r = [HV.world(c, w, mn) for w in range(a, b)]; return dict(stats=np.array([x[0] for x in r]), lots=np.array([x[1] for x in r]), closed=np.array([x[2] for x in r]))
    if kind == 'discount': r, a, b = args; return dict(best=G.discount_chunk(r, a // ctx['chunk'], ctx['ks'], b - a))
    if kind == 'program': k, a, b = args; L = np.linalg.cholesky(np.array(ctx['corr'])); r = [G.program_world(k, w, L) for w in range(a, b)]; return dict(X=np.array([x[0] for x in r]), C=np.array([x[1] for x in r]), plant=np.array([x[2] for x in r]))
    if kind == 'frames_hw': r = [F.hw_family_world(w, ctx['noise']) for _, w in args]
    else: r = [F.minute_family_world(W.W_PW if kind == 'frames_pw' else W.W_W0, c, w) for c, w in args]
    return dict({k: np.array([x[k] for x in r]) for k in r[0]}, cells=np.array([c for c, _ in args]), worlds=np.array([w for _, w in args]))

def worker(conn):
    """one worker process: it dies with the run that started it, so no unit of a killed run goes on beside a restarted one"""
    try: ctypes.CDLL(None).prctl(1, signal.SIGKILL)                              # PR_SET_PDEATHSIG
    except Exception: pass
    while True:
        m = conn.recv()
        if m is None: return
        name, kind, args, ctx, path = m; t = time.process_time(); t1 = time.time()
        try:
            d = compute(kind, args, ctx); f = io.BytesIO(); np.savez(f, **d, cpu_secs=time.process_time() - t); write_atomic(path, f.getvalue()); conn.send((name, time.process_time() - t, time.time() - t1, None))
        except Exception: conn.send((name, 0., 0., traceback.format_exc()))

class Run:
    def __init__(self, d):
        self.d = os.path.abspath(d); self.cfg = json.load(open(os.path.join(self.d, 'READY.json'), encoding='utf-8')); self.test = self.cfg['mode'] != 'full'; self.cn = self.cfg['counts']; self.sz = self.cfg['unit_sizes']; self.budget = self.cfg['budget_core_hours']
        dg = hashlib.sha256(json.dumps(self.cfg['files'], sort_keys=True).encode()).hexdigest()[:12]; self.ck = os.path.join(self.d, 'ckpt_' + dg); os.makedirs(self.ck, exist_ok=True); self.out = os.path.join(self.d, 'out') if self.test else os.path.join(HERE, 'out'); self.cuts = []; self.pc = {}
        p = os.path.join(self.ck, 'cuts.json')
        if os.path.exists(p): self.cuts = json.load(open(p, encoding='utf-8'))

    def path(self, name): return os.path.join(self.ck, name + '.npz')
    def covered(self, u): return any(u[1].startswith(c['prefix']) for c in self.cuts)
    def load(self, u):
        """(the arrays of a unit, None) or (None, what is wrong with its file)"""
        p = self.path(u[0])
        if not os.path.exists(p): return None, f'{u[0]} is missing'
        try:
            with np.load(p) as z: x = {k: z[k] for k in z.files}
            n = len(x[WORLDS_OF[u[1].split('_')[0]]]); float(x['cpu_secs'])
        except Exception as e: return None, f'{u[0]} cannot be read ({type(e).__name__}: {e}); delete {p} to have it computed again'
        return (x, None) if n == u[3] else (None, f'{u[0]} holds {n} worlds, not {u[3]}; delete {p} to have it computed again')
    def arrays(self, us, keep=True):
        """the arrays of the units us; a unit that no cut covers must be there, and every file that is there must be readable (owner's session, second
        check of C1). keep=False: the check alone"""
        out = []; bad = []
        for u in us:
            if self.covered(u) and not self.done(u): continue
            x, e = self.load(u); out += [x] if keep and e is None else []; bad += [e] if e else []
        if bad: raise RuntimeError(f'{len(bad)} unit(s) that no cut covers are missing or unreadable, nothing is written: ' + '; '.join(bad))
        return out
    def done(self, u): return os.path.exists(self.path(u[0]))
    def line(self, s):
        with open(os.path.join(self.d, 'progress.txt'), 'a', encoding='utf-8') as f: f.write(f'{utc()} UTC  {s}\n')
        print(f'[C1] {utc()} {s}', flush=True)

    def verify(self):
        bad = [f for f, h in self.cfg['files'].items() if not os.path.exists(os.path.join(HERE, f)) or sha(os.path.join(HERE, f)) != h]
        if bad: print(f'[C1] refused: {len(bad)} code or input files differ from READY.json: {bad}', flush=True); sys.exit(4)

    def register(self):
        """one registration before the first world, under the pinned-hash check; a restart finds its key and registers nothing"""
        import lib
        lib.check_env(); lib.check_prereg(); lib.check_snapshot()
        if lib.s3_batch() is not None: raise RuntimeError('S3 is open in this process: L2.C reads no S3 row')
        if self.test: self.reg = lib.Register(os.path.join(self.d, 'trials.jsonl'))
        else: lib.check_register(); self.reg = lib.register()
        if self.test and os.path.abspath(self.reg.T.path) == os.path.abspath(lib.REGISTER): raise RuntimeError('a test run must not use the real register')
        cfg = dict(component='C1', prereg_section='L2.C', counts=self.cn, unit_sizes=self.sz, budget_core_hours=self.budget, seeds=self.cfg['seeds'], files=self.cfg['files']); code = [os.path.join(HERE, f) for f in CODE if f.endswith('.py')]; win = 'synthetic worlds (no market outcome)'
        self.key = lib.Register.make_key(dict(cfg, family='deterministic', name=NAME), win, code)
        if self.reg.known(self.key): self.line(f'registered before as {self.key[:16]}: not registered again'); return
        k = lib.begin_run('deterministic', NAME, cfg, win, code, prereg=lib.prereg_id('L2.C'), kind='test', T=self.reg.T, mode='on').key
        if k != self.key: raise RuntimeError('the key of the registration is not the key computed beforehand')
        self.line(f'registered as {k[:16]} (family deterministic, committed= the pinned-hash check) before the first world')

    # ---- the scheduler
    def est(self, u):
        s = self.secs.get(u[1]); return u[3] * (s[0] / s[1] if s and s[1] else self.cfg['est_cpu_secs_per_world'][u[1]])
    def used(self): return sum(s[0] for s in self.secs.values()) / 3600.
    def load_secs(self, us):
        self.secs = {}
        for u in us:
            if self.done(u):
                x, e = self.load(u)
                if e: raise RuntimeError(f'a finished unit of an earlier start: {e}')
                s = self.secs.setdefault(u[1], [0., 0]); s[0] += float(x['cpu_secs']); s[1] += u[3]

    def cut(self, rule, prefix, what):
        if any(c['prefix'] == prefix for c in self.cuts): return
        self.cuts.append(dict(rule=rule, prefix=prefix, utc=utc(), what=what)); write_atomic(os.path.join(self.ck, 'cuts.json'), jdump(self.cuts)); self.line(f'CUT, L2.B rule ({rule}): {what}')

    def run_units(self, us, ctx, reserve_h=0., extra=0):
        todo = [u for u in us if not self.done(u)]; n = len(us) + extra; fin = sum(self.done(u) for u in us) + extra; cx = mp.get_context('fork'); W_ = []
        for _ in range(min(WORKERS, len(todo))): a, b = cx.Pipe(); p = cx.Process(target=worker, args=(b,), daemon=True); p.start(); b.close(); W_.append([a, p, None])
        flying = {}
        def next_unit():
            while todo:
                u = todo[0]
                if self.covered(u): todo.pop(0); continue
                need = self.used() + sum(self.est(x) for x in flying.values()) / 3600. + self.est(u) / 3600.
                if u[1].startswith('frames') and need + reserve_h > self.budget: self.cut('a', 'frames', f'the frame study stops at {self.used():.2f} core-hours: the families whose study is not complete use Holm'); continue
                if u[1].startswith('harvest') and need > self.budget: self.cut('d', 'harvest', f'the matched-twin and zero-skill study stops at {self.used():.2f} core-hours: the arms whose cells are not complete are estimates'); continue
                return todo.pop(0)
            return None
        def give(w):
            u = next_unit(); w[2] = u
            if u is None: w[0].send(None)
            else: flying[u[0]] = u; w[0].send((*u[:3], ctx, self.path(u[0])))
        for w in W_: give(w)
        while flying:
            for c in wait([w[0] for w in W_ if w[2]]):
                w = next(x for x in W_ if x[0] is c)
                try: name, cpu, wall, err = c.recv()
                except EOFError: raise RuntimeError(f'the worker of unit {w[2][0]} died')
                if err: raise RuntimeError(f'unit {name} failed:\n{err}')
                u = flying.pop(name); s = self.secs.setdefault(u[1], [0., 0]); s[0] += cpu; s[1] += u[3]; fin += 1; self.line(f'unit {name} done: {fin} of {n} units, {self.used():.3f} core-hours used (this unit {cpu:.0f} s of CPU, {wall:.0f} s)'); give(w)
        for w in W_: w[1].join(30)

    # ---- the whole run
    def main(self):
        self.verify(); os.makedirs(self.out, exist_ok=True); err = os.path.join(self.d, 'ERROR.txt')
        if os.path.exists(os.path.join(self.d, 'DONE.json')): print('[C1] DONE.json exists: the run is finished, nothing is started'); return 0
        if os.path.exists(err): os.replace(err, err + '.earlier')                 # this start continues; ERROR.txt always belongs to the last start
        try:
            if not self.test and any(os.path.exists(os.path.join(self.out, f)) for f in OUTFILES) and not os.path.exists(os.path.join(self.ck, 'writing')): raise RuntimeError('an L2C output exists in out/ and is not of this run: L2.C runs once')
            self.t0 = time.time(); self.register(); us = units(self.cn, self.sz); pu = program_units(self.cn, self.sz); self.load_secs(us + pu); nz = os.path.join(self.ck, 'hwcal.json')
            if not os.path.exists(nz): s, g, n = F.hw_noise_sd(); write_atomic(nz, json.dumps(dict(sd=s, oracle_gain=float(g), origins=n)))
            self.hw = json.load(open(nz)); self.line(f'start: {sum(self.done(u) for u in us + pu)} of {len(us) + len(pu)} units already done, {self.used():.3f} core-hours used; at most {WORKERS} workers'); reserve = sum(self.est(u) for u in pu) / 3600.
            self.run_units(us, dict(noise=self.hw['sd'], ks=self.cfg['discount_K']['list'], chunk=self.sz['discount']), reserve, 0)
            self.analyse_1(us); self.run_units(pu, dict(corr=self.corr), 0., len(us)); self.analyse_2(pu); self.write(us + pu)
            return 0
        except Exception: return failed(self.d)

    def stack(self, us, kind):
        """the arrays of the finished units of a kind, in the units' order"""
        r = self.arrays([u for u in us if u[1] == kind]); return {k: np.concatenate([x[k] for x in r]) for k in r[0] if k != 'cpu_secs'} if r else None

    def analyse_1(self, us):
        need = self.cn['need']; res = {}; self.arrays(us, False)
        for c in range(len(W.CELLS)):
            r = self.arrays([u for u in us if u[1].startswith('harvest') and u[2][0] == c])
            if r: res[c] = tuple(np.concatenate([x[k] for x in r]) for k in ('stats', 'lots', 'closed'))
        self.h_mu, self.h_cv, self.h_te, self.h_bind, self.h_ext, self.h_sizes = G.harvest_tables(res, need); lad, st = HV.plan(True); g0 = HV.GATES.index((.25, 14)); ix = [next(i for i, s in enumerate(st) if s[:5] == k) for k in (('hv1', 0, 1000, -1, 'day'), ('hv2_buy', 0, 1000, g0, 'day'), ('hv2_soft', 0, 1000, g0, 'day'), ('mv1', 0, 1000, -1, 'raw'))]
        self.h_corr, self.h_const = G.arm_corr([res[c][0][:, ix, 0] for c in W.DRIFTLESS if c in res]); self.lots = {c: len(res[c][0]) for c in res}; self.complete_h = all(self.lots.get(c, 0) >= need for c in range(len(W.CELLS)))
        import l2_c0_var_sr as C0
        self.bars = {k: float(v) for k, v in seen_bars(C0).items()}; T = dict(PW=self.stack(us, 'frames_pw'), W0=self.stack(us, 'frames_w0'), HW=self.stack(us, 'frames_hw')); self.fr = {}; self.rows_f = []; self.rows_m = []; self.rows_s = []; self.proc = {}; self.worlds_f = {k: (len(v['cells']) if v else 0) for k, v in T.items()}; blocks = [self.h_corr]
        want = dict(CMQ=('PW', 'W0'), CMR=('PW', 'W0'), TFR=('PW', 'HW'), TFB=('PW', 'W0'))
        for fam, types in want.items():
            J = len(G.SPEC[fam]['labels']); null = {}; o = self.fr[fam] = dict(worlds={}, readings={}); cor = []
            for rd, centred in dict(CMR=(('registered', False), ('centred', True)), CMQ=(('registered', True), ('uncentred', False))).get(fam, (('registered', True),)):
                R = o['readings'][rd] = {}; fs = {}
                for ty in types:
                    A = T[ty]
                    if A is None or len(A['cells']) < 2: null[ty] = (dict.fromkeys(('bare_maxt', 'full_maxt', 'bare_pooled', 'full_pooled'), math.nan), False); continue
                    f = fs[ty] = G.Family(fam, A, A['cells'], A['worlds'] % 2, centred); rows = G.study(f, self.bars); R[ty] = self.summary(fam, f, rows, A); self.tidy(fam, rd, ty, rows)
                    if rd == 'registered': null[ty] = (rows[0], len(A['cells']) >= need); cor.append(G.member_corr(f.C, J)); o['worlds'][ty] = len(A['cells']); self.null_means(fam, ty, f, A)
                    if fam == 'TFR' and ty == 'HW':
                        B = {k.replace('TFN_', 'TFR_'): v for k, v in A.items() if k.startswith('TFN_')}; fn = G.Family(fam, B, A['cells'], A['worlds'] % 2, True, base=A); rn = G.study(fn, self.bars, planted=True); rn[0].update(effect=1., delta=.045); R['HW noise construction'] = self.summary(fam, fn, rn, B); self.tidy(fam, rd, 'HW noise construction', rn)
                if fs: rs, ks = G.single_tests(fs); self.rows_s += [dict(family=fam, reading=rd, **x) for x in rs]; o.setdefault('single_tests', {})[rd] = dict(kappa_in_the_worst_world_type=ks, note='printed beside the registered procedure, which binds; the rates are in L2C_single_tests.csv')
            if fam == 'CMR': o['event_weighted_null_mean'] = self.event_weighted(T)
            o['primary'], o['joint_accepted'] = G.primary(fam, null); self.proc[fam] = o['primary']; o['size_check'] = {ty: dict(bare=r[f"bare_{G.SPEC[fam]['joint']}"], full=r[f"full_{G.SPEC[fam]['joint']}"], complete=c) for ty, (r, c) in null.items()}; m = np.mean(cor, 0) if cor else np.full((J, J), .6) + .4 * np.eye(J); o['member_correlation'] = m; blocks.append(m)
            nb = G.NEIGH[fam]; o['f6_keep_normal_at_2.125'] = {G.SPEC[fam]['labels'][j]: G.f6_normal(float(np.mean([m[j, q] for q in nb[j]])), len(nb[j])) for j in range(J)}
            for q, v in o['readings'].items():
                for ty, x in v.items(): x['mde80_primary'] = x['mde80'][o['primary']]
        n = sum(len(b) for b in blocks); K = np.zeros((n, n)); a = 0
        for b in blocks: K[a:a + len(b), a:a + len(b)] = b; a += len(b)
        if not np.isfinite(K).all(): raise RuntimeError('the arm correlation is not finite: a member statistic is constant or missing')
        self.corr = [[float(f'{v:.12g}') for v in r] for r in (K + K.T) / 2 * (1 - 1e-9) + 1e-9 * np.eye(n)]

    def summary(self, fam, f, rows, A):
        lab = G.SPEC[fam]['labels']; e = [r['effect'] for r in rows]; o = dict(worlds=f.n, at_0=rows[0], at_delta_star=next((r for r in rows if r['effect'] == 1.), None), mde80={}, effect_unit=G.DELTA_UNIT[fam], delta_star=G.SPEC[fam]['unit'], block_median=float(np.median(f.block)), undefined_window_means=f.undefined)
        for p in ('maxt', 'holm', 'pooled'):
            o['mde80'][p] = dict(any_member_full={f's3_sigma_{W.SIGMAS[i]}': G.interp(e, [r[f'full_{p}_s3_{i}'] for r in rows], .8) for i in (0, 1)}, member_full={lab[j]: G.interp(e, [min(r[f'full_member_{p}_s3_{i}'][j] for i in (0, 1) if r[f'full_member_{p}_s3_{i}']) for r in rows], .8) for j in range(f.J)}, unit='multiples of delta* (None: not reached at the largest effect of the grid)')
            if G.SPEC[fam]['bar']: o['mde80'][p]['member_with_seen_bar'] = {lab[j]: G.interp(e, [r[f'bar_member_{p}'][j] for r in rows], .8) for j in range(f.J)}
        if fam in ('CMQ', 'CMR'): o['episodes_min'] = dict(p01=float(np.quantile(f.ep, .01)), median=float(np.median(f.ep)))
        if fam == 'CMR': o['events'] = dict(zip(lab, A['CMR_ev'].mean(0).tolist())); o['events_dropped'] = dict(zip(lab, A['CMR_drop'].mean(0).tolist())); o['mean_sigma_rem'] = dict(zip(lab, A['CMR_x'][:, :, 1].mean(0).tolist())); o['se'] = dict(zip(lab, np.sqrt(A['CMR_v']).mean(0).tolist()))
        if fam == 'TFR': o['nonpositive_replaced'] = float(A['TFR_neg'].mean()) if 'TFR_neg' in A else 0.
        return o

    def tidy(self, fam, rd, ty, rows):
        lab = G.SPEC[fam]['labels']
        for r in rows:
            for p in ('maxt', 'holm', 'pooled'):
                b = dict(family=fam, reading=rd, world_type=ty, worlds=r['worlds'], effect_delta_star=r['effect'], effect=r['delta'], procedure=p); v = lambda x: x if x is not None else [None] * len(lab)
                self.rows_f.append(dict(b, member='any', bare_rate=r[f'bare_{p}'], bare_se=r[f'bare_{p}_se'], full_rate=r[f'full_{p}'], full_se=r[f'full_{p}_se'], full_rate_s3_sigma_2_5=r[f'full_{p}_s3_0'], full_rate_s3_sigma_4_0=r[f'full_{p}_s3_1'], full_rate_with_seen_bar=r.get(f'bar_{p}'), full_rate_with_t_of_3=r.get(f't3_{p}')))
                for j, l in enumerate(lab): self.rows_f.append(dict(b, member=l, bare_rate=r[f'bare_member_{p}'][j], full_rate=r[f'full_member_{p}'][j], full_rate_s3_sigma_2_5=v(r[f'full_member_{p}_s3_0'])[j], full_rate_s3_sigma_4_0=v(r[f'full_member_{p}_s3_1'])[j], full_rate_with_seen_bar=r[f'bar_member_{p}'][j] if f'bar_member_{p}' in r else None, full_rate_with_t_of_3=r[f't3_member_{p}'][j] if f't3_member_{p}' in r else None))

    def event_weighted(self, T):
        """CMR's estimate with every event weighted equally (sum of y less its control over the days and phases / number of events, S1i and S2): its mean
        over the driftless null worlds per arm and world type, beside the registered daily average's (owner's session on D-V12-L2-18 (c);
        a reading: nothing else depends on it). The standard error keeps the cells apart"""
        out = {}; lab = G.SPEC['CMR']['labels']
        for ty, cells in (('PW', W.DRIFTLESS), ('W0', (0,))):
            A = T[ty]
            if A is None: continue
            m = np.isin(A['cells'], cells); G.finite(f'CMR: event-weighted means, {ty}', A['CMR_mev'])
            for j, l in enumerate(lab):
                r = dict(family='CMR', member=l, world_type=ty, cell='driftless cells', worlds=int(m.sum()), used='printed only (D-V12-L2-18 (c))')
                for nm, x in (('null_mean', A['CMR_m'][:, j, 0]), ('event_weighted_null_mean', A['CMR_mev'][:, j])):
                    g = [x[A['cells'] == c] for c in cells if (A['cells'] == c).any()]; n = sum(len(y) for y in g); r[nm] = float(sum(y.sum() for y in g) / n); r[nm + '_se'] = math.sqrt(sum(len(y) * y.var(ddof=1) for y in g) / n ** 2) if min(len(y) for y in g) > 1 else None
                self.rows_m.append(r); out.setdefault(l, {})[ty] = dict(event_weighted=r['event_weighted_null_mean'], se=r['event_weighted_null_mean_se'], daily_average=r['null_mean'], daily_average_se=r['null_mean_se'], worlds=r['worlds'], event_weighted_within_0_005_of_zero=abs(r['event_weighted_null_mean']) <= .005)
        return dict(unit='sigma_rem, natural sign', by_member=out, within_0_005_on_every_driftless_world_type=all(x['event_weighted_within_0_005_of_zero'] for v in out.values() for x in v.values()) and all(len(v) == 2 for v in out.values()) if out else None)

    def null_means(self, fam, ty, f, A):
        lab = G.SPEC[fam]['labels']; se = np.sqrt(f.v if fam == 'CMR' else f.v[:, :, 0])
        for c in np.unique(A['cells']):
            m = A['cells'] == c
            for j, l in enumerate(lab): x = f.null_mean[m, j]; e = A['CMR_mev'][m, j] if fam == 'CMR' else None; self.rows_m.append(dict(family=fam, member=l, world_type=ty, cell=int(c), worlds=int(m.sum()), null_mean=float(x.mean()), null_mean_se=float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else None, mean_standard_error_of_one_world=float(se[m, j].mean()), benchmark_loss=None if fam == 'CMR' else float(f.mL[m, j, 0].mean()), used='printed only: CMR is registered uncentred' if fam == 'CMR' else 'subtracted (L2.P centring)', event_weighted_null_mean=float(e.mean()) if e is not None else None, event_weighted_null_mean_se=float(e.std(ddof=1) / math.sqrt(len(e))) if e is not None and len(e) > 1 else None))

    def analyse_2(self, pu):
        kp = {'HV1': self.h_bind['hv1|day']['kappa_low'], 'HV2-buy': self.h_bind['hv2_buy|day']['kappa'], 'HV2-soft': self.h_bind['hv2_soft|day']['kappa']}; X = {}
        for k in ('null', 'planted'): r = self.arrays([u for u in pu if u[0].startswith(f'program_{k}')]); X[k] = tuple(np.concatenate([x[q] for x in r]) for q in ('X', 'C', 'plant'))
        fw = lambda fam, rd: {ty: dict(full_gate_fwer=x['at_0'][f'full_{self.proc[fam]}'], se=x['at_0'][f'full_{self.proc[fam]}_se'], worlds=x['worlds']) for ty, x in self.fr[fam]['readings'][rd].items() if ty != 'HW noise construction'}
        fr = {fam: dict(procedure=self.proc[fam], by_world_type=fw(fam, 'registered'), readings_not_used={rd: fw(fam, rd) for rd in self.fr[fam]['readings'] if rd != 'registered'}) for fam in self.fr}
        self.prog = G.program_study(X['null'], X['planted'], self.proc, dict(HV1=self.bars['HV1'], CMR=self.bars['CMR'], TFB=self.bars['TFB']), kp, fr); self.kappa_used = kp

    def write(self, us):
        self.arrays(us, False); ks = self.cfg['discount_K']['list']; dis = dict(composition=self.cfg['discount_K'], method='D6.3: the null 95th percentile of the best annualized Sharpe ratio (= the best iid t on 365 days) and of the best Newey-West (10 lags) t of K correlated driftless daily series, the largest over the three correlations', by_K={}); ds = {}
        for r in range(len(G.RHOS)): x = [y['best'] for y in self.arrays([u for u in us if u[1] == 'discount' and u[2][0] == r])]; ds[r] = np.concatenate(x)
        for i, k in enumerate(ks): dis['by_K'][str(k)] = dict(best_sr_or_t_q95={f'rho {G.RHOS[r]}': float(np.quantile(ds[r][:, i, 0], .95)) for r in ds}, best_nw10_t_q95={f'rho {G.RHOS[r]}': float(np.quantile(ds[r][:, i, 1], .95)) for r in ds}); q = dis['by_K'][str(k)]; q['discount_t'] = max(q['best_sr_or_t_q95'].values()); q['discount_nw10_t'] = max(q['best_nw10_t_q95'].values())
        dis['runs_per_rho'] = len(ds[0]); dis['primary_K'] = self.cfg['discount_K']['primary']; dis['v011_values'] = 'V0.11: 2.594 at K 145, 2.492 at K 78, Newey-West 2.935 (K 145)'; pr = []
        a, b = dis['by_K']['145']['discount_t'], dis['by_K'][str(dis['primary_K'])]['discount_t']; dis['null_series'] = "V0.11's D6.3 drew its null years from published pairs of real daily series. Section 3 of PREREG-2 allows only parametric worlds in L2.C, so the null years here are PW's: its daily volatility path, common to the K series, times correlated normal shocks. The method is unchanged (K series with the same common factor, the largest value over the three correlations; V0.11 also took the largest over its three pairs); the series is not, so the value at K = 145 differs from V0.11's 2.594 because of the series, not of K"
        dis['the_series_and_the_larger_K_apart'] = dict(v011_series_at_K_145=2.594, pw_series_at_K_145=a, pw_series_at_the_primary_K=b, effect_of_the_series=a - 2.594, effect_of_the_larger_K=b - a)
        for sc in ('as_written', 'tighter'):
            r = self.prog[sc]; pr.append(dict(screen=sc, quantity='program FWER', value=r['program_fwer'], se=r['program_fwer_se'], worlds=r['null_worlds'])); pr += [dict(screen=sc, quantity=f'FWER of {f}', value=v[0], se=v[1], worlds=r['null_worlds']) for f, v in r['family_fwer'].items()]; pr.append(dict(screen=sc, quantity='program FDR (largest of null and planted worlds)', value=r['program_fdr']))
            for ir in G.IRS: q = r[f'ir_{ir}']; pr += [dict(screen=sc, quantity=f'FDR, planted IR {ir}', value=q['fdr'], se=q['fdr_se'], worlds=r['planted_worlds']), dict(screen=sc, quantity=f'power, planted IR {ir}', value=q['power'], worlds=r['planted_worlds'])] + [dict(screen=sc, quantity=f'power of {a}, IR {ir}', value=v) for a, v in q['arm_power'].items()]
        cd = self.prog['conditions']; pr += [dict(screen='condition of the tighter screen', quantity='program FDR above 0.10', value=cd['program_fdr']['value'], exceeded=cd['program_fdr']['exceeded'])] + [dict(screen='condition of the tighter screen', quantity=f'FWER of {f} in the program worlds above 0.05', value=v, exceeded=v > G.ALPHA) for f, v in cd['family_fwer_in_the_program_worlds']['values'].items()]
        pr += [dict(screen='condition of the tighter screen', quantity=f"full-gate FWER of {f} under {q['procedure']} on {ty} above 0.05", value=x['full_gate_fwer'], se=x['se'], worlds=x['worlds'], exceeded=x['full_gate_fwer'] > G.ALPHA) for f, q in cd['frame_family_full_gate_fwer']['families'].items() for ty, x in q['by_world_type'].items()]
        rel = os.path.relpath(self.out, self.d if self.test else HERE).replace(os.sep, '/'); summ = dict(component='C1 = PREREG-2 L2.C', label='all arms in (power gate off)', counts=self.cn, reached=dict(harvest_worlds_per_cell=self.lots, frames=self.worlds_f, program=self.cn['program'], discount_per_rho=len(ds[0])), cuts=self.cuts, seeds=self.cfg['seeds'], seen_bars=self.bars, hw_noise=self.hw, matched_statistics=self.h_bind,
                    matched_statistics_complete=self.complete_h, zero_skill_extremes_pts_yr=self.h_ext, matched_statistics_at_85_and_250_usd=self.h_sizes, hv1_proposal_condition_at_85_usd=G.proposal_centre(self.h_ext, self.complete_h), frame_families=self.fr, program=dict(self.prog, procedures=self.proc, kappa=self.kappa_used, arm_correlation=self.corr, arms=G.ARMS, hv_arms_with_a_constant_null_statistic=[G.ARMS[i] for i in self.h_const]), discount=dict(primary_K=dis['primary_K'], discount_t=dis['by_K'][str(dis['primary_K'])]['discount_t'], discount_nw10_t=dis['by_K'][str(dis['primary_K'])]['discount_nw10_t'], null_series="PW's volatility path (V0.11: published pairs); see L2C_discount.json"),
                    notes=dict(lot_count="N follows section 7's element 9 (the sleeve's own value), as in batch HV; days with N = 0 stay in the mean, as in batch HV, and their share is printed. Beside it, at 85 and 250 USD and the primary fill rule, n_rule 'price': N by price alone (L2.C's text), on the same worlds",
                               cost_rule_at_0_25pct="batch HV centres HV2's cost rule at the 0.25% fee on the zero-skill mean of the primary cost (0% fee and 2 bp a side) in these tables; a centre computed at 0.25% would take the additional cost back out of the statistic",
                               days_that_matter='a day matters when the difference is at least 2e-5 of the sleeve, one cent on the 500 USD sleeve that decides; kappa over the worlds with at least 30 (60) such days in S1i and in S2 is a reading, the registered kappa binds', driftless="mu = 0 is L2.P's formula: the drift of the log return is zero; the price itself drifts up by half its variance", costs='harvest worlds: 0% fee + 2 bp a side on every fill; the daily matched twin is a return formula without a fill and pays nothing', no_difference='a driftless cell in which a statistic is zero in every world says nothing about its power and does not enter the minimum (MV1: SR binds)', kappa='every critical value of a matched statistic, the tighter screen\'s added 3.0 included, is scaled by its kappa'))
        kinds = {k: dict(worlds=v[1], cpu_seconds=round(v[0], 1), cpu_seconds_per_world=round(v[0] / max(v[1], 1), 4)) for k, v in self.secs.items()}; run = dict(core_hours=round(self.used(), 4), budget_core_hours=self.budget, by_kind=kinds, workers=WORKERS, finished_utc=utc(), note='CPU time of the finished units; a restart does not count the lost part of an unfinished unit')
        data = {'L2C_harvest_mu0.csv': table(self.h_mu), 'L2C_harvest_cv.csv': table(self.h_cv), 'L2C_harvest_te.csv': table(self.h_te), 'L2C_frames.csv': table(self.rows_f), 'L2C_single_tests.csv': table(self.rows_s), 'L2C_null_means.csv': table(self.rows_m), 'L2C_program.csv': table(pr), 'L2C_discount.json': jdump(dis), 'L2C.json': jdump(summ), 'L2C_runtime.json': jdump(run)}
        write_atomic(os.path.join(self.ck, 'writing'), utc()); hs = {}
        for f in OUTFILES: b = data[f].encode('utf-8'); write_atomic(os.path.join(self.out, f), b); hs[f] = hashlib.sha256(b).hexdigest()
        write_atomic(os.path.join(self.out, 'L2C.sha256'), ''.join(f'{h}  {rel}/{f}\n' for f, h in hs.items())); p = self.prog
        if not any(r.get('key') == self.key and r.get('status') == 'ran' for r in self.reg.T.rows()): self.reg.update(self.key, 'ran', n=sum(v[1] for v in self.secs.values()), note=f"L2.C: {sum(self.done(u) for u in us)} units, cuts {len(self.cuts)}, tighter screen {p['tighter_screen_applies']}; no market outcome read; out/L2C.sha256")
        write_atomic(os.path.join(self.d, 'DONE.json'), jdump(dict(utc=utc(), exit_status=0, core_hours=round(self.used(), 4), units=sum(self.done(u) for u in us), units_planned=len(us), outputs={f'{rel}/{f}': h for f, h in hs.items()}, cuts=self.cuts, register_key=self.key))); self.line(f'DONE: {self.used():.3f} core-hours, {len(self.cuts)} cuts, outputs in {rel}/ with L2C.sha256')

def failed(d):
    """the traceback of the current error as ERROR.txt of the run folder; exit status 1"""
    e = traceback.format_exc(); write_atomic(os.path.join(d, 'ERROR.txt'), f'{utc()} UTC\n{e}'); print(e, flush=True); return 1

def run(d):
    """the run of the folder d; an error before the run's own error handling (READY.json missing or unreadable) is written to ERROR.txt too"""
    try: o = Run(d)
    except Exception: return failed(os.path.abspath(d))
    return o.main()

def seen_bars(C0):
    """L2's seen bars (2.8), each max(3.8, t_DSR), from out/var_sr.json through C0's reader"""
    b = C0.bars(); return {k: max(3.8, b[k] if not isinstance(b[k], dict) else b[k]['bar']) for k in ('HV1', 'CMR', 'TFB')}

# ------------------------------------------------------------------ READY.json
def discount_K():
    """K of the contamination discount and its composition: every test whose statistic was read on the old vault year (S3). D6.3 counts an opening's tests
    each time the vault was opened"""
    a = json.load(open(os.path.join(HERE, 'out', 'L2_accept.json'), encoding='utf-8'))['s3']['checks']; l2 = sorted(k for k, v in a.items() if v.get('counted_in_k')); n2 = len(l2) + 1; parts = {'openings before V0.11 (D6.3: 9.9.24 28, V0.03 2, V0.05 37, V0.06 11, 9.9.24 28, V0.03 2 and V0.05 37 uncounted repeats)': 145,
         "V0.11's trials (PREREG-2 A-1: 478 trials run by V0.11; nearly every V0.11 batch opened the vault, 29 openings, so each trial counts once)": 478, f"L2's S3-reading identity checks ({', '.join(l2)}; and L2-1 (d), D-V12-L2-1 item 6)": n2, "V0.12's in-sample arms, whose S3 sign is read once each": 17}
    k = sum(parts.values()); low = 145 + 29 + n2 + 17; return dict(primary=k, parts=parts, list=sorted({145, low, k, 1000}), sensitivity={'145': "V0.11's K", str(low): "each of V0.11's 29 openings counted as one test", '1000': 'a round upper value: reruns and readouts of V0.11 counted as well'})

def ready(d, mode):
    import lib_stats as LS
    LS.fixedb_table('bartlett', .1); p = W.LEVELS
    if not os.path.exists(p): W.levels_build(p)
    W.levels(p); cn, sz = dict(full=(FULL, SIZE), smoke=(SMOKE, SIZE_S), test=(TEST, SIZE_T))[mode]; files = {f: sha(os.path.join(HERE, f)) for f in CODE + INPUTS}; us = units(cn, sz) + program_units(cn, sz); est = {}
    for u in us: est[u[1]] = est.get(u[1], 0) + u[3] * EST_S[u[1]] / 3600.
    r = dict(component='C1', what=NAME, mode=mode, written_utc=utc(), command=f'bash {os.path.join(DEV, "run_full.sh")}', counts=cn, unit_sizes=sz, units=len(us), workers=WORKERS, budget_core_hours=BUDGET_H, est_cpu_secs_per_world=EST_S, estimate_core_hours={k: round(v, 3) for k, v in est.items()}, estimate_core_hours_total=round(sum(est.values()), 2),
             seeds={'program calibration and discount (a = 1)': dict(PW=W.table_seed(1, 1)), 'frame-family size studies (a = 2)': dict(PW=W.table_seed(2, 1), W0=W.table_seed(2, 3), HW=W.table_seed(2, 4), HW_members=W.table_seed(2, 9)), 'matched-twin size (a = 3)': dict(PW=W.table_seed(3, 1)), 'spawn_key': '(purpose, cell, world)'}, discount_K=discount_K(), files=files)
    os.makedirs(d, exist_ok=True); write_atomic(os.path.join(d, 'READY.json'), jdump(r)); print(f"[C1] READY.json written to {d}: {len(us)} units, estimate {r['estimate_core_hours_total']} core-hours"); return r

def compare(a, b):
    bad = []; n = 0
    for f in OUTFILES + ('L2C.sha256',):
        x, y = (os.path.join(q, 'out', f) for q in (a, b))
        if f == 'L2C_runtime.json': continue
        if f == 'L2C.sha256': u, v = ([l for l in open(q, encoding='utf-8') if 'runtime' not in l] for q in (x, y)); same = u == v
        else: same = sha(x) == sha(y)
        n += 1
        if not same: bad.append(f)
    r = [sum(1 for l in open(os.path.join(q, 'trials.jsonl'), encoding='utf-8') if json.loads(l).get('status') == 'registered') for q in (a, b)]; print(f'[C1] compare: {n - len(bad)} of {n} output files equal by hash (the runtime file is excluded){"; different: " + ", ".join(bad) if bad else ""}; registrations {r}'); return 0 if not bad and r == [1, 1] else 1

if __name__ == '__main__':
    m = sys.argv[1] if len(sys.argv) > 1 else ''
    if m == 'prepare': ready(DEV, 'full')
    elif m == 'prepare-test': ready(os.path.abspath(sys.argv[2]), 'test')
    elif m == 'prepare-smoke': ready(os.path.abspath(sys.argv[2]), 'smoke')
    elif m == 'run': sys.exit(run(sys.argv[2]))
    elif m == 'compare': sys.exit(compare(sys.argv[2], sys.argv[3]))
    else: print(__doc__)
