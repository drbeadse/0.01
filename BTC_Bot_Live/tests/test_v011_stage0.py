"""V0.11 stage 0: the money-path and safety fixes found by the audits. Each check fails on V0.10 and passes on the fix; each fix has its
own switch, and the switch off gives V0.10 back (checked here too).
B0: the minor issues the V0.10 final verifier left open (V010-R1..R5): a cancel of the AI-authority request during its apply, the
minute's governance tick waiting for every account's lock, the harvest request's halt warning with engine_safety.gov_stop_ends off,
non-numeric harvest values, and V0.10 changes that had no switch back to V0.09.
Driven on the real engine (its HTTP routes, with its token) and real executors (livebot.LiveBot, no keys: nothing can be sent).
B1 (S0-01, S0-10, S0-17): the executor's books through a crash after a send, an order the exchange does not show, and a state file that cannot
be read; real executors in live mode against the mock CEX.IO (tests/mock_cex.py on a free port, mock amounts only)."""
import os, sys, json, time, threading, http.client, shutil
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); SENT = []; E.tg = lambda *a, **k: SENT.append(a[0] if a else '')
CLICK = E.CNSN.CLICK
ES_CFG = E.conf.setdefault('engine_safety', {}); _ES_OLD = {}


def sw(k, v, sec=None):
    """a config switch for the next lines (engine_safety unless sec names another section); None = back to what it was"""
    d_ = ES_CFG if sec is None else E.conf.setdefault(sec, {}); key_ = (sec, k)
    if v is None:
        if key_ in _ES_OLD:
            o_ = _ES_OLD.pop(key_)
            if o_ is KeyError: d_.pop(k, None)
            else: d_[k] = o_
        return
    _ES_OLD.setdefault(key_, d_.get(k, KeyError)); d_[k] = v


def mk_bot(name, usd=100., btc=0., budget=30.):
    """a fresh executor, live with mock dollars and a mock price (its own state folder emptied first)"""
    shutil.rmtree(f'{home}/state/live' if name == 'main' else f'{home}/state/live_{name}', ignore_errors=True)
    b_ = E.LV.LiveBot(home, name=name, notify=lambda m: None, log=lambda *a: None)
    b_.st['mode'] = 'live'; b_.last_quote = dict(mid=70000., bid=69990., ask=70010.); b_.last_bal = {'USD': dict(total=usd, hold=0.), 'BTC': dict(total=btc, hold=0.)}
    b_.set_harvest(budget=budget); E.ACCTS[name] = b_; return b_


srv_ = E.Srv(('127.0.0.1', 0), E.H); port_ = srv_.server_address[1]; E.S['port'] = port_; E.TOKEN = 'tok011' + 'z' * 26       # a free port the system picks
threading.Thread(target=srv_.serve_forever, daemon=True).start()


def post(path, obj):
    c = http.client.HTTPConnection('127.0.0.1', port_, timeout=30)
    c.request('POST', path, body=json.dumps(obj).encode(), headers={'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}); r = c.getresponse(); b_ = r.read(); c.close()
    return json.loads(b_) if r.status == 200 else dict(status=r.status)


def pend(k): return k in (E._gov_load().get('pending') or {})
def due(k): G_ = E._gov_load(); G_['pending'][k]['at'] = time.time() - 1; E._gov_save(G_)
def last(k): return next((d_ for d_ in reversed(E._gov_load().get('done') or []) if d_.get('kind') == k), {})


# ---- B0 / V010-R1: a cancel of the AI-authority request that lands during its apply
vs0_ = E.LOOP.st.get('verdicts'); E.LOOP.st['verdicts'] = dict(vs0_ or {}, ai=dict(verdict='מועמד לקידום'))
au = lambda: bool((E.AIB.st.get('authority') or {}).get('on'))
SA0 = E.AIB.set_authority


def ai_req():
    SA0(False); r_ = E.gov_request('ai_authority', 'מוח AI מקבל סמכות על יעד הליבה', dict(on=True), check=lambda: True); due('ai_authority'); return r_


ai_req(); bx_ = {}
def sa_nested(on, confirm=None, loop_verdict=None):
    bx_.update(E.gov_cancel('ai_authority', 'בוטל בזמן ההפעלה')); return SA0(on, confirm, loop_verdict)
E.AIB.set_authority = sa_nested; n0 = len(SENT); E.gov_tick(); E.AIB.set_authority = SA0; s1_ = SENT[n0:]; d1_ = last('ai_authority')
check('R1a. a cancel of the AI-authority request made during its apply is honoured: the authority goes back to off, the cancel\'s "cancelled" is true, '
      'and no "applied" or harvest message is sent (V0.10: the authority was turned on anyway, and Telegram told to move the harvest)',
      bx_.get('cancelled') is True and not au() and d1_.get('result') == 'בוטל' and not any('הופעל' in s_ or 'הקציר' in s_ or 'נכנס לתוקף' in s_ for s_ in s1_), (bx_, au(), d1_, s1_))
ai_req(); ent_ = threading.Event(); cx_ = {}
def sa_slow(on, confirm=None, loop_verdict=None):
    ent_.set(); time.sleep(.8); return SA0(on, confirm, loop_verdict)
def do_cancel():
    ent_.wait(10); cx_.update(E.gov_cancel('ai_authority', 'בוטל בדף בקרה'))
E.AIB.set_authority = sa_slow; th_ = threading.Thread(target=do_cancel, daemon=True); th_.start(); n0 = len(SENT); E.gov_tick(); th_.join(10); E.AIB.set_authority = SA0
s2_ = SENT[n0:]; d2_ = last('ai_authority')
check('R1b. a cancel from another thread during the apply gets a true answer: "cancelled" with the authority off, or "not waiting" with the authority on and recorded as applied (V0.10: "cancelled" while the authority went on)',
      not th_.is_alive() and ((cx_.get('cancelled') is True and not au()) or (cx_.get('cancelled') is False and au() and d2_.get('result') == 'הופעל')) and not any('הקציר' in s_ for s_ in s2_), (cx_, au(), d2_, s2_))
ai_req(); n0 = len(SENT); E.gov_tick(); d3_ = last('ai_authority')
check('R1c. with no cancel a due AI-authority request applies as before: the authority on, recorded once as applied, "נכנס לתוקף" in Telegram',
      au() and d3_.get('result') == 'הופעל' and not pend('ai_authority') and any('נכנס לתוקף' in s_ for s_ in SENT[n0:]), (au(), d3_, SENT[n0:]))
E.LOOP.st['verdicts'] = dict(vs0_ or {}, ai=dict(verdict='נשאר בצל')); sw('gov_pre_check', False); ai_req(); sw('gov_pre_check', None); E.gov_tick(); d4_ = last('ai_authority')
check('R1d. ...and one that set_authority refuses at due fails with its reason, once (not retried), the authority stays off',
      not au() and d4_.get('result') == 'נכשל' and not d4_.get('tries') and not pend('ai_authority'), (au(), d4_))
E.LOOP.st['verdicts'] = dict(vs0_ or {}, ai=dict(verdict='מועמד לקידום'))
sw('gov_ai_atomic', False); ai_req(); E.AIB.set_authority = sa_nested; n0 = len(SENT); E.gov_tick(); E.AIB.set_authority = SA0; sw('gov_ai_atomic', None); s5_ = SENT[n0:]
check('R1e. switch engine_safety.gov_ai_atomic off: V0.10 exactly (the cancel during the apply leaves the authority on, with V0.10\'s message)',
      au() and any('הופעל בזמן שהבקשה בוטלה' in s_ and 'העבר את הקציר' in s_ for s_ in s5_), (au(), s5_))
SA0(False); E.LOOP.st['verdicts'] = vs0_

# ---- B0 / V010-R2: the minute's governance tick took every account's lock (hv_set_reserve locked before its no-change check)
def held_tick(b_, secs=3.):
    """gov_tick while a step holds the account's lock for secs: how long gov_tick took"""
    in_ = threading.Event(); out_ = threading.Event()
    def hold():
        with b_.lock: in_.set(); out_.wait(secs)
    t_ = threading.Thread(target=hold, daemon=True); t_.start(); in_.wait(5)
    t0_ = time.time(); E.gov_tick(); dt_ = time.time() - t0_; out_.set(); t_.join(5); return round(dt_, 2)
hb_ = mk_bot('hb')
dn_ = held_tick(hb_); hb_.cfg['safety']['hv_reserve'] = False; do_ = held_tick(hb_); hb_.cfg['safety']['hv_reserve'] = True
check('R2a. with nothing waiting the minute\'s governance tick does not wait for an account\'s lock held by a step (V0.10 waited every minute, with live.safety.hv_reserve on or off)',
      dn_ < 1.5 and do_ < 1.5, (dn_, do_))
E.gov_request('harvest_real:hb', 'x', dict(acct='hb', mode='real', budget=30., confirm=True), check=lambda: True); rv1_ = hb_.hv_reserve(); dw_ = held_tick(hb_); rv2_ = hb_.hv_reserve()
check('R2b. ...nor with a request waiting whose dollars are already set aside; they stay set aside', rv1_ > 30. and dw_ < 1.5 and rv2_ == rv1_, (rv1_, dw_, rv2_))
hb_.st['harvest'].pop('reserve', None); dc_ = held_tick(hb_, 1.); rv3_ = hb_.hv_reserve()
check('R2c. a reserve that does change still takes the lock and is set (the tick waits for the step, as before)', dc_ >= .9 and rv3_ == rv1_, (dc_, rv3_))
E.gov_cancel('harvest_real:hb', 'test'); rv4_ = hb_.hv_reserve()
hb_.cfg['safety']['hv_reserve_nolock'] = False; df_ = held_tick(hb_, 1.); hb_.cfg['safety'].pop('hv_reserve_nolock', None)
check('R2d. a cancel gives the dollars back at once; switch live.safety.hv_reserve_nolock off: V0.10 (the tick waits for the lock even with nothing to change)',
      rv4_ == 0. and df_ >= .9, (rv4_, df_))
E.ACCTS.pop('hb', None)

# ---- B0 / V010-R3: the harvest request's "trading is stopped" warning with engine_safety.gov_stop_ends off
h3_ = mk_bot('h3'); h3_.st['halts'] = [dict(kind='manual', reason='בדיקה')]
def hreq3():
    r_ = post('/api/live/harvest?acct=h3', dict(acct='h3', mode='real', confirm=CLICK)); E.gov_cancel('harvest_real:h3', 'test'); return r_
sw('gov_stop_ends', False); w1_ = hreq3(); sw('gov_stop_ends', None); w2_ = hreq3()
sw('gov_stop_ends', False); sw('gov_halt_warn_follows', False); w3_ = hreq3(); sw('gov_halt_warn_follows', None); sw('gov_stop_ends', None)
check('R3a. gov_stop_ends off (a due request IS applied under a halt): the harvest request no longer warns that it will not be applied (V0.10 warned, then applied it)',
      w1_.get('pending') and not w1_.get('warning') and 'עצור עכשיו' not in (w1_.get('note') or ''), w1_)
check('R3b. gov_stop_ends on (the default): the warning stays', w2_.get('pending') and 'עצור עכשיו' in (w2_.get('warning') or ''), w2_)
check('R3c. switch engine_safety.gov_halt_warn_follows off: V0.10 (the warning also with gov_stop_ends off)', w3_.get('pending') and 'עצור עכשיו' in (w3_.get('warning') or ''), w3_)
E.ACCTS.pop('h3', None)

# ---- B0 / V010-R4: non-numeric max_loss_pct / depth (and shadow_budget) in the harvest body
h4_ = mk_bot('h4'); H4 = lambda: h4_.st['harvest']
v1_ = post('/api/live/harvest?acct=h4', dict(acct='h4', max_loss_pct='abc')); v2_ = post('/api/live/harvest?acct=h4', dict(acct='h4', depth='x'))
v3_ = post('/api/live/harvest?acct=h4', dict(acct='h4', shadow_budget='x'))
check('R4a. direct: a non-numeric max loss, depth or shadow budget answers code bad_value with a sentence (V0.10: a bare "ValueError")',
      all(v_.get('ok') is False and v_.get('code') == 'bad_value' and 'אינ' in (v_.get('error') or '') for v_ in (v1_, v2_, v3_)), (v1_, v2_, v3_))
ml0_ = H4().get('max_loss_pct')
try: hx_ = h4_.set_harvest(max_loss_pct=33, depth='x')
except Exception as e_: hx_ = dict(raised=repr(e_))
check('R4b. ...and nothing of that request is half applied (V0.10 set the max loss, then raised on the depth)', hx_.get('code') == 'bad_value' and H4().get('max_loss_pct') == ml0_, (hx_, H4().get('max_loss_pct'), ml0_))
q1_ = post('/api/live/harvest?acct=h4', dict(acct='h4', mode='real', confirm=CLICK, max_loss_pct='abc')); p1_ = pend('harvest_real:h4'); E.gov_cancel('harvest_real:h4', 'test')
q2_ = post('/api/live/harvest?acct=h4', dict(acct='h4', mode='real', confirm=CLICK, depth='x')); p2_ = pend('harvest_real:h4'); E.gov_cancel('harvest_real:h4', 'test')
check('R4c. the 24-hour path: a request with such a value is refused when asked, with the reason, and nothing waits or is set aside (V0.10 queued it)',
      q1_.get('ok') is False and 'אינ' in (q1_.get('error') or '') and not p1_ and q2_.get('ok') is False and 'אינ' in (q2_.get('error') or '') and not p2_ and h4_.hv_reserve() == 0., (q1_, q2_, p1_, p2_))
sw('gov_pre_check', False); q3_ = post('/api/live/harvest?acct=h4', dict(acct='h4', mode='real', confirm=CLICK, max_loss_pct='abc')); sw('gov_pre_check', None)
due('harvest_real:h4'); E.gov_tick(); d4_ = last('harvest_real:h4'); p3_ = pend('harvest_real:h4'); rv_ = h4_.hv_reserve(); E.gov_cancel('harvest_real:h4', 'test')
check('R4d. one queued anyway (gov_pre_check off) fails at its due minute with the reason, code bad_value, not retried; the dollars set aside go back (V0.10: retried 30 minutes with them set aside)',
      q3_.get('pending') and d4_.get('result') == 'נכשל' and d4_.get('code') == 'bad_value' and not d4_.get('tries') and not p3_ and rv_ == 0. and H4().get('mode') != 'real', (q3_, d4_, p3_, rv_))
ok_ = post('/api/live/harvest?acct=h4', dict(acct='h4', max_loss_pct='33', depth=2))
check('R4e. numbers (also as text) are taken as before', ok_.get('ok') and H4().get('max_loss_pct') == 33. and H4().get('depth') == 2, (ok_, H4().get('max_loss_pct'), H4().get('depth')))
h4_.cfg['safety']['hv_bad_value'] = False; v4_ = post('/api/live/harvest?acct=h4', dict(acct='h4', max_loss_pct='abc')); h4_.cfg['safety'].pop('hv_bad_value', None)
check('R4f. switch live.safety.hv_bad_value off: V0.10 exactly (a bare "ValueError")', v4_ == {'ok': False, 'error': 'ValueError'}, v4_)
E.ACCTS.pop('h4', None)

# ---- B0 / V010-R5: V0.10 changes with no switch back to V0.09 (the /live page's own budget check; the continue route; the minute's lock: R2)
g1_ = E.gov_of('harvest_real:main'); sw('gov_pre_check', False); g2_ = E.gov_of('harvest_real:main'); sw('gov_page_pre_check', False); g3_ = E.gov_of('harvest_real:main')
sw('gov_page_pre_check', None); sw('gov_pre_check', None)
lv_ = open(os.path.join(APP, 'live.html'), encoding='utf-8').read()
check('R5a. the /live page\'s own "set a budget first" check follows engine_safety.gov_pre_check (V0.10 refused on the page even with it off)',
      g1_.get('pre_check') is True and g2_.get('pre_check') is False and 'G.pre_check!==false&&!(+H.budget>0)' in lv_, (g1_.get('pre_check'), g2_.get('pre_check')))
check('R5b. switch engine_safety.gov_page_pre_check off: V0.10 (the page always checks)', g3_.get('pre_check') is True, g3_.get('pre_check'))
cc0_ = E.UPG.continue_candidates
E.UPG.continue_candidates = lambda h: [dict(idx=7, folder=os.path.join(home, 'no_such_a'), name='a'), dict(idx=8, folder=os.path.join(home, 'no_such_b'), name='b')]
c1_ = post('/api/tools/continue', {}); sw('need_idx', False, 'continuity'); c2_ = post('/api/tools/continue', {}); sw('need_idx', None, 'continuity'); E.UPG.continue_candidates = cc0_
check('R5c. continuity.need_idx on (the default, V0.10): several folders and none named are refused, the page names one', c1_.get('ok') is False and 'כמה תיקיות' in (c1_.get('error') or ''), c1_)
check('R5d. continuity.need_idx off: V0.09 (the first folder is taken; this run has the staged continue off, so it stops right after the choice, nothing is moved)',
      c2_.get('ok') is False and 'כמה תיקיות' not in (c2_.get('error') or '') and 'BOT_NO_CONTINUE' in (c2_.get('error') or ''), c2_)

# ---- B0: the switches are in config.example.json, on, explained, and listed on the safety page
cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}
ESW = ('gov_ai_atomic', 'gov_halt_warn_follows', 'gov_page_pre_check'); LSW = ('hv_reserve_nolock', 'hv_bad_value')
check('B0. the new switches: engine_safety (also on the safety page), live.safety (V006_SAFE), continuity.need_idx; all on in config.example.json and explained in _doc_V0.11',
      all(cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv_ for k_ in ESW)
      and all(cx_['live']['safety'].get(k_) is True and E.LV.V006_SAFE.get(k_, (None,))[0] is True and ('live.safety.' + k_) in dv_ for k_ in LSW)
      and cx_['continuity'].get('need_idx') is True and 'continuity.need_idx' in dv_ and 'need_idx' in (cx_['continuity'].get('_doc') or ''), dv_)


# ======================================================================================================================================
# B1 (S0-01, S0-10, S0-17): the executor's books through a crash after a send, an order the exchange does not show, and a state file that
# cannot be read. Real executors (livebot.LiveBot) in live mode against the mock CEX.IO (tests/mock_cex.py, a free port), with a test clock;
# every amount is a mock value. Each check fails on V0.10 and passes on the fix; each switch off gives V0.10 back (checked too).
import tempfile, traceback, zipfile, io
import mock_cex as MK
LB = E.LV; CXm = LB.CX; HVm = LB.HV
mks_ = MK.serve(0); MKP_ = mks_.server_address[1]
PUB_, PRV_ = f'http://127.0.0.1:{MKP_}/api/spot/rest-public', f'http://127.0.0.1:{MKP_}/api/spot/rest'
CLK = [time.time()]; NOTES = []; B1H = []
def clock(): return CLK[0]
def mreset(usd=80., btc=0., px=48500.):
    with MK.LK: MK.ST.update(orders={}, sent=[], fills=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, px_fix=px, real_base_min=None, fail=0, orders_fail=0)
PLAN1 = dict(t='x', px=48500., harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.), short=dict(window=False))
def api1(k, s):
    a_ = CXm.CexSpot(k, s, public=PUB_, private=PRV_)
    for bk_ in (a_.prv_bucket, a_.pub_bucket): bk_.cap = bk_.tokens = 1e6          # the test clock runs hours in seconds: the per-minute call budget would only add waits
    return a_
def bot1(home=None, safety=None, sleeves=False, **cfg):
    if home is None: home = tempfile.mkdtemp(prefix='b1_'); B1H.append(home)
    c = dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01, sleeves=dict(core=sleeves, bid=False, swing=False, lab=False)); c.update(cfg)
    if safety: c['safety'] = dict(safety)
    b_ = LB.LiveBot(home, cfg=c, notify=NOTES.append, log=lambda *a: None, clock=clock, api_factory=api1)
    if not b_.keys().get('key'): b_.save_keys(MK.KEY, MK.SECRET, 'sub1')
    b_.set_plan(dict(PLAN1)); return b_
def live1(b_):
    r_ = b_.set_mode('live', LB.CONFIRM); t_ = getattr(b_, '_test_thread', None); (t_.join(30) if t_ else None); return r_
def steps1(b_, n=1, dt=1., plan=None):
    for _ in range(n):
        CLK[0] += dt; b_._bal_t = 0; b_.plan_at = clock()
        if plan is not None: b_.plan = plan
        b_.step()
def mbtc():
    with MK.LK: return MK.ST['bal']['BTC']
def mopen(pre, side=None):
    with MK.LK: return [o['clientOrderId'] for o in MK.ST['orders'].values() if str(o['clientOrderId']).startswith(pre) and o['status'] in ('NEW', 'PARTIALLY_FILLED') and (side is None or o['side'] == side)]
def jrows(b_, cid):
    try:
        import csv as _csv
        with open(f'{b_.dir}/journal.csv', encoding='utf-8', newline='') as f_: return [r_ for r_ in _csv.DictReader(f_) if r_.get('cid') == cid and r_.get('kind') == 'fill']
    except FileNotFoundError: return []
def hv_real(b_, cash, lots=None):
    R_ = dict(HVm.Ladder(cash=cash, fee=.0025).dump(), budget_in=cash, started=clock(), peak=cash)
    if lots: R_['lots'] = lots; R_['seq'] = max(l['id'] for l in lots)
    b_.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=cash, confirmed=True, real=R_, shadow=None)
def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-900:])
    finally: CLK[0] = max(CLK[0], time.time())
def rec_ok(b_): return bool((b_.st.get('reconcile') or {}).get('ok'))


# ---- B1 / S0-01 (E14): a fill between the send and the end of the step's save is lost after a restart
def s01a():
    mreset(); b_ = bot1(); live1(b_); steps1(b_)
    rec_ = b_._place('core', 'buy', 0.0003, b_.last_quote['ask'] * 1.003, tif='IOC'); cid_ = rec_['cid']         # fills on the mock; the process stops before its save
    disk_ = cid_ in json.load(open(f'{b_.dir}/state.json', encoding='utf-8')).get('orders', {})
    b2_ = bot1(home=b_.home); steps1(b2_, 3)
    check('S0-01a. an IOC buy filled before the step\'s save: written to the books before it was sent, booked after the restart (core 0.0003, reconcile ok), '
          'and its fill is in journal.csv once (V0.10: the order unknown, core 0, reconcile not ok)',
          disk_ and abs(b2_.st['core']['btc'] - 0.0003) < 1e-9 and cid_ in b2_.st['orders'] and rec_ok(b2_) and len(jrows(b2_, cid_)) == 1,
          (disk_, b2_.st['core']['btc'], cid_ in b2_.st['orders'], b2_.st.get('reconcile'), len(jrows(b2_, cid_))))
    mreset(); b_ = bot1(safety=dict(wal_place=False, orphan_recover=False)); live1(b_); steps1(b_)
    rec_ = b_._place('core', 'buy', 0.0003, b_.last_quote['ask'] * 1.003, tif='IOC'); cid_ = rec_['cid']
    b2_ = bot1(home=b_.home, safety=dict(wal_place=False, orphan_recover=False)); steps1(b2_, 4)
    check('S0-01f. switches live.safety.wal_place and orphan_recover off: V0.10 exactly (the order unknown after the restart, core 0, the exchange holds 0.0003)',
          b2_.st['core']['btc'] < 1e-12 and cid_ not in b2_.st['orders'] and mbtc() > 2e-4 and not rec_ok(b2_), (b2_.st['core']['btc'], b2_.st.get('reconcile')))
    mreset(btc=0.0003); b_ = bot1(); live1(b_); steps1(b_)
    def boom(*a, **k): raise OSError('disk full (test)')
    p0_ = b_._persist; b_._persist = boom
    try:
        rb_ = b_._place('core', 'buy', 0.0003, b_.last_quote['ask'] * 1.003, tif='IOC')
        rs_ = b_._place('core', 'sell', 0.00025, b_.last_quote['bid'] * .997, tif='IOC')
    finally: b_._persist = p0_
    check('S0-01g. books that cannot be written before a send: a new buy is not sent (skip with code wal_fail); a sale still goes out',
          rb_ is None and not mopen('blco', 'BUY') and not [f_ for f_ in MK.ST.get('fills', []) if f_[1] == 'BUY'] and rs_ is not None and rs_.get('wal_fail')
          and any('לא ניתן היה לשמור את הספרים' in e_['text'] for e_ in b_.st['events'][-5:]), (rb_, rs_ and rs_.get('status'), b_.st['events'][-3:]))
sect('S0-01a', s01a)


# ---- B1 / S0-01: the start-up relink (a resting chase order and a harvest buy sent before a crash; manual orders and the swing's stop untouched)
def s01b():
    mreset(); b_ = bot1(); live1(b_); steps1(b_)
    k_ = b_._new_chase('core', 'buy', 0.0003); b_._chases(b_.last_quote)          # rests on the mock; the process stops before its save
    o0_ = mopen('blco'); b2_ = bot1(home=b_.home); steps1(b2_, 3)
    op_ = mopen('blco'); ch_ = b2_.st['chases'].get(k_) or {}
    check('S0-01b. a resting chase order sent before a crash: after the restart that same order still rests, alone, and the chase points to it (V0.10: the chase was lost and its order held as unknown)',
          len(o0_) == 1 and op_ == o0_ and ch_.get('cid') == op_[0], (o0_, op_, ch_))
    mreset(); b_ = bot1(); live1(b_); steps1(b_); hv_real(b_, 40.); b_.save()
    b_._harvest(b_.last_quote)                                                      # the harvest's buy goes out; the process stops before its save
    h0_ = mopen('blha', 'BUY'); b2_ = bot1(home=b_.home); steps1(b2_, 2)
    hb_ = mopen('blha', 'BUY'); h2_ = (b2_.st['harvest'].get('buy') or {}).get('cid')
    check('S0-01c. a harvest buy sent before a crash: after the restart that same buy still rests, alone, linked back to the ladder (V0.10: two, the first held 15 minutes as unknown)',
          len(h0_) == 1 and hb_ == h0_ and h2_ == hb_[0], (h0_, hb_, h2_))
    mreset(usd=80., btc=0.0003); MK.ST['strict_types'] = False; b_ = bot1(); live1(b_); steps1(b_)
    mo_ = b_.manual_order('buy', 'limit', usd=15., price=b_.last_quote['mid'] * .9)
    b_.st['core']['btc'] = 0.; b_.st['swing'].update(state='holding', lot=0.0003, entry=48500., tp=51000., sl=46000., until=clock() + 86400, tp_cid=None)
    sl_ = b_._place('swing', 'sell', 0.0003, 45540., otype='Stop Limit', tif='GTC', extra={'stopPrice': 46000.}); b_.st['swing']['sl_cid'] = sl_['cid']; b_.save()
    b2_ = bot1(home=b_.home); steps1(b2_, 2)
    check('S0-01h. after a restart the relink leaves a manual order of the page and the swing\'s exchange stop alone (both still rest, the stop still linked)',
          mo_.get('ok') and mo_['cid'] in mopen('blma') and sl_['cid'] in mopen('blsw') and b2_.st['swing'].get('sl_cid') == sl_['cid'], (mo_, mopen('blma'), mopen('blsw'), b2_.st['swing'].get('sl_cid')))
    wnd_ = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(clock())); plb_ = dict(PLAN1, twin=dict(value=1000., capital=1000., bid=dict(state=1, placed=wnd_, level=46000., notional=300., hold_days=2)))
    mreset(); b_ = bot1(); b_.cfg['sleeves']['bid'] = True; live1(b_); steps1(b_); b_.plan = plb_; b_._bid(b_.last_quote)          # the range buy rests; the process stops before its save
    bb0_ = mopen('blbi', 'BUY'); b2_ = bot1(home=b_.home); b2_.cfg['sleeves']['bid'] = True; steps1(b2_, 2, plan=plb_)
    bb_ = mopen('blbi', 'BUY')
    check('S0-01n. a range buy sent before a crash: after the restart that same buy still rests, alone, and the range buy is resting on it in the same window (V0.10: placed a second time)',
          len(bb0_) == 1 and bb_ == bb0_ and b2_.st['bid'].get('cid') == bb0_[0] and b2_.st['bid'].get('state') == 'resting' and b2_.st['bid'].get('last_window') == wnd_, (bb0_, bb_, b2_.st['bid']))
    mreset(); b_ = bot1(safety=dict(wal_place=False)); live1(b_); steps1(b_); k_ = b_._new_chase('core', 'buy', 0.0003); b_._chases(b_.last_quote)
    b2_ = bot1(home=b_.home, safety=dict(wal_place=False)); steps1(b2_, 2)
    check('S0-01i. switch live.safety.wal_place off: V0.10 (the chase and its order are not in the books after the restart)', k_ not in b2_.st['chases'] and not any(c_.startswith('blco') for c_ in b2_.st['orders']), list(b2_.st['orders']))
sect('S0-01b', s01b)


# ---- B1 / S0-01: the backstop for own fills the books never saw (orphan_recover)
def s01d():
    def orphan(extra_btc=0., sw=None):
        mreset(); b_ = bot1(safety=dict(wal_place=False)); live1(b_); steps1(b_)
        cid_ = b_._place('core', 'buy', 0.0003, b_.last_quote['ask'] * 1.003, tif='IOC')['cid']          # not written before the send (switch off), filled
        if extra_btc:
            with MK.LK: MK.ST['bal']['BTC'] += extra_btc
        CLK[0] += 5; b2_ = bot1(home=b_.home, safety=sw); steps1(b2_, 1); steps1(b2_, 2, dt=130.)
        return b2_, cid_
    b2_, cid_ = orphan()
    check('S0-01d. a filled order of the bot the books never saw, sent just before the stop: booked to the core when a fresh balance shows exactly it, with a message naming it (V0.10: never booked)',
          abs(b2_.st['core']['btc'] - 0.0003) < 1e-9 and (b2_.st['orders'].get(cid_) or {}).get('recovered') and any(cid_ in e_['text'] for e_ in b2_.st['events'] if e_['kind'] == 'fix') and rec_ok(b2_),
          (b2_.st['core']['btc'], b2_.st['orders'].get(cid_), b2_.st['events'][-4:]))
    b2_, cid_ = orphan(extra_btc=0.0001)
    check('S0-01e. ...but when the balance shows something else too (0.0001 BTC more), nothing is booked and a warning names it',
          b2_.st['core']['btc'] < 1e-12 and cid_ not in b2_.st['orders'] and cid_ in b2_.st['ext_seen'] and any(cid_ in e_['text'] for e_ in b2_.st['events'] if e_['kind'] == 'warn'), (b2_.st['core']['btc'], b2_.st['events'][-3:]))
    b2_, cid_ = orphan(sw=dict(orphan_recover=False))
    check('S0-01j. switch live.safety.orphan_recover off: V0.10 (nothing booked)', b2_.st['core']['btc'] < 1e-12 and cid_ not in b2_.st['orders'], b2_.st['core']['btc'])
sect('S0-01d', s01d)


# ---- B1 / S0-01 (E28): the execution check's test orders through the books
def s01e():
    orig_ = CXm.CexSpot.new_order
    def no_sell(self, account, cid, side, *a, **k):
        if str(cid).startswith('blver') and side == 'SELL': raise CXm.CexError('Insufficient funds', http=400)
        return orig_(self, account, cid, side, *a, **k)
    def run(sw=None):
        mreset(); b_ = bot1(safety=sw); live1(b_); steps1(b_)
        CXm.CexSpot.new_order = no_sell
        try: r_ = b_.verify_execution()
        finally: CXm.CexSpot.new_order = orig_
        steps1(b_, 3); return b_, r_
    b_, r_ = run()
    vk_ = [c_ for c_ in b_.st['orders'] if c_.startswith('blver')]
    check('S0-01k. the execution check\'s sell-back is refused: its BTC is the core\'s (core = the exchange\'s BTC, reconcile ok, the test orders in the books) (V0.10: orphan BTC, reconcile not ok)',
          mbtc() > 1e-4 and abs(b_.st['core']['btc'] - mbtc()) < 1e-9 and rec_ok(b_) and vk_, (mbtc(), b_.st['core']['btc'], b_.st.get('reconcile'), vk_, [s_.get('status') for s_ in r_.get('steps', [])]))
    b_, r_ = run(dict(verify_books=False))
    check('S0-01l. switch live.safety.verify_books off: V0.10 (the BTC is in no book)', mbtc() > 1e-4 and b_.st['core']['btc'] < 1e-12 and not [c_ for c_ in b_.st['orders'] if c_.startswith('blver')], (mbtc(), b_.st['core']['btc']))
    mreset(); b_ = bot1(); live1(b_); steps1(b_); b_.st['halts'].append(dict(kind='manual', reason='test', t=clock())); n0_ = len(MK.ST['sent'])
    r_ = b_.verify_execution()
    check('S0-01m. with the account stopped the execution check sends no order', r_.get('ok') is False and len(MK.ST['sent']) == n0_, (r_, len(MK.ST['sent']) - n0_))
sect('S0-01e', s01e)


# ---- B1 / S0-10 (E19): an order not found for 120 s is lost; its sleeve must not buy again while it may still fill
def lost_patch(hide_s, fill_all=True):
    H_ = dict(cid=None, until=0.); on_ = CXm.CexSpot.new_order; oo_ = CXm.CexSpot.orders
    def new_to(self, account, cid, *a, **k):
        d_ = on_(self, account, cid, *a, **k)
        if str(cid).startswith('blco'):
            with MK.LK:
                o_ = MK.ST['orders'].get(cid)
                if fill_all and o_ and o_['status'] == 'NEW': MK.fill(o_, float(o_['amountCcy1']) - float(o_.get('executedAmountCcy1') or 0), float(o_['price']))
                d_ = {kk: vv for kk, vv in (o_ or d_).items() if kk != '_exp'}
            if H_['cid'] is None: H_['cid'] = cid; H_['until'] = clock() + hide_s; raise CXm.CexError('timeout', retry=True)
        return d_
    def orders_h(self, *a, **k):
        r_ = oo_(self, *a, **k)
        if H_['cid'] and clock() < H_['until']: r_ = [x for x in (r_ or []) if x.get('clientOrderId') != H_['cid']]
        return r_
    CXm.CexSpot.new_order = new_to; CXm.CexSpot.orders = orders_h
    def undo(): CXm.CexSpot.new_order = on_; CXm.CexSpot.orders = oo_
    return H_, undo
def blco_fills():
    with MK.LK: return [f_ for f_ in MK.ST.get('fills', []) if str(f_[0]).startswith('blco')]
def s10():
    def run(sw=None):
        mreset(); b_ = bot1(safety=sw); live1(b_); steps1(b_)
        H_, undo = lost_patch(180)
        try:
            b_._new_chase('core', 'buy', 0.0003, urgent=True); steps1(b_, 1)
            for _ in range(8): steps1(b_, 1, dt=30.)
        finally: undo()
        return b_, H_
    b_, H_ = run(); o_ = b_.st['orders'].get(H_['cid']) or {}
    check('S0-10a. a buy hidden by the exchange for 3 minutes after a timeout, then shown filled: one buy, core 0.0003, the chase done, the order filled and no longer lost '
          '(V0.10: lost at 120 s, sent again, two buys, core 0.0006)',
          len({f_[0] for f_ in blco_fills()}) == 1 and abs(b_.st['core']['btc'] - 0.0003) < 1e-9 and not b_.st['chases'] and o_.get('status') == 'filled' and not o_.get('lost'),
          (blco_fills(), b_.st['core']['btc'], b_.st['chases'], o_.get('status'), o_.get('lost')))
    b_, H_ = run(dict(lost_hold=False))
    check('S0-10b. switch live.safety.lost_hold off: V0.10 (two buys, core 0.0006)', len({f_[0] for f_ in blco_fills()}) == 2 and abs(b_.st['core']['btc'] - 0.0006) < 1e-9, (blco_fills(), b_.st['core']['btc']))
    # the core sleeve on: a new daily target during the hold must not send the whole move again (the hold is by sleeve, not by chase)
    mreset(); b_ = bot1(sleeves=True); live1(b_); steps1(b_); b_.st['halt_mode'] = 'warn'          # (the hidden fill is a balance mismatch: a warning here, not a stop)
    tgt_ = 0.0003 * 48500. / b_.eq_used(b_.last_quote); pl1_ = dict(PLAN1, twin=dict(core_target=tgt_, decision_day='2099-01-01'))
    H_, undo = lost_patch(400); mid_ = None
    try:
        steps1(b_, 1, plan=pl1_)
        for i_ in range(18):
            steps1(b_, 1, dt=30., plan=dict(pl1_, twin=dict(core_target=tgt_, decision_day='2099-01-02')) if i_ >= 6 else pl1_)
            if i_ == 9: mid_ = (dict(b_.st['chases']), bool(b_.st['core'].get('pending')), clock() < H_['until'])
    finally: undo()
    nb_ = len({f_[0] for f_ in blco_fills() if f_[1] == 'BUY'})
    check('S0-10c. the core on, a new daily target while its buy is lost: no new core chase while it is unresolved (the move waits, pending), no second buy, and when the first '
          'shows up filled the core holds 0.0003 (V0.10: the new chase sent the whole move again)',
          mid_ is not None and not mid_[0] and mid_[1] and mid_[2] and nb_ == 1 and abs(b_.st['core']['btc'] - 0.0003) < 1e-9, (mid_, blco_fills(), b_.st['core']['btc'], b_.st['core']))
    # the late watch: an order still not shown after 24 hours is kept and looked up hourly; a fill shown on day 4 is booked
    mreset(); b_ = bot1(); live1(b_); steps1(b_)
    H_, undo = lost_patch(4 * 86400)
    try:
        b_._new_chase('core', 'buy', 0.0003, urgent=True); steps1(b_, 1); steps1(b_, 6, dt=30.)
        b_.st['chases'] = {}                                         # (the chase is not what this check is about)
        steps1(b_, 1, dt=86400.); lw_ = (b_.st['orders'].get(H_['cid']) or {}).get('late_watch')
        steps1(b_, 1, dt=2.5 * 86400); kept_ = H_['cid'] in b_.st['orders']
        CLK[0] = H_['until'] + 1; steps1(b_, 1, dt=3600.)
    finally: undo()
    o_ = b_.st['orders'].get(H_['cid']) or {}
    fnd_ = any(H_['cid'] in e_['text'] and 'נמצאה' in e_['text'] for e_ in b_.st['events'][-8:])
    # the harvest: no new buy while one of its buys is lost; a lost SALE never holds anything (an exit is never blocked)
    def hv_lost(sw=None):
        mreset(); b_ = bot1(safety=sw); live1(b_); steps1(b_); hv_real(b_, 40.)
        b_.st['orders']['blha100000000000011'] = dict(cid='blha100000000000011', sleeve='harvest', side='buy', qty=0.0003, price=47000., filled=0., status='lost', final=True, lost=True, lost_t=clock() - 200, placed=clock() - 400)
        b_._harvest(b_.last_quote); return b_
    hb_ = hv_lost()
    check('S0-10e. the harvest: no new buy while its previous buy is lost and unresolved (no_buy lost_wait; V0.10 bought again at once)', not mopen('blha', 'BUY') and hb_.st['harvest'].get('no_buy_code') == 'lost_wait', (mopen('blha'), hb_.st['harvest'].get('no_buy')))
    hb_ = hv_lost(dict(lost_hold=False))
    check('S0-10f. switch live.safety.lost_hold off: V0.10 (the harvest buys again at once)', len(mopen('blha', 'BUY')) == 1, mopen('blha'))
    check('S0-10g. a lost sale never holds its sleeve (an exit is never blocked), and a lost buy holds for lost_hold_h hours only',
          not hb_._lost_wait(dict(side='sell', lost=True, lost_t=clock())) and bot1()._lost_wait(dict(side='buy', lost=True, lost_t=clock() - 3600))
          and not bot1()._lost_wait(dict(side='buy', lost=True, lost_t=clock() - 2.1 * 3600)))
    check('S0-10d. not shown for 24 hours: still looked up (late_watch), kept in the books past 3 days, and its fill shown on day 4 is booked; the core is asked to trade back to its target '
          '(V0.10: the search stopped at 24 hours, the order was deleted on day 3 and the BTC never booked)',
          lw_ and kept_ and fnd_ and abs(b_.st['core']['btc'] - 0.0003) < 1e-9 and b_.st['core'].get('pending') and len(jrows(b_, H_['cid'])) == 1, (lw_, kept_, fnd_, o_.get('status'), b_.st['core'], len(jrows(b_, H_['cid']))))
sect('S0-10', s10)


# ---- B1 / S0-17 (F28 + F29): the state file
def s17():
    import stat as _stat
    mreset(); b_ = bot1(); live1(b_); steps1(b_); n_ = [0]; f0_ = LB.os.fsync
    def cnt(fd):
        if _stat.S_ISREG(os.fstat(fd).st_mode): n_[0] += 1          # the file itself (the folder entry is synced too, not counted)
        return f0_(fd)
    LB.os.fsync = cnt
    try: b_.save()
    finally: LB.os.fsync = f0_
    check('S0-17a. a save flushes the state file to the disk (fsync) before the rename (V0.10: none)', n_[0] >= 1, n_[0])
    CLK[0] += 301; b_.save(); CLK[0] += 301; b_.save(); d_ = b_.dir
    g_ = [json.load(open(f'{d_}/state.json.{i}', encoding='utf-8')).get('mode') for i in (1, 2) if os.path.exists(f'{d_}/state.json.{i}')]
    check('S0-17b. older copies state.json.1 and .2, one every 300 s, both readable (V0.10: none)', g_ == ['live', 'live'] and os.path.exists(f'{d_}/state.json'), g_)
    hv_real(b_, 30., lots=[dict(id=1, t=clock(), q=0.0003, ent=48000., lv=48000., tp=50000., amt=14.6, vol=.02)]); b_.save(); CLK[0] += 301; b_.save()
    open(f'{d_}/state.json', 'w').close()                                 # what a power cut after an unflushed rename can leave
    n0_ = len(NOTES); b2_ = bot1(home=b_.home)
    check('S0-17c. an empty state.json: the books come from state.json.1 (mode live, the harvest lot there) and a message says so (V0.10: an empty account, mode off, no lots, no word)',
          b2_.st['mode'] == 'live' and (b2_.st['harvest'].get('real') or {}).get('lots') and any('הספרים נקראו מהעותק' in m_ for m_ in NOTES[n0_:]), (b2_.st['mode'], NOTES[n0_:]))
    b2_.save(); bad_ = [f_ for f_ in os.listdir(d_) if f_.startswith('state.json.bad-')]
    check('S0-17c2. the unreadable file is kept aside (state.json.bad-<time>) before the first write, and a readable state.json is written', bad_ and json.load(open(f'{d_}/state.json', encoding='utf-8')).get('mode') == 'live', (bad_, os.listdir(d_)))
    for n_x in ('state.json', 'state.json.1', 'state.json.2'): open(f'{d_}/{n_x}', 'w').write('{')
    n0_ = len(NOTES); b3_ = bot1(home=b_.home)
    check('S0-17d. no copy readable: the account starts off with a manual stop that says state_unreadable, and a message (V0.10: an empty account, silently)',
          b3_.st['mode'] == 'off' and b3_.st['halts'] and b3_.st['halts'][0]['kind'] == 'manual' and 'state_unreadable' in b3_.st['halts'][0]['reason'] and any('state_unreadable' in m_ for m_ in NOTES[n0_:]), (b3_.st['halts'], NOTES[n0_:]))
    for n_x in ('state.json', 'state.json.1', 'state.json.2'): open(f'{d_}/{n_x}', 'w').write('{')
    b4_ = bot1(home=b_.home, safety=dict(state_gens=False, state_unreadable_halt=False))
    check('S0-17e. switches live.safety.state_gens and state_unreadable_halt off: V0.10 (an empty account, no stop)', b4_.st['mode'] == 'off' and not b4_.st['halts'], b4_.st['halts'])
    os.remove(f'{d_}/state.json'); json.dump(dict(mode='live', orders={}, core=dict(btc=0.0003, target=None, day=None, pending=False)), open(f'{d_}/state.json.1', 'w')); b5_ = bot1(home=b_.home)
    check('S0-17f. state.json missing and an older copy in live mode: the books are read from it (core 0.0003) with real money off (a deleted file is not resumed live)',
          b5_.st['mode'] == 'off' and b5_.st.get('resume_live') and abs(b5_.st['core']['btc'] - 0.0003) < 1e-9, (b5_.st['mode'], b5_.st['core']))
    mreset(); b_ = bot1(safety=dict(state_fsync=False, state_gens=False)); live1(b_); steps1(b_); n_ = [0]
    LB.os.fsync = cnt
    try: CLK[0] += 301; b_.save(); CLK[0] += 301; b_.save()
    finally: LB.os.fsync = f0_
    check('S0-17g. switches live.safety.state_fsync and state_gens off: V0.10 (no fsync, no copies)', n_[0] == 0 and not os.path.exists(f'{b_.dir}/state.json.1'), (n_[0], os.listdir(b_.dir)))
    # F29: turning real money off after a move, and a restore: atomic, and the older copies off too
    UPG = E.UPG; TL = E.TL
    def torn(mod):
        class J_:
            load = staticmethod(json.load); loads = staticmethod(json.loads); dumps = staticmethod(json.dumps)
            @staticmethod
            def dump(o, f, **k): f.write('{"mo'); raise OSError('disk full (test)')
        old_ = mod.json; mod.json = J_; return lambda: setattr(mod, 'json', old_)
    hm_ = tempfile.mkdtemp(prefix='b1u_'); B1H.append(hm_); sd_ = os.path.join(hm_, 'state', 'live'); os.makedirs(sd_)
    for n_x in ('state.json', 'state.json.1'): json.dump(dict(mode='live', orders={}), open(os.path.join(sd_, n_x), 'w'))
    json.dump(dict(mode='live', orders={}, core=dict(btc=0.0003, target=None, day=None, pending=False)), open(os.path.join(sd_, 'state.json.2'), 'w'))
    raw_ = open(os.path.join(sd_, 'state.json'), 'rb').read(); un_ = torn(UPG)
    try: UPG.turn_live_off(os.path.join(hm_, 'state'))
    finally: un_()
    mf_ = os.path.join(sd_, 'state.json.move_failed'); bm_ = LB.LiveBot(hm_, notify=lambda m: None, log=lambda *a: None)
    check('S0-17h. a write that fails half way while real money is turned off after a move breaks no file: the live state is set aside whole (state.json.move_failed) '
          'and the executor starts with real money off from the older copy (V0.10: a broken state.json, read as an empty account)',
          not os.path.exists(os.path.join(sd_, 'state.json')) and open(mf_, 'rb').read() == raw_ and bm_.st['mode'] == 'off' and bm_.st.get('resume_live'),
          (os.listdir(sd_), bm_.st['mode']))
    os.replace(mf_, os.path.join(sd_, 'state.json')); os.remove(os.path.join(sd_, 'state.json.2')); json.dump(dict(mode='live', orders={}), open(os.path.join(sd_, 'state.json.1'), 'w'))
    UPG.turn_live_off(os.path.join(hm_, 'state'))
    m_ = [json.load(open(os.path.join(sd_, n_x))).get('mode') for n_x in ('state.json', 'state.json.1')]
    check('S0-17i. turning real money off after a move turns it off in the older copy too (V0.10: state.json.1 stayed live, and a fallback to it would trade)', m_ == ['off', 'off'], m_)
    hr_ = tempfile.mkdtemp(prefix='b1r_'); B1H.append(hr_); sr_ = os.path.join(hr_, 'state', 'live'); os.makedirs(sr_)
    for n_x in ('state.json', 'state.json.1'): json.dump(dict(mode='live', orders={}), open(os.path.join(sr_, n_x), 'w'))
    json.dump(dict(port=1), open(os.path.join(hr_, 'config.json'), 'w'))
    zb_, _ = TL.make_backup(hr_, '0.11'); TL.stage_restore(hr_, zb_); rr_ = TL.apply_pending_restore(hr_, '0.11', log=lambda *a: None)
    m_ = [json.load(open(os.path.join(sr_, n_x))).get('mode') for n_x in ('state.json', 'state.json.1')]
    check('S0-17j. a restore turns real money off in the restored older copy too (V0.10: state.json.1 from the backup stayed live)', rr_.get('ok') and m_ == ['off', 'off'], (rr_, m_))
    json.dump(dict(mode='live', orders={}), open(os.path.join(sr_, 'state.json'), 'w')); os.utime(os.path.join(sr_, 'state.json'), (time.time() - 3600, time.time() - 3600))
    b6_ = LB.LiveBot(hr_, notify=lambda m: None, log=lambda *a: None)
    check('S0-17k. a live state file older than the last restore (its mode-off write failed) starts with real money off', b6_.st['mode'] == 'off', b6_.st['mode'])
    for n_x in ('state.json', 'state.json.1'): json.dump(dict(mode='live', orders={}), open(os.path.join(sr_, n_x), 'w'))
    zb_, _ = TL.make_backup(hr_, '0.11'); TL.stage_restore(hr_, zb_)
    class J2_:
        load = staticmethod(json.load); loads = staticmethod(json.loads); dump = staticmethod(json.dump)
        @staticmethod
        def dumps(o, **k):
            if isinstance(o, dict) and 'mode' in o: raise OSError('disk full (test)')
            return json.dumps(o, **k)
    oj_ = TL.json; TL.json = J2_
    try: rr_ = TL.apply_pending_restore(hr_, '0.11', log=lambda *a: None)
    finally: TL.json = oj_
    b7_ = LB.LiveBot(hr_, notify=lambda m: None, log=lambda *a: None)
    check('S0-17l. a restore whose mode-off write fails sets the restored live file aside (state.json.restore_failed) and the executor starts with real money off (V0.10: a half-written file)',
          rr_.get('ok') and os.path.exists(os.path.join(sr_, 'state.json.restore_failed')) and b7_.st['mode'] == 'off', (rr_, os.listdir(sr_), b7_.st['mode']))
sect('S0-17', s17)

# ---- B1: the switches are in config.example.json (live.safety, on), explained in _doc_V0.11, and on the safety page (V006_SAFE); the gate codes are registered
cx1_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv1_ = cx1_.get('_doc_V0.11') or {}
LSW1 = dict(state_fsync=True, state_gens=True, state_gen_s=300, state_unreadable_halt=True, wal_place=True, orphan_recover=True, verify_books=True, lost_hold=True, lost_hold_h=2.0, lost_watch_days=7)
import gapaudit as GA1
check('B1. the new switches: live.safety (V006_SAFE, the safety page) with their defaults in config.example.json and explained in _doc_V0.11; continuity/backup.atomic_state; gate codes wal_fail, lost_wait registered',
      all(cx1_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv1_ for k_, v_ in LSW1.items())
      and cx1_['continuity'].get('atomic_state') is True and cx1_['backup'].get('atomic_state') is True and 'continuity.atomic_state' in dv1_ and 'backup.atomic_state' in dv1_
      and 'wal_fail' in GA1.GATES and 'lost_wait' in GA1.GATES, [k_ for k_, v_ in LSW1.items() if cx1_['live']['safety'].get(k_) != v_])
mks_.shutdown(); mks_.server_close()
for h_ in B1H: shutil.rmtree(h_, ignore_errors=True)

srv_.shutdown(); srv_.server_close()
done()
