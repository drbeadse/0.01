"""9.9.17: the bot paces its paper work by the computer it runs on; the waiting time of a limit set by the execution study (and taken
back); the margin key found without a key typed by hand; four upgrades of V7's core target tested by a gate written in advance; the
account's step plan on paper; the fixed numbers in one list. Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile, re
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9217/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9217/api/spot/rest'
os.environ.pop('BOT_HALT_MODE', None)
import numpy as np, pandas as pd
import v7lab as VL, tradeplan as TP, constants as KS, consensus as CN, autoresearch as AR, mock_cex as MK, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
eng = src('engine.py')

# ---------------------------------------------------------------- 1. the pace of the computer
ns = {'ES': lambda k, d=True: True}; m = re.search(r"PACE=\{.*?(?=\ndef cycle_end)", eng, re.S); exec(m.group(0), ns)
a0 = [ns['pace_due']('ctrl', 300 * i) for i in range(4)]
for _ in range(40): ns['pace_note'](120.)
m1 = ns['PACE']['mode']; ns['PACE']['last'].clear(); a1 = [ns['pace_due']('ctrl', 300 * i) for i in range(7)]
for _ in range(40): ns['pace_note'](200.)
m2 = ns['PACE']['mode']; ns['PACE']['last'].clear(); a2 = [ns['pace_due']('ctrl', 300 * i) for i in range(25)]
for _ in range(60): ns['pace_note'](20.)
m3 = ns['PACE']['mode']; a3 = [ns['pace_due']('ctrl', 300 * (100 + i)) for i in range(3)]
check('1a. the bot measures how long a bar takes on this computer: a fast one runs the paper control accounts every bar; at 120 seconds a bar every 15 minutes; at 200 every hour; and back to every bar when the computer is fast again (a new, stronger PC is used in full)',
      all(a0) and m1 == 'every 15 minutes' and a1 == [True, False, False, True, False, False, True] and m2 == 'every hour' and sum(a2) == 3 and m3 == 'every bar' and all(a3), (m1, a1, m2, sum(a2), m3))
ns['ES'] = lambda k, d=True: False; check('1b. engine_safety.pace off = every bar on any computer', all(ns['pace_due']('ctrl', 300 * i) for i in range(5)))
blk = eng.split("ctrl_now=pace_due('ctrl',bar)")[1].split("try: rc99_loop(m)")[0]; money = eng.split("tk('persist'); m=merged(m0,until)")[1].split("tk('live_plan')")[0]
check('1c. only the control accounts and the V8 candidate are paced; nothing between the merge and the plan for real money reads the pace', 'if ctrl_now else ()' in blk and 'SIMVT is not None and ctrl_now' in blk and 'pace_due' not in money and 'PACE' not in money)

# ---------------------------------------------------------------- 2. the waiting time, automatic, and the margin key
MK.serve(9217); time.sleep(.3)
with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 106., 'BTC': 0.}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
bot = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=4), notify=lambda m: pushed.append(m), log=lambda *a: None)
bot.save_keys(MK.KEY, MK.SECRET, 'sub1'); bot.set_plan(dict(t='x', px=64000.)); bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None)
w0 = bot._wait_h(); r = bot.set_exec_auto(1., 'לימיט שעה: זולה ב-7.5 נקודות בסיס (t=-3.1)', base_bp=20., fills=40); w1 = bot._wait_h(); r_same = bot.set_exec_auto(1., 'שוב')
bot.cfg['safety'] = dict(bot.cfg.get('safety') or {}, exec_auto=False); w_off = bot._wait_h(); bot.cfg['safety']['exec_auto'] = True; c = bot.clear_exec_auto('המילויים עלו יותר'); w2 = bot._wait_h()
check('2a. the waiting time the executor uses is the study\'s when it set one, said once with the reason; the switch off or taking it back returns to the setting',
      (w0, w1, w_off, w2) == (4., 1., 4., 4.) and r['ok'] and r_same.get('same') and c['was']['base_bp'] == 20. and any('שונה לבד מ-4 ל-1' in m for m in pushed) and any('חזר ל-4' in m for m in pushed), (w0, w1, w_off, w2))
check('2b. every place that decides "it waited long enough" reads that one number', src('livebot.py').count("self.clock() - ch['start'] >= self._wait_h() * 3600") == 3 and "float(self.cfg['chase_max_hours']) * 3600" not in src('livebot.py'))
ap = eng.split('def exec_apply')[1].split('\n    try: r_[')[0] if False else eng.split('def exec_apply(r_):')[1].split('def research_daily')[0]
check('2c. the engine changes it only when the choice is cheaper by t <= -2 on events it had not seen, never in limit-only mode, and takes it back when 20 new real fills cost over 2 basis points more than before',
      "float(ch_['t'])>-2" in ap and "LVB.st.get('limit_only')" in ap and ">=20" in ap and "+2:" in ap and 'clear_exec_auto' in ap and "if not ES('exec_auto')" in ap)
class OkM:
    def __init__(self, k, s): self.k = k
    def positions(self, pair=None): return []
class BadM(OkM):
    def positions(self, pair=None): raise LB.CX.CexError('Unauthorized') if hasattr(LB.CX, 'CexError') else RuntimeError('Unauthorized')
real = LB.CX.CexMargin; LB.CX.CexMargin = BadM; n0 = len(pushed); f1 = bot.find_margin_key(); f1b = bot.find_margin_key(); told = [m for m in pushed[n0:] if 'מרג' in m]
LB.CX.CexMargin = OkM; f2 = bot.find_margin_key(); k = bot.keys(); f3 = bot.find_margin_key(); LB.CX.CexMargin = real
check('2d. no margin key typed by hand: the key the account already has is tried, read only, against the margin API. Refused = one message with what only the user can do; accepted = kept as the margin key, nothing opened',
      f1['ok'] is False and f1['tried'] and 'לא יכול לעשות במקומך' in f1['todo'] and len(told) == 1 and f2['ok'] and k.get('margin_key') == MK.KEY and f3.get('tried') is False, (f1.get('why'), len(told), f2.get('found')))
bot.stop = True

# ---------------------------------------------------------------- 3. upgrades of V7's core target, by a gate written first
rng = np.random.default_rng(17); N = 3400; ix = pd.date_range('2016-06-01', periods=N, freq='D', tz='UTC'); px = pd.Series(8000 * np.exp(np.cumsum(rng.normal(.0006, .035, N))), index=ix)
ma = px.rolling(100).mean(); rule = ((px > ma).astype(float) * .5 + (px > px.rolling(30).mean()).astype(float) * .5).shift(1).fillna(0.); ml = rule.rolling(3).mean().round(2).clip(0, 1); ml = (ml * 4).round() / 4; q = pd.Series(.5, index=ix)
T = VL.targets(rule, ml, q, px); S = VL.study(rule, ml, q, px)
check('3a. the baseline of the test is the core target as the engine builds it (steps of 25 points, the value floor and ceiling); the raw average is already in steps of 12.5, so "no rounding" and "steps of 12.5" are one variant',
      float(((((rule + ml) / 2 * 4).round() / 4) - T['base']).abs().max()) == 0. and T['fine8'].equals(T['raw']) and "E=((rule+ml.fillna(rule))/2*4).round()/4" in eng and VL.WRITTEN == '2026-12-03')
qf = pd.Series(.05, index=ix); T2 = VL.targets(rule, ml, qf, px); qc = pd.Series(.95, index=ix); T3 = VL.targets(rule, ml, qc, px)
check('3b. the floor (75% when value is in its lowest tenth) and the ceiling (50% in its highest) apply to every variant', float(T2['fine8'].min()) >= .75 and float(T3['base'].max()) <= .5)
px2 = px.copy(); px2.iloc[2000:] *= 1.5; ta = VL.run(T['base'], px).iloc[:1999]; tb = VL.run(VL.targets(rule, ml, q, px2)['base'], px2).iloc[:1999]
check('3c. no look-ahead in the simulator: the target known at a close is held from the next close, and a later price changes nothing before it', float((ta - tb).abs().max()) < 1e-9)
g = S['rows']['fine8']['gate']; b = S['rows']['base']['periods']; f8 = S['rows']['fine8']['periods']
want = all(f8[k]['final'] >= b[k]['final'] * 1.02 for k in b)
check('3d. the gate is what was written: 2% above the baseline in BOTH periods, drawdown, double cost, a neighbour; a variant passes only with all of them', S['ok'] and g['edge'] == want and S['rows']['fine8']['passed'] == bool(g['edge'] and g['dd'] and g['double_cost'] and g['neighbour'] is not False)
      and S['rows']['volsize50'].get('passed') is None and set(S['passed']) <= {'fine8', 'raw', 'volsize60'}, (g, S['passed']))
v, n = VL.small_account(T['base'], px.iloc[:800], 'half'); v2, n2 = VL.small_account(T['base'], px.iloc[:800], 'full'); sm = S['small']
check('3e. the small account starts each period with 100$, never trades under the exchange\'s minimum, and the three rounding rules are compared against today\'s', n >= n2 and float(v.iloc[0]) <= 100.01 and set(sm['rules']) == {'half', 'full', 'same_dir'} and sm['best'] in sm['rules'] and (sm['passed'] is False or sm['best'] != 'half'))
check('3f. what could not be tested is said (more than one decision a day), and the engine runs the study by itself every 90 days through the research queue', S['not_tested'] and "R_.add('v7lab',day" in eng and '>=90' in eng and 'v7lab=h_v7lab' in eng and 'v7lab' in AR.KINDS)

# ---------------------------------------------------------------- 4. the step plan, the fixed numbers, the grading move
st = dict(explain=dict(state='gap', gap_usd=-30., target=.25, min_usd=12.), quote=dict(mid=60000.), holds=dict(free_usd=10.), harvest=dict(mode='real', buy=dict(usd=20., level=58000.), real=dict(lots=[])))
P = TP.plan(st)
check('4a. the account\'s next steps side by side: the core sells 30$ while the harvest buys 20$ = a conflict (two fees on a move that cancels out), and the buy wants more than the free dollars',
      [s['part'] for s in P['steps']] == ['core', 'harvest'] and P['steps'][0]['kind'] == 'exit' and {c['kind'] for c in P['conflicts']} == {'opposite', 'short_of_cash'} and P['steps'][1]['funded'] is False and P['conflicts'][0]['waste_usd'] > 0, P['verdict'])
P2 = TP.plan(dict(explain=dict(state='gap', gap_usd=4., target=.5, min_usd=12.), holds=dict(free_usd=50.), harvest=dict(mode='off')))
P3 = TP.plan(dict(explain=dict(state='too_small', gap_usd=2.5, min_usd=12.))); P4 = TP.plan({})
check('4b. a step under the exchange\'s minimum is listed as accumulating, not as an order; a core that cannot trade and an empty status give no step; every step carries its cost',
      P2['steps'][0]['state'] == 'accumulating' and P2['n_orders'] == 0 and not P2['conflicts'] and not P3['steps'] and not P4['steps'] and P['steps'][0]['cost_usd'] == round(30 * .00265, 4))
h = tempfile.mkdtemp(); os.makedirs(f'{h}/state'); Ty = TP.Tally(h); [Ty.note('2026-12-03', P) for _ in range(3)]; Ty.note('2026-12-03', P2); V = Ty.view()['last30']
check('4c. conflicts are counted by day, and the plan sends nothing (it only reads the status)', V['bars'] == 4 and V['conflicts'] == 3 and V['conflict_pct'] == 75. and V['opposite'] == 3 and not any(w in src('tradeplan.py') for w in ('_place(', 'set_mode', 'venue.')))
kv = KS.view(); gates = [r for r in KS.ROWS if r['kind'] == 'gate']
check('4d. the fixed numbers in one list: a gate of a test stays fixed on purpose; a number the bot behaves by says whether it follows the market and what a test of it showed', kv['n'] >= 14 and len(gates) >= 4 and all(r['adaptive'].startswith('קבוע') for r in gates)
      and kv['adaptive'] >= 3 and KS.view('auto')['adaptive'] == kv['adaptive'] + 1 and all(r.get('tested') and r.get('he') and r.get('value') and r.get('adaptive') for r in kv['rows']))          # (V0.11: the wait of a limit is proposed, and counted only while the study may set it by itself)
check('4e. the move a lean needs to be called right is 0.5%, or a quarter of the usual move over its horizon when that is more (a wild market does not turn noise into hits)',
      CN.need_move('short') == .005 and CN.need_move('short', 2.) == .005 and abs(CN.need_move('long', 4.) - .25 * .04 * 30 ** .5) < 1e-9 and CN.need_move('week', 4.) > CN.need_move('week', 2.) > .005)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); now = [1000.]; G = CN.Log(home, clock=lambda: now[0])
B = CN.build([dict(src='a', kind='prob', h=720, value=.6, base=.5)], px=100., now=1000., vol_pct=4.); G.add(B, 'd1'); now[0] += 31 * 86400; G.grade(lambda t: 104.); rec = {r['src']: r for r in G.record()}
check('4f. ... so a 4% rise over a month in a 4%-a-day market is neither right nor wrong', rec['a']['n'] == 1 and rec['a']['right'] == 0 and rec['a']['wrong'] == 0, rec.get('a'))
check('4g. the page shows the step plan, the V7 upgrade tests, the fixed numbers and the pace', all(k in src('learning.html') for k in ('tptb', 'vltb', 'kstb', 'PC.ema')) and "('constants',lambda: KST.view(" in eng and 'tradeplan_now(True)' in eng)
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('5. the switches are in config.example.json, on, and explained', all(cx['engine_safety'].get(k) is True for k in ('pace', 'exec_auto', 'margin_find')) and all(k in cx.get('_doc_9.9.17', {}) for k in ('engine_safety.pace', 'engine_safety.exec_auto', 'engine_safety.margin_find')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
