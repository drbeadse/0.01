"""9.9.3 batch C5: the engine's hooks for the new modules. The Risk Authority runs before the plans and its decision reaches every spot
and margin account as plan['risk'] (and on demand into the plans already there, without making them look fresh); the allocator's caps
go into each spot plan as plan['alloc']; the market state into every plan as plan['state']; the surprise monitor extends the C3 field
plan['surprise'] without changing its keys; everything is in the decision record; the page 'בטיחות וסיכון' and 'מצבים דומים' are
served with their APIs. Real engine module from a throwaway folder, real LiveBot / MarginBot objects in shadow / paper."""
import os, sys, json, time, threading, http.client, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import check, make_home, import_engine, done, PKG
import numpy as np, pandas as pd
home = make_home(dict(telegram_token='T', telegram_chat_id='1'))
E = import_engine(home)
SENT = []; E.tg_send = lambda t: SENT.append(t); E.tg = lambda t: SENT.append(t); E.RA.notify = lambda t: SENT.append(t)
import livebot as LB, margin as MG, decisions as DCL, risk as RSK
T = [time.time()]; P = [60000.]
def clock(): return T[0]
def quote(): return dict(bid=P[0] - 1, ask=P[0] + 1, last=P[0])
os.makedirs(home + '/state/x', exist_ok=True)
b1 = LB.LiveBot(home, cfg=dict(poll_sec=1), clock=clock, sim_quote=quote, log=lambda *a: None, name='main'); b1.set_mode('shadow', usd=1000.)
b2 = LB.LiveBot(home, cfg=dict(poll_sec=1), clock=clock, sim_quote=quote, log=lambda *a: None, name='sub1'); b2.set_mode('shadow', usd=500.)
mg = MG.MarginBot(home, name='mg1', cfg=dict(paper_usd=100.), clock=clock, api_factory=lambda k, s: None, keys_file=home + '/secrets/m.json'); mg.st['stage'] = 'paper'
mg.st['paper'] = dict(usd=100., short_btc=0., entry=None, opened=None, fees=0., rollover=0., trades=[], equity=[], start=100.)
for b in (b1, b2): b.set_plan(dict(t='x', px=P[0], twin=dict(value=1000., capital=1000., core_target=.5, decision_day='2027-01-01', bid=dict(state=0)))); b.px_live = (P[0], T[0]); b.step()
E.ACCTS.clear(); E.MARG.clear(); E.ACCTS.update(main=b1, sub1=b2); E.MARG['mg1'] = mg; E.LVB = b1

# ---- 1. the Risk Authority over every account, before the plans
bar = int(time.time()) // 300 * 300 - 300; E.cycle_start(bar)
dq = dict(ok=True, blocked=[], candles=dict(official=True))
rk = E.risk_run(P[0], dq)
check('1 a decision for every spot and margin account', set(rk['accounts']) == {'main', 'sub1', 'mg1'}, rk['accounts'].keys())
check('1 with the defaults: no block, size 1, no ceiling for any of them', all(not v['block_entries'] and v['size_factor'] == 1. and v['max_buy_usd'] is None for v in rk['accounts'].values()), rk['accounts'])
check('1 the shadow accounts and the paper margin are one group (shadow), never mixed with real money', rk['accounts']['main']['group'] == 'shadow' and rk['accounts']['mg1']['group'] == 'shadow' and 'live' not in rk['groups'], rk['groups'])
# live_plan hands each account its own decision (live_plan_one stubbed: the frozen code is not run here)
got = {}
real_one = E.live_plan_one
E.live_plan_one = lambda bot, m, pr, I_, F, px, bar, labt=None, extra=None: got.__setitem__(bot.name, extra)
m = pd.DataFrame(dict(close=[P[0]] * 5, open=P[0], high=P[0], low=P[0], volume=1.), index=pd.date_range('2027-01-01', periods=5, freq='1min', tz='UTC'))
rk['accounts']['sub1'] = RSK.clamp_decision(dict(block_entries=True, why=['test']))
bad = E.live_plan(m, {}, None, None, P[0], bar, extra=dict(cycle_id=E.CYC['id'], dq=dq), risk=rk['accounts'])
E.live_plan_one = real_one
check('1 live_plan: each spot account gets ITS decision in plan[\'risk\'] (sub1 blocked, main not)', got['sub1']['risk']['block_entries'] is True and got['main']['risk']['block_entries'] is False and got['main']['cycle_id'] == E.CYC['id'], got)
check('1 live_plan: the margin account\'s plan carries its decision too', mg.plan.get('risk', {}).get('group') == 'shadow' and mg.plan.get('cycle_id') == E.CYC['id'], mg.plan)
got = {}; E.live_plan_one = lambda bot, m, pr, I_, F, px, bar, labt=None, extra=None: got.__setitem__(bot.name, extra)
E.live_plan(m, {}, None, None, P[0], bar, extra=dict(cycle_id='c'), risk=None); E.live_plan_one = real_one
check('1 risk.on false (risk=None): the plans are exactly as in C4 (no risk key)', 'risk' not in got['main'] and 'risk' not in mg.plan, got)
# on demand: into the plans already there, without making them fresh
pa = b1.plan_at; E.RA.cfg['max_btc_exposure_pct'] = 0.
o = E.risk_run(P[0], dq, on_demand=True); E.RA.cfg['max_btc_exposure_pct'] = 100.
check('1 on demand: the decision is written into the plan that is there', b1.plan.get('risk', {}).get('block_entries') is True, b1.plan.get('risk'))
check('1 ... and the plan\'s arrival time is not changed (a stale plan stays stale)', b1.plan_at == pa, (b1.plan_at, pa))
b1.plan.pop('risk', None); mg.plan.pop('risk', None)

# ---- 2. the surprise field: the C3 keys stay, the monitor's are added
rng = np.random.default_rng(5); n = 40 * 1440; ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min'), periods=n, freq='1min')
c = 60000 * np.exp(np.cumsum(rng.normal(0, .02 / math.sqrt(1440), n))); M = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix)
c3 = dict(down4h=False, active=False, t=None, hours=24, z=.1, thr=-1.6, ret_pct=.2, level_px=59000.)
s = E.c5_surprise(M, bar, dict(c3))
check('2 the C3 keys are unchanged', all(s[k] == v for k, v in c3.items()), s)
check('2 ... and the monitor\'s PITs and extremes are added (R62 only: under 400 days, R53 needs 300 days of pool)', 'pit' in s and 'extreme' in s and '1h' in s['pit'] and 'r62' in s['pit']['1h'], s.get('pit'))
s = E.c5_surprise(M, bar, None)
check('2 when the C3 check failed, the field still says active=False (livebot\'s D1 hook cannot read it as a surprise)', s['active'] is False and s['t'] is None, s)
check('2 too little history: the C3 field is passed through untouched', E.c5_surprise(M.iloc[:1000], bar, dict(c3)) == c3)

# ---- 3. the market state and the decision record
st = E.SMC.step(s, dq, E.quotes_now(), P[0], ws_ok=True, cycle_id=E.CYC['id'])
check('3 the market state of the bar, record only by default', st['state'] in ('calm', 'normal', 'turbulent') and st['enforce'] is False, st)
E.CYC['state'] = st; E.CYC['risk'] = RSK.Authority.brief(rk); E.CYC['surprise'] = s; E.CYC['dq'] = dq
b1.set_plan(dict(b1.plan, cycle_id=E.CYC['id'], risk=rk['accounts']['main'], alloc=dict(would_cap=['bid'], enforce=False)))
E.tk('risk'); E.money_path_done(bar, True); E.cycle_end('ok')
rec = DCL.DecisionLog(E.HOME).read(3)[-1]
check('3 the record has the Risk Authority\'s decisions of the bar (blocked list, groups)', rec['risk']['blocked'] == ['sub1'] and 'shadow' in rec['risk']['groups'], rec.get('risk'))
check('3 ... the market state, and what each account was told (risk, would-be caps)', rec['state']['state'] == st['state'] and rec['plans']['main']['risk']['block_entries'] is False and rec['plans']['main']['alloc_would'] == ['bid'], (rec.get('state'), rec['plans'].get('main')))
check('3 ... and the surprise PITs', 'pit' in rec['surprise'], rec['surprise'].keys())
check('3 the chain still verifies', DCL.verify(E.HOME)['ok'])

# ---- 4. the allocator inside the spot plan
al = E.ALLOC.plan_for(b1, P[0], 'c', plan=b1.plan)
check('4 the allocator gives caps for the spot account (core 50% of the twin\'s target), shadow', al and abs(al['caps']['core'] - .5) < .01 and al['enforce'] is False, al)

# ---- 5. the pages and their APIs
port = 18500 + os.getpid() % 400; E.S['port'] = port; E.TOKEN = 'tokc5' + 'x' * 27
srv = E.Srv(('127.0.0.1', port), E.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def req(method, path, headers=None, body=None):
    c_ = http.client.HTTPConnection('127.0.0.1', port, timeout=30); c_.request(method, path, body=body, headers=headers or {}); r = c_.getresponse(); b_ = r.read(); c_.close(); return r.status, b_
def post(path, obj): return req('POST', path, {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}, json.dumps(obj).encode())
stt, body = req('GET', '/api/safety'); j = json.loads(body)
check('5 GET /api/safety: risk, allocator, state, surprise, data quality, the last cycles, the switches', stt == 200 and all(k in j for k in ('risk', 'alloc', 'state', 'surprise', 'dq', 'cycles', 'flags')) and j['cycles'] and j['flags']['dd_block'] is False and j['flags']['alloc_enforce'] is False, (stt, list(j)))
check('5 ... the last cycle in it is this bar\'s, with each account\'s block', j['cycles'][0]['cycle_id'] == E.CYC['id'] and 'main' in j['cycles'][0]['plans'], j['cycles'][0])
for pg, key in (('/safety', 'בטיחות וסיכון'), ('/analog', 'הקשר בלבד: לא עבר מבחן (H1-H5 נכשלו)')):
    stt, body = req('GET', pg); check(f'5 the page {pg} is served with its title/label and the token meta', stt == 200 and key in body.decode('utf-8') and b'bot-token' in body, (stt, body[:200]))
stt, body = req('GET', '/api/analog'); j = json.loads(body)
check('5 GET /api/analog before the first hourly job: not ready, with the label', stt == 200 and j['ready'] is False and 'H1-H5' in j['label'], j)
stt, body = post('/api/safety/risk_run', {}); j = json.loads(body)
check('5 POST /api/safety/risk_run (with the token): the authority on demand', stt == 200 and j['ok'] and 'main' in j['result']['accounts'], j)
stt, _ = req('POST', '/api/safety/risk_run', {'Content-Type': 'application/json'}, b'{}')
check('5 ... refused without the token', stt == 403, stt)
stt, body = post('/api/safety/risk_reset', dict(group='shadow', confirm='no')); j = json.loads(body)
check('5 resetting the peak without its phrase is refused', stt == 200 and not j['ok'] and j.get('need_confirm') == RSK.RESET_CONFIRM, j)

# ---- 6. the drawdown block end to end: a 40% fall of the shadow accounts warns; with risk.dd_block on (off by default since C8) it blocks
check('6 the shipped default: risk.dd_block is off', E.RA.C('dd_block') is False, E.RA.cfg.get('dd_block'))
E.RA.st['groups'] = {}; E.risk_run(P[0], dq); P[0] = 60000.
for b in (b1, b2):
    b.venue.bal['BTC'] = b.venue.bal['USD'] / P[0]; b.venue.bal['USD'] = 0.; b.st['core']['btc'] = b.venue.bal['BTC']; b.last_bal = b.venue.balances()
E.risk_run(P[0], dq); P[0] = 36000.
for b in (b1, b2): b.last_quote = quote()
n0 = len(SENT); rk = E.risk_run(P[0], dq)
check('6 dd_block off (default): the same fall warns and blocks nothing', rk['groups']['shadow']['dd_pct'] <= -35. and rk['groups']['shadow']['warn'] and not any(rk['accounts'][k]['block_entries'] for k in ('main', 'sub1', 'mg1')) and not any('אין כניסות חדשות' in t for t in SENT[n0:]), rk['groups'])
E.RA.cfg['dd_block'] = True; rk = E.risk_run(P[0], dq)
check('6 BTC -40% (the paper margin\'s cash dilutes it to about -37%): below -35%, every shadow account is blocked', rk['groups']['shadow']['dd_pct'] <= -35. and all(rk['accounts'][k]['block_entries'] for k in ('main', 'sub1', 'mg1')), rk['groups'])
check('6 ... and the block itself was sent by Telegram', any('אין כניסות חדשות' in t for t in SENT[n0:]), SENT[-3:])
E.RA.cfg['dd_block'] = False
srv.shutdown(); done()
