"""Shared helpers of the batch tests (research_V0.12/tests_b): python3 -B tests_b/test_<batch>.py prints one line per check and 'FAILED: n' at the
end (exit code 1 when n > 0). Synthetic data only; everything lies in a folder of its own under cache/tmp/tests_b and is removed at the end."""
import sys; sys.dont_write_bytecode = True
import atexit, contextlib, io, json, os, shutil, subprocess, tempfile, traceback

T_DIR = os.path.dirname(os.path.abspath(__file__)); R12 = os.path.dirname(T_DIR)
if R12 not in sys.path: sys.path.insert(0, R12)
import v12_run as R
import lib

os.makedirs(os.path.join(lib.TMP, 'tests_b'), exist_ok=True)
TMP = tempfile.mkdtemp(prefix='t_', dir=os.path.join(lib.TMP, 'tests_b')); atexit.register(shutil.rmtree, TMP, True)
_N = [0, 0]

def check(name, ok, detail=''):
    _N[0] += 1; _N[1] += not ok; print(f'{"ok  " if ok else "FAIL"} {name}' + (f' | {detail}' if detail != '' else ''), flush=True); return bool(ok)

def group(fn):
    """a group of checks that raises counts as one failure and does not hide the groups after it"""
    try: fn()
    except Exception: check(f'{fn.__name__} ran to its end', False, traceback.format_exc()[-900:])

def end(): print(f'{_N[0]} checks, FAILED: {_N[1]}', flush=True); sys.exit(1 if _N[1] else 0)

def raises(exc, fn, *a, **k):
    try: fn(*a, **k)
    except exc as e: return str(e) or type(e).__name__
    return None

def run(batch, *argv, home=None):
    """main() in this process: (exit code, what it printed). The harness writes to sys.__stdout__, so that one is replaced"""
    f = io.StringIO(); old = sys.__stdout__; sys.__stdout__ = f
    try:
        with contextlib.redirect_stdout(f): code = R.main(batch, list(argv), home=home)
    finally: sys.__stdout__ = old
    return code, f.getvalue()

def sub(script, *argv, **k): return subprocess.run([sys.executable, '-B', script, *argv], capture_output=True, text=True, timeout=600, **k)

def lines(p):
    with open(p, encoding='utf-8') as f: return [json.loads(x) for x in f if x.strip()]

def load(*p):
    with open(os.path.join(*p), encoding='utf-8') as f: return json.load(f)

def run_ok(B, home, **change):
    """write a permission file into a test folder (never into out/)"""
    os.makedirs(os.path.join(home, 'out'), exist_ok=True); assert os.path.realpath(home) != os.path.realpath(R12)
    d = dict(batch=B.name, files=R.code_hashes(B.script)); d.update(change)
    with open(os.path.join(home, 'out', f'run_ok_{B.name}.json'), 'w', encoding='utf-8') as f: json.dump(d, f)

def folder(name): d = os.path.join(TMP, name); os.makedirs(d, exist_ok=True); return d
