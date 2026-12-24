"""The toy batch of the harness tests (test_run.py, test_run_resume.py): three steps on a seven-day synthetic store."""
import sys; sys.dont_write_bytecode = True
import importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt

TOY = '''"""a toy batch: it reads a synthetic store on both sides of 2025-12-09"""
import sys; sys.dont_write_bytecode = True
import os, time
sys.path.insert(0, %r)
import v12_run as R
import v12_worlds as VW, lib
MARK = 'v1'
S3 = True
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
BATCH = R.Batch('TOY', b=5, script=__file__, arms=ARMS, steps=[('one', one), ('two', two), ('three', boom)], finish=finish, s3=S3, worlds={'W0': R.World(world, about='seven days')}, planned={'F-SLEEVE': 2, 'deterministic': 2, 'F-VOL': 1})
if __name__ == '__main__': sys.exit(R.main(BATCH))
''' % bt.R12

def toy(name, text=TOY):
    """write the batch into a folder of its own and import it: (module, its batch, its path). The same name again replaces the file"""
    p = os.path.join(bt.folder(name), 'b_toy.py'); open(p, 'w').write(text); s = importlib.util.spec_from_file_location('b_toy_' + name, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m, m.BATCH, p
