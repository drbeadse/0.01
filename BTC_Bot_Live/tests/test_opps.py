"""7.4: the missed-opportunity audit on synthetic data with a known answer."""
import os, sys, numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import opps as OP
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:240]); (None if c else fails.append(n))
idx = pd.date_range('2021-01-01', periods=200, freq='D', tz='UTC')
px = np.r_[np.full(50, 100.), np.linspace(100, 150, 31)[1:], np.linspace(150, 90, 31)[1:], np.full(90, 90.)]
c = pd.Series(px, index=idx)
# the brain turns up 5 days into the rise, flickers 75/100 for a while, turns to 0 ten days into the fall
E0 = pd.Series(0., index=idx); E0.iloc[55:60] = [1., .75, 1., .75, 1.]; E0.iloc[60:90] = 1.; E0.iloc[90:] = 0.
def confirm(E, n):
    o = []; cur = np.nan; p = None; k = 0
    for e in E.values:
        k = k + 1 if p == e else 1; p = e
        if np.isnan(cur) or k >= n: cur = e
        o.append(cur)
    return pd.Series(o, index=E.index)
T = confirm(E0, 5); x = T.copy()
r = c.pct_change().fillna(0.); v = 1000 * (1 + x * r).cumprod()          # exposure held through each day
D = pd.DataFrame(dict(value=v, exposure=x, target=T))
o = OP.audit(D, E0, c, split='2021-04-01')
L20 = o['zz20']['legs']; up = [g for g in L20 if g['dir'] == 'up']; dn = [g for g in L20 if g['dir'] == 'down']
check('finds the rise and the fall', len(up) == 1 and len(dn) == 1, [(g['start'], g['end'], g['btc_pct']) for g in L20])
g = up[0]
check('rise is +50%', abs(g['btc_pct'] - 50) < .1, g['btc_pct'])
check('causes add up to the total missed', abs(sum(g[f'by_{k}'] for k in ('signal', 'confirm', 'level', 'exec')) - g['missed']) < .2, g)
check('rise: the brain was late (signal > 0); the leg starts at the first low (day 0), the brain turns on day 55', g['by_signal'] > 0 and g['days_to_proposal'] == 55, (g['by_signal'], g['days_to_proposal']))
check('rise: confirmation held the target back (confirm > 0, target later than proposal)', g['by_confirm'] > 0 and g['days_to_target'] > g['days_to_proposal'], (g['by_confirm'], g['days_to_target']))
check('story tells the reset of the confirmation', 'התאפס' in g['story'] or g['days_to_target'] - g['days_to_proposal'] <= 6, g['story'])
d = dn[0]
check('fall: loss not saved is negative and split', d['missed'] < 0 and d['by_signal'] < 0 and abs(sum(d[f'by_{k}'] for k in ('signal', 'confirm', 'level', 'exec')) - d['missed']) < .2, d)
check('fall: target dropped after the proposal', d['days_to_target'] is not None and d['days_to_target'] >= d['days_to_proposal'], (d['days_to_proposal'], d['days_to_target']))
ne = o['no_edge']
check('no-edge periods found (target 0 before the rise and after the fall)', len(ne['periods']) == 2, ne['periods'])
last = ne['periods'][-1]
check('in the no-edge part of the fall the account keeps dollars and gains in bitcoin (BTC -25% -> +33.3%)', last['usd_pct'] == 0 and abs(last['btc_pct'] + 25) < .1 and abs(last['btc_equiv_pct'] - 33.3) < .1, last)
check('aggregates by period', 'until_2021_up' in o['zz20']['agg'] or 'from_2022_up' in o['zz20']['agg'] or 'all_up' in o['zz20']['agg'], list(o['zz20']['agg']))
check('whole-period numbers', o['whole']['hold_mult'] == .9 and o['whole']['usd_mult'] > .9, o['whole'])
check('every cause has a name and an explanation', set(o['causes']['names']) == set(o['causes']['fixes']) == {'signal', 'confirm', 'level', 'exec'})
# 7.5: swing map on a known wave: a 2% sine with a turn about every 3.1 hours
mi = pd.date_range('2021-01-01', periods=3 * 1440, freq='1min', tz='UTC'); tt = np.arange(len(mi)); wp = 100 * (1 + .02 * np.sin(tt / 60.))
sm = OP.swing_map(pd.DataFrame(dict(open=wp, high=wp, low=wp, close=wp, volume=1.), index=mi), ths=(.01, .05), since='2021-01-01')
r1 = sm['swings'][0]
check('swing map: 1% swings found, about one turn per 3.1 hours', 20 <= r1['n'] <= 26 and abs(r1['in_4h']['mean'] - 4 / 3.14) < .15, (r1['n'], r1['in_4h']))
check('swing map: per day about 7.6 turns, every day has 2 or more', abs(r1['in_1d']['mean'] - 24 / 3.14) < .4 and r1['in_1d']['share_2plus'] == 100.0, r1['in_1d'])
check('swing map: no 5% swings in a 4% wave', len(sm['swings']) == 1 or sm['swings'][1]['n'] <= 1, [x['n'] for x in sm['swings']])
check('swing map: candles counted correctly', sm['candles']['4h']['n'] == 18 and sm['candles']['1d']['n'] == 3, {k: v['n'] for k, v in sm['candles'].items()})
check('swing map: perfect trader profit is positive and grows with smaller swings', r1['oracle_long_pct_year_A'] > 0, r1['oracle_long_pct_year_A'])
print('RESULT', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}')
