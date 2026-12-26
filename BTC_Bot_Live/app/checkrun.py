"""9.9: the package's own check on the user's computer (CHECK.cmd runs it). Runs every tests/test_*.py (mock servers on 127.0.0.1 only: no
internet, no keys, no real orders) and writes app/test_results.json {file: {pass, fail}, _total, _failed, _made}, which the "ready" page
reads. Prints the summary; nothing secret is read or written.
V0.03: on a slow computer (or with the bot running beside it) the whole run took more than the one hour limit of 9.9 to V0.02, and the
check stopped with a traceback and saved nothing. Now each file runs on its own with its own limit (no limit on the whole run), the
progress is printed as it goes, the results are saved after every file, a file that runs out of time is marked 'timeout' and the run
goes on, and the tests run at low priority so a bot running beside them keeps its speed.
V0.11 stage 1, batch MB1B (D9): the run makes one temporary root (<system temp>/btcbot-tests-<pid>-<start>-checkrun) and gives each test
file its own folder in it through TMPDIR/TEMP/TMP, so what the tests make with tempfile lands inside it (emptied after the file, so the
root stays small); the root is removed at the end (try/finally, and an atexit hook), a root left by an earlier run that no longer runs is
removed at the start, and what a file left OUTSIDE the root is printed beside its line (reported, never deleted). A disk floor stops the run between files when the free disk is below both 10% of the
disk and 5 GB. Switches: tools/ci/rules.toml [harness] tmp_root and disk_floor (off = V0.11 stage 0: no root, no floor); tools/ci/tmproot.py."""
import json, os, re, subprocess, sys, time
home = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_TIMEOUT = 2400                           # seconds for one file (the slowest takes about 10 minutes on the build machine)


def _files():
    d = os.path.join(home, 'tests')
    return sorted(x for x in os.listdir(d) if x.startswith('test_') and x.endswith('.py'))


def _save(out):
    o = dict(out); o['_made'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
    rows = {k: v for k, v in o.items() if not k.startswith('_')}
    o['_total'] = sum(v['pass'] for v in rows.values()); o['_failed'] = sum(v['fail'] for v in rows.values()); o['_files'] = len(rows)
    o['_timeouts'] = sorted(k for k, v in rows.items() if v.get('timeout'))
    tmp = os.path.join(home, 'app', 'test_results.json.tmp'); json.dump(o, open(tmp, 'w', encoding='utf-8'), indent=1); os.replace(tmp, os.path.join(home, 'app', 'test_results.json'))
    return o


def _low_priority():
    if sys.platform == 'win32': return dict(creationflags=0x00004000)          # BELOW_NORMAL_PRIORITY_CLASS
    return dict(preexec_fn=lambda: os.nice(10)) if hasattr(os, 'nice') else {}


def run_one(f, timeout=FILE_TIMEOUT, env=None):
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join('tests', f)], cwd=home, capture_output=True, text=True, encoding='utf-8', errors='replace',
                           timeout=timeout, env=env, **_low_priority())
        out = (r.stdout or '') + (r.stderr or ''); p = out.count('\nPASS ') + out.startswith('PASS '); fl = [l for l in out.splitlines() if l.startswith('FAIL ')]
        return dict(pass_=p, fail=len(fl) + (1 if r.returncode != 0 and not fl else 0), secs=round(time.time() - t0, 1), lines=fl[:10], code=r.returncode,
                    tail=None if r.returncode == 0 or fl else out.strip().splitlines()[-3:])
    except subprocess.TimeoutExpired:
        return dict(pass_=0, fail=1, secs=round(time.time() - t0, 1), lines=[f'FAIL timeout: more than {timeout} seconds'], code=None, timeout=True)


def _tmp_root(log):
    """V0.11 stage 1 (MB1B, D9): this run's temporary root (tools/ci/tmproot.py); None when the tools folder is not there (stage-0 run)"""
    try:
        d = os.path.join(home, 'tools', 'ci')
        if d not in sys.path: sys.path.insert(0, d)
        import tmproot as TMR
        return TMR.Root('checkrun', log=log).start()
    except Exception as e:
        log(f'(התיקייה הזמנית של ההרצה לא נוצרה: {type(e).__name__}; הבדיקות משתמשות בתיקייה הזמנית של המערכת כמו קודם)'); return None


def run(timeout=FILE_TIMEOUT, files=None, log=print):
    env = dict(os.environ, BOT_HALT_MODE=os.environ.get('BOT_HALT_MODE', 'stop'), BOT_NO_CONTINUE='1')
    try:
        sys.path.insert(0, os.path.join(home, 'app')); import tools as TL
        if TL.bot_running(home, 0): log('הבוט רץ עכשיו מהתיקייה הזו: הבדיקות ירוצו לאט יותר (בעדיפות נמוכה, כדי לא להאט אותו).')
    except Exception: pass
    L = files or _files(); out = {}; t0 = time.time(); R = _tmp_root(log)
    if R is not None: env = R.env(env)
    try:
        for i, f in enumerate(L, 1):
            if R is not None:
                ok_, why_ = R.floor_ok()
                if not ok_: log('נעצר: ' + why_); out['_stopped'] = why_; break
            seen0 = R.outside() if R is not None and R.path else None
            sub = R.sub(f'f{i}') if R is not None and R.path else None      # each file in its own sub-root, emptied after it (the root stays small)
            r = run_one(f, timeout, R.env(env, os.path.join(sub, 'tmp')) if sub else env)
            if sub: R.remove_sub(sub)
            out[f] = {'pass': r['pass_'], 'fail': r['fail'], 'secs': r['secs']}
            if r.get('timeout'): out[f]['timeout'] = True
            log(f"[{i}/{len(L)}] {f:30s} pass {r['pass_']:4d}  fail {r['fail']}  {r['secs']:7.1f}s" + ('  (נגמר הזמן)' if r.get('timeout') else ''))
            for l in r['lines']: log('      ' + l[:900])                        # the measured numbers stand at the end of a line: a failure on another machine must be readable
            for l in r.get('tail') or []: log('      ' + l[:200])
            if seen0 is not None:
                left_ = sorted(R.outside() - seen0)
                if left_: out[f]['tmp_left'] = len(left_); log(f'      השאיר {len(left_)} פריטים מחוץ לתיקייה הזמנית של ההרצה (רק מדווח, לא נמחק): ' + ', '.join(left_[:5]))
            _save(out)
    finally:
        if R is not None: R.close()
    o = _save(out); o['_secs'] = round(time.time() - t0)
    return o


if __name__ == '__main__':
    print('Running the package\'s tests one file at a time (local mock servers only: no internet, no keys, no real orders).')
    print('Each file shows its result as it finishes; the results are saved after every file.\n', flush=True)
    o = run(log=lambda s: print(s, flush=True))
    slow = sorted(((k, v.get('secs', 0)) for k, v in o.items() if not k.startswith('_')), key=lambda x: -x[1])[:3]
    print(f"\n{o['_files']} files, {o['_total']} checks passed, {o['_failed']} failed, in {o['_secs'] // 60} minutes. Written to app\\test_results.json (the Ready page shows it).")
    print('Slowest: ' + ', '.join(f'{k} {s:.0f}s' for k, s in slow))
    if o['_timeouts']: print('Ran out of time (counted as failed): ' + ', '.join(o['_timeouts']))
    if o.get('_stopped'): print('Stopped before the end: ' + o['_stopped'])
    sys.exit(0 if o['_failed'] == 0 and not o['_timeouts'] and not o.get('_stopped') else 1)
