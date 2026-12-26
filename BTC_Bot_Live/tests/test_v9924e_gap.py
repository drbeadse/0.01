"""9.9.24: the gate codes, the block ledger and the gap between opportunity and execution (app/gapaudit.py, livebot._block).
Held here: every skip and pause of the executor carries a gate code that the registry knows; the event itself is unchanged (exactly
t, kind, text); a block line is written once per episode and can never fail an order; what-would-have-happened reads only the
minutes AFTER the block; the ledger of a hand-made day equals a plain recomputation; each rise is attributed to the step where it
was lost; the sentences of the versions before the codes map to the same codes; the measured target can only raise the harvest
ladder's target.
Synthetic minutes and the mock exchange only: no internet, no keys, no real orders."""
import os, sys, re, json, time, tempfile, csv
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9245/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9245/api/spot/rest'
os.environ.pop('BOT_HALT_MODE', None)
import mock_cex as MK, livebot as LB, gapaudit as GA, costs as CO, harvest as HV, measure as ME
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
def near(a, b, tol=1e-9): return a is not None and b is not None and abs(a - b) <= tol

# ---------------------------------------------------------------- 1. the registry and the executor's source
lb = src('livebot.py')
calls = re.findall(r"self\._(?:event|hv_ev)\('(?:skip|pause)',[^\n]*?(?=; return|\n|$)", lb)
sites = [ln for ln in lb.split('\n') if re.search(r"self\._(?:event|hv_ev)\('(?:skip|pause)'", ln)]
bare = [ln.strip()[:90] for ln in sites for m in re.finditer(r"self\._(?:event|hv_ev)\('(?:skip|pause)'", ln) if 'code=' not in ln[m.start():]]
check('1a. every skip and every pause the executor writes carries a gate code', len(sites) >= 25 and not bare, (len(sites), bare[:3]))
lit = set(re.findall(r"(?<![a-z_])code='([a-z0-9_]+)'", lb)) | set(re.findall(r"self\._block\('([a-z0-9_]+)'", lb)) | set(re.findall(r"nc = '([a-z0-9_]+)'", lb)) | set(re.findall(r"cuts\.append\('([a-z0-9_]+)'\)", lb))
lit = {c for c in lit if not c.endswith('_')}
# V0.10: the reason codes of a refused set_harvest / hv_real_why (LB.HV_CODES, the answer's 'code' to its caller) are not gates the executor
# writes as a skip or a pause; they are left out here (the codes such an answer can carry are declared in LB.HV_CODES)
hvc_ = set(getattr(LB, 'HV_CODES', ())); lit = lit - hvc_
dyn = {'pause_' + k for k in re.findall(r"st\['pauses'\]\['(\w+)'\] = ", lb)} | {'halt_' + k for k in LB.HALT_BLOCK + LB.HALT_ENTRY} | {'halt_other'}
check('1b. every code the executor can write is in the registry (the literal ones, one per pause, one per halt)', lit and not (lit | dyn) - set(GA.GATES), sorted((lit | dyn) - set(GA.GATES)))
check('1c. the registry: a Hebrew name, a known layer and a kind for every gate; an override key is one the executor has', len(GA.GATES) >= 50 and all(g['he'] and g['layer'] in GA.L_HE and g['kind'] in ('block', 'cut', 'would', 'note') and (g['override'] is None or g['override'] in LB.OVERRIDES) for g in GA.GATES.values()))
check('1d. only rule gates may be lifted by a promoted lesson, and only the four that are named; no risk, data, exchange, budget or user gate', GA.RELAXABLE == ('event_window', 'rule_a1_core0', 'rule_a2_cap', 'rule_d1_surprise') and all(GA.GATES[c]['layer'] == 'rule' for c in GA.RELAXABLE)
      and set(re.findall(r"_relaxed\('([a-z0-9_]+)'\)", lb)) == set(GA.RELAXABLE))
check('1e. every override key of a pause has its gate, and the lessons override exists', all(k in GA.GATES for k in LB.OVERRIDES if k.startswith('pause_')) and 'lessons' in LB.OVERRIDES and GA.GATES['lesson_block']['override'] == 'lessons')
imp = [ln for ln in lb.split('\n') if re.match(r'^(import|from) ', ln)]
check('1f. the executor imports what it imported before (the ledger is written with the standard library; gapaudit is not loaded by the money path)', imp in (['import re, json, os, time, math, threading, traceback, random, csv', 'import cexapi as CX', 'import harvest as HV', 'import execution as EXE'], ['import re, json, os, time, math, threading, traceback, random, csv, calendar', 'import cexapi as CX', 'import harvest as HV', 'import execution as EXE'], ['import re, json, os, time, math, threading, traceback, random, csv, calendar, copy', 'import cexapi as CX', 'import harvest as HV', 'import execution as EXE']), imp)      # V0.02: + calendar (standard library, the fee backfill); V0.10: + copy (standard library, hv_snapshot)
ga = src('gapaudit.py')
check('1g. gapaudit has no network code and sends nothing', not re.search(r'urllib|http\.client|socket|requests|websocket|cexapi', ga) and '.place(' not in ga)
check('1h. the three switches exist and are on by default; off = 9.9.23', all(LB.DEF['safety'].get(k) is True for k in ('gate_codes', 'lessons_gate', 'stamp_orders', 'meas_paper')))

# ---------------------------------------------------------------- 2. the block line
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); T = [1_800_000_000.]
bot = LB.LiveBot(home, cfg={}, clock=lambda: T[0], log=lambda *a: None); n0 = len(bot.st['events'])
bot._event('skip', 'בדיקה בלי קוד'); bot._event('skip', 'בדיקה עם קוד', code='risk_block', ctx=dict(sleeve='core', side='buy', want_usd=50.123, got_usd=0.))
ev = bot.st['events'][n0:]; bf = f'{home}/state/live/blocks/2027-01.jsonl'
rows = [json.loads(x) for x in open(bf, encoding='utf-8')] if os.path.exists(bf) else []
check('2a. an event is exactly t, kind, text, with a code and without one (the pages and the older tests read it as before)', len(ev) == 2 and all(set(e) == {'t', 'kind', 'text'} for e in ev) and ev[1]['text'] == 'בדיקה עם קוד')
check('2b. the coded one wrote one line: code, sleeve, side, dollars wanted and sent, the account, the mode and the time', len(rows) == 1 and rows[0]['code'] == 'risk_block' and rows[0]['sleeve'] == 'core' and rows[0]['side'] == 'buy' and rows[0]['want_usd'] == 50.12 and rows[0]['got_usd'] == 0.
      and rows[0]['acct'] == 'main' and rows[0]['t'] == T[0] and rows[0]['text'] == 'בדיקה עם קוד' and 'hb' not in rows[0], rows[:1])
for k in range(30): T[0] += 10; bot._block('risk_block', 'שוב', sleeve='core', side='buy', want_usd=50.)
rows = [json.loads(x) for x in open(bf, encoding='utf-8')]
check('2c. the same gate on the same sleeve within 5 minutes writes nothing more (one line per episode, not one per step)', len(rows) == 1, len(rows))
bot._block('risk_block', 'מסלול אחר', sleeve='bid', side='buy'); bot._block('pause_feed', 'קוד אחר', sleeve='core')
rows = [json.loads(x) for x in open(bf, encoding='utf-8')]
check('2d. another sleeve or another code is its own episode', len(rows) == 3 and rows[1]['sleeve'] == 'bid' and rows[2]['code'] == 'pause_feed' and rows[2]['side'] == '*' and rows[2]['want_usd'] is None)
for k in range(400): T[0] += 10; bot._block('risk_block', 'נמשך', sleeve='core', side='buy', want_usd=50.)
rows = [json.loads(x) for x in open(bf, encoding='utf-8')]; hb = [r for r in rows if r.get('hb')]
check('2e. while it goes on: one heartbeat line an hour, with the count since the last line and the start of the episode', len(hb) == 1 and hb[0]['code'] == 'risk_block' and hb[0]['n'] >= 300 and hb[0]['since'] == 1_800_000_000. and len(rows) == 4, (len(hb), len(rows)))
T[0] += 301; bot._block('risk_block', 'אחרי שקט', sleeve='core', side='buy'); rows = [json.loads(x) for x in open(bf, encoding='utf-8')]
check('2f. after 5 quiet minutes the same gate opens a new episode', len(rows) == 5 and 'hb' not in rows[-1])
bot.cfg['safety']['gate_codes'] = False; T[0] += 400; bot._event('skip', 'מתג כבוי', code='risk_block', ctx=dict(sleeve='core')); n_off = len(open(bf, encoding='utf-8').readlines()); bot.cfg['safety']['gate_codes'] = True
check('2g. safety.gate_codes off: the event is written, no line (9.9.23)', n_off == 5 and bot.st['events'][-1]['text'] == 'מתג כבוי')
home2 = tempfile.mkdtemp(); os.makedirs(f'{home2}/state/live'); open(f'{home2}/state/live/blocks', 'w').write('a file where the folder should be')
b2 = LB.LiveBot(home2, cfg={}, clock=lambda: T[0], log=lambda *a: None); ok_ = True
try: b2._event('skip', 'הדיסק שבור', code='risk_block', ctx=dict(sleeve='core', side='buy', want_usd='לא מספר')); b2._block(None); b2._block('x', want_usd=object())
except Exception as e: ok_ = False
check('2h. a ledger that cannot be written (no folder, a bad value) never raises: the event is there and the money path goes on', ok_ and b2.st['events'][-1]['text'] == 'הדיסק שבור')

# ---------------------------------------------------------------- 3. the executor on the mock exchange: real blocks get real codes
MK.serve(9245); time.sleep(.3)
def reset(usd=106., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot(**cfg):
    h_ = tempfile.mkdtemp(); os.makedirs(f'{h_}/state'); pushed = []
    b = LB.LiveBot(h_, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **cfg), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, h_
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day, **k): return dict(t='x', px=64000., twin=dict(value=106., capital=106., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False), **k)
def lines(h_):
    out = []; d = f'{h_}/state/live/blocks'
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []: out += [json.loads(x) for x in open(f'{d}/{f}', encoding='utf-8')]
    return out
def core_orders(): return [o for o in MK.ST['sent'] if str(o.get('clientOrderId', '')).startswith('blco')]
reset(); bot, H = live_bot(); steps(bot, 1)
bot.set_plan(plan(.5, 'd1', risk=dict(block_entries=True, why=['בדיקת חסימה']))); steps(bot, 2); L1 = lines(H)
r1 = next((r for r in L1 if r['code'] == 'risk_block'), None)
check('3a. the Risk Authority blocks the core buy: the line says risk_block, core, buy, the dollars the buy wanted, the price and the mode; no order went', r1 is not None and r1['sleeve'] == 'core' and r1['side'] == 'buy' and 45 < r1['want_usd'] < 60 and r1['got_usd'] == 0.
      and r1['mode'] == 'live' and r1['px'] and not core_orders(), r1)
bot.set_plan(plan(.5, 'd1', risk=dict(size_factor=.5))); steps(bot, 3); L2 = lines(H); r2 = next((r for r in L2 if r['code'] == 'size_cut'), None)
check('3b. a size cut: size_cut with its part (risk_size), wanted and sent, and the smaller order did go', r2 is not None and r2['parts'] == ['risk_size'] and near(r2['got_usd'], r2['want_usd'] / 2, .6) and len(core_orders()) >= 1, r2)
bot.st['pauses']['feed'] = 'אין מחיר חי (בדיקה)'; bot.set_plan(plan(.9, 'd2')); steps(bot, 2); L3 = lines(H); r3 = next((r for r in L3 if r['code'] == 'pause_feed'), None)
check('3c. a pause: pause_feed (the code of the pause that holds), on the core buy that waits', r3 is not None and r3['sleeve'] in ('core', '*') and bot.st['core'].get('pending') is True, r3)
bot.st['pauses'].pop('feed'); bot.halt('manual', 'בדיקה', cancel=False); steps(bot, 1); L4 = lines(H)
check('3d. a blocking halt: halt_manual, all sleeves', any(r['code'] == 'halt_manual' and r['sleeve'] == '*' for r in L4), [r['code'] for r in L4])
bot.resume(); bot.set_mode('off'); bot.step(); L5 = lines(H)
check('3e. an account that is off says so once a day (acct_off)', sum(1 for r in L5 if r['code'] == 'acct_off') == 1)
check('3f. every line of the run has a code the registry knows, and the events kept their three keys', all(r['code'] in GA.GATES for r in L5) and all(set(e) == {'t', 'kind', 'text'} for e in bot.st['events']), sorted({r['code'] for r in L5}))
B_, bad_ = GA.read_blocks(H); check('3g. read_blocks returns them sorted by time, with the account name', len(B_) == len(L5) and bad_ == 0 and all(a['t'] <= b['t'] for a, b in zip(B_[:-1], B_[1:])) and all(r['acct'] == 'main' for r in B_))
bot.stop = True

# ---------------------------------------------------------------- 4. what would have happened: the minutes after the block only
BASE = 29_000_000                                             # an epoch minute
SEG = ((100, 160, 1.03), (260, 320, .98), (420, 480, 1.03), (500, 560, .98), (600, 660, 1.03), (700, 760, .98), (800, 860, 1.03), (900, 960, .98), (1000, 1060, 1.03), (1100, 1160, .98))
def market(n=1300):
    c = np.empty(n); p = 100.
    for i in range(n):
        s = next((s for s in SEG if s[0] <= i < s[1]), None)
        if s: p = p * s[2] ** (1. / (s[1] - s[0]))
        c[i] = p
    o = np.r_[100., c[:-1]]
    return dict(em=BASE + np.arange(n, dtype=np.int64), o=o, h=np.maximum(o, c), l=np.minimum(o, c), c=c.copy())
M = market(); C = CO.Costs(); sec = lambda i: (BASE + i) * 60. + 30.
w = GA.whatif(M, sec(99), C, 200., 60, None)
check('4a. a blocked buy with no measured percent: in at the open of the first minute after the block, out at the close of the horizon, net of the market-exit cost at that size', w is not None and near(w['entry'], 100.) and near(w['exit'], M['c'][159]) and near(w['gross'], .03, 1e-9)
      and near(w['net'], .03 - C.market_exit(200.)) and w['hit'] is False and w['t_in'] == (BASE + 100) * 60 and w['t_out'] == (BASE + 160) * 60, w)
w2 = GA.whatif(M, sec(99), C, 200., 60, .01)
check('4b. with a measured percent: out by the limit when the price trades through it, at the limit-exit cost, and earlier', w2['hit'] and near(w2['gross'], .01) and near(w2['net'], .01 - C.limit_exit(200.)) and w2['t_out'] < w['t_out'])
M2 = {k: v.copy() for k, v in M.items()}
for k in ('o', 'h', 'l', 'c'): M2[k][:100] = 1.; M2[k][160:] = 9e9
M2['o'][100] = M['o'][100]
w3 = GA.whatif(M2, sec(99), C, 200., 60, None)
check('4c. nothing at or before the block\'s minute and nothing after the horizon is read: garbage there changes no number', w3 is not None and all(near(w3[k], w[k]) for k in ('entry', 'exit', 'gross', 'net', 'mfe', 'mae')), (w3, w))
check('4d. a horizon whose minutes are not all there yet is not graded (None), and neither is a block after the last minute', GA.whatif(M, sec(1250), C, 100., 60) is None and GA.whatif(M, sec(1299), C, 100., 60) is None and GA.whatif(M, sec(1239), C, 100., 60) is not None)
ws = GA.whatif(M, sec(259), C, 100., 60, None, side='sell')
check('4e. a blocked sale: the fall it would have avoided, less one side\'s cost', near(ws['gross'], -(M['c'][319] / M['c'][259] - 1)) and near(ws['net'], ws['gross'] - C.side(100., taker=True, out=True)) and ws['gross'] > .019)

# ---------------------------------------------------------------- 5. the ledger of a hand-made day
def blk(i, code, sleeve='core', want=None, got=0., **k): return dict(t=sec(i), acct='main', mode='live', cycle='', sleeve=sleeve, side='buy', code=code, want_usd=want, got_usd=got, px=None, text='', **k)
BL = [blk(99, 'risk_block', want=200.), blk(259, 'pause_feed', want=100.), blk(419, 'size_cut', want=50., got=20., parts=['risk_size']), blk(430, 'risk_block', hb=True, n=5, since=sec(99))]
TFS = dict(core='1h', bid='1h', swing='1h', harvest='1h', lab='1h')
LG = GA.ledger(BL, M, C, None, ref_usd=100., min_n=30, sleeve_tf=TFS); R = {r['code']: r for r in LG['rows']}
m1 = 200. * (.03 - C.market_exit(200.)); s2 = 100. * (.02 + C.market_exit(100.)); m3 = 30. * (.03 - C.market_exit(30.))
check('5a. risk_block kept 200$ out of a 3% rise: the opportunity missed is 200 x (3% - cost), nothing saved, the gate\'s worth is minus that', near(R['risk_block']['missed_usd'], round(m1, 2)) and R['risk_block']['saved_usd'] == 0. and near(R['risk_block']['value_usd'], -round(m1, 2))
      and R['risk_block']['blocks'] == 1 and R['risk_block']['lines'] == 2, R.get('risk_block'))
check('5b. pause_feed kept 100$ out of a 2% fall: the loss saved is 100 x (2% + cost), the gate\'s worth is plus that', near(R['pause_feed']['saved_usd'], round(s2, 2), .011) and R['pause_feed']['missed_usd'] == 0. and R['pause_feed']['value_usd'] > 0, R.get('pause_feed'))
check('5c. a cut with one part is booked on that part (risk_size), on the dollars it kept back (50 wanted, 20 sent: 30)', 'size_cut' not in R and near(R['risk_size']['usd_kept_back'], 30.) and near(R['risk_size']['missed_usd'], round(m3, 2), .011) and R['risk_size']['kind'] == 'cut', R.get('risk_size'))
check('5d. no verdict from 1 case: "too few", t is not turned into a claim; the rows are ordered from the gate that costs most', all(r['verdict'] == 'מעט מדי מקרים' for r in LG['rows']) and LG['rows'][0]['code'] == 'risk_block' and LG['rows'][-1]['code'] == 'pause_feed' and LG['t_req'] == ME.t_required(1))
many = [blk(99 + 61 * k, 'risk_block', want=100.) for k in range(18)] + [blk(100 + 61 * k, 'risk_block', sleeve='bid', want=100.) for k in range(18)]
LM = GA.ledger(many, M, C, None, min_n=10, sleeve_tf=TFS); rm = LM['rows'][0]
check('5e. t is computed on blocks whose windows do not overlap (36 blocks, 18 independent windows)', rm['graded'] == 36 and rm['n_indep'] == 18 and rm['t'] is not None, (rm['graded'], rm['n_indep'], rm['t']))
up = [blk(i, 'rule_a1_core0', want=100.) for i in (99, 419, 599, 799, 999)] * 1
LU = GA.ledger(up + [blk(99 + k, 'rule_a1_core0', sleeve=f's{k}', want=100.) for k in range(1, 40)], M, C, None, min_n=3, sleeve_tf=TFS); ru = LU['rows'][0]
check('5f. a gate that kept money out of rise after rise is called "costs money" only when t clears the bar', ru['code'] == 'rule_a1_core0' and ru['n_indep'] == 5 and ru['mean_net_pct'] > 0 and (ru['verdict'] == 'השער עולה כסף') == (ru['t'] is not None and ru['t'] <= -LU['t_req']) and ru['relax'] is True, (ru['t'], LU['t_req'], ru['verdict']))
unk = GA.ledger([dict(blk(99, 'no_code', want=10.), legacy=True)], M, C, None, sleeve_tf=TFS)['rows'][0]
check('5g. a sentence with no code is counted under its own row, not dropped and not booked on a gate', unk['code'] == 'no_code' and unk['layer'] == '?' and unk['blocks'] == 1)

# ---------------------------------------------------------------- 6. where each rise was lost
ops, rt = GA.opportunities(M, C, 100.); ups = [o for o in ops if o['up']]
check('6a. the hand-made day has five rises above one round-trip cost (and the falls between them are listed, not counted as a spot opportunity)', len(ups) == 5 and near(rt, C.limit_exit(100.)) and all(near(o['pct'], 3., .02) and near(o['net_pct'], 3. - rt * 100, .02) and o['cls'] == 'net' for o in ups)
      and sum(1 for o in ops if not o['up']) >= 4, [(o['t0'] - BASE, o['t1'] - BASE, o['pct']) for o in ops])
px = lambda i: float(M['c'][i])
def jr(i, kind, side, price=None, qty=.001): return dict(t=sec(i), acct='main', mode='live', kind=kind, sleeve='core', side=side, qty=qty, price=price, usd=None, fee=0., cid='x', cycle='')
J = [jr(425, 'place', 'buy'), jr(425, 'fill', 'buy', px(425)), jr(435, 'fill', 'sell', px(435)),            # rise 2: in, and out long before the top
     jr(602, 'fill', 'buy', px(602)), jr(657, 'fill', 'sell', px(657)),                                       # rise 3: taken
     jr(1005, 'place', 'buy')]                                                                                  # rise 5: an order that rested
A = GA.attribute(ops, BL, J, acct='main', usd=100., rt=rt); st = [r['stage'] for r in A['rows'] if r['up']]
check('6b. each rise is attributed to the furthest step it reached: blocked by a gate / entered and left early / captured / nobody proposed an entry / an order rested unfilled', st == ['signal_blocked', 'exit_early', 'captured', 'no_signal', 'placed_unfilled'], st)
a1, a2, a3 = [r for r in A['rows'] if r['up']][:3]
check('6c. the blocked one names its gate; the early exit carries the cut that preceded it as a flag, what was there and what was taken', a1['codes'] == ['risk_block'] and a2['sized_down'] is True and a2['got_pct'] < .5 * a2['avail_pct'] and a3['got_pct'] >= .5 * a3['avail_pct'] and a3['lost_usd'] == 0.)
check('6d. the totals: one per step, the capture rate, the dollars lost per gate', A['n'] == 5 and A['by_stage']['captured']['n'] == 1 and A['capture_pct'] == 20. and list(A['by_code']) == ['risk_block'] and near(A['by_code']['risk_block']['lost_usd'], a1['net_pct'], .01)
      and all(A['by_stage'][s]['n'] == 1 for s in ('no_signal', 'signal_blocked', 'placed_unfilled', 'exit_early')))
A0 = GA.attribute(ops, [], [], usd=100., rt=rt)
check('6e. with no blocks and no orders every rise is "no signal" (the bot proposed nothing): the gap is the model\'s, not a gate\'s', A0['by_stage']['no_signal']['n'] == 5 and not A0['by_code'])
iv = GA.intervals(BL)
check('6f. a heartbeat extends its episode: the gate is known to have been blocking the whole time', near(iv[('main', 'risk_block', 'core')][0][0], sec(99)) and iv[('main', 'risk_block', 'core')][0][1] >= sec(430))

# ---------------------------------------------------------------- 7. the sentences of the versions before the codes
import missed as MS
snap = dict(px=64000., real=dict(main=dict(mode='live', equity=100., btc=0., core_target=0.)), plan=dict(core_target=0., swing_p=.5, short=True), board=[('cost_gate', 'סגור')])
why = MS.gate_reasons(snap, 'main', dict(swing_real=False, bid=True)); cds = [GA.code_of_text(w) for w in why]
check('7a. every reason the missed report gives (from the minute snapshot) maps to a gate code', len(why) >= 4 and all(c in GA.GATES for c in cds) and {'core_target_zero', 'swing_paper_only', 'short_spot', 'cost_gate'} <= set(cds), list(zip(cds, why)))
old = {'ליבה: קנייה נדחתה (רצפת הציפייה)': 'halt_expect', 'קניית טווח: לא הוצבה (רשות הסיכון: חשיפה)': 'risk_block', 'ליבה: 0.00010000 BTC מתחת למינימום של הבורסה (18.20$)': 'exch_min', 'פקודה נדחתה: אין מחיר חי מ-Bitstamp כבר 5 דקות': 'pause_feed',
       'קניית טווח: לא הוצבה, כי יעד הליבה המאושר היום 0% (כלל A1)': 'rule_a1_core0', 'תנודה קצרה: האות ישן מדי (הבוט עלה אחרי שהאות ניתן)': 'swing_stale', 'משפט שאף כלל לא מכיר': None}
check('7b. the executor\'s older sentences map to the same codes; an unknown sentence maps to nothing (and is counted as such)', all(GA.code_of_text(k) == v for k, v in old.items()), {k: GA.code_of_text(k) for k in old if GA.code_of_text(k) != old[k]})

# ---------------------------------------------------------------- 8. the daily job on files
home3 = tempfile.mkdtemp(); os.makedirs(f'{home3}/state/live/blocks'); os.makedirs(f'{home3}/state/missed')
ym = time.strftime('%Y-%m', time.gmtime(sec(99)))
with open(f'{home3}/state/live/blocks/{ym}.jsonl', 'w', encoding='utf-8') as f:
    for r in BL: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    f.write('{broken line\n')
with open(f'{home3}/state/live/journal.csv', 'w', encoding='utf-8', newline='') as f:
    wtr = csv.DictWriter(f, fieldnames=['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note', 'cycle']); wtr.writeheader()
    for r in J: wtr.writerow(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(r['t'])), mode='live', kind=r['kind'], sleeve='core', side=r['side'], qty=r['qty'], price=r['price'] or '', usd='', fee=0, cid='x', note='', cycle=''))
day0 = time.strftime('%Y-%m-%d', time.gmtime(sec(0)))
json.dump(dict(day=day0, rows=[dict(window='1h', t=sec(40), why=['שער העלות סגור: התנועה הצפויה לשעה קטנה מעלות סבב', 'משפט לא מוכר']), dict(window='15m', t=sec(41), why=['שער העלות סגור'])]), open(f'{home3}/state/missed/{day0}.json', 'w', encoding='utf-8'), ensure_ascii=False)
now = (BASE + 1299) * 60.
V = GA.build(home3, M=M, C=C, summ=None, days=1, now=now, sleeve_tf=TFS); V2 = GA.view(home3)
check('8a. build reads the blocks, the journal and the days before the codes, and writes state/gap/latest.json', V['ok'] and V2.get('ok') and V['blocks']['lines'] == 4 and V['blocks']['bad_lines'] == 1 and V['blocks']['legacy'] == 2 and V['blocks']['legacy_unknown'] == 1, V.get('blocks'))
st8 = V['opportunities']['by_stage']
check('8b. the same attribution from the files as from the lists; one account, its mode read from its journal', [st8[s]['n'] for s in GA.STAGES] == [1, 1, 0, 1, 1, 0, 1] and V['accounts']['main']['mode'] == 'live' and V['accounts']['main']['n'] == 5, {s: st8[s]['n'] for s in GA.STAGES})
codes8 = {r['code'] for r in V['ledger']['rows']}
check('8c. the ledger holds the coded gates, the legacy one (cost_gate) and the row of sentences with no code', {'risk_block', 'pause_feed', 'risk_size', 'cost_gate', 'no_code'} <= codes8, sorted(codes8))
check('8d. the headline and the digest are plain Hebrew lines; the exits say what each sleeve was judged with', len(V['headline']) == 3 and all(isinstance(x, str) for x in GA.digest(V)) and V['exits']['core']['tf'] == '1h' and V['exits']['core']['p'] is None and 'סגירת סוף הטווח' in V['exits']['core']['basis'])
check('8e. with no minutes: a plain reason, not a number', GA.build(tempfile.mkdtemp(), M=None, save=False).get('ok') is False and GA.view(tempfile.mkdtemp()).get('ok') is False)
summ = dict(frames={'1h': dict(ok=True, real=dict(open={'100': dict(kind='open', p=1.0, realizable=1.0, hold=dict(t=3.1, mean_net=.2), fit=dict())}))})
ex = GA.exit_plan(summ, 'core', 100., TFS); ex0 = GA.exit_plan(dict(frames={'1h': dict(ok=True, real=dict(open={'100': dict(kind='open', p=1.0, realizable=None, why='מת', hold=dict(t=0.), fit=dict())}))}), 'core', 100., TFS)
check('8f. the exit is the measured percent when measure.py found one alive for that frame and size, and never a percent when it did not', near(ex['p'], .01) and ex['horizon_min'] == 60 and ex0['p'] is None, (ex, ex0))

# ---------------------------------------------------------------- 9. the harvest ladder's measured minimum target
La = HV.Ladder(cash=100., fee=.0025); Lb = HV.Ladder(cash=100., fee=.0025); Lb.tmin = .05; Lc = HV.Ladder(cash=100., fee=.0025); Lc.tmin = .0001
check('9a. no measured target: the tested rule exactly; a measured one can only raise the target, never lower it under the rule\'s own floor', near(La.target(100., .01, 2.), 102.) and near(La.target(100., .001, 2.), 100.8) and near(Lb.target(100., .01, 2.), 105.) and near(Lc.target(100., .001, 2.), 100.8)
      and 'tmin' not in La.dump())
check('9b. real money takes the measured target only when the plan marks it promoted (target_real), the paper twin as soon as it exists', "P.get('target_real') is True" in lb and "h['shadow_meas']" in lb and "sw.get('meas_real') is not True" in lb and "key='swing_paper_meas'" in lb)
b9 = LB.LiveBot(tempfile.mkdtemp() + '/h', cfg={}, clock=lambda: T[0], log=lambda *a: None) if os.makedirs(tempfile.gettempdir(), exist_ok=True) is None else None
fx = (1.05, .95, 7 * 86400., False)
check('9c. the swing levels: the fixed 5% / 5% / 7 days unless measured ones exist; real money only when promoted; a broken value falls back to the fixed ones',
      b9._swing_levels({}, True) == fx and b9._swing_levels(dict(tp_meas=.03, sl_meas=.02, days_meas=2), True) == fx and b9._swing_levels(dict(tp_meas=.03, sl_meas=.02, days_meas=2), False) == (1.03, .98, 2 * 86400., True)
      and b9._swing_levels(dict(tp_meas=.03, sl_meas=.02, days_meas=2, meas_real=True), True) == (1.03, .98, 2 * 86400., True) and b9._swing_levels(dict(tp_meas='x', sl_meas=.02, days_meas=2), False) == fx
      and b9._swing_levels(dict(tp_meas=5., sl_meas=.02, days_meas=2), False) == fx and b9._swing_levels(None, False) == fx)

print('\nFAILED:', len(fails), fails) if fails else print('\nALL PASS')
sys.stdout.flush(); os._exit(1 if fails else 0)
