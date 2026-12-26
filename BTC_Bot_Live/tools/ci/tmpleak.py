"""V0.11 stage 1, batch MB1B, D9 (the bot): the temporary-directory leak check of a test or mutation run (recommendations A.2 D9).

  python tools/ci/tmpleak.py run [--mode block|report|clean] [--systmp DIR] [--cap-gb 2] [--every-s 15] -- python app/checkrun.py

It lists the system temporary folder before and after the wrapped run, outside the run's temporary roots (btcbot-tests-*, made by the
harness: tools/ci/tmproot.py), and samples the size of those roots while the run goes on.
  block   (CI)  the job fails when the run left any new entry outside its roots, or a root passed its size cap (default 2 GB). The
                runner is thrown away afterwards, so nothing is cleaned there.
  report        the same findings are printed and never fail the job.
  clean   (local: the owner's PC and any development machine) a root the run left behind is removed (only a folder with the
                harness's name and marker whose process has ended); a new entry outside the roots is REPORTED, never deleted, because
                another process may own it. app/checkrun.py and tests/run_all.py print, for each test file, what appeared outside
                the root while that file ran, which names the files to look at.
The wrapped command's own exit code is kept: a failing test run fails the job whatever this bot finds."""
import argparse, os, subprocess, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, tmproot as TR


def listing(d):
    try: return set(os.listdir(d))
    except OSError: return set()


def is_run_root(name):
    return bool(TR._NAME.match(name))


class Sampler(threading.Thread):
    """samples the size of the run's roots (new btcbot-tests-* folders) every few seconds; peak in bytes"""

    def __init__(self, systmp, before, every_s=15., cap=None):
        super().__init__(daemon=True); self.systmp = systmp; self.before = before; self.every = float(every_s); self.cap = cap
        self.peak = 0; self.peak_root = None; self.stop_ev = threading.Event(); self.n = 0

    def sample(self):
        for n in listing(self.systmp) - self.before:
            if not is_run_root(n): continue
            s = TR.dir_size(os.path.join(self.systmp, n), stop_at=(self.cap * 4 if self.cap else None))
            if s > self.peak: self.peak = s; self.peak_root = n
        self.n += 1

    def run(self):
        while not self.stop_ev.wait(self.every):
            try: self.sample()
            except Exception: pass


def check_run(before, after, systmp, peak, cap, mode_):
    """the findings of one run: new entries outside the roots, roots left behind, a root over its cap"""
    F = []; new = sorted(after - before)
    outside = [n for n in new if not is_run_root(n)]
    left_roots = [n for n in new if is_run_root(n)]
    for n in outside:
        F.append(dict(rule='outside_root', where=os.path.join(systmp, n), text='a new entry outside the run\'s temporary root' + (' (reported, never deleted: another process may own it)' if mode_ == 'clean' else ''), block=True))
    for n in left_roots:
        F.append(dict(rule='root_left', where=os.path.join(systmp, n), text='the run\'s temporary root was not removed' + (': removed now' if mode_ == 'clean' else ''), block=False))
    if cap and peak > cap:
        F.append(dict(rule='root_over_cap', where='', text=f'the temporary root reached {peak / 2 ** 30:.2f} GB, over its cap of {cap / 2 ** 30:.2f} GB', block=True))
    return F


def run(cmd, mode_='block', systmp=None, cap_gb=2., every_s=15., out=None):
    """run cmd, judge the temporary folder; returns (exit code, findings)"""
    out = out or sys.stdout; systmp = os.path.abspath(systmp or tempfile.gettempdir()); os.makedirs(systmp, exist_ok=True)
    cap = float(cap_gb) * 2 ** 30 if cap_gb else None
    before = listing(systmp); S = Sampler(systmp, before, every_s, cap); S.start()
    env = dict(os.environ)
    for k in ('TMPDIR', 'TEMP', 'TMP'): env[k] = systmp            # the harness makes its root in this folder
    try: rc = subprocess.run(cmd, env=env).returncode
    except OSError as e: print(f'[tmpleak] the command could not start: {e}', file=out); rc = 127
    S.stop_ev.set(); S.join(5)
    try: S.sample()
    except Exception: pass
    after = listing(systmp)
    F = check_run(before, after, systmp, S.peak, cap, mode_)
    if mode_ == 'clean':
        for n in sorted(after - before):
            p = os.path.join(systmp, n); m = TR._NAME.match(n)
            if m and TR.is_root(p) and not TR.pid_alive(int(m.group(1))): TR.shutil.rmtree(p, ignore_errors=True)
    print(f'[tmpleak] {len(after - before)} new entries in {systmp}; root peak {S.peak / 2 ** 20:.1f} MB ({S.n} samples)', file=out)
    code = C.report('tmpleak', F, 'block' if mode_ == 'block' else 'report', out=out)
    return (rc if rc != 0 else code), F


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--' not in argv: print(__doc__); return 2
    i = argv.index('--'); opts, cmd = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description='D9: the temporary-directory leak check')
    ap.add_argument('action', choices=['run']); ap.add_argument('--mode', default=None); ap.add_argument('--systmp', default=None)
    ap.add_argument('--cap-gb', type=float, default=None); ap.add_argument('--every-s', type=float, default=15.)
    a = ap.parse_args(opts)
    rules = C.load_rules()
    m = a.mode if a.mode in C.MODES else C.mode('tmpleak', rules=rules)
    cap = a.cap_gb if a.cap_gb is not None else float(C.setting('tmpleak', 'size_cap_gb', 2, rules=rules))
    if not cmd: print('[tmpleak] no command to run'); return 2
    rc, _ = run(cmd, m, a.systmp, cap, a.every_s)
    return rc


if __name__ == '__main__': sys.exit(main())
