"""V0.11 stage 2, batch S2C: the long run of the crash harness (tests/s2c_scen.py) on the executor itself. Not a test of the suite: tests/test_v011_s2c.py runs a sample of
the same schedules, and names this run's result (tests/fixtures/s2c_crash.json) only while it belongs to the code that is there.

    python3 tests/s2c_long.py run <folder> [--each 100] [--jobs 2] [--app <another app folder>] [--arms book,points]
    python3 tests/s2c_long.py sum <folder> [--write]

run: every arm with --each new schedules, in pieces of 25, --jobs at a time. It can be stopped and started again: finished pieces in <folder> are kept (the
     folder names the code it was made with; another code needs another folder). sum: the totals and every bad run; --write puts them into the fixture.
No internet, no keys, no stored market data: synthetic prices on a simulated clock."""
import os, sys, json, time, glob, hashlib, argparse, collections, subprocess, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PIECE = 25
CODE = ('app/livebot.py', 'app/sendpath.py', 'app/pretrade.py', 'app/policy.py', 'tests/s2c_scen.py')
LA = dict(p_late=.3); AN = dict(p_noanswer=.3, lag_s=45.); TR = dict(transit=(0., 29.)); OP = dict(p_open_late=.5); ALL = dict(LA, **AN, **TR, p_stale=.2, p_open_late=.3); LN = dict(lines=True)
BK = dict(p_book=.35); PT = dict(points=True); OUT = dict(outage=True)
one_, two_, three_ = 'one sleeve at a time', 'the core and the lab at once', "the core, the lab and the harvest's ladder at once"
# name, harness, what, faults
ARMS = [('crash', 'Run', f'{one_}: crashes only', {}), ('late_req', 'Run', f'{one_}: requests that arrive up to 29 s late', TR), ('no_answer', 'Run', f'{one_}: 30% lost answers, 45 s lookup lag', AN),
        ('stale', 'Run', f'{one_}: older answers after newer ones, late requests', dict(TR, p_stale=.2)), ('line', 'Run', f'{one_}: a kill at any line of the send path, late requests', dict(TR, **LN)),
        ('late', 'Run', f'{one_}: late fills after a cancel (30% of the cancels hide a fill for up to 30 s)', LA), ('late_line', 'Run', f'{one_}: late fills after a cancel, a kill at any line', dict(LA, **LN)), ('all', 'Run', f'{one_}: every fault together', ALL),
        ('late2', 'Pair', f'{two_}: late fills after a cancel', LA), ('open2', 'Pair', f'{two_}: late fills after a cancel, and half of the resting orders are shown open for up to 30 s after they filled', dict(LA, **OP)),
        ('all2', 'Pair', f'{two_}: every fault together', ALL), ('all2_line', 'Pair', f'{two_}: every fault together, a kill at any line', dict(ALL, **LN)),
        ('late3', 'Trio', f'{three_}: late fills after a cancel', LA), ('open3', 'Trio', f'{three_}: late fills after a cancel, and half of the resting orders are shown open for up to 30 s after they filled', dict(LA, **OP)),
        ('all3', 'Trio', f'{three_}: every fault together', ALL), ('all3_line', 'Trio', f'{three_}: every fault together, a kill at any line', dict(ALL, **LN)),
        ('book', 'Run', f'{one_}: 35% of the bookings of a fill fail, late fills after a cancel', dict(LA, **BK)), ('book2', 'Pair', f'{two_}: 35% of the bookings of a fill fail, lost answers and a lookup lag', dict(AN, **BK)), ('book3', 'Trio', f'{three_}: 35% of the bookings of a fill fail, every fault together', dict(ALL, **BK)),
        ('gone', 'Run', f"{one_}: the owner withdrew his own BTC, the books still hold it; lost answers", dict(AN, gone=.2)), ('gone2', 'Pair', f'{two_}: the owner withdrew half of his own BTC; every fault together', dict(ALL, gone=.1)), ('gone3', 'Trio', f'{three_}: the owner withdrew his own BTC; late fills after a cancel', dict(LA, gone=.2)),
        ('points', 'Run', f"{one_}: the key's real budget (200 points a minute, a call waits up to 20 s); every fault together", dict(ALL, **PT)), ('points2', 'Pair', f"{two_}: the key's real budget; every fault together", dict(ALL, **PT)), ('points3', 'Trio', f"{three_}: the key's real budget, bookings that fail; every fault together", dict(ALL, **PT, **BK)),
        ('out', 'Run', f"{one_}: 35% of the bookings of a fill fail, and every restart comes after an hour to two days", dict(AN, **BK, **OUT)), ('out2', 'Pair', f"{two_}: 35% of the bookings of a fill fail, late fills, restarts after an hour to two days", dict(LA, **BK, **OUT)), ('out3', 'Trio', f"{three_}: 35% of the bookings of a fill fail, every fault together, restarts after an hour to two days", dict(ALL, **BK, **OUT)),
        ('sale', 'Sale', "sell everything with 3 to 20 resting orders on the key's real budget: cancels that land up to 35 s late, an archive that lags 45 s, up to 12 orders it does not list, a crash in the middle", {}),
        ('sale_core', 'Sale', "the core's sale in the seconds after the exchange cancelled 3 to 20 resting orders, on the key's real budget", dict(core=True)),
        ('hand', 'Hand', "a sale of the core, the lab or a harvest lot whose answer is lost, an archive that is silent for up to 50 minutes, and one to three trades of the owner's by hand on the site, of random size and time", {})]
SEED0 = 200000                                                           # arm k: seeds from SEED0 + 10000 k (the sample of the suite uses others)
# the records of the later batches are off (they write files, they decide nothing here); the three switches of the send path are at their defaults
OFF = {k: 'off' for k in ('gate', 'states', 'post_trade', 'collar', 'flow_brake', 'headroom', 'venue', 'venue_freeze', 'sentinel', 'sleeve_ctl', 'harm', 'envelope')}
isbad = lambda r: bool(r.get('error') or r['dup'] or r['orphans'] or r['unknown'] or not r['done'] or abs(r['gap']) > 1e-7 or r['sell_excess'] > 1e-7 or r.get('exit_refused'))


def code(app=None):
    f = lambda p: os.path.join(app, os.path.basename(p)) if app and p.startswith('app/') else os.path.join(ROOT, p)
    return {p: hashlib.md5(open(f(p), 'rb').read()).hexdigest() if os.path.exists(f(p)) else None for p in CODE}


def one(k, a, z, out, app):
    os.environ['BOT_HALT_MODE'] = 'warn'; os.environ['BOT_NO_CONTINUE'] = '1'; os.fsync = lambda fd: None; sys.path.insert(0, HERE); import s2c_scen as S
    _, cls, _, kw = ARMS[k]; W = list(S.DEDUP); f = open(out + '.tmp', 'w', encoding='utf-8')
    for sd in range(a, z):
        t0 = time.time(); w = W[sd % 4]
        try: r = getattr(S, cls)(S.make_schedule(sd), S.DEDUP[w], app=app, enforce=OFF, fast=not kw.get('lines'), **kw).run()
        except Exception as e: r = dict(seed=sd, error=repr(e)[:300])
        r.update(w=w, k=k, sec=round(time.time() - t0, 2)); f.write(json.dumps(r, default=str) + '\n'); f.flush()
    f.close(); S.cleanup(); os.replace(out + '.tmp', out)


def run(a):
    os.makedirs(a.folder, exist_ok=True); m = os.path.join(a.folder, 'code.json'); c = code(a.app); names = [x for x in (a.arms or '').split(',') if x]
    if os.path.exists(m) and json.load(open(m)) != c: sys.exit(f'{a.folder} was made with other code: give a new folder')
    json.dump(c, open(m, 'w'), indent=1)
    Q = [(k, SEED0 + 10000 * k + i, SEED0 + 10000 * k + min(i + PIECE, a.each)) for i in range(0, a.each, PIECE) for k, x in enumerate(ARMS) if not names or x[0] in names]
    Q = [q for q in Q if not os.path.exists(f'{a.folder}/{q[0]:02d}_{q[1]}.jsonl')]; print(f'{len(Q)} pieces to run', flush=True); live = []

    def end(p, q, tmp):
        shutil.rmtree(tmp, ignore_errors=True); f = f'{a.folder}/{q[0]:02d}_{q[1]}.jsonl'; R = [json.loads(l) for l in open(f)] if os.path.exists(f) else []; bad = [r['seed'] for r in R if isbad(r)]
        print(time.strftime('%H:%M:%S'), ARMS[q[0]][0], q[1], f'{len(R)} runs, {sum(r["sec"] for r in R):.0f} s', f'BAD {bad}' if bad else 'none bad' if R else f'FAILED {p.returncode}', flush=True)
    for q in Q + [None] * a.jobs:
        while live and (q is None or len(live) >= a.jobs):
            for x in list(live):
                if x[0].poll() is not None: live.remove(x); end(*x)
            if live and (q is None or len(live) >= a.jobs): time.sleep(.5)
        if q is None: continue
        tmp = tempfile.mkdtemp(prefix='s2clong_'); env = dict(os.environ, TMPDIR=tmp, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none')
        live.append((subprocess.Popen([sys.executable, '-X', 'utf8', os.path.abspath(__file__), 'one', str(q[0]), str(q[1]), str(q[2]), f'{a.folder}/{q[0]:02d}_{q[1]}.jsonl', a.app or ''], env=env, stdout=subprocess.DEVNULL), q, tmp))


def total(a):
    R = [json.loads(l) for f in sorted(glob.glob(a.folder + '/*_*.jsonl')) for l in open(f)]; bad = [r for r in R if isbad(r)]; A = []
    print(f"{len(R)} runs, {len({r['seed'] for r in R})} schedules, {len(bad)} bad, {sum(r['sec'] for r in R):.0f} s of work")
    for r in bad[:30]: print('  ', ARMS[r['k']][0], {q: r.get(q) for q in ('seed', 'w', 'error', 'dup_excess', 'sell_excess', 'orphans', 'unknown', 'done', 'gap', 'exit_refused')})
    for k, (nm, cls, arm, kw) in enumerate(ARMS):
        X = [r for r in R if r['k'] == k]; G = [r for r in X if not r.get('error')]
        if not X: continue
        K = collections.Counter(q[0] for r in G for q in r['kills']); s = {q: sum(f(r) for r in G) for q, f in dict(dup=lambda r: bool(r['dup']), orphans=lambda r: bool(r['orphans']), unknown=lambda r: bool(r['unknown']), not_done=lambda r: not r['done'], gap=lambda r: abs(r['gap']) > 1e-7, oversold=lambda r: r['sell_excess'] > 1e-7).items()}
        A.append(dict(arm=arm, harness=cls, seeds=[min(r['seed'] for r in X), max(r['seed'] for r in X)], runs=len(X), windows=dict(collections.Counter(r['w'] for r in X)), kills=dict(functions=len(K), total=sum(K.values())) if kw.get('lines') else dict(K), restarts=sum(r['restarts'] for r in G), steps=sum(r['steps'] for r in G), errors=len(X) - len(G), **s,
                      **(dict(failed_bookings=sum(r.get('book_faults') or 0 for r in G)) if kw.get('p_book') else {}), **(dict(longest_exit_wait_s=max((r['exit_wait'] for r in G), default=0.), exits_refused=sum(r['exit_refused'] for r in G), fewest_points=min((r['points_low'] for r in G), default=None)) if kw.get('points') or cls == 'Sale' else {}), **(dict(most_steps_unsold=max((r['held'] for r in G), default=0)) if cls == 'Sale' else {}), **(dict(booked_by_balance=sum(r['booked'] for r in G), taken_back=sum(r['back'] for r in G), second_sales=sum(r['second'] for r in G), exit_took_place=sum(bool(r['took']) for r in G), answers_lost=sum(r['tried'] for r in G), kept_by_band=sum(bool(r['band']) for r in G)) if cls == 'Hand' else {})))
        print(f'{len(X):6d}', nm, {q: v for q, v in A[-1].items() if q in ('failed_bookings', 'longest_exit_wait_s', 'exits_refused', 'fewest_points', 'most_steps_unsold', 'booked_by_balance', 'taken_back', 'second_sales', 'exit_took_place', 'answers_lost', 'kept_by_band')} or '', {q: v for q, v in dict(s, errors=len(X) - len(G)).items() if v} or 'none bad')
    if a.write:
        c = json.load(open(os.path.join(a.folder, 'code.json')))
        if c != code(): sys.exit('the code changed since this run: it does not go into the fixture')
        F = dict(what='V0.11 stage 2, batch S2C: the long run of the crash harness (tests/s2c_long.py, on tests/s2c_scen.py: Run, Pair, Trio) on the executor itself; tests/test_v011_s2c.py runs a sample of the same kind. Point kills: the state file is kept in memory and written when the process dies (Run fast=True); kills at any line: the executor writes its own files. The later stage-2 records are off',
                 code=c, runs=len(R), schedules=len({r['seed'] for r in R}), kills=sum(len(r.get('kills') or ()) for r in R), restarts=sum(r.get('restarts') or 0 for r in R), steps=sum(r.get('steps') or 0 for r in R), arms=A)
        json.dump(F, open(os.path.join(HERE, 'fixtures', 's2c_crash.json'), 'w'), indent=1); print('written: tests/fixtures/s2c_crash.json')
    return len(bad)


if __name__ == '__main__':
    if sys.argv[1:2] == ['one']: one(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6] or None); sys.exit(0)
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('cmd', choices=('run', 'sum')); P.add_argument('folder'); P.add_argument('--each', type=int, default=100); P.add_argument('--jobs', type=int, default=2); P.add_argument('--app'); P.add_argument('--arms'); P.add_argument('--write', action='store_true')
    a_ = P.parse_args(); a_.app = os.path.abspath(a_.app) if a_.app else None
    if a_.cmd == 'run': run(a_)
    sys.exit(1 if total(a_) else 0)
