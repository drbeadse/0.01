"""9.9.3 batch C5 (adaptive-intelligence report, proposal D): the expectation-vs-reality monitor (app/surprise.py). The PIT of the last
1h/4h/1d moves in R53's band (exact, the same recipe as rangemodel.bands) and R62's (approximate), the extreme flags, the rolling log,
the Telegram alert (once per horizon and side per cooldown) and that it changes no order. Synthetic minute prices (seeded): calibrated
on a constant-volatility walk, extreme on an injected crash. The audit's finding it serves: evidence/analog U1/r6_surprise.py and X3
(R53 marks 7-9 of 24 hours outside its 80% band on a crash day, expected 4.8; nothing read that signal)."""
import os, sys, json, math, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import surprise as SP, rangemodel as RGM
fails = []; HOMES = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600]); (None if cond else fails.append(name))

rng = np.random.default_rng(11); days = 430; n = days * 1440
ix = pd.date_range('2025-01-01', periods=n, freq='1min', tz='UTC'); sig_m = .02 / math.sqrt(1440)          # 2% a day
lc = np.log(50000.) + np.cumsum(rng.normal(0, sig_m, n)); c = np.exp(lc)
M = pd.DataFrame(dict(open=c, high=c * 1.0002, low=c * .9998, close=c, volume=1.), index=ix)
h = tempfile.mkdtemp(); HOMES.append(h); msgs = []; T = [1_900_000_000.]
mon = SP.Monitor(h, notify=msgs.append, clock=lambda: T[0])

# ---- 1. exact against R53's own band: a move that ends on R53's 10% level has a PIT of 0.10
k = n - 24 * 60 * 20; k -= (k % 60) + 1                                   # the last minute of an hour (HH:59)
hc = RGM.hourly(M.iloc[:k + 1]); b = RGM.bands(hc)
q10 = b[1]['q10']; q90 = b[1]['q90']
m2 = M.iloc[:k + 61].copy(); m2.iloc[-1, m2.columns.get_loc('close')] = q10      # one hour later the price is exactly R53's 10% level
o = mon.step(m2)
check('1 a move that ends on R53\'s 10% level of the hour before: PIT 0.10 (the same recipe as rangemodel.bands)', abs(o['pit']['1h']['r53'] - .10) < .003, (o['pit']['1h'], q10))
m2.iloc[-1, m2.columns.get_loc('close')] = q90; mon.pkey = None; o = mon.step(m2)
check('1 ... and on its 90% level: PIT 0.90', abs(o['pit']['1h']['r53'] - .90) < .003, o['pit']['1h'])
check('1 the 1-day row says it was not part of R53\'s test', 'לא נבדק' in o['pit']['1d'].get('note', ''), o['pit']['1d'])
check('1 R62\'s approximate PIT is there too', 0 <= o['pit']['1h'].get('r62', -1) <= 1, o['pit']['1h'])

# ---- 2. calibrated on a constant-volatility walk: the tails hold about their share
pits = {'1h': [], '4h': []}
for kk in range(n - 24 * 60 * 150, n, 12 * 60):
    o = mon.step(M.iloc[:kk])
    for hh in pits:
        if o and o['pit'].get(hh, {}).get('r53') is not None: pits[hh].append(o['pit'][hh]['r53'])
for hh, v in pits.items():
    a = np.asarray(v); lo = float(np.mean(a < .1)); hi = float(np.mean(a > .9))
    check(f'2 {hh}: {len(a)} bars, the PITs are spread (below 0.1: {lo:.2f}, above 0.9: {hi:.2f}, between 0.03 and 0.2 each)', len(a) >= 250 and .03 <= lo <= .2 and .03 <= hi <= .2 and .35 <= np.median(a) <= .65, (lo, hi, np.median(a)))

# ---- 3. a crash: extreme flags and one alert per cooldown
m3 = M.iloc[:n - 60].copy(); cl = m3.close.values.copy(); cl[-30:] = cl[-31] * np.linspace(1, .92, 30); m3['close'] = cl
T[0] += 86400; n0 = len(msgs); o = mon.step(m3)
check('3 an 8% fall in 30 minutes: the 1-hour PIT is below 1%', o['pit']['1h']['r53'] < .01, o['pit']['1h'])
check('3 ... flagged as extreme and strong, down', '1h_down' in o['extreme'] and '1h_down' in o['strong'], o)
check('3 ... one Telegram alert that says it changes no order', len(msgs) == n0 + len([s for s in o['strong'] if s.endswith('_down')]) and 'אף פקודה לא משתנה' in msgs[-1], msgs[n0:])
T[0] += 3600; o = mon.step(m3); check('3 the same extreme an hour later: no second alert (6-hour cooldown)', len(msgs) == n0 + len([s for s in o['strong'] if s.endswith('_down')]), msgs[n0:])
T[0] += 7 * 3600; mon.step(m3); check('3 after the cooldown it alerts again', len(msgs) > n0 + 1, len(msgs) - n0)
mon2 = SP.Monitor(h, cfg=dict(alert=False), notify=msgs.append, clock=lambda: T[0] + 86400); n1 = len(msgs); mon2.step(m3)
check('3 surprise.alert false: no message', len(msgs) == n1)

# ---- 4. the rolling log and the page
rows = mon.rows(); v = mon.view()
check('4 every bar is in the log with its PITs', len(rows) >= 300 and 'r53' in rows[-1]['1h'], rows[-1])
check('4 the page has the calibration of the log (share in each 5% tail) and the extremes', '1h' in v['calibration'] and v['extremes'] and v['extremes'][0]['ex'], v['calibration'])
mon3 = SP.Monitor(h, cfg=dict(keep_days=1), clock=lambda: T[0])
open(mon3.lpath, 'a').write(('{"t":"x","px":1,"ex":[]}\n') * 1000); mon3._log(dict(t='y', px=1., pit={}, extreme=[]))
check('4 the log is cut to keep_days (288 bars a day)', len(mon3.rows()) <= 288 + 1, len(mon3.rows()))
check('4 surprise.on false: nothing is computed', SP.Monitor(h, cfg=dict(on=False)).step(M) is None)
check('4 too little history: nothing (no guess)', SP.Monitor(h).step(M.iloc[:1440 * 10]) is None)

# ---- 5. it changes no order: livebot reads only 'active' and 't' of plan['surprise'], and only with the D1 rule on (default off)
import livebot as LB
src = open(os.path.join(os.path.dirname(LB.__file__), 'livebot.py'), encoding='utf-8').read()
check('5 livebot never reads the monitor\'s fields (pit, extreme, strong)', all(f"'{k}'" not in src for k in ('pit', 'strong')) and "get('extreme')" not in src)
for x in HOMES: shutil.rmtree(x, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
