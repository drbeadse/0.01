"""research_V0.12: the shared run harness of the batch scripts b_*.py (PREREG.md 2.9, 2.13, 2.14 and section 16, RUN-R).

A batch script declares WHAT it runs (arms, steps, S3 use, dry worlds, outputs) and calls main(); the harness does everything that must be
the same for every batch: the start checks, the permission to touch real data, one run only, the registration of every arm before the run
and its outcome after it, checkpoints and resume, the S3 bracket, hashed outputs, the time log, and the blinding rule of 2.13.

HOW A BATCH IS DECLARED (the whole interface)

    import v12_run as R                                          # first: it sets one thread per process before numpy loads
    ARMS = [R.Arm('X1', 'F-SLEEVE', 'X1 what it tests', block='HV1', config={...}, window=(...)), ...]
    def step_a(ctx): return {...}                                # any picklable value; it is the step's checkpoint
    def finish(ctx, r): return R.Result(files=..., outcomes=..., summary=..., gate=...)      # r = {step id: its value}
    BATCH = R.Batch('HV', b=5, script=__file__, arms=ARMS, steps=[('a', step_a), ...], finish=finish, s3=True, needs=('TF0', 'MV0'),
                    blocked=lambda ctx: None if ctx.gates['TF0']['passed'] else 'not run: data defect', worlds={'W0': R.World(build, gates={...})})
    if __name__ == '__main__': sys.exit(R.main(BATCH))

  arms       a list of Arm, or a function ctx -> list (when an arm depends on ctx.gates). One Arm per register key: every arm and every
             counted variant of 2.9. kind 'test', or 'variant' with a note that starts with 'readout' or 'reading'. retest_of and seen go to
             the registration line, the note to the status line. archived='not run: ...' registers the arm and archives it (it stays counted).
             block: the first word of the PREREG heading that the arm belongs to. planned={family: n} checks the number of keys against 2.9.
  windows    a window is data of the arm (part of its key); the harness does not cut data. S3 is the exception: see ctx.s3.
  steps      [(id, function(ctx))], run in this order, each one a checkpoint. ctx.map(fn, items) makes every item its own checkpoint and uses
             up to --workers processes (at most 2). An interrupted run goes on at the first missing checkpoint.
  s3=True    the batch may read S3, only inside `with ctx.s3('what is read'):`. The first use writes the batch's own vault_open line; the line is
             marked as used when the batch is complete. Outside the block every loader of lib refuses S3. s3=('step', ...) names the only
             steps that may read S3: the line is then marked as used as soon as the last of them has its checkpoint. When S3 has to be
             read again after that (a run after a fix, a damaged checkpoint), the reading gets a further line of its own in the register,
             '<BATCH> reading 2': every opening is counted, no line is used twice.
  needs      batches that must be complete; ctx.gates[name] is their gate.json (a dry run takes World.gates[name] instead).
  blocked    ctx -> None or a reason: with a reason no step runs, every arm is registered and archived with it ('not run: data defect').
  worlds     {name: World(build, gates, about)} for --dry: build(ctx, folder) writes synthetic data once into folder (it lies under cache/tmp, the
             only place that lib's synthetic S3 opening reaches): btc.sqlite becomes lib.store(); cache/ becomes lib.CACHE (also the place
             of I.pkl, F.pkl, trips.pkl, funding_binance.csv, which lib_engine._input_file then reads without the pinned hashes); root/,
             frozen/, dl/ become lib.ROOT, lib.FROZEN, lib.DLCACHE. Real data are out of reach in a dry run, whatever the batch calls.
             v12_worlds.py builds the PW and W0 stores.
  finish     returns Result: files {name.json|csv|txt: dict or list | rows | text}, outcomes {arm id: Outcome}, summary (the lines printed when
             all is written), gate (a dict for later batches), deviations [{id, what, why}] (2.14), late_arms (conditional arms that this
             batch closed: archived only). Files hold statistics only: at most MAX_ROWS rows or list entries each.
  Outcome    Outcome(status, t, n, note), status 'ran', 'passed', 'failed', 'not applicable', or 'archived' with a note that starts with 'not
             run' (an arm that an earlier step of the same run closed). The register has no status 'not applicable' (app/trials.py), so such an
             arm gets 'ran' with a note that starts with 'not applicable'.
  ctx        batch, dry (world name or None), keys {arm id: register key} (pass key=ctx.keys[id] to the guarded functions of lib), gates, r
             (values of the earlier steps), folder (dry data), seed(a, wtype) (2.8), s3(what), map(fn, items), pinned(name) (path of a hashed file of
             out/), workers. discount() gives the S3 discount t of L2.C.

COMMANDS
    python3 -B b_x.py                       the real run. Refused unless out/run_ok_<BATCH>.json holds the SHA-256 of every code file of the batch
    python3 -B b_x.py --dry W0 --to DIR     the same code path on a synthetic world: outputs, checkpoints and a throw-away register under DIR/W0
    python3 -B b_x.py --list                arms, worlds and the code files with their hashes, in the form that run_ok needs (nothing is written)
  options: --workers N (at most 2); dry only: --stop-after STEP (leaves an interrupted run), --keep (keeps the synthetic data);
           --after-fix 'reason': go on after an interrupted run whose code had to change. The old keys are archived (they stay counted), the
           arms get new keys and every step runs again; the old run's vault line is marked as used, so S3 is read again under a further
           line. Without it a changed code file is refused. It is refused itself when the register already holds outcomes of the
           interrupted run: that run was cut off while it was being written, its results stand, and it is completed with its own code.
           A PREREG.md that changed since the start is refused as well.
  exit codes: 0 complete, 1 a step failed (the run can go on later), 2 refused (nothing was run).

out/run_ok_<BATCH>.json = {"batch": "<BATCH>", "files": {"b_x.py": "<sha256>", "v12_run.py": "<sha256>", "lib.py": "<sha256>", ...}}. Only the owner's session
writes it, after the code was checked and committed. No code of this folder writes it.

WHAT IT WRITES. Real run: out/<BATCH>/ (the batch's files, arms.csv, gate.json, deviations.json, runtime.json, <BATCH>.sha256 and, last, DONE.json, which
makes a second run impossible), lines in out/trials.jsonl, checkpoints in cache/v12/<BATCH>/. While the run goes on it prints the names
and the seconds of the steps and nothing else (2.13): what the code prints is kept and an error is written to a file, not shown."""
import sys; sys.dont_write_bytecode = True
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import argparse, ast, contextlib, csv, fcntl, functools, glob, hashlib, io, json, math, pickle, re, resource, shutil, time, traceback
from dataclasses import dataclass, field

T_LOAD = time.time()                               # code files are loaded from here on
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import lib

SEED0 = 20261222                                   # 2.8: seed = SEED0 + 1000 b + a + 100 x world type
W_PW, W_SR, W_W0, W_HW, W_ZERO = 1, 2, 3, 4, 5     # 2.8's world types
MAX_ROWS = 5000                                    # rows of one output table or entries of one list: more would be per-order or per-minute data
MAX_NOTE = 300                                     # app/trials.py cuts longer notes silently
MAX_WORKERS = 2                                    # the machine is shared: never more processes than this, whatever --workers says
GIVEN_UP = 'interrupted run; the code changed before any result was written'      # the note of the keys that --after-fix archives
STATUSES = ('ran', 'passed', 'failed', 'not applicable', 'archived')
_NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.+-]*$')


class Refused(RuntimeError):
    """the run may not start or go on: nothing was run"""

class StepFailed(RuntimeError):
    """a step raised; the details are in a file of the state folder"""


@dataclass
class Arm:
    id: str; family: str; name: str; block: str; config: dict; window: tuple = ()
    kind: str = 'test'; note: str = ''; retest_of: str = None; seen: bool = None; archived: str = None

@dataclass
class Outcome:
    status: str; t: float = None; n: int = None; note: str = ''

@dataclass
class Result:
    files: dict; outcomes: dict; summary: list; gate: dict = field(default_factory=dict); deviations: list = field(default_factory=list); late_arms: list = field(default_factory=list)

@dataclass
class World:
    build: object = None; gates: dict = field(default_factory=dict); about: str = ''

@dataclass
class Batch:
    name: str; b: int; script: str; arms: object; steps: list; finish: object
    about: str = ''; s3: object = False; needs: tuple = (); blocked: object = None; worlds: dict = field(default_factory=dict); planned: dict = None


# ------------------------------------------------------------------ small tools
def utc(): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

def write_atomic(p, data):
    """a temporary name, then rename: a reader or a restart never sees half a file"""
    os.makedirs(os.path.dirname(p), exist_ok=True); tmp = f'{p}.{os.getpid()}.tmp'
    with open(tmp, 'wb') as f: f.write(data if isinstance(data, bytes) else data.encode('utf-8')); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)

def clean(x):
    """JSON values: numbers at 10 significant digits, NaN and infinity as null"""
    if isinstance(x, dict): return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)): return [clean(v) for v in x]
    if isinstance(x, np.ndarray): return clean(x.tolist())
    if isinstance(x, (bool, np.bool_)): return bool(x)
    if isinstance(x, (int, np.integer)): return int(x)
    if isinstance(x, (float, np.floating)): return float(f'{float(x):.10g}') if math.isfinite(x) else None
    return x if x is None or isinstance(x, str) else str(x)

def _too_long(x):
    if isinstance(x, dict): return len(x) > MAX_ROWS or any(_too_long(v) for v in x.values())
    return isinstance(x, (list, tuple, np.ndarray)) and (len(x) > MAX_ROWS or any(_too_long(v) for v in x))

def to_bytes(name, x):
    """an output file as bytes; refuses names outside the batch folder and anything that is longer than a table of statistics"""
    if not _NAME.match(name) or '..' in name: raise ValueError(f'not a file name for the outputs: {name!r}')
    if name.endswith('.json'):
        if _too_long(x): raise ValueError(f'{name}: more than {MAX_ROWS} entries in one list; outputs hold statistics only')
        return (json.dumps(clean(x), indent=1, ensure_ascii=False) + '\n').encode('utf-8')
    if name.endswith('.csv'):
        rows = list(x)
        if len(rows) > MAX_ROWS: raise ValueError(f'{name}: {len(rows)} rows; outputs hold statistics only')
        cols = []
        for r in rows: cols += [c for c in r if c not in cols]
        f = io.StringIO(); w = csv.writer(f, lineterminator='\n'); w.writerow(cols)
        for r in rows: w.writerow(['' if (v := clean(r.get(c))) is None else ('|'.join(map(str, v)) if isinstance(v, list) else v) for c in cols])
        return f.getvalue().encode('utf-8')
    if name.endswith('.txt') and isinstance(x, str) and x.count('\n') <= MAX_ROWS: return x.encode('utf-8')
    raise ValueError(f'{name}: outputs are .json, .csv or short .txt files')

def pinned(name):
    """the path of a file of out/ after its check against the .sha256 file of L2 that lists it (critical values, power.csv, discount)"""
    p = os.path.join(lib.OUT, name); want = None
    for h in sorted(os.listdir(lib.OUT)):
        if h.endswith('.sha256'):
            for f, s in lib.read_hash_file(os.path.join(lib.OUT, h)).items():
                if f in (name, 'out/' + name): want = s
    if want is None or lib.sha256_file(p) != want: raise RuntimeError(f'out/{name} is missing in the .sha256 files or does not match its hash')
    return p

def discount():
    """the t that an S3 number is printed beside (2.3, L2.C): {'t': 3.680, 'nw': 3.864, 'K': 651}"""
    with open(pinned('L2C_discount.json'), encoding='utf-8') as f: d = json.load(f)
    k = str(d['primary_K']); return dict(t=d['by_K'][k]['discount_t'], nw=d['by_K'][k]['discount_nw10_t'], K=int(k))

@functools.lru_cache(maxsize=256)
def _imports(text):
    """the module names that a source text imports; kept by the text itself, because the code list is made again for every arm"""
    m = []
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, ast.Import): m += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module: m.append(n.module)
        elif isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', '')) == 'import_module' and n.args and isinstance(n.args[0], ast.Constant): m.append(str(n.args[0].value))
    return tuple(m)

def code_files(script):
    """the batch script and every research module it imports, directly or through others (also inside functions and by import_module('name')):
    {file name: path}. The bot's modules are pinned separately by out/app_snapshot.sha256"""
    out = {}; todo = [os.path.abspath(script)]
    while todo:
        p = todo.pop()
        if os.path.basename(p) in out: continue
        out[os.path.basename(p)] = p
        with open(p, encoding='utf-8') as f: m = _imports(f.read())
        todo += [q for x in m if os.path.isfile(q := os.path.join(HERE, x.split('.')[0] + '.py'))]
    return dict(sorted(out.items()))

def code_hashes(script): return {k: lib.sha256_file(p) for k, p in code_files(script).items()}
def digest(h): return hashlib.sha256(json.dumps(h, sort_keys=True).encode()).hexdigest()

def check_run_ok(batch, out_dir):
    """the permission for real data: out/run_ok_<BATCH>.json names exactly the batch's code files with their present hashes. Returns the file's
    own SHA-256; raises Refused otherwise"""
    p = os.path.join(out_dir, f'run_ok_{batch.name}.json')
    if not os.path.isfile(p): raise Refused(f'run_ok_{batch.name}.json is missing: the real run waits for the owner\'s session (its file list: --list)')
    try:
        with open(p, encoding='utf-8') as f: doc = json.load(f)
        want = dict(doc['files']); name = doc['batch']
    except (ValueError, KeyError, TypeError) as e: raise Refused(f'run_ok_{batch.name}.json cannot be read ({type(e).__name__})')
    if name != batch.name: raise Refused(f'run_ok_{batch.name}.json is for batch {name!r}')
    have = code_hashes(batch.script)
    bad = [f'missing {k}' for k in sorted(set(have) - set(want))] + [f'unknown {k}' for k in sorted(set(want) - set(have))] + [f'changed {k}' for k in sorted(set(have) & set(want)) if have[k] != want[k]]
    if bad: raise Refused(f'run_ok_{batch.name}.json does not match the code: ' + ', '.join(bad))
    return lib.sha256_file(p)

def read_done(name, out_dir):
    """the gate.json of a complete batch, after every file of out/<name>/ was checked against its hash; None when the batch is not complete"""
    d = os.path.join(out_dir, name); p = os.path.join(d, 'DONE.json')
    if not os.path.isfile(p): return None
    with open(p, encoding='utf-8') as f: done = json.load(f)
    for f_, h in done['files'].items():
        if lib.sha256_file(os.path.join(d, f_)) != h: raise RuntimeError(f'out/{name}/{f_} changed after the run')
    with open(os.path.join(d, 'gate.json'), encoding='utf-8') as f: return json.load(f)


# ------------------------------------------------------------------ where a run reads and writes
class _NoStore:
    """a dry run without a synthetic store: nothing answers"""
    def __getattr__(self, k): raise RuntimeError('dry run: this world has no minute store, and the real one stays closed')

class synthetic_only:
    """inside the block no loader of lib or lib_engine reaches real data: the store, the caches and the folders of real files point into
    `folder` (synthetic fixtures under cache/tmp), downloads are refused, and the engine inputs come from folder/cache alone"""
    def __init__(self, folder): self.f = folder
    def __enter__(self):
        import lib_engine as E
        if not lib.is_fixture(self.f): raise RuntimeError(f'synthetic data must lie under {lib.S3_FIXTURE_DIR}')
        self.E = E; self.old = {n: getattr(lib, n) for n in ('ROOT', 'FROZEN', 'DLCACHE', 'CACHE', '_STORE', 'dl')}; self.inp = E._input_file; self.IN = dict(E._IN)
        for n, d in (('ROOT', 'root'), ('FROZEN', 'frozen'), ('DLCACHE', 'dl'), ('CACHE', 'cache')): os.makedirs(os.path.join(self.f, d), exist_ok=True); setattr(lib, n, os.path.join(self.f, d))
        def no_dl(url, *a, **k): raise RuntimeError('dry run: nothing is downloaded')
        def fixture_input(name):
            p = os.path.join(lib.CACHE, name)
            if not (lib.is_fixture(p) and os.path.isfile(p)): raise RuntimeError(f'dry run: this world has no {name}, and the real engine inputs stay closed')
            return p
        lib.dl = no_dl; E._input_file = fixture_input; E._IN.clear()
        p = os.path.join(self.f, 'btc.sqlite'); lib._STORE = lib.guarded_store(p) if os.path.isfile(p) else _NoStore()
        return self
    def reopen(self):
        """after the world was built"""
        p = os.path.join(self.f, 'btc.sqlite'); lib._STORE = lib.guarded_store(p) if os.path.isfile(p) else _NoStore()
    def __exit__(self, *e):
        with contextlib.suppress(Exception): lib._STORE.close()
        for n, v in self.old.items(): setattr(lib, n, v)
        self.E._input_file = self.inp; self.E._IN.clear(); self.E._IN.update(self.IN); return False

def _inside(p, d): p, d = os.path.realpath(p), os.path.realpath(d); return p == d or p.startswith(d + os.sep)

class Env:
    """real: out/, cache/v12/ and the real register. dry or home (tests): everything under one folder, a throw-away register, no real data"""
    def __init__(self, batch, world, to, home):
        self.real = world is None and home is None; self.need_ok = world is None or home is not None
        if self.real: self.out = lib.OUT; self.state = os.path.join(HERE, 'cache', 'v12', batch.name)
        else:
            base = home or to
            if not base: raise Refused('a dry run needs --to DIR (or V12_DRY_DIR): it never writes under out/')
            base = os.path.abspath(base) if home else os.path.join(os.path.abspath(base), world)
            if _inside(base, lib.ROOT) and not _inside(base, lib.S3_FIXTURE_DIR): raise Refused('--to must lie outside the bot folder (or under cache/tmp)')
            self.out = os.path.join(base, 'out'); self.state = os.path.join(base, 'state', batch.name); self.reg = os.path.join(base, 'trials.jsonl')
            self.data = os.path.join(base, 'data') if lib.is_fixture(base) else os.path.join(lib.TMP, 'v12', f'{batch.name}_{world or "none"}_{hashlib.sha256(base.encode()).hexdigest()[:10]}')
        self.dir = os.path.join(self.out, batch.name)


def s3_line(name, REG):
    """the vault line that a batch's S3 reads stand under now: its own name or, when that line is marked as used, the next line of its own"""
    n, x = 1, name
    while name not in lib.S3_SPENT and lib.vault_used(x, REG): n += 1; x = f'{name} reading {n}'
    return x


# ------------------------------------------------------------------ checkpoints: 64 hex digits of the hash, a line end, the pickled value
def _save(p, x): b = pickle.dumps(x, protocol=5); write_atomic(p, hashlib.sha256(b).hexdigest().encode() + b'\n' + b)

def _load(p):
    """the value of a checkpoint, or None when it is missing or damaged (the step then runs again). Our own files only"""
    try:
        with open(p, 'rb') as f: h, b = f.read(65), f.read()
    except OSError: return None
    return pickle.loads(b) if h == hashlib.sha256(b).hexdigest().encode() + b'\n' else None

@contextlib.contextmanager
def _captured():
    """what the batch code prints is kept, not shown: nothing real is printed before the batch is complete (2.13)"""
    f = io.StringIO()
    with contextlib.redirect_stdout(f), contextlib.redirect_stderr(f): yield f

def _cpu(): a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN); return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime
def _rss_mb(): return round(max(resource.getrusage(w).ru_maxrss for w in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)) / 1024., 1)

_JOB = None
def _one(i):
    """one item of ctx.map: compute, write its checkpoint; returns the traceback instead of raising (a worker process cannot raise cleanly)"""
    ctx, fn, items, paths = _JOB
    try:
        with _captured() as f: v = fn(ctx, items[i])
        _save(paths[i], dict(v=v, out=f.getvalue())); return i, None, None
    except Exception as e: return i, type(e).__name__, traceback.format_exc()

class Ctx:
    def __init__(self, batch, env, world, workers):
        self.batch = batch.name; self.dry = world; self.workers = workers; self.keys = {}; self.gates = {}; self.r = {}; self.folder = None
        self._b = batch; self._env = env; self._step = None; self._ck = None

    def seed(self, a, wtype=0): return SEED0 + 1000 * self._b.b + int(a) + 100 * int(wtype)
    def pinned(self, name): return pinned(name)

    @contextlib.contextmanager
    def s3(self, what):
        """S3 reads inside the block, under the batch's own vault_open line (2.9), which the first use writes. In a dry run the line is in the
        throw-away register and lib lets synthetic data through only"""
        if not self._b.s3: raise lib.S3Refused(f'batch {self.batch} was declared without S3 (Batch.s3)')
        if self._b.s3 is not True and self._step not in self._b.s3: raise lib.S3Refused(f'step {self._step} of batch {self.batch} is not declared as one that reads S3 (Batch.s3)')
        with open(os.path.join(self._env.state, 'vault.lock'), 'w') as lk:            # two worker processes must not write two lines
            fcntl.flock(lk, fcntl.LOCK_EX); REG = lib.register(); line = s3_line(self.batch, REG); REG.vault_open(line)
            with open(os.path.join(self._env.state, 's3_reads.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(dict(utc=utc(), step=self._step, what=str(what), line=line)) + '\n')
        with lib.s3_reads(line, synthetic_reg=None if self._env.real else REG):
            if self._env.real and lib.s3_batch(real=True) != line: raise lib.S3Refused('the vault is not open for this batch')
            yield

    def map(self, fn, items, workers=None):
        """[fn(ctx, item) for item in items]; every item is a checkpoint of its own. fn may be any function; the items must not depend on
        anything but the code (a resumed run finds them by position)"""
        global _JOB
        items = list(items); paths = [os.path.join(self._ck, f'{self._step}.{i:05d}.pkl') for i in range(len(items))]; todo = [i for i in range(len(items)) if _load(paths[i]) is None]
        w = min(workers or self.workers, self.workers, max(len(todo), 1)); _JOB = (self, fn, items, paths)
        try:
            if w <= 1: done = map(_one, todo); self._collect(done)
            else:
                import multiprocessing as mp
                with mp.get_context('fork').Pool(w, initializer=_die_with_parent) as pool: self._collect(pool.imap_unordered(_one, todo)); pool.close(); pool.join()
        finally: _JOB = None
        out = [_load(p) for p in paths]
        if any(x is None for x in out): raise RuntimeError('a checkpoint of ctx.map is missing after it was written')
        return [x['v'] for x in out]

    def _collect(self, it):
        for i, kind, tb in it:
            if kind: raise StepFailed(f'{kind} in item {i}', tb)

def _die_with_parent():
    import ctypes, signal
    with contextlib.suppress(Exception): ctypes.CDLL(None).prctl(1, signal.SIGKILL)       # no worker goes on beside a restarted run


# ------------------------------------------------------------------ registration (2.9)
def _check_arms(batch, arms):
    ids = [a.id for a in arms]; names = [(a.family, a.name) for a in arms]
    if len(set(ids)) != len(ids) or len(set(names)) != len(names): raise Refused('two arms share an id or a name')
    for a in arms:
        if a.kind not in ('test', 'variant'): raise Refused(f'{a.id}: kind {a.kind!r} is not test or variant')
        if a.kind == 'variant' and not a.note.startswith(('readout', 'reading')): raise Refused(f"{a.id}: a counted variant has a note that starts with 'readout' or 'reading' (2.9)")
        if len(a.name) > 200 or len(a.note) > 150: raise Refused(f'{a.id}: name or note too long for the register')
        if a.retest_of and not a.seen: raise Refused(f'{a.id}: a re-test is seen (2.9)')
    if batch.planned is not None:
        n = {}
        for a in arms: n[a.family] = n.get(a.family, 0) + 1
        if n != dict(batch.planned): raise Refused(f'the arms do not match the planned keys of 2.9: {n} against {dict(batch.planned)}')

def _reg_args(batch, a, dry):
    cfg = dict(batch=batch.name, arm=a.id, app_snapshot=lib.sha256_file(lib.SNAP_HASHES), **({'dry': dry} if dry else {}), config=clean(a.config))
    return a.family, a.name, cfg, tuple(str(w) for w in a.window), list(code_files(batch.script).values())

def _key(batch, a, dry):
    f, n, c, w, code = _reg_args(batch, a, dry); return lib.Register.make_key(dict(c, family=f, name=n), w, code)

def _register(batch, arms, keys, earlier, dry):
    """one registration line per arm, before anything runs. An arm that is already registered under its key (a resumed run) is not
    registered again; a name that another run registered under another key is refused"""
    REG = lib.register(); mine = set(keys.values()) | set(earlier)
    taken = {(r.get('family'), r.get('name')) for r in REG.own_rows() if r.get('status') == 'registered' and str(r.get('key')).split('|rerun')[0] not in mine}
    dup = [a.id for a in arms if (a.family, a.name[:200]) in taken]
    if dup: raise Refused(f'already registered by another run: {dup}')
    for a in arms:
        if REG.known(keys[a.id]): continue
        f, n, c, w, code = _reg_args(batch, a, dry)
        k = REG.register(f, n, c, w, code, kind=a.kind, prereg=lib.prereg_id(a.block), retest_of=a.retest_of, seen=a.seen)
        if k != keys[a.id]: raise RuntimeError(f'{a.id}: the register returned another key')

def _note(*parts):
    s = '; '.join(p for p in parts if p)
    if len(s) > MAX_NOTE: raise ValueError(f'a note of {len(s)} characters is longer than the register keeps ({MAX_NOTE}): {s[:60]}...')
    return s or None

def _outcome_lines(a, o):
    """[(status, t, n, note)] of an arm (2.9: `ran`, then `passed` or `failed`)"""
    if a.archived: return [('archived', None, None, _note(a.note, a.archived))]
    if o.status == 'archived': return [('archived', None, None, _note(a.note, o.note))]
    if o.status == 'not applicable': return [('ran', o.t, o.n, _note('not applicable', a.note, o.note))]
    return [('ran', o.t, o.n, _note(a.note, o.note if o.status == 'ran' else ''))] + ([(o.status, o.t, o.n, _note(a.note, o.note))] if o.status != 'ran' else [])


# ------------------------------------------------------------------ the run
class _Run:
    def __init__(self, batch, env, ctx, args):
        self.b, self.env, self.ctx, self.a = batch, env, ctx, args; self.file = os.path.join(env.state, 'run.json'); self.t0 = time.time(); self.world = args.dry

    def say(self, s): print(f'[{self.b.name}{" dry " + self.world if self.world else ""}] {s}', file=sys.__stdout__, flush=True)
    def save(self): write_atomic(self.file, json.dumps(self.st, indent=1))

    def fail(self, where, kind, tb):
        p = os.path.join(self.env.state, f'error_{len(self.st["sessions"])}.txt'); write_atomic(p, f'{utc()} {where}\n{tb}')
        self.say(f'{where} failed: {kind}. The details are in {p}; they may show results of an unfinished run. Finished steps are kept.')

    def start(self):
        """checks that need no data, the permission, the lock, the state of an earlier start, the registration"""
        b, env = self.b, self.env
        if os.path.exists(os.path.join(env.dir, 'DONE.json')): raise Refused(f'{b.name} is complete ({env.dir}/DONE.json): it runs once')
        prereg = lib.check_prereg(); lib.check_env(); lib.check_snapshot()
        if b.s3 and b.s3 is not True and (isinstance(b.s3, str) or set(b.s3) - {s for s, _ in b.steps}): raise Refused(f'Batch.s3 is True, False or a tuple of step ids, not {b.s3!r}')
        if self.env.real: lib.check_register()
        code = code_files(b.script)
        for n, p in code.items():
            if n.startswith(('b_', 'v12_')) or p == os.path.abspath(b.script): lib.audit_raw_calls(p, force=True)       # helpers too, not only the script
        if lib.s3_batch() is not None: raise Refused('S3 is already open in this process')
        if os.path.abspath(getattr(sys.modules['__main__'], '__file__', None) or '') == os.path.abspath(b.script) and (late := [n for n, p in code.items() if os.stat(p).st_ctime > T_LOAD]):
            raise Refused(f"code files were written while this process was loading them ({', '.join(late)}): what runs may not be what the hashes name; start again")
        ok = check_run_ok(b, env.out) if env.need_ok else None
        for n in b.needs:
            g = b.worlds[self.world].gates.get(n) if self.world else read_done(n, env.out)
            if g is None: raise Refused(f'{b.name} runs after {n}, which is not complete')
            self.ctx.gates[n] = g
        if env.real and lib._STORE is not None and lib.is_fixture(lib._STORE.path): raise Refused('a synthetic store is open: not a real run')
        os.makedirs(env.state, exist_ok=True); self.lock = open(os.path.join(env.state, 'lock'), 'w')
        try: fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: raise Refused(f'{b.name} is running in another process')
        if not env.real: self.old_reg = lib._REG; lib._REG = lib.Register(env.reg)
        arms = b.arms(self.ctx) if callable(b.arms) else list(b.arms); _check_arms(b, arms)
        self.block = b.blocked(self.ctx) if b.blocked else None
        if self.block: arms = [Arm(**{**a.__dict__, 'archived': a.archived or self.block}) for a in arms]
        self.arms = arms; h = {n: lib.sha256_file(p) for n, p in code.items()}; dg = digest(h); keys = {a.id: _key(b, a, self.world) for a in arms}
        old = json.load(open(self.file, encoding='utf-8')) if os.path.exists(self.file) else None
        REG = lib.register(); lines = [r for r in REG.own_rows() if r.get('status') != 'registered']; given_up = {r['key'] for r in lines if str(r.get('note', '')).startswith(GIVEN_UP)}
        holds = lambda ks: {r['key'] for r in lines if r.get('key') in ks} - given_up                  # keys with an outcome of a run
        if given_up & set(keys.values()): raise Refused(f'this version of the code of {b.name} was given up by an earlier --after-fix and its keys are archived: go on with the changed one')
        if old is None and (n := len(holds(keys.values()))): raise Refused(f'the register already holds outcomes of this run ({n} keys) but its state folder is gone')
        if old is not None and old['digest'] != dg:
            ch = sorted(k for k in set(h) | set(old['code']) if h.get(k) != old['code'].get(k)); okeys = {**old['keys'], **old.get('late', {})}
            if n := len(holds(okeys.values())): raise Refused(f"the interrupted run of {b.name} was already being written ({n} keys hold outcomes in the register) and its code has changed since ({', '.join(ch)}). Its results stand: put the code (and its run_ok file) back and start again; --after-fix is refused")
            if not self.a.after_fix: raise Refused(f"an interrupted run of {b.name} exists and its code has changed since ({', '.join(ch)}): put the code back, or give --after-fix 'reason'")
            for k in okeys.values():
                if REG.known(k): REG.update(k, 'archived', note=_note(GIVEN_UP, self.a.after_fix[:200]))
            self.s3_end()                                         # what the old code read of S3 stays counted: the changed code reads under a line of its own, wherever the old run was cut off
            earlier = old['earlier'] + [dict(digest=old['digest'], keys=okeys, reason=self.a.after_fix, changed=ch, prereg=old.get('prereg'), sessions=old['sessions'], steps=old['steps'])]; old = None
            if earlier[-1]['prereg'] not in (None, prereg): self.say('the registered text (PREREG.md) also changed since the interrupted run was started: runtime.json names both hashes')
            self.say(f'after a fix: {len(earlier[-1]["keys"])} old keys archived, every step runs again')
        else: earlier = old['earlier'] if old else []
        if old is not None and old['prereg'] != prereg: raise Refused(f'PREREG.md has changed since the interrupted run of {b.name} was started: put it and its hash back and complete the run first')
        if old is None: self.st = dict(batch=b.name, dry=self.world, digest=dg, code=h, prereg=prereg, keys=keys, late={}, run_ok=ok, started=utc(), earlier=earlier, sessions=[], steps={})
        else: self.st = old
        if self.st['keys'] != keys: raise Refused('the arms of the interrupted run differ from the arms declared now')
        self.st['sessions'].append(dict(started=utc(), pid=os.getpid(), steps_found=len(self.st['steps']))); self.save()
        self.ctx._ck = os.path.join(env.state, 'ck_' + dg[:12]); self.ctx.keys = dict(keys)
        _register(b, arms, keys, [k for e in earlier for k in e['keys'].values()], self.world)
        n = len(self.st['sessions'])
        self.say(f'{"start" if n == 1 else f"resumed (session {n})"}: {len(arms)} arms registered, {len(b.steps)} steps' + (f'; {self.block}: no step runs' if self.block else ''))

    def s3_log(self):
        p = os.path.join(self.env.state, 's3_reads.jsonl')
        if not os.path.exists(p): return []
        with open(p, encoding='utf-8') as f: return [json.loads(x) for x in f]

    def s3_lines(self): return list(dict.fromkeys(x.get('line', self.b.name) for x in self.s3_log()))

    def s3_end(self):
        """the vault lines open S3 for the reads of this run and for nothing else: they are marked as used, each one once"""
        REG = lib.register()
        for x in self.s3_lines():
            if not lib.vault_used(x, REG): REG.vault_close(x)

    def steps(self):
        last = None if self.b.s3 in (True, False) else [s for s, _ in self.b.steps if s in self.b.s3][-1:]
        for sid, fn in self.b.steps:
            p = os.path.join(self.ctx._ck, sid + '.pkl'); x = _load(p)
            if x is None:
                self.ctx._step = sid; t, c = time.time(), _cpu()
                try:
                    with _captured() as f: v = fn(self.ctx)
                    if lib.s3_batch() is not None: raise RuntimeError('the step left S3 open')
                except Exception as e:
                    self.fail(f'step {sid}', e.args[0] if isinstance(e, StepFailed) else type(e).__name__, e.args[1] if isinstance(e, StepFailed) else traceback.format_exc()); return False
                x = dict(v=v, out=f.getvalue()); _save(p, x); s = dict(wall_s=round(time.time() - t, 1), cpu_s=round(_cpu() - c, 1), session=len(self.st['sessions'])); self.st['steps'][sid] = s; self.save()
                self.say(f'step {sid} done ({s["wall_s"]} s, {s["cpu_s"]} s of CPU)')
            else: self.say(f'step {sid} kept from an earlier session')
            self.ctx.r[sid] = x['v']
            if last == [sid]: self.s3_end()                       # after its checkpoint: a process that dies in between closes it at its next start
            if self.a.stop_after == sid: self.say(f'stopped after {sid} as asked'); return False
        return True

    def runtime(self):
        s = list(self.st['steps'].values()); ses = self.st['sessions']; ses[-1].update(ended=utc(), wall_s=round(time.time() - self.t0, 1)); s3 = self.s3_log()
        return dict(batch=self.b.name, dry=self.world, steps=self.st['steps'], wall_minutes=round(sum(x['wall_s'] for x in s) / 60, 2), core_hours=round(sum(x['cpu_s'] for x in s) / 3600, 3),
                    note='finished steps only; the part of a step that was cut off is not counted', peak_rss_mb=_rss_mb(), workers=self.ctx.workers, sessions=ses, resumed=len(ses) > 1, earlier_runs=self.st['earlier'],
                    s3_reads=s3, vault_line='; '.join(lib.vault_line(x) for x in self.s3_lines()) or None, prereg_sha256=self.st['prereg'], run_ok_sha256=self.st['run_ok'], code=self.st['code'])

    def result(self):
        if self.block: return Result(files={}, outcomes={}, summary=[f'{self.b.name}: {self.block}; {len(self.arms)} arms registered and archived, nothing was computed'], gate=dict(passed=False, blocked=self.block))
        with _captured(): return self.b.finish(self.ctx, dict(self.ctx.r))

    def publish(self, res):
        """outcomes in the register, the vault closed, outputs, DONE last. Everything is checked and computed before the first line is written, so
        that afterwards only the machine can fail, and every part can be repeated by the same code when the process dies in between"""
        b, env, REG = self.b, self.env, lib.register()
        if lib.check_prereg() != self.st['prereg']: raise RuntimeError('PREREG.md has changed since the run was started: put it and its hash back and start again')
        h = code_hashes(b.script) if env.need_ok else self.st['code']; ch = sorted(k for k in set(h) | set(self.st['code']) if h.get(k) != self.st['code'].get(k))
        if ch: raise RuntimeError(f"code files have changed while the run went on ({', '.join(ch)}): put them back and start again")
        live = {a.id for a in self.arms if not a.archived}
        if set(res.outcomes) != live: raise ValueError(f'outcomes and arms differ: missing {sorted(live - set(res.outcomes))}, unknown {sorted(set(res.outcomes) - live)}')
        if bad := [k for k, o in res.outcomes.items() if o.status not in STATUSES]: raise ValueError(f'unknown status for {bad}')
        if bad := [k for k, o in res.outcomes.items() if o.status == 'archived' and not o.note.startswith('not run')]: raise ValueError(f"archived without a note that starts with 'not run': {bad}")
        if any(not a.archived for a in res.late_arms): raise ValueError('late_arms are archived arms: an arm that runs is registered before the run')
        for d in res.deviations:
            if not str(d.get('id', '')).startswith(f'D-V12-{b.name}-'): raise ValueError(f'a deviation id is D-V12-{b.name}-<n> (2.14)')
        late = list(res.late_arms); _check_arms(Batch(b.name, b.b, b.script, late, [], None), late)
        files = {n: to_bytes(n, x) for n, x in res.files.items()}; lines = {a.id: _outcome_lines(a, res.outcomes.get(a.id)) for a in self.arms + late}       # every check before the first write
        for i, x in lines.items():
            for _, t, n, _ in x:
                try: t is None or float(t); n is None or int(n)                # as the register will store them
                except (TypeError, ValueError, OverflowError): raise ValueError(f'{i}: t or n is no number that the register can hold ({t!r}, {n!r})')
        if set(files) & {'arms.csv', 'gate.json', 'deviations.json', 'runtime.json', 'DONE.json', f'{b.name}.sha256'}: raise ValueError('a file of the batch has a name that the harness uses')
        lkeys = {a.id: _key(b, a, self.world) for a in late}; keys = {**self.st['keys'], **lkeys}; rows = []
        for a in self.arms + late:
            o = res.outcomes.get(a.id); s, t, n, note = lines[a.id][-1]
            rows.append(dict(arm=a.id, family=a.family, name=a.name, kind=a.kind, block=a.block, status=s if a.archived else o.status, t=t, n=n, note=note, retest_of=a.retest_of, seen=a.seen, key=keys[a.id]))
        files.update({'arms.csv': to_bytes('arms.csv', rows), 'gate.json': to_bytes('gate.json', res.gate), 'deviations.json': to_bytes('deviations.json', res.deviations), 'runtime.json': to_bytes('runtime.json', self.runtime())})
        h = {n: hashlib.sha256(x).hexdigest() for n, x in sorted(files.items())}
        self.st['late'] = lkeys; self.save(); _register(b, late, keys, [k for e in self.st['earlier'] for k in e['keys'].values()], self.world)
        for a in self.arms + late:
            for s, t, n, note in lines[a.id]: REG.update(keys[a.id], s, sr=t if t is not None and math.isfinite(t) else None, n=n, note=note)          # a line that is already there is not written again (trials.add)
        self.s3_end()
        for n, x in files.items(): write_atomic(os.path.join(env.dir, n), x)
        write_atomic(os.path.join(env.dir, f'{b.name}.sha256'), ''.join(f'{s}  out/{b.name}/{n}\n' for n, s in h.items()))
        write_atomic(os.path.join(env.dir, 'DONE.json'), json.dumps(dict(batch=b.name, dry=self.world, utc=utc(), code_digest=self.st['digest'], files=h), indent=1) + '\n'); self.save()
        for s in res.summary: self.say(s)
        if len(x := self.s3_lines()) > 1: self.say(f'S3 was read under {len(x)} vault lines, each of them counted: {", ".join(x)}')
        self.say(f'complete: {len(h)} files in {env.dir}')


def main(batch, argv=None, home=None):
    """home: a folder for tests of the real path (run_ok, refusals, vault): out/, state/ and the register lie in it, and real data stay closed"""
    ap = argparse.ArgumentParser(description=batch.about or batch.name)
    ap.add_argument('--dry', choices=sorted(batch.worlds)); ap.add_argument('--to', default=os.environ.get('V12_DRY_DIR')); ap.add_argument('--list', action='store_true')
    ap.add_argument('--workers', type=int, default=1); ap.add_argument('--stop-after'); ap.add_argument('--keep', action='store_true'); ap.add_argument('--after-fix')
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.list: return _list(batch)
    if not batch.name or not _NAME.match(batch.name): raise ValueError('a batch needs a simple name')
    run = None; syn = None
    try:
        env = Env(batch, a.dry, a.to, home); ctx = Ctx(batch, env, a.dry, max(1, min(a.workers, MAX_WORKERS)))
        if env.real and (a.stop_after or a.keep): raise Refused('--stop-after and --keep belong to dry runs')
        run = _Run(batch, env, ctx, a); run.old_reg = lib._REG; run.lock = None; run.start()
        if not env.real:
            ctx.folder = env.data + '_' + run.st['digest'][:8]; os.makedirs(ctx.folder, exist_ok=True); syn = synthetic_only(ctx.folder); syn.__enter__()
            w = batch.worlds.get(a.dry); mark = os.path.join(ctx.folder, 'READY')
            if w and w.build and not run.block and not os.path.exists(mark):
                t = time.time()
                with _captured(): w.build(ctx, ctx.folder)
                write_atomic(mark, utc()); syn.reopen(); run.say(f'synthetic world {a.dry} built ({time.time() - t:.0f} s)')
        if not run.block and not run.steps(): run.runtime(); run.save(); return 0 if a.stop_after else 1
        try:
            res = run.result()
            if syn: syn.__exit__(None, None, None); syn = None             # a registration reads PREREG.md through lib.ROOT
            run.publish(res)
        except Exception as e: run.fail('writing the results', type(e).__name__, traceback.format_exc()); return 1
        if not env.real and not a.keep:
            for d in glob.glob(glob.escape(env.data) + '_*'): shutil.rmtree(d, ignore_errors=True)
        return 0
    except Refused as e:
        print(f'[{batch.name}] refused: {e}', flush=True); return 2
    finally:
        if syn: syn.__exit__(None, None, None)
        if run:
            lib._REG = run.old_reg
            if run.lock: run.lock.close()

def _list(batch):
    ctx = Ctx(batch, None, None, 1)
    if callable(batch.arms): print(f'{batch.name}: the arms depend on the gates of {batch.needs}')
    else:
        _check_arms(batch, batch.arms)
        for x in batch.arms: print(f'{x.id:16} {x.family:14} {x.kind:8} {"archived  " if x.archived else ""}{x.name}')
    for k, w in batch.worlds.items(): print(f'world {k}: {w.about}')
    print('S3: ' + ('not read' if not batch.s3 else 'read inside ctx.s3 only' + ('' if batch.s3 is True else f', in {", ".join(batch.s3)}')), '| needs:', ', '.join(batch.needs) or 'nothing', '| steps:', ', '.join(s for s, _ in batch.steps))
    print(json.dumps(dict(batch=batch.name, files=code_hashes(batch.script)), indent=1)); return 0


if __name__ == '__main__': print(__doc__)
