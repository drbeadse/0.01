"""V0.11 stage 0: the money-path and safety fixes found by the audits. Each check fails on V0.10 and passes on the fix; each fix has its
own switch, and the switch off gives V0.10 back (checked here too).
B0: the minor issues the V0.10 final verifier left open (V010-R1..R5): a cancel of the AI-authority request during its apply, the
minute's governance tick waiting for every account's lock, the harvest request's halt warning with engine_safety.gov_stop_ends off,
non-numeric harvest values, and V0.10 changes that had no switch back to V0.09.
Driven on the real engine (its HTTP routes, with its token) and real executors (livebot.LiveBot, no keys: nothing can be sent)."""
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

srv_.shutdown(); srv_.server_close()
done()
