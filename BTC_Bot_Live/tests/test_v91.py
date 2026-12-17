"""9.1: the brain without a connection (local brain, automatic fallback, manual relay), conditional plans, calibration, notes, the committee,
the rule book helpers, the engine's quiet-window rate, trust weights and hourly ladders, the audit (ranking, capture, scales, what-if of real
orders), the recorded order book analysis, several resting harvest buys on the mock exchange, and the experience hook for real orders."""
import os, sys, json, tempfile, time, re, gzip
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9191/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9191/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); sys.path.insert(0, app); sys.path.insert(0, here)
import numpy as np, pandas as pd
import aibrain as AB, localbrain as LBR, pathmodel as PM, ruletest as RT, audit as AUD, obmodel as OBM
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def mk(key=True):
    h = tempfile.mkdtemp(); os.makedirs(f'{h}/state'); os.makedirs(f'{h}/secrets')
    if key: json.dump(dict(key=KEY), open(f'{h}/secrets/anthropic_key.json', 'w'))
    return h
KEY = 'sk-ant-' + 'q' * 40; now = [1794700000.]; clock = lambda: now[0]; sent = []; ANS = [dict(exposure=.5)]
class Resp:
    def __init__(s, b): s.b = b
    def read(s): return s.b
def fake(req, timeout=0):
    sent.append(json.loads(req.data.decode())); return Resp(json.dumps(dict(model='t', usage=dict(input_tokens=5, output_tokens=5), content=[dict(type='text', text=json.dumps(ANS[0], ensure_ascii=False))])).encode())
def boom(req, timeout=0): raise OSError('service down ' + KEY)
CTX = dict(market=dict(ret_30d_pct=-10., vol30_daily_pct=1.9), plan=dict(core=dict(target=.25)),
           engine9=dict(now=dict(flat4=.55, cell_text='x', plans=[dict(off=.01, tp=.02, sl=.02, ev_pct=.2, lesson=None), dict(off=.02, tp=.02, sl=.03, ev_pct=.3, lesson='bad'), dict(off=.005, tp=.01, sl=.015, ev_pct=.01, lesson=None)]),
                        skill=dict(dir0=dict(now_pct=58., base_pct=51., trust=1.))))
# ---- 1. the brain never stops
B = AB.AIBrain(mk(key=False), opener=fake, clock=clock)
r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide); d = r['decision']
check('no key: the local brain decides at once, on the same paper account', r['ok'] and r['local'] and d['source'] == 'local' and 'מפתח' in r['why_local'] and not sent, r.get('why_local'))
check('the local brain: V7\'s core target, no short, the harvest on', d['exposure'] == .25 and d['short'] == 0 and d['harvest'] == 'on' and 'V7' in d['why'], d['why'][:80])
check('its expectation for 4 hours comes from the local model and the quiet-window rate (flat 55% beats up 26% and down 19%)', d['expect']['dir'] == 'flat' and d['expect']['p'] == .55 and d['expect']['h'] == 4, d['expect'])
check('its limit plans: only positive expected value above 0.05% that no lesson blocks', len(B.st['plans']) == 1 and B.st['plans'][0]['off'] == .01, B.st['plans'])
c3 = dict(market=dict(v7_core_target=.75), plan=dict(core=dict(target=None))); check('with no real account on, the local brain takes V7\'s own target of today', LBR.decide(c3, B)['exposure'] == .75)
c2 = json.loads(json.dumps(CTX)); c2['engine9']['skill']['dir0']['trust'] = 0.; c2['engine9']['now']['flat4'] = .2
e2 = LBR.decide(c2, B)['expect']; check('a model with no recent skill gets no weight: the chance falls back to the base rate (up 0.8 x 51%)', e2['dir'] == 'up' and abs(e2['p'] - .408) < 1e-9, e2)
B.st['cfg']['on'] = True; B.st['next_at'] = 0; check('due without a key in the automatic mode; not due in "Claude only"', B.due() and not (B.set_cfg(mode='claude') and B.due()))
r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide); check('"Claude only" with no key: an error, the last decision stays', not r['ok'] and 'מפתח' in r['error'], r)
B = AB.AIBrain(mk(), opener=boom, clock=clock); r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide)
check('the service is down: the local brain takes over, and the key never shows', r['ok'] and r['decision']['source'] == 'local' and 'Claude לא זמין' in r['why_local'] and KEY not in json.dumps(r, ensure_ascii=False), r['why_local'])
B = AB.AIBrain(mk(), opener=fake, clock=clock); B.set_cfg(mode='local'); n0 = len(sent); r = B.decide(CTX, 70000., force=True, local_fn=LBR.decide)
check('"local only": nothing is sent to Anthropic even with a key', r['ok'] and len(sent) == n0 and r['decision']['source'] == 'local')
B.set_cfg(mode='auto', max_calls_day=1); ANS[0] = dict(exposure=.6); r1 = B.decide(CTX, 70000., force=True, local_fn=LBR.decide); r2 = B.decide(CTX, 70000., force=True, local_fn=LBR.decide)
check('Claude first; when the daily cap is full the local brain continues', r1['decision']['source'] == 'claude' and r2['decision']['source'] == 'local' and 'מכסה' in r2['why_local'], (r1['decision']['source'], r2.get('why_local')))
check('the view counts decisions by source', B.view(70000.)['sources'] == dict(claude=1, llm=0, local=2, relay=0), B.view(70000.)['sources'])
# ---- 2. relay: no API at all
B = AB.AIBrain(mk(key=False), opener=boom, clock=clock); B.add_note('החלטת ריבית ביום רביעי'); p = B.relay_prompt(CTX)['text']
check('the relay prompt: the instructions, the state, the user\'s note, no key', 'exposure' in p and 'המצב עכשיו' in p and 'החלטת ריבית' in p and 'sk-ant' not in p, len(p))
r = B.relay_answer('הנה: {"exposure": 0.4, "expect": {"dir": "up", "p": 0.6, "h": 24}, "why": "מהשיחה"}', 70000.)
check('a pasted answer is adopted like any decision, marked "relay"', r['ok'] and r['decision']['source'] == 'relay' and r['decision']['exposure'] == .4 and abs(B.st['paper']['exposure'] - .4) < 1e-9, r)
check('a pasted text with no decision is refused', not B.relay_answer('שלום', 70000.)['ok'])
check('notes: added, cleared', len(B.st['notes']) == 1 and B.clear_notes()['ok'] and not B.st['notes'] and not B.add_note('  ')['ok'])
# ---- 3. conditional plans
B = AB.AIBrain(mk(), opener=fake, clock=clock); B.set_cfg(max_calls_day=24)
ANS[0] = dict(exposure=.3, conditionals=[dict(side='below', level=65000, exposure=.8, valid_h=24), dict(side='above', level=60000, exposure=.1), dict(side='above', level=75000, exposure=.1, valid_h=1)])
B.decide(CTX, 70000., force=True); check('conditionals: only levels on the right side of the price are kept', len(B.st['conds']) == 2 and B.st['cond_stats']['set'] == 2, B.st['conds'])
check('nothing happens before the level', B.step_conds(66000.) == 0 and abs(B.st['paper']['exposure'] - .3) < 1e-9)
now[0] += 2 * 3600; n = B.step_conds(64900.)
check('at the level the plan runs on paper; the expired one is dropped', n == 1 and abs(B.st['paper']['exposure'] - .8) < 1e-9 and B.st['cond_stats']['triggered'] == 1 and B.st['cond_stats']['expired'] == 1 and not B.st['conds'], B.st['cond_stats'])
B.st['authority'] = dict(on=True, at='x'); rt = B.real_target(); check('9.9.2: with authority a triggered conditional moves only the paper account; the real target stays the decision', rt['target'] == .3 and not rt['decision'].endswith('c0'), rt)
B.st['cfg']['auth_safety'] = dict(paper_conds=False, max_step=0); rt = B.real_target(); check('with paper_conds off (9.9.1 behaviour) the real target follows the triggered plan, with its own id', rt['target'] == .8 and rt['decision'].endswith('c0'), rt)
B.st['cfg'].pop('auth_safety'); B.st['authority'] = dict(on=False, at=None)
ANS[0] = dict(exposure=.75); B.decide(CTX, 64900., force=True); check('the next decision stayed with its own plan: counted as kept', B.st['cond_stats']['kept'] == 1 and B.st['cond_stats']['broken'] == 0)
ANS[0] = dict(exposure=.9, conditionals=[dict(side='above', level=66000, exposure=.2)]); B.decide(CTX, 64900., force=True); B.step_conds(66500.); ANS[0] = dict(exposure=.9); B.decide(CTX, 66500., force=True)
check('a decision far from the triggered plan is counted as broken', B.st['cond_stats']['broken'] == 1, B.st['cond_stats'])
dg = sent[-1]['messages'][0]['content']; check('the brain reads its conditionals, calibration, rule book and notes', all(k in dg for k in ('my_conditionals', 'my_calibration', 'rulebook', 'user_notes')))
# ---- 4. calibration and the committee
B.st['decisions'] = [dict(id=f'a{i}', t=0, when='x', px=1., exposure=.5, short=0, harvest='on', why='', expect=dict(dir='up', p=.7, h=4), outcome=dict(hit=i < 15, brier=.1, move_pct=1.)) for i in range(25)]
K = B.calibration(); check('calibration: said 70%, happened 60% -> the distance from 50% is halved', K['n'] == 25 and K['slope'] == .5 and K['table'] == [dict(said='70-80%', n=25, happened_pct=60.0)], K)
ANS[0] = dict(exposure=.5, expect=dict(dir='up', p=.9, h=4)); r = B.decide(CTX, 66500., force=True); check('a new expectation carries the corrected chance (90% -> 70%)', r['decision']['expect']['p_cal'] == .7, r['decision']['expect'])
B.set_cfg(committee=True); n0 = len(sent); B.decide(CTX, 66500., force=True); S5 = sent[n0:]
check('the committee: four expert calls, then the judge who reads them', len(S5) == 5 and all('מומחה' in x['system'] for x in S5[:4]) and S5[4]['system'] == AB.SYSTEM and 'חוות הדעת' in S5[4]['messages'][0]['content'], len(S5))
# ---- 5. rule book helpers on V7's real days
D = pd.read_csv(os.path.join(here, 'fixtures', 'v7days_2022.csv.gz'), index_col=0, parse_dates=True); rule = dict(name='x', when=[dict(f='r1', op='>', v=-9)], then=dict(exposure=.5))
n_ = RT.now(rule, D); s_ = RT.since(rule, D, '2026-01-01')
check('a rule today: active, and the BTC share it implies', n_ == dict(active=True, exposure=.5), n_)
check('a rule since it was adopted, against V7\'s core', s_['days'] > 200 and s_['final'] > 0 and s_['base'] > 0 and s_['active_days'] == s_['days'], s_)
# ---- 6. the engine: quiet-window rate, version, hourly ladders, trust
rng = np.random.default_rng(3); n = 9000; idx = pd.date_range('2025-01-01', periods=n, freq='h', tz='UTC'); c = 60000 * np.exp(np.cumsum(rng.normal(0, .006, n))); o = np.r_[c[0], c[:-1]]
h = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * (1 + np.abs(rng.normal(0, .003, n))), low=np.minimum(o, c) * (1 - np.abs(rng.normal(0, .003, n))), close=c, volume=rng.uniform(10, 100, n)), index=idx)
eh = mk(); E = PM.Engine(eh); E.do_train(h.iloc[:n - 200]); M = E.M
check('training keeps the share of quiet 4-hour windows for each volatility third', len(M['flat4']) == 3 and all(0 < x < 1 for x in M['flat4']), M['flat4'])
E.M['ver'] = 90; check('a model from 9.0 is retrained', E.need_train(idx[-1])); E.M['ver'] = 91
for i in range(n - 200, n + 1): E.step(h.iloc[max(0, i - 1500):i], hv=dict(vol=.02, gate=True, k=1., m=2., widen=1.))
V = E.view(); HH = E.st['hvh']
check('two hourly harvest ladders on paper; the gated one never has more lots than the plain one', HH['plain']['value'] > 0 and HH['gated']['n_closed'] + HH['gated']['n_open'] <= HH['plain']['n_closed'] + HH['plain']['n_open'], {k: (v['value'], v['n_closed'], v['n_open']) for k, v in HH.items()})
check('the hour\'s forecast carries the quiet-window rate', 0 < E.st['now']['flat4'] < 1)
E.st['score']['dir0']['recent'] = [[.9, 0, .5]] * 120; sk = E.skill()['dir0']; check('a forecast with negative recent skill gets weight zero', sk['trust'] == 0. and sk['recent_bss_pct'] < 0, sk['recent_bss_pct'])
# ---- 7. the audit
R = AUD.rank(dict(v6c=dict(days=40, m28=dict(ret_pct=1.)), hv_shadow=dict(days=40, m28=dict(ret_pct=3.)), planner=dict(days=40, m28=dict(ret_pct=-4.))), dict(dir0=dict(n=300, bss_pct=1.4), path1=dict(n=300, bss_pct=-2.)), dict(tests_fail=0, tests_total=800, job_fails=0, restarts=0, halts=''))
by = {x['key']: x for x in R['rows']}
check('ranking: the core A; the harvest (passed its test, +2 points live) above it; the planner (failed, behind) D', by['core']['grade'] == 'A' and by['harvest']['score'] == 95 and by['planner']['grade'] == 'D' and by['planner']['live'] == 10, (by['core']['score'], by['harvest']['score'], by['planner']['score']))
check('ranking: a forecast with live skill above 1% scores more than one without', by['dir0']['live'] == 35 and by['path1']['live'] == 10 and by['dir0']['score'] > by['path1']['score'])
check('ranking: the infrastructure rows, the scoring rules shown, sorted by field and score', by['tests']['grade'] == 'A' and R['rules']['research'] and [x['cat'] for x in R['rows']] == sorted([x['cat'] for x in R['rows']], key=['מסחר', 'ניבוי', 'תשתית'].index))
check('an active halt lowers the books row', {x['key']: x for x in AUD.rank(None, None, dict(tests_fail=0, tests_total=1, halts='balance'))['rows']}['books']['grade'] == 'C')
cp = AUD.capture(dict(hold=[['d1', 100.], ['d2', 110.], ['d3', 99.], ['d4', 108.9]], a=[['d1', 1000.], ['d2', 1050.], ['d3', 1050.], ['d4', 1100.]]))
check('capture: +10% against a perfect daily forecast of +21% = 47.6%', cp[0]['ret_pct'] == 10. and cp[0]['perfect_pct'] == 21. and cp[0]['capture_pct'] == 47.6 and cp[0]['hold_pct'] == 8.9, cp)
sc = AUD.scales(os.path.join(here, '..')); check('small moves: six time scales from the research file, none passed, the break-even fee far under 0.25%', len(sc) == 6 and not any(x['passed'] for x in sc) and all(x['breakeven_fee_pct'] < .25 for x in sc) and sc[0]['moves_0'] > sc[0]['moves_025'], [(x['scale'], x['breakeven_fee_pct']) for x in sc])
mi = pd.date_range('2026-11-01', periods=3000, freq='min', tz='UTC'); px = np.r_[np.linspace(100, 96, 600), np.linspace(96, 104, 2400)]; mm = pd.DataFrame(dict(high=px + .1, low=px - .1, close=px), index=mi)
t0 = mi[0].timestamp(); W = AUD.order_whatif({'a': dict(final=True, sleeve='harvest', side='buy', filled=1., avg=100., placed=t0, first_fill_at=t0), 'b': dict(final=True, sleeve='harvest', side='buy', filled=0., price=95., placed=t0)}, mm)
ra = [x for x in W['rows'] if x['filled']][0]; rb = [x for x in W['rows'] if not x['filled']][0]
check('what-if: a buy at 100 could have been 4.3% lower within 24 hours and was 1.2% down after them; an unfilled buy at 95 missed by 0.95%', abs(ra['better_pct'] - 4.28) < .05 and abs(ra['after_pct'] + 1.2) < .05 and abs(rb['missed_by_pct'] - .95) < .05, (ra, rb))
# ---- 8. the recorded order book
oh = mk(); os.makedirs(f'{oh}/data/record/bitstamp'); os.makedirs(f'{oh}/data/record/binance')
def rec(stream, days, informative):
    for dnum in range(days):
        t = np.arange(8640) * 10 + 1794000000 + dnum * 86400; g = np.random.default_rng(dnum + (0 if informative else 99)); imb = g.normal(0, .3, len(t)).clip(-1, 1)
        step = g.normal(0, .0002, len(t)) + (np.r_[0, imb[:-1]] * .0004 if informative else 0); mid = 70000 * np.exp(np.cumsum(step))
        df = pd.DataFrame(dict(t=t, bid=mid - 1, ask=mid + 1, spread_bp=.3, imb50=imb)); df.to_csv(f'{oh}/data/record/{stream}/2026-11-{dnum + 1:02d}_book10s.csv.gz', index=False, compression='gzip')
rec('bitstamp', 8, True); rec('binance', 2, False); res = OBM.run(oh, .001)
bs = res['streams']['bitstamp']; bn = res['streams']['binance']
check('order book: an informative book is found (positive, significant, above the fee given) after 7 days', bs['days'] == 8 and bs['horizons']['1m']['t'] > 3 and bs['horizons']['1m']['breakeven_fee_pct'] > .001 and bs['status'] == 'מועמד לבדיקה', bs['horizons']['1m'])
check('order book: under 7 days it is only "collecting"; no recordings is said', 'אוסף' in bn['status'] and res['streams']['cex']['status'] == 'אין עדיין הקלטות' and os.path.exists(f'{oh}/state/obmodel.json'), bn['status'])
# ---- 9. several resting harvest buys on the mock exchange, and the experience hook
import mock_cex as MK, livebot as LB
MK.serve(9191); time.sleep(.3)
with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 300., 'BTC': 0.}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=70000.)
PLAN = dict(t='x', px=70000., harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.)); lh = tempfile.mkdtemp(); os.makedirs(f'{lh}/state')
bot = LB.LiveBot(lh, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m_: None, log=lambda *a: None); bot.save_keys(MK.KEY, MK.SECRET, 'sub1'); seen = []; bot.xp = lambda kind, **k: seen.append((kind, k))
def steps(k=3):
    for _ in range(k): bot._bal_t = 0; bot.step(); time.sleep(.05)
def setpx(p):
    with MK.LK: MK.ST['px_fix'] = p
    bot.set_plan(dict(PLAN, px=p))
def resting(side): return sorted([float(x['price']) for x in MK.ST['orders'].values() if x['clientOrderId'].startswith('blha') and x['side'] == side and x['status'] == 'NEW'], reverse=True)
bot.set_mode('live', LB.CONFIRM); t_ = getattr(bot, '_test_thread', None); (t_.join(30) if t_ else None); bot.set_plan(dict(PLAN)); steps(1)
bot.set_harvest(budget=60.); bot.set_harvest(mode='real', confirm=LB.HV_CONFIRM); steps(3)
check('depth 1 (the default): one resting buy, as tested', resting('BUY') == [68600.0] or len(resting('BUY')) == 1, resting('BUY'))
r = bot.set_harvest(depth=3); steps(5); bu = resting('BUY')
check('depth 3: three resting buys, each 2% under the one above (68,600, 67,228, 65,883)', len(bu) == 3 and abs(bu[0] - 68600) < 1 and abs(bu[1] - 68600 * .98) < 1 and abs(bu[2] - 68600 * .98 * .98) < 1, bu)
check('the page shows the depth and the deeper buys', bot.status['harvest']['depth'] == 3 and len(bot.status['harvest']['deep']) == 2)
check('the ladder\'s money on all three orders is not free for other sleeves', bot.hv_reserved() < 60 - 3 * 11.5, bot.hv_reserved())
setpx(67000.); steps(6); lots = bot.status['harvest']['real']['lots']
check('a fast drop through two levels: two lots, each from its own level', len(lots) == 2 and abs(max(l['ent'] for l in lots) - 68600) < 1 and abs(min(l['ent'] for l in lots) - 67228) < 1, [(l['ent'], l['tp']) for l in lots])
se = resting('SELL'); check('each lot has its sell at its own target (+4%)', len(se) == 2 and abs(se[0] - 68600 * 1.04) < 2 and abs(se[1] - 67228 * 1.04) < 2, se)
bu = resting('BUY'); check('the deepest buy became the next one, and deeper ones are added under it', len(bu) >= 1 and abs(bu[0] - 65883.4) < 2 and len(set(bu)) == len(bu), bu)
check('books match the exchange, no halt', bot.st['reconcile']['ok'] and not bot.st['halts'], bot.st['reconcile'])
bot.set_harvest(depth=1); steps(5); check('back to depth 1: only one resting buy remains', len(resting('BUY')) == 1, resting('BUY'))
steps(2); ro = [k for kind, k in seen if kind == 'real_order' and k.get('sleeve') == 'harvest' and k.get('side') == 'buy' and float(k.get('filled') or 0) > 0]
check('every final real order goes once to the experience store', len(ro) == 2 and len({k['cid'] for k in ro}) == 2 and all(k.get('avg') for k in ro), len(ro))
bot.stop = True
# ---- 10. engine and pages
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: the local brain as fallback and on its own, relay, notes, rule book, audit, order-book job, new families', all(x in eng for x in ("local_fn=LBR.decide", "state='ailocal.json'", "('local',AIL,ail_decide)", "a=='relay'", "a=='note'", "a=='adopt'", 'book_refresh()', "'/api/audit'", "JOBS.thread('obmodel'", "vals['ai_local']", "mk['v7_core_target']", "('gated','hv_h_dir4')", 'b_.xp=P9.xp', 'B_.step_conds(px)', "depth=b.get('depth')")))
for p_ in ('ai', 'audit', 'engine9', 'live'):
    s_ = open(os.path.join(app, p_ + '.html'), encoding='utf-8').read(); ids = set(re.findall(r"\$\('([a-zA-Z_0-9]+)'\)", s_)); missing = [i for i in ids if f'id="{i}"' not in s_]
    check(f'page {p_}: every element its script uses exists; the menu has the audit', not missing and 'href="/audit"' in s_, missing)
print('ALL PASSED' if not fails else 'SOME FAILED'); sys.exit(1 if fails else 0)
