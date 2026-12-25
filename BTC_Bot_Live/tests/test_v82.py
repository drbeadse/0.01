"""8.2: the machine never stops (sizes instead of postponement, retries smaller, supervised threads, the computer's profile), the closed
loop (shadow ledgers, verdicts by the L1 rules, the budget envelope), V7 with a margin short at real costs (parity with research R6),
the continuous brain in shadow, the analyst (attribution, ranking, grades, the optional AI review with a fake service), the plan forward,
the safe margin discovery, the conservative core on the mock exchange, and the new pages."""
import os, sys, time, json, tempfile, threading, io, gzip, re
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9184/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9184/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); sys.path.insert(0, app); sys.path.insert(0, here)
import numpy as np, pandas as pd
import health as HLT, loop as LP, brainshadow as BS, analyst as AN, fwdplan as FP, margin as MG, harvest as HV
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); os.makedirs(f'{home}/secrets')

# ---- 1. never stops
J = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=180, commit_free_mb=600, proc_mb=100))
ok, why, mode = J.allow('learner', 1200.); check('nothing is postponed: 180 MB free, a 1200 MB job still runs at the minimal size', ok and mode == 'tight' and J._scale == .25, (why, mode))
seen = []
def mem_hungry():
    seen.append(HLT.scale())
    if HLT.scale() > .125: raise MemoryError('Unable to allocate 11.9 MiB')
    return 'done'
J2 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=3000, commit_free_mb=5000, proc_mb=100))
r = J2.run('lab', mem_hungry)
check('a MemoryError is retried at once at half the size until it fits (1, 0.5, 0.25, 0.125)', r == 'done' and seen == [1., .5, .25, .125], seen)
check('the retries are counted for the page', J2.jobs['lab'].get('retried_smaller') == 3 and J2.jobs['lab'].get('last_scale') == .125, J2.jobs['lab'])
mem = [100.]
def grow(): mem[0] = 400.; time.sleep(1.3); return 1
J3 = HLT.Heavy(home, mem_fn=lambda: dict(free_mb=3000, commit_free_mb=5000, proc_mb=mem[0])); J3.run('opps', grow)
check('the memory a job needs is learned from its own run (peak minus start)', J3.jobs['opps'].get('learned_mb') == 300.0 and J3.need('opps') == 390.0, (J3.jobs['opps'].get('learned_mb'), J3.need('opps')))
P = HLT.machine_profile(home, refresh=True); check('the computer profile: cores, memory, disk, heavy slots and threads', P['cpus'] >= 1 and P['heavy_slots'] in (1, 2) and P['threads'] >= 1 and P['tier'], P)
HLT.CTX.scale = .5; e = HLT.child_env({}); HLT.CTX.scale = 1.
check('a child process gets its size and one thread when memory is short', e['BOT_SCALE'] == '0.5' and e['OMP_NUM_THREADS'] == '1', e)
S = HLT.Supervisor(); calls = [0]
def flaky():
    calls[0] += 1
    if calls[0] == 1: raise RuntimeError('boom')
    time.sleep(5)
import contextlib
with contextlib.redirect_stderr(io.StringIO()):
    S.keep('flaky', flaky); time.sleep(.3); rs = S.check()
check('a background thread that died is started again', rs == ['flaky'] and S.view()['flaky']['restarts'] == 1 and calls[0] == 2, (rs, S.view()))
S.keep('stopped', lambda: None, want=lambda: False); time.sleep(.2); check('a thread that was asked to stop is left stopped', 'stopped' not in S.check())
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('the engine keeps its loops, the websocket and the live accounts under the supervisor', all(x in eng for x in ("SUP.keep('websocket'", "SUP.keep('live_'", "SUP.keep('report'", "('px_feed',px_feed_loop)")))
check('the learning layer gets the size and threads from the profile', 'HLT.child_env(' in eng and "'OMP_NUM_THREADS':'2'" not in eng)

# ---- 2. the closed loop
L = LP.Loop(home, clock=lambda: time.mktime((2026, 3, 2, 12, 0, 0, 0, 0, -1)), cfg=LP.SAFE_OFF)      # 9.9.3: the L1 rules and the 9.9.2 envelope (research_safety.loop all off); the new rules: test_v993_loop.py
days = pd.date_range('2026-01-01', periods=40, freq='D').strftime('%Y-%m-%d')
for i, d in enumerate(days):
    L.record(d, dict(v6c=1000 * (1 + .001 * i), v7s=1000 * (1 + .003 * i), hv_shadow=1000 * (1 + .0012 * i), brain=1000 * (1 - .0005 * i), hold=70000.))
L.record(days[-1], dict(v6c=1000 * (1 + .001 * 39)))
check('one row a day per family, the same day only once', len(L.st['ledger']['v6c']) == 40, len(L.st['ledger']['v6c']))
V = L.evaluate()
check('a family that failed its test and beats the core by more than 3 points is a miss to research', V['v7s']['verdict'] == 'פספוס לחקירה', V['v7s'])
check('a family that passed its test, with a route and not worse than the core, is a candidate for promotion', V['hv_shadow']['verdict'] == 'מועמד לקידום', V['hv_shadow'])
check('a failed family that does not beat the core stays in shadow', V['brain']['verdict'] == 'נשאר בצל', V['brain'])
lots = [dict(t='2026-02-20 10:00', pnl=-.01)] * 20
V = L.evaluate(harvest_lots=lots); check('the real harvest is paused when proven unprofitable (20 lots, mean below zero, 56 days)', V['hv_real']['verdict'] == 'להשהות', V['hv_real'])
r = L.set_envelope(True, 50, 30, 5, 20, ['harvest'], confirm='כן'); check('the envelope needs its typed phrase', not r['ok'] and LP.ENV_CONFIRM in r['error'], r)
r = L.set_envelope(True, 50, 30, 5, 20, ['options'], confirm=LP.ENV_CONFIRM); check('only routes that exist in this version can be in it (margin exists since 9.9.19)', not r['ok'], r)

class FakeBot:
    def __init__(s, confirmed): s.st = dict(harvest=dict(mode='shadow', confirmed=confirmed)); s.calls = []
    def set_harvest(s, mode=None, budget=None, **k): s.calls.append((mode, budget)); s.st['harvest']['mode'] = mode; return dict(ok=True)
L.evaluate(); fb = FakeBot(True); acts = L.decide(bots=dict(main=fb), day='2026-03-02')
check('without an envelope a promotion is a proposal only', fb.calls == [] and any(a['action'] == 'propose_promote' for a in acts), acts)
check('the miss is written for the next research round', any(m['family'] == 'v7s' for m in L.st['misses']))
L.set_envelope(True, 50, 30, 5, 20, ['harvest'], confirm=LP.ENV_CONFIRM); fb = FakeBot(True); acts = L.decide(bots=dict(main=fb), day='2026-03-09')
check('inside the envelope the harvest is promoted to real money with the envelope budget', fb.calls == [('real', 30.0)] and any(a['action'] == 'promoted' and a['done'] for a in acts), (fb.calls, acts))
fb2 = FakeBot(False); acts = L.decide(bots=dict(main=fb2), day='2026-03-16')
check('the envelope never opens a route whose own phrase was never typed', fb2.calls == [] and any('לא אושר' in a['text'] for a in acts), acts)
L.evaluate(harvest_lots=lots); fb3 = FakeBot(True); fb3.st['harvest']['mode'] = 'real'; acts = L.decide(bots=dict(main=fb3), day='2026-03-23')
check('inside the envelope a proven loser is paused by itself', fb3.calls == [('paused', None)], fb3.calls)
v = L.view(); check('the page view has families with an index, verdicts, decisions and the rules', v['families'] and v['families'][0]['idx'][0][1] == 100. and v['rules']['version'] == 'L1' and v['decisions'])

# ---- 3. V7 with a margin short at CEX.IO costs = research R6
D = pd.read_csv(os.path.join(here, 'fixtures', 'v7days_2022.csv.gz'), index_col=0, parse_dates=True)
s = LP.margin_short_value(D, pd.Timestamp('2022-01-01'))
check('V7 + margin short in the loop matches research R6 from 2022 (3500.6, drawdown -34.6%)', round(float(s.iloc[-1]), 1) == 3500.6 and round(float((s / s.cummax() - 1).min() * 100), 1) == -34.6, (s.iloc[-1],))

D2 = D.copy(); D2.index = D2.index.tz_localize('UTC'); s2 = LP.margin_short_value(D2, pd.Timestamp('2022-01-01'))
check('the same with the engine\'s UTC dates and a plain start date', s2 is not None and round(float(s2.iloc[-1]), 1) == 3500.6)
# ---- 4. the continuous brain in shadow
SL = np.array([[-.01, -.002, 0, 0]]); SH = np.array([[0, .02, .03, 0]]); SC = np.array([.005])
n = BS.plan_net(SL, SH, SC, -.005, .01); check('plan: fill in the first hour, target in a later one', abs(n[0] - ((1.01) * (1 - BS.COST) / ((1 - .005) * (1 + BS.COST)) - 1)) < 1e-12, n)
n = BS.plan_net(np.array([[0., 0, 0, 0]]), SH, SC, -.005, .01); check('plan: no fill, no trade, zero', n[0] == 0., n)
idx = pd.date_range('2015-10-01', periods=24 * 600, freq='h', tz='UTC'); rng = np.random.default_rng(1)
c = 300 * np.exp(np.cumsum(rng.normal(0, .004, len(idx)))); o = np.r_[c[0], c[:-1]]
h = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.003, low=np.minimum(o, c) * .997, close=c), index=idx)
B = BS.Brain(home)
for k in range(len(h) - 60, len(h) + 1): B.step(h.iloc[:k])
bv = B.view(); check('the brain plans every hour from 200 analogs and records its shadow value', bv['plans'] >= 55 and (bv['plan'] or {}).get('analogs') == 200 and bv['value'] > 0, {k: bv[k] for k in ('plans', 'skipped', 'trades', 'value')})
check('it never sends an order (no exchange in the module)', 'cexapi' not in open(os.path.join(app, 'brainshadow.py'), encoding='utf-8').read())

# ---- 5. the analyst
lv = f'{home}/state/live'; os.makedirs(lv, exist_ok=True)
t0 = time.time() - 8 * 86400
with open(f'{lv}/equity.csv', 'w') as f_:
    f_.write('t,equity,usd,btc,price,start_equity\n')
    f_.write(time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t0)) + ',100,50,0.0007142857,70000,100\n')
    f_.write(time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(time.time())) + ',125,80,0.0007142857,63000,100\n')
A = AN.attribution(f'{lv}/equity.csv', [dict(t=time.time() - 86400, usd=30.)], [dict(t=time.time() - 3600, fee=.05)], windows=(30,))
a = A['30d']; check('attribution: +25$ = 30$ deposit - 5$ from the BTC price + 0$ from trading', a['change'] == 25. and a['flows'] == 30. and a['price_effect_usd'] == -5. and a['trading'] == 0. and a['fees'] == .05, a)
rk = AN.rank([dict(key='real', label='אמיתי', m28=dict(ret_pct=1.)), dict(key='v7', label='V7', m28=dict(ret_pct=3.5))])
check('ranking: the best family and the gap of the real account', rk['best']['key'] == 'v7' and rk['gap_pts'] == 2.5 and 'פער' in rk['text'], rk)
ev = [dict(kind='harvest', text='קנייה במחיר 70000', t=1000.), dict(kind='harvest', text='מכירה במחיר 72000', t=2000.)]
g = AN.grade_decisions(ev, lambda t: 70000. if t < 50000 else 71000.); check('decisions graded by the next 24 hours (buy before a rise: yes; sell before a rise: no)', g['n'] == 2 and g['favour'] == 1, g)
an = AN.Analyst(home, clock=time.time, opener=None)
check('a malformed key is refused', not an.save_key('abc')['ok'])
KEY = 'sk-ant-' + 'x' * 40; an.save_key(KEY)
dg = AN.Analyst.digest(A, rk, g, None, {'v7s': dict(label='x', verdict='y', why='z')}, {'R6': 'לא עבר'}, dict(core_target=.25))
check('the digest has numbers only: no key, no e-mail, no account id', KEY not in json.dumps(dg, ensure_ascii=False) and '@' not in json.dumps(dg, ensure_ascii=False) and 'key' not in dg)
sent = {}
class Resp:
    def __init__(s, b): s.b = b
    def read(s): return s.b
def fake(req, timeout=0):
    sent['h'] = dict(req.header_items()); sent['body'] = json.loads(req.data.decode('utf-8'))
    out = dict(model='claude-test', usage=dict(input_tokens=10, output_tokens=20),
               content=[dict(type='text', text='{"review": "החשבון ירד בגלל המחיר", "better": "V7", "hypotheses": [{"name": "h1", "rule": "קנה כש...", "why": "כי", "test": "R11"}]}')])
    return Resp(json.dumps(out).encode('utf-8'))
an.opener = fake; r = an.ask(dg)
check('the AI review is off unless switched on (or asked from the page)', not r['ok'] and 'כבוי' in r['error'], r)
r = an.ask(dg, force=True)
check('the AI review is read and its hypotheses go to the queue, never to a rule', r['ok'] and r['hypotheses'][0]['status'].startswith('ממתין') and an.view()['hypotheses'][0]['source'] == 'AI', r)
check('the request: Anthropic messages API, the key only in its header, the model set', sent['body']['model'] == AN.DEF_MODEL and KEY not in json.dumps(sent['body']) and any(v == KEY for v in sent['h'].values()), sent['body'].get('model'))
an.set_cfg(max_calls_day=1); r = an.ask(dg, force=True); check('the daily cap holds', not r['ok'] and 'מכסה' in r['error'], r)
def boom(req, timeout=0): raise OSError('failed with key ' + KEY)
an.st['calls'] = {}; an.opener = boom; r = an.ask(dg, force=True); check('an error message never shows the key', not r['ok'] and KEY not in r['error'] and '***' in r['error'], r)
import tools as TL, zipfile
ex_, m_ = TL.export_for_claude(home, '8.2', lambda t: t, dict(note='x')); zb = ex_ if isinstance(ex_, (bytes, bytearray)) else open(ex_, 'rb').read()
zz = zipfile.ZipFile(io.BytesIO(zb)); allb = b''.join(zz.read(n) for n in zz.namelist())
bk_, _ = TL.make_backup(home, '8.2', include_keys=True); zz2 = zipfile.ZipFile(io.BytesIO(bk_)); allb2 = b''.join(zz2.read(n) for n in zz2.namelist())
check('the Anthropic key is in no export and no backup (not even with keys)', KEY.encode() not in allb and KEY.encode() not in allb2, [n for n in zz.namelist() if 'secret' in n])
check('the key is kept in secrets/ only', os.path.exists(f'{home}/secrets/anthropic_key.json') and KEY not in json.dumps(an.view()))

# ---- 6. the plan forward
di = pd.date_range('2014-01-01', periods=4400, freq='D', tz='UTC'); cc = 500 * np.exp(np.cumsum(rng.normal(0, .03, len(di)))); oo = np.r_[cc[0], cc[:-1]]
dd = pd.DataFrame(dict(open=oo, high=np.maximum(oo, cc) * np.exp(np.abs(rng.normal(0, .015, len(di)))), low=np.minimum(oo, cc) * np.exp(-np.abs(rng.normal(0, .015, len(di)))), close=cc), index=di)
cal = FP.calibrate(dd)
check('touch levels: a level reached on 20% of days is farther than one reached on 50%', cal['lo'][.2] > cal['lo'][.5] > 0 and cal['hi'][.2] > cal['hi'][.5], (cal['lo'], cal['hi']))
px = float(dd.close.iloc[-1]); Ld = HV.Ladder(cash=100., fee=.0025); Ld.mark(px)
pl = FP.plan(dd, px, dict(usd=100., btc=0.), hv=dict(state=Ld.dump(), vol=.03, params=dict(k=1., m=2., widen=1.), min_usd=12.5, real=True))
pls = FP.plan(dd, px, dict(usd=100., btc=0.), hv=dict(state=Ld.dump(), vol=.03, params=dict(k=1., m=2., widen=1.), min_usd=12.5, real=False))
check('a shadow ladder shows its orders but its paper money stays out of the account scenarios', pls['ladder']['buys'] and all(r['harvest_buys'] == 0 for r in pls['scenarios']['rows']) and 'בצל' in pls['scenarios']['note'])
bu = pl['ladder']['buys']; check('the ladder: next buys below the price, each lower, sizes at least the minimum', len(bu) >= 3 and all(bu[i]['price'] > bu[i + 1]['price'] for i in range(len(bu) - 1)) and bu[0]['price'] < px and min(b['usd'] for b in bu) >= 10, bu[:3])
sc = {x['move_pct']: x for x in pl['scenarios']['rows']}
check('scenarios: an all-cash ladder buys on the way down and loses less than the price', sc[-10]['harvest_buys'] >= 1 and -10 < sc[-10]['change_pct'] < 0 and sc[0]['change'] == 0, sc[-10])
check('the protection options with their measured price are on the plan', len(pl['protection']) >= 6 and any('R6' in p['name'] for p in pl['protection']))

# ---- 7. margin discovery
class FakeM:
    def __init__(s, pos=0): s.sent = []; s.pos = pos
    def positions(s): return [dict(id=1)] * s.pos
    def prv(s, a, p):
        s.sent.append((a, dict(p)))
        if a in ('openPosition', 'closePosition'): raise CX.CexError(f'{a}: Mandatory parameter amount is missing', http=200, action=a)
        if a == 'getPositions': return []
        raise CX.CexError(f'{a}: Unknown action', http=400, action=a)
import cexapi as CX
mb = MG.MarginBot(home, 'm1', api_factory=lambda k, s_: FakeM()); mb.save_keys('k' * 20, 's' * 20)
api = FakeM(); mb.api = lambda: api
r = mb.discover('כן'); check('discovery needs its typed phrase', not r['ok'] and r.get('need_confirm') == MG.DISCOVER_CONFIRM, r)
api.pos = 1; r = mb.discover(MG.DISCOVER_CONFIRM, sleep=0); check('discovery refuses while a position is open', not r['ok'] and 'פתוחות' in r['error'], r); api.pos = 0
r = mb.discover(MG.DISCOVER_CONFIRM, names=MG.CANDIDATES + ['closeAllPositions', 'cancelAll', 'withdraw'], sleep=0)
check('every candidate is sent with no parameters at all', all(p == {} for a, p in api.sent) and len(api.sent) >= 30, len(api.sent))
check('names that could act on everything or move money are never sent', not any(MG.BANNED.search(a) for a, p in api.sent) and any(x['name'] == 'closeAllPositions' and not x['sent'] for x in r['rows']))
check('open and close are found and suggested; unknown names are told apart', set(r['found']) >= {'openPosition', 'closePosition', 'getPositions'} and r['suggestion'] == dict(open='openPosition', close='closePosition')
      and any(x['name'] == 'getFees' and x['result'] == 'לא קיימת' for x in r['rows']), (r['found'], r['suggestion']))
check('the missing parameter is read from the answer', any(x['name'] == 'openPosition' and 'amount' in x['result'] for x in r['rows']))
mb._publish(); check('the page gets the discovery and its phrase', (mb.status.get('discovery') or {}).get('found') and mb.status.get('discover_confirm') == MG.DISCOVER_CONFIRM)

# ---- 8. the conservative core on the mock exchange
import mock_cex as MK, livebot as LB
MK.serve(9184); time.sleep(.3)
with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 200., 'BTC': 0.}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=70000.)
h2 = tempfile.mkdtemp(); os.makedirs(f'{h2}/state')
bot = LB.LiveBot(h2, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: None, log=lambda *a: None); bot.save_keys(MK.KEY, MK.SECRET, 'sub1')
r = bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None)
check('a wrong core mode is refused', not bot.set_core_mode('wild')['ok'])
r = bot.set_core_mode('conservative'); check('the conservative core is chosen without a phrase (it can only lower the BTC share)', r['ok'] and bot.st['core_mode'] == 'conservative')
plan = dict(t='x', px=70000., twin=dict(core_target=.5, decision_day='2026-11-14', cons_scale=.4, value=200, capital=200))
bot.set_plan(plan); check('its scale comes from the plan (V8: 40% volatility target)', bot.core_scale() == .4, bot.core_scale())
with MK.LK: n0 = len(MK.ST['sent'])
for _ in range(3): bot._bal_t = 0; bot.step(); time.sleep(.1)
core_orders = [r_ for r_ in bot.st['orders'].values() if r_.get('sleeve') == 'core']; st_ = bot.status or {}
q_ = float(core_orders[0].get('qty') or 0) if core_orders else 0.
check('the core order is 0.5 x 0.4 = 20% of the 200$ account (40$), not 50% (100$)', abs(q_ * 70000 - 40) < 1, dict(qty=q_, usd=q_ * 70000))
check('the page shows the core mode and its scale', st_.get('core_mode') == 'conservative' and st_.get('core_scale') == .4, {k: st_.get(k) for k in ('core_mode', 'core_scale')})
bot.set_core_mode('v7'); check('back to V7: scale 1', bot.core_scale() == 1.)
bot.stop = True

# ---- 9. pages and routes
for p_ in ('plan', 'loop', 'ai', 'machine'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read()
    ids = set(re.findall(r"\$\('([a-zA-Z_0-9]+)'\)", s_)); missing = [i for i in ids if f'id="{i}"' not in s_]
    check(f'page {p_}: the menu, and every element its script uses exists', '<!--NAV-->' in s_ and 'href="/machine"' in s_ and not missing, missing)
    check(f'page {p_} is served', f"'{p_}'" in eng.split("for k in ('monitor'")[1].split(')')[0])
for r_ in ('/api/loop', '/api/plan', '/api/analyst', '/api/machine', '/api/loop/envelope', "a=='ask'", "a=='discover'", "a=='core_mode'"):
    check(f'route {r_}', r_ in eng)
lvh = open(os.path.join(app, 'live.html'), encoding='utf-8').read()
check('the live page has the core mode and the margin discovery', all(x in lvh for x in ('id="core_mode"', 'id="mg_disc"', "mpost('discover'")))
print('passed', 0 if fails else 'all', 'failed', len(fails)); print('ALL PASSED' if not fails else 'SOME FAILED'); sys.exit(1 if fails else 0)
