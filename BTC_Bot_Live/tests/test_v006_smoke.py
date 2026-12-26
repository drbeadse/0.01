"""V0.06: the release smoke run inside the test run: the real engine on synthetic minutes against local mock servers (tests/smoke_engine.py),
then the V0.06 marks of a light loop in its decision record: the paper accounts (D, V3-V6) run once per daily preparation and are marked to
the price on the other bars, so their stage time on the later bars is near zero; nothing failed; the frozen parts did not start."""
import os, sys, json, re, statistics, subprocess, shutil
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600], flush=True); (None if cond else fails.append(name))
env = dict(os.environ, SMOKE_KEEP='1', SMOKE_PORT=os.environ.get('SMOKE_PORT_V006', '8801'))
p = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(here, 'smoke_engine.py')], env=env, capture_output=True, text=True, timeout=2300)
out = p.stdout + p.stderr
check('1. the smoke run of the real engine passes (every check of tests/smoke_engine.py)', p.returncode == 0 and 'FAILED: 0' in out, out[-2500:])
m = re.search(r'engine log kept in (\S+)', out) or re.search(r'^home (\S+)', out, re.M); home = m.group(1) if m else None
rr = []
if home and os.path.isdir(f'{home}/state/decisions'):
    for f_ in sorted(os.listdir(f'{home}/state/decisions')): rr += [json.loads(x) for x in open(f'{home}/state/decisions/{f_}', encoding='utf-8') if x.strip()]
ok_ = [x for x in rr if x.get('status') in ('ok', 'partial')]
later = ok_[1:]
each = [sum(float((x.get('stages') or {}).get(k) or 0) for k in ('D', 'V3', 'V4')) for x in later]          # the middle one: on a crowded machine a single bar can take longer; accounts that run on every bar make all of them long
check('2. the paper accounts run once per preparation: on the decided bars after the first, D+V3+V4 take under half a second (the middle one of them)',
      len(ok_) >= 2 and statistics.median_low(each) < .5,
      [(x.get('bar'), {k: (x.get('stages') or {}).get(k) for k in ('D', 'V3', 'V4', 'V5', 'V6', 'V7')}) for x in ok_][:6])
L = open(f'{home}/engine_stdout.txt', encoding='utf-8', errors='replace').read() if home else ''
check('3. no part of any bar failed', 'bar part failed' not in L, [l for l in L.splitlines() if 'bar part failed' in l][:3])
check('4. the frozen parts did not run (no arena generation, no multi files)', bool(L) and 'generation,' not in L and 'multi files' not in L)
if home: shutil.rmtree(home, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
