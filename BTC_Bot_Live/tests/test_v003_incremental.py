"""V0.03, the engine that computes only what is new (9.9.10, 9.9.15 to 9.9.19). Measured on the real minutes (8,052,007): the daily
prep took 72.5 seconds on the build machine (141 to 334 on the user's computer, where it delays that candle's orders), 26 of them in the
frozen harvest_walk, whose choice for a year comes only from the years before it (the same choices with the history cut on 10.6, 20.11
and 8.12.2026). That walk is now computed once a year (or when its fee, capital, cap or start change): the prep took 17.1 seconds with
an identical result. Switch engine_safety.prep_walk_cache off = computed every day as before."""
import os, sys, json
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
from eng993 import make_home, import_engine, check, done
os.environ['BOT_NO_CONTINUE'] = '1'
home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False))
E = import_engine(home)
calls = []
def fake_walk(b5, vol5, may5, day, nd, cap_usd, fee, cap, ts):
    calls.append((int(b5.index[-1].year), fee)); return 'r', [(2025, np.float64(1.0), 2.0, 99.0, 1.0), (int(b5.index[-1].year), 1.5, 2.5, 99.0, 1.0)]
E.M.harvest_walk = fake_walk
b5 = pd.DataFrame(dict(close=[1., 2.]), index=pd.to_datetime(['2026-12-01', '2026-12-08'], utc=True)); ts = pd.Timestamp('2026-12-06', tz='UTC')
r1 = E.walk_cached(b5, None, None, None, 10, 500., .0025, .1, ts); r2 = E.walk_cached(b5, None, None, None, 10, 500., .0025, .1, ts)
check('1a. the same year, fee, capital, cap and start: the walk runs once, the second prep reads the same choices', len(calls) == 1 and r1[1] == r2[1] and r2[1][0] == (2025, 1.0, 2.0, 99.0, 1.0), (calls, r1, r2))
check('1b. the cache is kept on disk (a restart does not compute it again), as plain numbers', json.load(open(E.WALKF, encoding='utf-8'))['choices'][0] == [2025, 1.0, 2.0, 99.0, 1.0])
E.WALKC.clear(); r3 = E.walk_cached(b5, None, None, None, 10, 500., .0025, .1, ts)
check('1c. after a restart (memory empty) the file answers', len(calls) == 1 and r3[1] == r1[1])
E.walk_cached(b5, None, None, None, 10, 500., 0., .1, ts)
check('1d. a new fee (the measured one) computes again', len(calls) == 2 and calls[-1] == (2026, 0.))
b6 = pd.DataFrame(dict(close=[1., 2.]), index=pd.to_datetime(['2026-12-01', '2027-01-02'], utc=True)); E.walk_cached(b6, None, None, None, 10, 500., 0., .1, ts)
check('1e. a new year computes again (its choice is made from the year that just ended)', len(calls) == 3 and calls[-1] == (2027, 0.))
E.conf.setdefault('engine_safety', {})['prep_walk_cache'] = False; E.walk_cached(b6, None, None, None, 10, 500., 0., .1, ts)
check('1f. switch off: computed every day, as before', len(calls) == 4)
src = open(os.path.join(home, 'app', 'engine.py'), encoding='utf-8').read()
check('1g. the daily prep goes through the cache; harvest_params kept its own (year and fee)', "_,choices=walk_cached(b5,vol5,may5,day,len(idx),p['capital']/2,p['fee'],p['cap'],ts)" in src
      and "if int(c.get('year'))==y and abs(float(c.get('fee'))-fee)<1e-9: return c" in src)
done()
