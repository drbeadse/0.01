"""9.9.3 batch C4 (audit v2 N9, stage 6.2): the missed-opportunity report gives the reason from the gates recorded at that moment and
counts fills in shadow. The 9.9.2 report (research_safety.missed off) is shown first: a fixed sentence about 8.1 and 'did nothing' for
an account that filled in shadow."""
import sys, os, tempfile, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import missed as MS
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:400]); (None if cond else fails.append(name))
S0 = dict(MS.SAFE)

day = '2026-11-10'; t0 = pd.Timestamp(day, tz='UTC'); ix = pd.date_range(t0, periods=1440, freq='1min')
p = 70000 * (1 + .012 * np.sin(np.arange(1440) / 1440 * 2 * np.pi * 3))           # three swings of ~2.4% in the day
m = pd.DataFrame(dict(open=p, high=p * 1.0005, low=p * .9995, close=p), index=ix)
T = lambda hhmm: int((t0 + pd.Timedelta(hhmm)).timestamp())
def snap(t, mode='live', core=.5, btc=.5 / 70000 * 1000, bid='placed', level=68500., swing_p=.72, cost='פתוח'):
    return dict(t=t, px=70000., real={'main': dict(mode=mode, equity=1000., usd=500., btc=btc, core_target=core, orders=[], not_trading=None)},
                plan=dict(core_target=core, decision_day=day, bid_state=bid, bid_level=level, swing_p=swing_p, short=False), board=[['cost_gate', cost, 'info', 'שער העלות']])
snaps = [snap(T('0h')), snap(T('6h'), bid='filled'), snap(T('12h'), core=.75)]
home = tempfile.mkdtemp(); os.makedirs(os.path.join(home, 'state', 'live'))
with open(os.path.join(home, 'state', 'live', 'journal.csv'), 'w', encoding='utf-8') as f:
    f.write('t,mode,kind,sleeve,side,price,usd\n'); f.write(f"{day} 03:10:00,shadow,fill,bid,buy,69000,10\n")
gates = dict(swing_on=True, swing_real=False, swing_needs_confirm=True, swing_ok=False, swing_theta=.65, mode='live')

MS.SAFE.update(real_reasons=False, shadow_fills=False); r0 = MS.build(m, day, home=home, snaps=snaps, gates=gates)
w0 = [x for x in r0['rows'] if x['window'] == '1h']; why0 = sum((x['why'] or [] for x in w0), [])
check('9.9.2 reproduced: every reason ends with the fixed "no proven method ... until 8.1" sentence', any('8.1' in x for x in why0) and all(x != 'קניית טווח ממתינה ב-68,500$' for x in why0), set(why0))
h3 = next(x for x in w0 if x['at'] == '03:00'); check('9.9.2 reproduced: the hour in which the account filled in shadow says "did nothing"', h3['real'] == 'לא פעל', h3)

MS.SAFE.update(S0); r1 = MS.build(m, day, home=home, snaps=snaps, gates=gates)
w1 = [x for x in r1['rows'] if x['window'] == '1h']; why1 = sum((x['why'] or [] for x in w1), [])
check('9.9.3: no reason carries the fixed 8.1 sentence', not any('8.1' in x for x in why1), set(why1))
h1 = next(x for x in w1 if x['at'] == '00:00'); h7 = next(x for x in w1 if x['at'] == '07:00'); h13 = next(x for x in w1 if x['at'] == '15:00')
check('9.9.3: 00:00 reads the 00:00 snapshot: the core at its target, the range buy resting at its level, the swing paper-only',
      any('הליבה ביעד (50%' in x for x in h1['why']) and 'קניית טווח ממתינה ב-68,500$' in h1['why'] and any('swing_real' in x for x in h1['why']), h1['why'])
check('9.9.3: 07:00 reads the 06:00 snapshot (the range buy already filled), never a later one', 'קניית הטווח של היום כבר בוצעה' in h7['why'] and not any('75%' in x for x in h7['why']), h7['why'])
check('9.9.3: 15:00 reads the 12:00 snapshot: the core on its way to a new target of 75%', any('בדרך ליעד 75%' in x for x in h13['why']), h13['why'])
h3 = next(x for x in w1 if x['at'] == '03:00')
check('9.9.3: the shadow fill is counted ("a fill in shadow"), and the summary counts it', h3['real'] == 'מילוי בצל' and h3['why'] is None and r1['summary']['1h']['shadow_captured'] >= 1, (h3, r1['summary']['1h']))
g2 = dict(gates, swing_real=True); r2 = MS.build(m, day, home=home, snaps=snaps, gates=g2); h1b = next(x for x in r2['rows'] if x['window'] == '1h' and x['at'] == '00:00')
check('9.9.3: with swing_real on and no phrase the reason is the missing phrase', any('ממתינה למשפט' in x for x in h1b['why']), h1b['why'])
sh = [snap(T('0h'), mode='shadow', cost='סגור')]; r3 = MS.build(m, day, home=home, snaps=sh, gates=gates); h1c = next(x for x in r3['rows'] if x['window'] == '1h' and x['at'] == '00:00')
check('9.9.3: shadow mode and a closed cost gate are named', 'מצב צל: פקודות מדומות בלבד' in h1c['why'] and any('שער העלות סגור' in x for x in h1c['why']), h1c['why'])
r4 = MS.build(m, day, home=home, snaps=[], gates=gates); check('9.9.3: no snapshot: says so', any('אין תמונת מצב' in x for x in (r4['rows'][0]['why'] or [])), r4['rows'][0])

es = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'engine.py'), encoding='utf-8').read()
check('engine: the missed report gets the swing gates; whynot shows paper-only / waiting for the phrase / off',
      'gates=swing_gates()' in es and "'נייר בלבד'" in es and "'ממתין למשפט'" in es and "RSF('missed').get('whynot_swing',True)" in es)
print('passed all' if not fails else f'FAILED {len(fails)}: {fails}')
sys.exit(1 if fails else 0)
