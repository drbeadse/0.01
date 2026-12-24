"""Tests of the run harness v12_run.py with a toy batch on a seven-day synthetic store (python3 -B tests_b/test_run.py)."""
import sys; sys.dont_write_bytecode = True
import importlib.util, os, shutil, signal, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt
from bt import R, check, group, lib, load, run
import numpy as np

TOY = '''"""a toy batch: it reads a synthetic store on both sides of 2025-12-09"""
import sys; sys.dont_write_bytecode = True
import os, time
sys.path.insert(0, %r)
import v12_run as R
import v12_worlds as VW, lib
MARK = 'v1'
D0, D1 = lib._day('2025-12-05'), lib._day('2025-12-12')
ARMS = [R.Arm('A', 'F-SLEEVE', 'TOY A a test', 'HV1', dict(x=1), ('2018-01-01', '2025-12-08'), retest_of='B4.2-off', seen=True),
        R.Arm('A-r', 'F-SLEEVE', 'TOY A readout', 'HV1', dict(x=2), kind='variant', note='readout'),
        R.Arm('B', 'deterministic', 'TOY B check', 'MV0', dict(), note='toy'), R.Arm('C', 'deterministic', 'TOY C', 'MV0', dict()),
        R.Arm('Z', 'F-VOL', 'TOY Z', 'TFR', dict(), archived='not run: toy decision')]
def world(ctx, folder): VW.store(folder, VW.minutes('W0', VW.words(ctx.seed(0, R.W_W0)), D0, D1))
def item(ctx, i):
    if os.environ.get('TOY_SLEEP') and i == 2: open(os.environ['TOY_SLEEP'], 'w').close(); time.sleep(60)
    print('SECRET item', i); return dict(i=i, pid=os.getpid(), t=time.time())
def one(ctx): print('SECRET step'); return ctx.map(item, range(5))
def two(ctx):
    if ctx.folder is None or isinstance(lib._STORE, R._NoStore): return dict(n=0, s3=0, batch=lib.s3_batch(real=True))
    n = len(lib.minutes(D0, lib.S3_DAY)); closed = 0
    try: lib.minutes(D0, D1)
    except lib.S3Refused: closed = 1
    g = [guarded(ctx, ctx.keys['A']), guarded(ctx, None), guarded(ctx, '0' * 64)] + ctx.map(guarded, [ctx.keys['A-r'], ctx.keys['A-r']])
    with ctx.s3('the toy days after 2025-12-08'): m = len(lib.minutes(lib.S3_DAY, D1)); real = lib.s3_batch(real=True)
    return dict(n=n, s3=m, closed=closed, real=real, guarded=g)
def bars():
    i = np.arange(600); c = 100 + 3 * np.sin(i / 9.); return pd.DataFrame(dict(high=c + .2, low=c - .2, close=c, volume=1e3), index=pd.date_range('2024-01-01', periods=600, freq='5min', tz='UTC') + pd.Timedelta(minutes=5))
def guarded(ctx, key):
    import lib_engine
    try: return len(lib_engine.harvest_port(bars(), np.full(600, .002), key=key)['events'])
    except lib.UnregisteredTrial: return 'refused'
def boom(ctx):
    if os.environ.get('TOY_BOOM'): raise ValueError('SECRET number 42')
    return 1
def finish(ctx, r):
    O = R.Outcome
    return R.Result(files={'toy.json': dict(two=r['two'], x=np.float64('nan')), 'toy.csv': [dict(a=1, b=1/3), dict(a=2, c='x')]}, summary=['the only result line'], gate=dict(passed=True, n=r['two']['n']),
                    outcomes={'A': O('passed', 1.5, 2899, 'won'), 'A-r': O('ran', .5, 10), 'B': O('failed', note='lost'), 'C': O('not applicable', note='no data')},
                    deviations=[dict(id='D-V12-TOY-1', what='w', why='y')], late_arms=[R.Arm('L', 'F-SLEEVE', 'TOY L late', 'MV1', dict(), archived='not run: closed')])
import numpy as np, pandas as pd
BATCH = R.Batch('TOY', b=5, script=__file__, arms=ARMS, steps=[('one', one), ('two', two), ('three', boom)], finish=finish, s3=True, worlds={'W0': R.World(world, about='seven days')}, planned={'F-SLEEVE': 2, 'deterministic': 2, 'F-VOL': 1})
if __name__ == '__main__': sys.exit(R.main(BATCH))
''' % bt.R12

def toy(name, text=TOY):
    p = os.path.join(bt.folder(name), 'b_toy.py'); open(p, 'w').write(text); s = importlib.util.spec_from_file_location('b_toy_' + name, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m, m.BATCH, p

def permission():
    m, B, p = toy('perm'); reg = os.path.getsize(lib.REGISTER); out0 = sorted(os.listdir(lib.OUT)); real_state = os.path.join(bt.R12, 'cache', 'v12', 'TOY')
    c, s = run(B); check('real run without run_ok is refused and leaves nothing behind', c == 2 and 'run_ok_TOY.json is missing' in s and sorted(os.listdir(lib.OUT)) == out0 and os.path.getsize(lib.REGISTER) == reg and not os.path.exists(real_state), s.strip())
    h = bt.folder('perm/home'); H = R.code_hashes(p)
    for what, ch, want in (('for another batch', dict(batch='HV'), "is for batch 'HV'"), ('with a changed file', dict(files={**H, 'lib.py': '0' * 64}), 'changed lib.py'), ('without a file', dict(files={k: v for k, v in H.items() if k != 'v12_run.py'}), 'missing v12_run.py'),
                           ('with an unknown file', dict(files={**H, 'x.py': '1'}), 'unknown x.py'), ('without its list', dict(files=None), 'cannot be read')):
        bt.run_ok(B, h, **ch); c, s = run(B, home=h); check(f'run_ok {what} is refused', c == 2 and want in s and not os.path.exists(os.path.join(h, 'trials.jsonl')), s.strip()[-150:])
    open(os.path.join(h, 'out', 'run_ok_TOY.json'), 'w').write('{broken'); c, s = run(B, home=h); check('a broken run_ok is refused', c == 2 and 'cannot be read' in s)
    check('the code list holds the script, the harness, the libraries it loads by name and the worlds', {'b_toy.py', 'v12_run.py', 'lib.py', 'lib_engine.py', 'lib_stats.py', 'v12_worlds.py', 'l2_c1_worlds.py'} <= set(H), ' '.join(H))
    bt.run_ok(B, h); open(p, 'a').write('# edited after the check\n'); c, s = run(B, home=h); check('code edited after run_ok was written is refused', c == 2 and 'changed b_toy.py' in s)

def complete():
    m, B, p = toy('full'); h = bt.folder('full/home'); bt.run_ok(B, h); reg = os.path.getsize(lib.REGISTER); keep = (lib.ROOT, lib.FROZEN, lib.DLCACHE, lib.CACHE, lib._STORE, lib.dl, lib._REG)
    c, s = run(B, home=h); d = os.path.join(h, 'out', 'TOY')
    check('a permitted run completes', c == 0, s.strip()[-300:]); check('the real register is not touched by a test run', os.path.getsize(lib.REGISTER) == reg)
    check('lib is as it was after the run', keep == (lib.ROOT, lib.FROZEN, lib.DLCACHE, lib.CACHE, lib._STORE, lib.dl, lib._REG))
    check('nothing that a step prints is shown; the result line comes after the last step', 'SECRET' not in s and s.index('the only result line') > s.index('step three done'))
    L = bt.lines(os.path.join(h, 'trials.jsonl')); K = load(h, 'state', 'TOY', 'run.json')['keys']; by = {}
    for r in L: by.setdefault(r['key'], []).append(r)
    st = {i: [r['status'] for r in by[k]] for i, k in K.items()}
    check('every arm is registered first, then ran, then its verdict', st == {'A': ['registered', 'ran', 'passed'], 'A-r': ['registered', 'ran'], 'B': ['registered', 'ran', 'failed'], 'C': ['registered', 'ran'], 'Z': ['registered', 'archived']}, st)
    check('all registrations come before the first outcome, except the arm that this batch closed', [r['name'] for r in L if r['status'] == 'registered'] == [a.name for a in B.arms] + ['TOY L late'] and all(r['status'] == 'registered' for r in L[:5]))
    a = by[K['A']]; check('retest_of, seen, prereg id, t and n are in the register', a[0]['retest_of'] == 'B4.2-off' and a[0]['seen'] is True and a[0]['prereg'].startswith('research_V0.12/PREREG.md#HV1@') and a[2]['sr'] == 1.5 and a[2]['n'] == 2899 and a[2]['note'] == 'won')
    check('notes: readout, not applicable, archived', by[K['A-r']][1]['note'] == 'readout' and by[K['C']][1]['note'] == 'not applicable; no data' and by[K['Z']][1]['note'] == 'not run: toy decision' and by[K['B']][2]['note'] == 'toy; lost')
    check('the key is trials.run_key over config, window and every code file', K['A'] == lib.snap('trials').run_key(dict(batch='TOY', arm='A', app_snapshot=lib.sha256_file(lib.SNAP_HASHES), config=dict(x=1), family='F-SLEEVE', name='TOY A a test'), ('2018-01-01', '2025-12-08'), R.code_files(p).values()))
    T = lib.snap('trials').Trials(h); T.path = os.path.join(h, 'trials.jsonl'); check('count() counts every arm once, archived ones too', T.count('F-SLEEVE') == 3 and T.count('deterministic') == 2 and T.count('F-VOL') == 1)
    sh = lib.read_hash_file(os.path.join(d, 'TOY.sha256')); check('every output file has its hash', set(sh) == {f'out/TOY/{f}' for f in os.listdir(d) if f not in ('TOY.sha256', 'DONE.json')} and all(lib.sha256_file(os.path.join(h, f)) == x for f, x in sh.items()), len(sh))
    check('NaN is written as null, floats at ten digits, missing cells empty', load(d, 'toy.json')['x'] is None and open(os.path.join(d, 'toy.csv')).read() == 'a,b,c\n1,0.3333333333,\n2,,x\n')
    check('without a world the store stays closed and S3 is not opened', load(d, 'toy.json')['two'] == dict(n=0, s3=0, batch=None) and not any(r['kind'] == 'vault_open' for r in L))
    rt = load(d, 'runtime.json'); check('the time log has steps, CPU, sessions and the permission hash', set(rt['steps']) == {'one', 'two', 'three'} and rt['core_hours'] >= 0 and len(rt['sessions']) == 1 and rt['run_ok_sha256'] == lib.sha256_file(os.path.join(h, 'out', 'run_ok_TOY.json')) and rt['peak_rss_mb'] > 10)
    n = len(L); c, s = run(B, home=h); check('a second run is refused', c == 2 and 'it runs once' in s and len(bt.lines(os.path.join(h, 'trials.jsonl'))) == n, s.strip())
    check('read_done gives the gate', R.read_done('TOY', os.path.join(h, 'out')) == dict(passed=True, n=0)); open(os.path.join(d, 'gate.json'), 'a').write(' ')
    check('read_done refuses a file changed after the run', 'changed after the run' in (bt.raises(RuntimeError, R.read_done, 'TOY', os.path.join(h, 'out')) or ''))
    shutil.rmtree(os.path.join(h, 'out', 'TOY')); shutil.rmtree(os.path.join(h, 'state')); c, s = run(B, home=h); check('outputs and state removed: the register still refuses a second run', c == 2 and 'already holds outcomes' in s, s.strip())

def dry():
    m, B, p = toy('dry'); to = bt.folder('dry/to'); c, s = run(B, '--dry', 'W0', '--to', to); o = os.path.join(to, 'W0', 'out', 'TOY'); L = bt.lines(os.path.join(to, 'W0', 'trials.jsonl'))
    check('a dry run completes on the synthetic store and says that it is dry', c == 0 and '[TOY dry W0]' in s and load(o, 'DONE.json')['dry'] == 'W0', s.strip()[-200:])
    t = load(o, 'toy.json')['two']; check('S3 is refused outside ctx.s3 and read inside it, under a synthetic opening only', {k: t[k] for k in ('n', 's3', 'closed', 'real')} == dict(n=4 * 1440, s3=3 * 1440, closed=1, real=None), t)
    g = t['guarded']; check('the guarded functions of lib take the keys of ctx.keys and refuse others, in worker items too', isinstance(g[0], int) and g[0] > 0 and g[1:] == ['refused', 'refused', g[0], g[0]], g)
    v = [(r['name'], r['status']) for r in L if r['kind'] == 'vault_open']; check('the batch wrote its own vault line and closed it', v == [('vault opened: research_V0.12 TOY', 'ran'), ('vault opened: research_V0.12 TOY', 'archived')], v)
    rt = load(o, 'runtime.json'); check('the S3 read is in the time log', [x['what'] for x in rt['s3_reads']] == ['the toy days after 2025-12-08'] and rt['vault_line'].endswith('TOY'))
    check('the synthetic data are removed at the end', not [f for f in os.listdir(os.path.join(to, 'W0')) if f.startswith('data')])
    c, s = run(B, '--dry', 'W0', '--to', to); check('a second dry run in the same folder is refused', c == 2)
    c, s = run(B, '--dry', 'W0', '--to', os.path.join(bt.R12, 'out', 'x')); check('a dry run never writes inside the bot folder', c == 2 and 'outside the bot folder' in s and not os.path.exists(os.path.join(bt.R12, 'out', 'x')))
    old = os.environ.pop('V12_DRY_DIR', None); c, s = run(B, '--dry', 'W0'); check('a dry run needs its folder', c == 2 and '--to' in s); old and os.environ.update(V12_DRY_DIR=old)
    c, s = run(B, '--stop-after', 'one'); check('--stop-after belongs to dry runs', c == 2 and 'belong to dry runs' in s)
    c, s = run(B, '--list'); check('--list prints the arms and the list that run_ok needs', c == 0 and '"b_toy.py"' in s and 'archived' in s)

def closed_world():
    f = bt.folder('closed/data'); import lib_engine as E; real = lib.ROOT
    with R.synthetic_only(f) as syn:
        tries = dict(store=lambda: lib.minutes('2020-01-01', '2020-01-02'), quotes=lambda: lib.cex_quotes('2025-01-01', '2025-01-02'), inputs=lambda: E.inputs(), funding=lib.funding, cm=lib.cm, dl=lambda: lib.dl('https://data.binance.vision/x'), rv5=lib.rv5_daily, close=lib.daily_close)
        keep = E.V011_CACHE; E.V011_CACHE = os.path.join(f, 'nothing')                # should the closed door fail one day, this test still loads no real inputs
        try: said = {k: bt.raises(Exception, fn) for k, fn in tries.items()}
        finally: E.V011_CACHE = keep
        check('in a dry run no loader reaches real data', all(said.values()) and all(said[k].startswith('dry run') for k in ('store', 'quotes', 'inputs', 'dl')) and lib.ROOT != real, {k: str(v)[:60] for k, v in said.items()})
        check('nothing was copied into the fixture cache', os.listdir(os.path.join(f, 'cache')) == [])
    check('synthetic data outside cache/tmp are refused', bt.raises(RuntimeError, R.synthetic_only('/tmp').__enter__) is not None)

def resume():
    m, B, p = toy('resume'); to = bt.folder('resume/to'); c, s = run(B, '--dry', 'W0', '--to', to, '--stop-after', 'one'); st = os.path.join(to, 'W0', 'state', 'TOY'); v1 = [R._load(os.path.join(st, f))for f in ()]
    check('an interrupted run leaves checkpoints and no outputs', c == 0 and not os.path.exists(os.path.join(to, 'W0', 'out', 'TOY')) and list(load(st, 'run.json')['steps']) == ['one'])
    n = len(bt.lines(os.path.join(to, 'W0', 'trials.jsonl'))); c, s = run(B, '--dry', 'W0', '--to', to)
    L = bt.lines(os.path.join(to, 'W0', 'trials.jsonl')); reg = [r for r in L if r['status'] == 'registered']
    check('it goes on from its checkpoints and says so', c == 0 and 'resumed (session 2)' in s and 'step one kept' in s and 'step two done' in s, s.strip()[:300]); check('a resumed run registers nothing twice', n == 5 and len(reg) == 6 and len({r['key'] for r in reg}) == 6)
    rt = load(to, 'W0', 'out', 'TOY', 'runtime.json'); check('the resume is in the time log', rt['resumed'] is True and [x['steps_found'] for x in rt['sessions']] == [0, 1])

def killed():
    m, B, p = toy('killed'); to = bt.folder('killed/to'); flag = os.path.join(to, 'flag'); env = {**os.environ, 'TOY_SLEEP': flag}
    P = subprocess.Popen([sys.executable, '-B', p, '--dry', 'W0', '--to', to], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); t = time.time()
    while not os.path.exists(flag) and time.time() - t < 90: time.sleep(.2)
    c, s = run(B, '--dry', 'W0', '--to', to); check('a second process of a running batch is refused', c == 2 and 'running in another process' in s, s.strip())
    P.send_signal(signal.SIGKILL); P.wait(); st = os.path.join(to, 'W0', 'state', 'TOY'); ck = next(os.path.join(st, x) for x in os.listdir(st) if x.startswith('ck_')); a = {f: R._load(os.path.join(ck, f)) for f in sorted(os.listdir(ck))}
    check('a run killed inside ctx.map keeps the finished items', sorted(a) == ['one.00000.pkl', 'one.00001.pkl'], sorted(a)); open(os.path.join(ck, 'one.00001.pkl'), 'ab').write(b'x')
    c, s = run(B, '--dry', 'W0', '--to', to, '--workers', '2'); b = R._load(os.path.join(ck, 'one.pkl'))['v']
    check('the next start keeps the good item, repeats the damaged one and completes with two workers', c == 0 and b[0] == a['one.00000.pkl']['v'] and b[1]['t'] != a['one.00001.pkl']['v']['t'] and [x['i'] for x in b] == list(range(5)) and b[2]['pid'] != os.getpid(), s.strip()[-160:])

def cut_off():
    """the process dies between the outcome lines and DONE.json: the next start writes the rest, nothing twice"""
    m, B, p = toy('cut'); to = bt.folder('cut/to'); wa = R.write_atomic
    def dies(q, data):
        if q.endswith('DONE.json'): raise OSError('disk')
        wa(q, data)
    R.write_atomic = dies
    try: c, s = run(B, '--dry', 'W0', '--to', to)
    finally: R.write_atomic = wa
    reg = os.path.join(to, 'W0', 'trials.jsonl'); n = len(bt.lines(reg)); check('without DONE.json the batch is not complete', c == 1 and R.read_done('TOY', os.path.join(to, 'W0', 'out')) is None and 'the only result line' not in s)
    c, s = run(B, '--dry', 'W0', '--to', to); check('the next start completes it and no register line is written twice', c == 0 and len(bt.lines(reg)) == n and 'the only result line' in s, (n, len(bt.lines(reg)), s.strip()[-200:]))

def fixed_code():
    m, B, p = toy('fix'); to = bt.folder('fix/to'); os.environ['TOY_BOOM'] = '1'; c, s = run(B, '--dry', 'W0', '--to', to); del os.environ['TOY_BOOM']; st = os.path.join(to, 'W0', 'state', 'TOY')
    check('a failing step stops the run and shows only the kind of the error', c == 1 and 'step three failed: ValueError' in s and '42' not in s.replace(st, '') and 'SECRET' not in s and 'number 42' in open(os.path.join(st, 'error_1.txt')).read(), s.strip()[-250:])
    m2, B2, p2 = toy('fix', TOY.replace("MARK = 'v1'", "MARK = 'v2'")); c, s = run(B2, '--dry', 'W0', '--to', to); check('changed code after an interrupted run is refused', c == 2 and 'its code has changed since (b_toy.py)' in s, s.strip())
    c, s = run(B2, '--dry', 'W0', '--to', to, '--after-fix', 'the toy raised'); L = bt.lines(os.path.join(to, 'W0', 'trials.jsonl')); arch = [r for r in L if r['status'] == 'archived' and 'interrupted run' in r.get('note', '')]
    check('--after-fix archives the old keys, registers new ones and runs every step again', c == 0 and len(arch) == 5 and 'the toy raised' in arch[0]['note'] and len({r['key'] for r in L if r['status'] == 'registered'}) == 11 and 'step one done' in s, s.strip()[-300:])
    e = load(to, 'W0', 'out', 'TOY', 'runtime.json')['earlier_runs']; check('the earlier run is in the time log', len(e) == 1 and e[0]['changed'] == ['b_toy.py'])

def declarations():
    m, B, p = toy('decl'); to = lambda i: bt.folder(f'decl/{i}'); A = R.Arm; k = [0]
    def bad(what, want, code=2, **ch):
        k[0] += 1; B2 = R.Batch(**{**B.__dict__, **ch}); d = to(k[0]); c, s = run(B2, '--dry', 'W0', '--to', d); st = os.path.join(d, 'W0', 'state', 'TOY'); e = ''.join(open(os.path.join(st, f)).read() for f in os.listdir(st) if f.startswith('error_')) if os.path.isdir(st) else ''
        check(what, c == code and want in s + e and not os.path.exists(os.path.join(d, 'W0', 'out', 'TOY', 'DONE.json')), (s + e).strip()[-130:])
    small = dict(steps=[('two', lambda ctx: dict(n=0))], planned=None); F = lambda **c: (lambda ctx, r: R.Result(**{**m.finish(ctx, dict(two=dict(n=0))).__dict__, **c}))
    bad('a number of keys that is not 2.9\'s is refused', 'planned keys', planned={'F-SLEEVE': 3}); bad('a variant without readout or reading is refused', "starts with 'readout'", arms=[A('a', 'F-SLEEVE', 'n', 'HV1', {}, kind='variant')], planned=None)
    bad('a re-test that is not marked as seen is refused', 'a re-test is seen', arms=[A('a', 'F-SLEEVE', 'n', 'HV1', {}, retest_of='B1')], planned=None); bad('a batch that needs another one waits for it', 'runs after TF0', needs=('TF0',))
    bad('an arm without an outcome stops the publication', "missing ['C']", 1, **small, finish=F(outcomes={k_: v for k_, v in m.finish(None, dict(two=dict(n=0))).outcomes.items() if k_ != 'C'}))
    bad('a table with a row per order is refused', 'statistics only', 1, **small, finish=F(files={'x.csv': [dict(i=i) for i in range(5001)]})); bad('a list with a value per minute is refused', 'statistics only', 1, **small, finish=F(files={'x.json': dict(a=[0] * 6000)}))
    bad('a file name that leaves the folder is refused', 'not a file name', 1, **small, finish=F(files={'../x.json': {}})); bad('a note that the register would cut is refused', 'longer than the register keeps', 1, **small, finish=F(outcomes={**m.finish(None, dict(two=dict(n=0))).outcomes, 'B': R.Outcome('failed', note='x' * 301)}))
    bad('a wrong deviation id is refused', 'D-V12-TOY-', 1, **small, finish=F(deviations=[dict(id='D-1')])); bad('S3 in a batch declared without it is refused', 'declared without S3', 1, s3=False)
    B3 = R.Batch(**{**B.__dict__, 'blocked': lambda ctx: 'not run: data defect'}); c, s = run(B3, '--dry', 'W0', '--to', to('blocked')); L = bt.lines(os.path.join(to('blocked'), 'W0', 'trials.jsonl'))
    check('a blocked batch registers and archives every arm and computes nothing', c == 0 and [r['note'] for r in L if r['status'] == 'archived'] == ['not run: data defect', 'readout; not run: data defect', 'toy; not run: data defect', 'not run: data defect', 'not run: toy decision'] and 'step' not in s.split('no step runs')[1], s.strip()[-200:])
    B4 = R.Batch(**{**B.__dict__, 'name': 'TOY2'}); d = to('dup'); run(B, '--dry', 'W0', '--to', d); c, s = run(B4, '--dry', 'W0', '--to', d); check('a trial that another batch registered is refused', c == 2 and 'already registered by another run' in s, s.strip())
    x = os.path.join(d, 'raw.py'); open(x, 'w').write('import lib_engine\nlib_engine._harvest_port\nlib.f.__wrapped__\n'); check('code that goes around the trial wrapper is refused', bt.raises(lib.UnregisteredTrial, lib.audit_raw_calls, x, True) is not None)

def tools():
    m, B, p = toy('tools'); c = R.Ctx(B, None, 'W0', 1); check('seeds follow 2.8', (c.seed(0), c.seed(3, R.W_W0)) == (20261222 + 5000, 20261222 + 5000 + 3 + 300))
    d = R.discount(); check('the S3 discount comes from the hashed file of L2.C', (round(d['t'], 3), round(d['nw'], 3), d['K']) == (3.680, 3.864, 651), d); check('power.csv is found with its hash', R.pinned('power.csv').endswith('out/power.csv'))
    check('a file of out/ without a hash is refused', bt.raises(RuntimeError, R.pinned, 'downloads.jsonl') is not None)
    import v12_worlds as VW; a, b = lib._day('2025-12-01'), lib._day('2025-12-12'); w = VW.words(1); M = VW.minutes('PW', w, a, b)
    ok = (M['l'] <= np.minimum(M['o'], M['c'])).all() and (M['h'] >= np.maximum(M['o'], M['c'])).all() and (M['o'][1:] == M['c'][:-1]).all() and ((M['vs'] == 0) == (M['flag'] == 1)).all()
    check('PW minutes have the shape of the store\'s minutes and about 4% without a trade', ok and len(M['em']) == (b - a) * 1440 and .02 < (M['flag'] == 1).mean() < .06, float((M['flag'] == 1).mean()))

for g in (permission, complete, dry, closed_world, resume, killed, cut_off, fixed_code, declarations, tools): group(g)
bt.end()
