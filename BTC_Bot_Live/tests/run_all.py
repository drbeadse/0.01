"""Runs every test in this folder, one after another, and prints a summary. From the bot folder: python tests/run_all.py
Each test starts its own mock servers on 127.0.0.1 (no internet, no real orders, no keys).
V0.11 stage 1, batch MB1B (D9): the run makes one temporary root (<system temp>/btcbot-tests-<pid>-<start>-run_all) and gives each test
file its own folder in it through TMPDIR/TEMP/TMP (emptied after the file); the root is removed at the end, a root of an earlier run that
no longer runs is removed at the start, what a file left outside the root is printed beside its line (never deleted), and a disk floor
stops the run between files. Switches: tools/ci/rules.toml [harness] tmp_root and disk_floor (off = V0.11 stage 0); tools/ci/tmproot.py."""
import os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__)); res = []
# 9.9.15: the tests written before 9.9.15 check the 'stop' behaviour of automatic halts, which is still there (live.auto_halt = stop);
# test_v9915.py sets the mode it checks by itself.
os.environ.setdefault('BOT_HALT_MODE', 'stop')
os.environ['BOT_NO_CONTINUE'] = '1'                 # V0.03: a test's bot folder never continues another folder by itself
R = None
try:                                                # V0.11 (MB1B, D9): one temporary root for the whole run
    sys.path.insert(0, os.path.join(here, '..', 'tools', 'ci')); import tmproot as TMR
    R = TMR.Root('run_all', log=print).start()
    if R.path: os.environ.update({k: R.path for k in ('TMPDIR', 'TEMP', 'TMP')})
except Exception as e: print('(no temporary root:', type(e).__name__, '- the tests use the system temporary folder as before)')
stopped = None
try:
    for f in sorted(x for x in os.listdir(here) if x.startswith('test_') and x.endswith('.py')):
        if R is not None:
            ok_, why_ = R.floor_ok()
            if not ok_: stopped = why_; print('STOPPED:', why_, flush=True); break
        seen0 = R.outside() if R is not None and R.path else None
        sub = R.sub('f' + str(len(res))) if R is not None and R.path else None     # each file in its own sub-root, emptied after it
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(here, f)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=2400,
                               env=R.env(None, os.path.join(sub, 'tmp')) if sub else None)
            out = r.stdout + r.stderr; rc = r.returncode
        except subprocess.TimeoutExpired:            # V0.03: one slow file is marked and the run goes on (it stopped the whole run before)
            out = 'FAIL timeout: more than 2400 seconds'; rc = 124
        finally:
            if sub: R.remove_sub(sub)
        p = out.count('\nPASS ') + out.startswith('PASS '); fl = [l for l in out.splitlines() if l.startswith('FAIL ')]
        res.append((f, rc, p, len(fl), round(time.time() - t0, 1))); print(f'{f:28s} exit {rc}  pass {p:3d}  fail {len(fl)}  {time.time() - t0:6.1f}s', flush=True)
        for l in fl[:10]: print('     ', l[:200])
        if seen0 is not None:
            left = sorted(R.outside() - seen0)
            if left: print(f'      left {len(left)} entries outside the temporary root (reported, never deleted):', ', '.join(left[:5]))
finally:
    if R is not None: R.close()
ok = all(x[1] == 0 and x[3] == 0 for x in res) and not stopped
print('\nALL PASSED' if ok else '\nSOME FAILED', f'({sum(x[2] for x in res)} checks)')
sys.exit(0 if ok else 1)
