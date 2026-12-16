"""V0.11 stage 0: the money-path and safety fixes found by the audits. Each check fails on V0.10 and passes on the fix; each fix has its
own switch, and the switch off gives V0.10 back (checked here too).
B0: the minor issues the V0.10 final verifier left open (V010-R1..R5): a cancel of the AI-authority request during its apply, the
minute's governance tick waiting for every account's lock, the harvest request's halt warning with engine_safety.gov_stop_ends off,
non-numeric harvest values, and V0.10 changes that had no switch back to V0.09.
Driven on the real engine (its HTTP routes, with its token) and real executors (livebot.LiveBot, no keys: nothing can be sent).
B1 (S0-01, S0-10, S0-17): the executor's books through a crash after a send, an order the exchange does not show, and a state file that cannot
be read; real executors in live mode against the mock CEX.IO (tests/mock_cex.py on a free port, mock amounts only).
B2 (S0-02, S0-07, S0-11): one entry gate for every sleeve (an entry-only block that ended no longer stops the harvest, the kill switch stops it
too) and the end of entry-only blocks; the daily order caps no longer refuse V7's de-risking sells, exits and take-profit sells, and a chase
counts once; another copy of the bot on the account blocks new buys in warn mode too. The same executors and mock.
B3 (S0-03, S0-04, S0-08): the user's manual lot through a mode change and the emergency sale (counted once, and gone with the BTC); a cap of one
order under the exchange minimum (sells and forced exits go out, set_risk refuses it, the harvest's resting buy is not re-sent under a cap); sizes
under the minimum checked at the order's own price with the fee (the harvest typed hv_no_cash, the depth split, dormant sleeves on the page) and
a refused range buy tried again in its window. The same executors and mock.
B4 (S0-05, S0-06, S0-09, S0-12): the harvest's release of the money it cannot use (the cash itself, once, by the reason's gate code, the budget kept
at what the open lots cost); one formula for the free dollars (the buys sent since the last balance read, a partly filled harvest buy counted once,
a harvest in shadow with real lots); the dollar books (usd_drift, a warning) and a hidden fee only when it is plausible; the gap from the paper twin
on V7's own part once money outside V7 is seen. The same executors and mock."""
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
import gapaudit as GA1
def bot2(safety=None, usd=80., btc=0., **cfg):
    mreset(usd=usd, btc=btc); b_ = bot1(safety=safety, **cfg); live1(b_); steps1(b_)
    if btc: b_.st['core']['btc'] = btc
    return b_


# ======================================================================================================================================
# B5 (S0-13, S0-14, S0-15, S0-16): a part of the plan that failed (data quality, the market state, the Risk Authority, the lessons, the
# allocator, the on-chain hold) no longer leaves the plan as if nothing restricted it, and a step of the executor that fails is seen. The real
# engine's functions (bar_safety, x28_extra, live_plan_one, money_plans) and real executors against the mock CEX.IO; every amount is a mock
# value. Each check fails on V0.10 and passes on the fix; each switch off gives V0.10 back (checked too).
import numpy as np, pandas as pd, guardian as GD5
def mins5(days=3, px=48500.):
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(minutes=1), periods=days * 1440, freq='1min')
    c = px * np.exp(np.cumsum(np.random.default_rng(5).normal(0, .0003, len(ix)))); c = c * px / c[-1]
    return pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix)
def raiser(msg):
    def f_(*a, **k): raise RuntimeError(msg)
    return f_
def mbuys():
    with MK.LK: return [o['clientOrderId'] for o in MK.ST['orders'].values() if o['side'] == 'BUY' and not str(o['clientOrderId']).startswith('bltest')]
def msells():
    with MK.LK: return [(o['clientOrderId'], float(o['amountCcy1'])) for o in MK.ST['orders'].values() if o['side'] == 'SELL' and not str(o['clientOrderId']).startswith('bltest')]
TODAY5 = time.strftime('%Y-%m-%d', time.gmtime()); YDAY5 = time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400))
def twin5(t=.5, day=TODAY5): return dict(value=80., capital=80., core_target=t, decision_day=day, v7_target=t, v7_day=day, bid=dict(state=0))
def restore5(obj, saved):
    for k_, v_ in saved.items(): setattr(obj, k_, v_)


# ---- B5 / S0-13 (F1): data quality, the market state and the Risk Authority fail open
def s13():
    M5 = mins5(); bar_ = int(M5.index[-1].timestamp()) - int(M5.index[-1].timestamp()) % 300; px_ = float(M5.close.iloc[-1])
    sv_ = dict(funding_counts=E.funding_counts, clock_offset=E.clock_offset, dq_record=E.dq_record); rd_ = E.RA.decide
    acc0_ = dict(E.ACCTS); mg0_ = dict(E.MARG)
    try:
        E.funding_counts = raiser('mock: a pandas change broke the funding counter')
        q_ = E.dq_record(M5, None, bar_, {})
        check('S0-13a. a funding counter that raises no longer takes the data-quality record with it: funding.error is written, nothing is blocked (V0.10: the record raised, and the stale-candle pause went with it)',
              isinstance(q_, dict) and q_['funding'].get('error') and q_['funding']['complete'] is None and q_['blocked'] == [] and 'candles' in q_, q_ and q_.get('funding'))
        sw('failclosed_parts', False)
        try: E.dq_record(M5, None, bar_, {}); r_ = 'no error'
        except RuntimeError as e_: r_ = 'raised'
        sw('failclosed_parts', None)
        check('S0-13a2. switch engine_safety.failclosed_parts off: V0.10 (the whole record raises)', r_ == 'raised', r_)
        E.funding_counts = sv_['funding_counts']; E.clock_offset = raiser('mock: clock check broke')
        q_ = E.dq_record(M5, None, bar_, {})
        check('S0-13a3. a clock check that raises is an entry-only block (k clock, the executor\'s dq_clock_entry_only: sales go on), not a full pause',
              [x_['k'] for x_ in q_['blocked']] == ['clock'] and (q_.get('errors') or {}).get('clock'), q_['blocked'])
        E.clock_offset = sv_['clock_offset']
        # the step-0 lines (bar_safety): data quality and the Risk Authority raise
        b_ = bot2(sleeves=True); E.ACCTS.clear(); E.MARG.clear(); E.ACCTS['main'] = b_
        E.dq_record = raiser('mock: data quality broke'); E.RA.decide = raiser('mock: risk decide broke'); E.SF.clear(); E.SFN.clear(); E.cycle_start(bar_); n0_ = len(SENT)
        dq_, sp_, stx_, rk_, P_ = E.bar_safety(M5, None, bar_, {}, px_)
        al_ = SENT[n0_:]
        check('S0-13b. data quality and the Risk Authority raise: the plan carries dq blocked (dq_error) and an entry block for every account, parts say failed, both are money-path failures with a message '
              '(V0.10: dq None and no risk in the plan, a log line only)',
              (dq_ or {}).get('blocked', [{}])[0].get('k') == 'dq_error' and rk_['accounts']['main']['block_entries'] is True and P_.get('dq') == 'failed' and P_.get('risk') == 'failed'
              and 'dq' in E.CYC['fails'] and 'risk' in E.CYC['fails'] and any('איכות הנתונים נכשלה' in t_ for t_ in al_) and any('רשות הסיכון לא רצה' in t_ for t_ in al_), (dq_, rk_, P_, E.CYC.get('fails'), al_))
        ex_ = dict(cycle_id=E.CYC['id'], dq=dq_, parts=E.plan_parts(P_))
        check('S0-13d. plan_parts: the bar\'s parts with the lessons part of x28_extra and as_of', ex_['parts'].get('dq') == 'failed' and ex_['parts'].get('as_of') and 'risk' in ex_['parts'], ex_['parts'])
        sw('failclosed_parts', False); E.SF.clear(); n1_ = len(SENT); E.cycle_start(bar_)
        dq0_, _, _, rk0_, P0_ = E.bar_safety(M5, None, bar_, {}, px_)
        sw('failclosed_parts', None)
        check('S0-13e. switch engine_safety.failclosed_parts off: V0.10 (dq None, no risk, no failure recorded, no message; the parts record is still made)',
              dq0_ is None and rk0_ is None and not E.CYC.get('fails') and len(SENT) == n1_ and P0_.get('dq') == 'failed', (dq0_, rk0_, E.CYC.get('fails'), SENT[n1_:]))
        E.dq_record = sv_['dq_record']; E.RA.decide = rd_
        # the executor with that plan: no buy (a core target of 50% on an empty core), the dq pause; the V0.10 plan (no dq, no risk) buys
        p_ = dict(PLAN1, cycle_id='c13', twin=twin5(), dq=dq_, risk=rk_['accounts']['main'], parts=ex_['parts']); steps1(b_, 2, plan=p_)
        check('S0-13c. the executor given that plan sends no buy and pauses on dq (sales and forced exits would still go)', not mbuys() and 'dq' in b_.st['pauses'], (mbuys(), b_.st['pauses']))
        b2_ = bot2(sleeves=True); steps1(b2_, 2, plan=dict(PLAN1, cycle_id='c13o', twin=twin5()))
        check('S0-13c2. ...while the plan V0.10 made in that bar (no dq, no risk) buys the core', len(mbuys()) == 1, mbuys())
    finally:
        restore5(E, sv_); E.RA.decide = rd_; E.ACCTS.clear(); E.ACCTS.update(acc0_); E.MARG.clear(); E.MARG.update(mg0_); E.SF.clear(); E.SFN.clear(); sw('failclosed_parts', None)
    src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
    check('S0-13f. the plan is still built in the one place test_v9924h_engine 3f pins, and the parts are merged after it (not as a keyword of that dict)',
          src_.count('**x28_extra())') == 1 and "extra_=dict(cycle_id=CYC['id'],dq=dq_,surprise=sp_,**({'state':stx_} if stx_ else {}),**x28_extra())" in src_ and "extra_['parts']=plan_parts(bparts_)" in src_)
sect('S0-13', s13)


# ---- B5 / S0-14 (F2): the on-chain hold fails open to the reduced ('sell everything') target
def s14():
    M5 = mins5(px=48500.); px_ = float(M5.close.iloc[-1]); bar_ = int(M5.index[-1].timestamp())
    def stub_rt(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        D = pd.DataFrame(dict(target=[.5, 0.]), index=pd.to_datetime([YDAY5, TODAY5]).tz_localize('UTC'))     # the new day's V7 target in reduced mode: 0%
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=D, cash=40., btc=.0007, bid_btc=0., short_btc=0., short_entry=None, gate=True,
                    L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    sv_ = dict(decide_rt=E.decide_rt, harvest_inputs=E.harvest_inputs, wjson=E.wjson); real_w = E.wjson
    def locked_w(path, obj, **kw):
        if str(path).endswith('core_hold.json'): raise PermissionError(13, 'mock: the file is open in another program', path)
        return real_w(path, obj, **kw)
    pr_ = dict(day=TODAY5, onchain=dict(on=True, source='live', mode='reduced', age_days=3.2, why='mock: Coin Metrics 3.2 days old'), d=None)
    def setup(day=YDAY5, hold=True, body=None):
        mreset(usd=40., btc=.0007, px=px_); b_ = bot1(sleeves=True); live1(b_); steps1(b_)
        b_.st['core'].update(btc=.0007, target=.5, day=day, pending=False); b_.save(); E.OCHM.update(H=None, alert_day=None, rel={})
        if body is not None: open(E.OCH_PATH(), 'w', encoding='utf-8').write(body)
        elif hold: real_w(E.OCH_PATH(), {b_.name: dict(target=.5, day=YDAY5, t=round(time.time() - 86400))})          # the last full-data target: 50%, a day old
        return b_
    def plan1(b_): E.live_plan_one(b_, M5, pr_, dict(b5=M5), None, px_, bar_, labt=[], extra=dict(cycle_id='c14')); return (b_.plan or {}).get('twin') or {}
    try:
        E.decide_rt = stub_rt; E.harvest_inputs = lambda pr: None
        b_ = setup(); E.wjson = locked_w; n0_ = len(SENT)
        tw_ = plan1(b_); tw2_ = plan1(b_); E.wjson = real_w; steps1(b_, 2, plan=dict(b_.plan))
        oc_msgs = [t_ for t_ in SENT[n0_:] if 'Coin Metrics' in t_]
        check('S0-14a. core_hold.json locked (the writes fail): the plan still holds the last full-data target (50%), the core keeps it and sells nothing; one age message for two plans '
              '(V0.10: the reduced 0% target, the core adopted it for the day and sold all its BTC; a message at every plan)',
              tw_.get('core_target') == .5 and (tw_.get('onchain_hold') or {}).get('held') is True and tw2_.get('core_target') == .5 and b_.st['core'].get('target') == .5 and not msells() and len(oc_msgs) == 1,
              (tw_.get('core_target'), tw_.get('onchain_hold'), b_.st['core'].get('target'), msells(), len(oc_msgs)))
        b_ = setup(body='{'); E.SF.clear(); E.SFN.clear(); n0_ = len(SENT)
        tw_ = plan1(b_); steps1(b_, 1, plan=dict(b_.plan)); tw2_ = plan1(b_); steps1(b_, 1, plan=dict(b_.plan))
        body_ = open(E.OCH_PATH(), encoding='utf-8').read()
        check('S0-14b. core_hold.json unreadable and nothing in memory, reduced mode: no target for real money (the core keeps 50% of the day before and its BTC), over two plans; the file is not written over; '
              'a money-path failure with a message, the short window closed, and V7\'s reduced target kept as v7_target (rule A1 reads it) (V0.10: the reduced 0%, sold everything)',
              tw_.get('core_target') is None and tw2_.get('core_target') is None and (tw_.get('onchain_hold') or {}).get('error') and b_.st['core'].get('target') == .5 and b_.st['core'].get('day') == YDAY5
              and not msells() and body_ == '{' and 'onchain_hold' in E.SF and any('ההחזקה של יעד הליבה' in t_ for t_ in SENT[n0_:]) and (b_.plan.get('short') or {}).get('window') is False and tw_.get('v7_target') == 0.,
              (tw_.get('core_target'), tw_.get('onchain_hold'), b_.st['core'], msells(), body_[:20], list(E.SF), (b_.plan.get('short') or {}).get('window'), tw_.get('v7_target')))
        b_ = setup(body='{', day=time.strftime('%Y-%m-%d', time.gmtime(time.time() - 6 * 86400)))
        tw_ = plan1(b_)
        check('S0-14c. ...but not for ever: when the core\'s own decision day is older than onchain_hold_days (3) + 1, the reduced target is released as V0.10 does after the hold days, with a message',
              tw_.get('core_target') == 0. and (tw_.get('onchain_hold') or {}).get('released') is True, (tw_.get('core_target'), tw_.get('onchain_hold')))
        sw('onchain_hold_failsafe', False); b_ = setup(); E.wjson = locked_w
        tw_ = plan1(b_); E.wjson = real_w; sw('onchain_hold_failsafe', None)
        check('S0-14d. switch engine_safety.onchain_hold_failsafe off: V0.10 (the locked file gives the reduced 0% target)', tw_.get('core_target') == 0. and tw_.get('onchain_hold') is None, (tw_.get('core_target'), tw_.get('onchain_hold')))
        E.OCHM.update(H=None, alert_day=None, rel={}); real_w(E.OCH_PATH(), {'main': dict(target=.5, day='2026-12-01', t=round(time.time()))})
        t1_, h1_ = E.oc_hold('main', dict(mode='full', age_days=1), .5, '2026-12-01')
        t2_, h2_ = E.oc_hold('main', dict(mode='reduced', age_days=4), 0., '2026-12-02', time.time() + 86400)
        t3_, h3_ = E.oc_hold('main', dict(mode='reduced', age_days=4), 0., '2026-12-05', time.time() + 4.2 * 86400)
        check('S0-14e. a readable file: the hold as V0.06 made it (full kept, held the next day, released after the hold days)', t1_ == .5 and t2_ == .5 and h2_['held'] and t3_ == 0. and h3_['released'], (t1_, t2_, t3_))
    finally:
        E.wjson = real_w; restore5(E, sv_); E.OCHM.update(H=None, alert_day=None, rel={}); E.SF.clear(); E.SFN.clear(); sw('onchain_hold_failsafe', None)
        try: os.remove(E.OCH_PATH())
        except OSError: pass
sect('S0-14', s14)


# ---- B5 / S0-15 (F3 + F25): silent partial plans (lessons, the allocator, the stamp; the executor's 'except: pass')
def s15():
    ld_ = f'{home}/state/lessons'; os.makedirs(ld_, exist_ok=True); os.makedirs(f'{home}/state/measure', exist_ok=True)
    L1 = dict(id='L1', key='gap:hv:block', src='gap', effect='block_entry', value=None, kind='tighten', sleeve='harvest', text='mock: harvest entries lose after costs', status='promoted', samples={}, created=1, last_seen=1, seen=1)
    def fresh(): E.X28.update(loop=None, extra=None, extra_t=0., parts=None); [E.X28.pop(k_, None) for k_ in list(E.X28) if k_.startswith('summ')]
    def put_l(): json.dump(dict(mode='c', lessons={'L1': dict(L1)}, seq=1, log=[], alerts=[]), open(f'{ld_}/lessons.json', 'w'))
    def blocks(ex_): return [(x_.get('id'), x_.get('sleeve')) for x_ in ((ex_ or {}).get('lessons') or {}).get('blocks') or []]
    BAD = '{"ok": true, "frames": 5, "props": 3}'; sl0_ = E.X28L
    try:
        put_l(); open(f'{home}/state/measure/summary.json', 'w').write(BAD); fresh()
        ex_ = E.x28_extra(force=True); P_ = dict(E.X28.get('parts') or {})
        check('S0-15a. a summary of the wrong shape: the stamp fails alone, the lessons in force stay in the plan (L1 blocks the harvest), the parts say so (V0.10: {}: every lesson dropped, a log line only)',
              ('L1', 'harvest') in blocks(ex_) and P_.get('stamp') == 'failed' and P_.get('lessons') == 'ok', (blocks(ex_), P_))
        sw('failclosed_parts', False); fresh(); ex0_ = E.x28_extra(force=True); sw('failclosed_parts', None)
        check('S0-15a2. switch engine_safety.failclosed_parts off: V0.10 (the extra is {})', ex0_ == {}, ex0_)
        # the cache after a failed rebuild: young it is used, older than x28_max_age_s it is not (the retired lesson stops blocking)
        open(f'{home}/state/measure/summary.json', 'w').write('{"ok": true}'); fresh(); c1_ = E.x28_extra(force=True)
        E.x28_loop().off('L1', by='user')
        class BadL:
            def __enter__(self): raise RuntimeError('mock: the rebuild failed')
            def __exit__(self, *a): return False
        E.X28L = BadL(); E.X28['extra_t'] = time.time() - 100; c2_ = E.x28_extra(force=True)
        E.X28['extra_t'] = time.time() - 1000; n0_ = len(SENT); E.X28.pop('lerr_tg', None); c3_ = E.x28_extra(force=True); E.X28L = sl0_
        check('S0-15b. a rebuild that fails: the last extra is used only while it is younger than engine_safety.x28_max_age_s (900 s); then the fail-closed part: the retired L1 no longer blocks, '
              'new entries of bid, swing, harvest and lab wait (lessons_error), never the core and never \'*\', with a message (V0.10: the retired lesson kept blocking, with no age limit)',
              ('L1', 'harvest') in blocks(c1_) and c2_ is c1_ and sorted(blocks(c3_)) == sorted(('lessons_error', s_) for s_ in ('bid', 'swing', 'harvest', 'lab')) and (E.X28.get('parts') or {}).get('lessons') == 'failed'
              and any('מעגל הטעויות לא נקרא' in t_ for t_ in SENT[n0_:]), (blocks(c1_), c2_ is c1_, blocks(c3_), E.X28.get('parts')))
        sw('x28_max_age_s', 0); E.X28L = BadL(); E.X28.update(extra=c1_, extra_t=time.time() - 5000); c4_ = E.x28_extra(force=True); E.X28L = sl0_; sw('x28_max_age_s', None)
        check('S0-15b2. engine_safety.x28_max_age_s 0: V0.10 (the cached extra of any age)', c4_ is c1_, blocks(c4_))
        put_l(); fresh(); E.x28_loop().plan = raiser('mock: a lesson cannot be resolved'); ex_ = E.x28_extra(force=True)
        check('S0-15c. the lessons part itself fails: the plan gets the fail-closed part (lessons_error for the 4 sleeves, nothing made bigger or lifted), parts.lessons failed',
              sorted(blocks(ex_)) == sorted(('lessons_error', s_) for s_ in ('bid', 'swing', 'harvest', 'lab')) and ex_['lessons']['enforce'] is True and not ex_['lessons']['relax'] and not ex_['lessons']['weights']
              and (E.X28.get('parts') or {}).get('lessons') == 'failed', (blocks(ex_), E.X28.get('parts')))
        open(f'{ld_}/lessons.json', 'w').write('{"mode": "c", "lessons": {"L1": {'); fresh(); ex_ = E.x28_extra(force=True)
        check('S0-15d. a lessons.json that exists and cannot be read is not "no lessons": the fail-closed part, and the file is kept aside before the loop writes over it (V0.10: every lesson gone in silence)',
              ('lessons_error', 'harvest') in blocks(ex_) and (E.X28.get('parts') or {}).get('lessons') == 'failed' and any(f_.startswith('lessons.json.bad-') for f_ in os.listdir(ld_)), (blocks(ex_), os.listdir(ld_)))
    finally:
        E.X28L = sl0_; sw('failclosed_parts', None); sw('x28_max_age_s', None); fresh()
        for f_ in os.listdir(ld_): os.remove(os.path.join(ld_, f_))
        try: os.remove(f'{home}/state/measure/summary.json')
        except OSError: pass
    # the executor
    b_ = bot2(sleeves=True)
    def plan_(**kw): b_.set_plan(dict(PLAN1, cycle_id='c15', twin=twin5(), **kw))
    plan_(); ctl_ = (b_.blocked(entry=True, sleeve='harvest'), b_._entry_usd('bid', 50.)[0])
    plan_(lessons=dict(enforce=True, blocks=7)); r1_ = (b_.blocked(entry=True, sleeve='harvest'), b_._lesson_block('core'), b_._entry_gate('harvest'))
    plan_(alloc=dict(enforce=True, caps_usd={'bid': 'bad', 'core': 'bad'})); r2_ = (b_._entry_usd('bid', 50.)[0], b_._entry_usd('core', 50.)[0])
    plan_(lessons=dict(enforce=True, blocks=[], size={'bid': 'x'})); r3_ = (b_._entry_usd('bid', 50.)[0], b_._entry_usd('core', 50.)[0])
    plan_(parts=dict(lessons='failed')); r4_ = (b_.blocked(entry=True, sleeve='harvest'), b_.blocked(entry=True, sleeve='core'))
    b_.override('lessons', hours=1.); r5_ = b_.blocked(entry=True, sleeve='harvest'); b_.override('lessons', off=True)
    check('S0-15e. the executor: a lessons field it cannot read blocks new entries of the harvest (code lessons_error), never the core; an enforced cap that is not a number is 0 for the range buy, the core '
          'keeps its size; a size factor that is not a number is 0 for the range buy; parts.lessons failed blocks the harvest, not the core; the override \'lessons\' lifts it (V0.10: no block, 50, 50)',
          ctl_ == (False, 50.) and r1_[0] is True and r1_[1] is None and (r1_[2] or ('',))[0] == 'lessons_error' and r2_ == (0., 50.) and r3_ == (0., 50.) and r4_ == (True, False) and r5_ is False,
          (ctl_, r1_, r2_, r3_, r4_, r5_))
    b_.cfg['safety']['plan_parts_gate'] = False
    plan_(lessons=dict(enforce=True, blocks=7)); o1_ = b_.blocked(entry=True, sleeve='harvest'); plan_(alloc=dict(enforce=True, caps_usd={'bid': 'bad'})); o2_ = b_._entry_usd('bid', 50.)[0]
    plan_(parts=dict(lessons='failed')); o3_ = b_.blocked(entry=True, sleeve='harvest')
    b_.cfg['safety']['plan_parts_gate'] = True
    check('S0-15f. switch live.safety.plan_parts_gate off: V0.10 (no block, the full 50$)', o1_ is False and o2_ == 50. and o3_ is False, (o1_, o2_, o3_))
    plan_(); b_.st['costs'] = None; n0_ = len(NOTES); c0_ = b_.st['core']['btc']
    b_._apply_fill(dict(sleeve='core', side='buy', cid='blcomock15', mid=48500.), 0.0001, 48500., fee=0.01)
    ce_ = dict(b_.st.get('costs_err') or {}); b_.st['costs'] = []; b_._publish(b_.last_quote)
    check('S0-15g. a fill whose cost record fails is booked, counted (costs_err, in status) and said once (V0.10: lost without a trace)',
          ce_.get('n') == 1 and abs(b_.st['core']['btc'] - c0_ - 0.0001) < 1e-12 and any('רישום העלות' in t_ for t_ in NOTES[n0_:]) and (b_.status.get('costs_err') or {}).get('n') == 1, (ce_, NOTES[n0_:]))
sect('S0-15', s15)


# ---- B5 / S0-16 (F24 + F42): a step of the executor that fails is seen; the guardian watches each executor; a twin that did not load
def run5(b_, secs):
    b_.stop = False; t_ = threading.Thread(target=b_.run, daemon=True); t_.start(); time.sleep(secs); b_.stop = True; t_.join(10)
def s16():
    # the guards raise at every step (a plan price that is text, no live price)
    b_ = bot2(sleeves=True); b_.cfg['poll_sec'] = 1; b_.px_live = None; b_.set_plan(dict(PLAN1, px='48500', cycle_id='c16', twin=twin5())); b_.plan_at = clock()
    m0_ = os.path.getmtime(f'{b_.dir}/state.json'); time.sleep(.05); n0_ = len(NOTES)
    run5(b_, 3.5)
    so_ = f'{b_.dir}/step_ok'
    check('S0-16a. the guards raise at every step: new buys pause (pause guards), the step still saves and publishes, the step_ok stamp is written, no buy, one message '
          '(V0.10: every step aborted: no save, no page, no message)',
          'guards' in b_.st['pauses'] and os.path.getmtime(f'{b_.dir}/state.json') > m0_ and 'guards' in (b_.status.get('pauses') or {}) and os.path.exists(so_) and time.time() - os.path.getmtime(so_) < 30
          and not mbuys() and len([t_ for t_ in NOTES[n0_:] if 'בדיקות הבטיחות' in t_]) == 1, (b_.st['pauses'], os.path.exists(so_), mbuys(), NOTES[n0_:]))
    b_.set_plan(dict(PLAN1, cycle_id='c16b', twin=twin5())); b_.plan_at = clock(); steps1(b_, 1)
    check('S0-16a2. when the guards pass again the pause ends and the core buys; the plan applied is recorded (st applied, status)',
          'guards' not in b_.st['pauses'] and len(mbuys()) == 1 and (b_.st.get('applied') or {}).get('cycle') == 'c16b' and (b_.status.get('applied') or {}).get('cycle') == 'c16b', (b_.st['pauses'], mbuys(), b_.st.get('applied')))
    b3_ = bot2(sleeves=True, safety=dict(guards_failclosed=False, step_fail_alert_n=0)); b3_.cfg['poll_sec'] = 1; b3_.px_live = None
    b3_.set_plan(dict(PLAN1, px='48500', cycle_id='c16c', twin=twin5())); b3_.plan_at = clock(); m3_ = os.path.getmtime(f'{b3_.dir}/state.json'); time.sleep(.05); n3_ = len(NOTES)
    run5(b3_, 2.5)
    check('S0-16b. switches live.safety.guards_failclosed off and step_fail_alert_n 0: V0.10 (no pause, no save, no message)',
          'guards' not in b3_.st['pauses'] and os.path.getmtime(f'{b3_.dir}/state.json') == m3_ and len(NOTES) == n3_, (b3_.st['pauses'], NOTES[n3_:]))
    # every step raises (a bug anywhere in the step): after 3 a message and status executor failing; a good step says it works again
    b4_ = bot2(sleeves=True); b4_.cfg['poll_sec'] = 1; b4_.set_plan(dict(PLAN1, cycle_id='c16d', twin=twin5(0.))); n4_ = len(NOTES)
    b4_.step = raiser('mock: a bug in the step'); run5(b4_, 4.2)
    fl_ = (b4_.status.get('executor'), bool(b4_.st.get('executor_failing')), [t_ for t_ in NOTES[n4_:] if 'נתיב הכסף לא עובד' in t_])
    del b4_.step; run5(b4_, 1.5)
    ok_ = (b4_.status.get('executor'), b4_.st.get('executor_failing'), [t_ for t_ in NOTES[n4_:] if 'חזר לעבוד' in t_])
    b4_.step = raiser('mock: a bug in the step again'); run5(b4_, 4.2); del b4_.step
    again_ = [t_ for t_ in NOTES[n4_:] if 'נתיב הכסף לא עובד' in t_]
    check('S0-16c. every step raises: after 3 one message and status executor failing (with the error); a good step: working again, one message; failing again within the hour: no second message '
          '(V0.10: a log line every step and nothing else)',
          fl_[0] == 'failing' and fl_[1] and len(fl_[2]) == 1 and 'mock: a bug in the step' in fl_[2][0] and ok_[0] == 'ok' and ok_[1] is None and len(ok_[2]) == 1 and len(again_) == 1 and b4_.status.get('executor') == 'failing',
          (fl_, ok_, again_))
    # the guardian: a live account whose step_ok stamp is 30 minutes old while the engine is alive
    g_ = tempfile.mkdtemp(prefix='b5g_'); B1H.append(g_); now_ = time.time()
    for d_ in ('state/live', 'state/decisions', 'secrets'): os.makedirs(f'{g_}/{d_}', exist_ok=True)
    open(f'{g_}/state/heartbeat.csv', 'w').write(f'{int(now_ - 30)}\n'); json.dump(dict(mode='live'), open(f'{g_}/state/live/state.json', 'w'))
    json.dump(dict(key='k', secret='s', account_id='a'), open(f'{g_}/secrets/cex_keys.json', 'w'))
    open(f'{g_}/state/decisions/{time.strftime("%Y-%m", time.gmtime(now_))}.jsonl', 'w').write(json.dumps(dict(bar=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now_ - 120)), status='ok')) + '\n')
    def stamp(rel, age): p_ = f'{g_}/{rel}'; open(p_, 'a').close(); os.utime(p_, (now_ - age, now_ - age))
    class GA5:
        def __init__(self): self.cancelled = []
        def orders(self, acct): return [dict(clientOrderId='blco1', side='BUY', status='NEW'), dict(clientOrderId='blha2', side='SELL', status='NEW'), dict(clientOrderId='web3', side='BUY', status='NEW')]
        def cancel(self, cid): self.cancelled.append(cid)
    ga_ = GA5(); gm_ = []
    stamp('state/port.txt', 7200); stamp('state/live/step_ok', 1800)
    G_ = GD5.Guardian(g_, api_factory=lambda k, s: ga_, notify=gm_.append, clock=lambda: now_); r_ = G_.step(); r2_ = G_.step()
    rec_ = [json.loads(l_) for l_ in open(f'{g_}/state/guardian.jsonl', encoding='utf-8')]
    check('S0-16d. the guardian: the engine alive, the executor\'s step_ok 30 minutes old: its resting buys are cancelled once (sells and website orders stay), a message and a stall record '
          '(V0.10: the guardian watched the engine only)',
          ga_.cancelled == ['blco1'] and r_ and r2_ is None and len(gm_) == 1 and any(x_.get('ev') == 'stall' and x_.get('what') == 'executor' for x_ in rec_), (ga_.cancelled, r_, gm_, rec_[-2:]))
    stamp('state/live/step_ok', 10); G_.step()
    check('S0-16d2. a fresh stamp ends the episode', not G_.xep, G_.xep)
    ga_.cancelled = []; stamp('state/port.txt', 300); stamp('state/live/step_ok', 1800); G3_ = GD5.Guardian(g_, api_factory=lambda k, s: ga_, notify=gm_.append, clock=lambda: now_); G3_.step()
    stamp('state/port.txt', 7200); G4_ = GD5.Guardian(g_, cfg=dict(watch_executor=False), api_factory=lambda k, s: ga_, notify=gm_.append, clock=lambda: now_); G4_.step()
    check('S0-16e. a stamp from before the engine\'s last start (state/port.txt) is not judged (the executors begin after the history loads); guardian.watch_executor off: V0.10', ga_.cancelled == [], ga_.cancelled)
    # the engine: the real-money twin did not load
    M5 = mins5(1); bar_ = int(M5.index[-1].timestamp()); s0_ = E.SIMRT; acc0_ = dict(E.ACCTS); mg0_ = dict(E.MARG)
    try:
        E.SIMRT = None; E.ACCTS.clear(); E.MARG.clear(); E.ACCTS['main'] = b4_; E.SF.clear(); E.SFN.clear(); E.cycle_start(bar_); n0_ = len(SENT)
        ok1_ = E.money_plans(M5, {}, None, None, 48500., bar_, {}, None); al_ = SENT[n0_:]
        b4_.st['mode'] = 'off'; E.SF.clear(); ok2_ = E.money_plans(M5, {}, None, None, 48500., bar_, {}, None); b4_.st['mode'] = 'live'
        sw('simrt_money_fail', False); E.SF.clear(); ok3_ = E.money_plans(M5, {}, None, None, 48500., bar_, {}, None); sw('simrt_money_fail', None)
        check('S0-16f. the real-money twin (SIMRT) did not load and an account trades: the money path failed (money_ok False, stage live_plan, a message); with every account off nothing; '
              'switch engine_safety.simrt_money_fail off: V0.10 (the bar counted as decided) (V0.10: money_ok True, no plan, no message)',
              ok1_ is False and any('SIMRT' in t_ for t_ in al_) and ok2_ is True and ok3_ is True, (ok1_, al_, ok2_, ok3_))
    finally:
        E.SIMRT = s0_; E.ACCTS.clear(); E.ACCTS.update(acc0_); E.MARG.clear(); E.MARG.update(mg0_); E.SF.clear(); E.SFN.clear(); sw('simrt_money_fail', None)
sect('S0-16', s16)

# ---- B5: the switches are in config.example.json, on, explained in _doc_V0.11, and on the safety page; the gate codes are registered
cx5_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv5_ = cx5_.get('_doc_V0.11') or {}
LSW5 = dict(plan_parts_gate=True, guards_failclosed=True, step_fail_alert_n=3); ESW5 = ('failclosed_parts', 'onchain_hold_failsafe', 'simrt_money_fail')
check('B5. the new switches: live.safety (V006_SAFE) and engine_safety (ENGINE_V006) with their defaults in config.example.json, engine_safety.x28_max_age_s 900, guardian.watch_executor, '
      'all explained in _doc_V0.11; the gate codes pause_guards (with its override) and lessons_error registered',
      all(cx5_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv5_ for k_, v_ in LSW5.items())
      and all(cx5_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv5_ for k_ in ESW5) and cx5_['engine_safety'].get('x28_max_age_s') == 900
      and 'engine_safety.x28_max_age_s' in dv5_ and cx5_['guardian'].get('watch_executor') is True and 'guardian.watch_executor' in dv5_ and GD5.DEF.get('watch_executor') is True
      and 'pause_guards' in GA1.GATES and 'pause_guards' in LB.OVERRIDES and 'lessons_error' in GA1.GATES,
      [k_ for k_, v_ in LSW5.items() if cx5_['live']['safety'].get(k_) != v_ or ('live.safety.' + k_) not in dv5_] + [k_ for k_ in ESW5 if cx5_['engine_safety'].get(k_) is not True])

mks_.shutdown(); mks_.server_close()
for h_ in B1H: shutil.rmtree(h_, ignore_errors=True)
srv_.shutdown(); srv_.server_close()
done()
