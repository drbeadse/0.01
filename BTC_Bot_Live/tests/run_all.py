"""Runs every test in this folder, one after another, and prints a summary. From the bot folder: python tests/run_all.py
Each test starts its own mock servers on 127.0.0.1 (no internet, no real orders, no keys)."""
import os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); res = []
# 9.9.15: the tests written before 9.9.15 check the 'stop' behaviour of automatic halts, which is still there (live.auto_halt = stop);
# test_v9915.py sets the mode it checks by itself.
os.environ.setdefault('BOT_HALT_MODE', 'stop')
for f in sorted(x for x in os.listdir(here) if x.startswith('test_') and x.endswith('.py')):
    t0 = time.time(); r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(here, f)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1800)
    out = r.stdout + r.stderr; p = out.count('\nPASS ') + out.startswith('PASS '); fl = [l for l in out.splitlines() if l.startswith('FAIL ')]
    res.append((f, r.returncode, p, len(fl), round(time.time() - t0, 1))); print(f'{f:28s} exit {r.returncode}  pass {p:3d}  fail {len(fl)}  {time.time() - t0:6.1f}s', flush=True)
    for l in fl[:10]: print('     ', l[:200])
print('\nALL PASSED' if all(x[1] == 0 and x[3] == 0 for x in res) else '\nSOME FAILED', f'({sum(x[2] for x in res)} checks)')
sys.exit(0 if all(x[1] == 0 and x[3] == 0 for x in res) else 1)
