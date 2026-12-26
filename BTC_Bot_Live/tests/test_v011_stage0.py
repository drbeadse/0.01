"""V0.11 stage 0: the money-path and safety fixes found by the audits. Each check fails on V0.10 and passes on the fix; each fix has its
own switch, and the switch off gives V0.10 back (checked here too).
B0: the minor issues the V0.10 final verifier left open (V010-R1..R5): a cancel of the AI-authority request during its apply, the
minute's governance tick waiting for every account's lock, the harvest request's halt warning with engine_safety.gov_stop_ends off,
non-numeric harvest values, and V0.10 changes that had no switch back to V0.09. Its fix round: the AI apply proven to hold the governance lock and
its early check, the authority undone when a save fails (governance.json, or the brain's own file inside set_authority), a value too big for its cast
(OverflowError), and a harvest request refused for any reason leaves nothing of itself (live.safety.hv_refuse_whole).
Driven on the real engine (its HTTP routes, with its token) and real executors (livebot.LiveBot, no keys: nothing can be sent).
B1 (S0-01, S0-10, S0-17): the executor's books through a crash after a send, an order the exchange does not show, and a state file that cannot
be read; real executors in live mode against the mock CEX.IO (tests/mock_cex.py on a free port, mock amounts only). Its fix round: a lost core buy
left out once and the target looked at again when its hold ends, a late fill of a sale whose lot was already sold booked against the core, books read
from an older copy with real money on (the archive read at once, buys wait for the backstop), '{}' no state, the safety page's load-time switches,
the restore told by its id, one wal_fail message, the stop checked under the lock, the range buy's relink while resting, a restore's flushes.
B2 (S0-02, S0-07, S0-11): one entry gate for every sleeve (an entry-only block that ended no longer stops the harvest, the kill switch stops it
too) and the end of entry-only blocks; the daily order caps no longer refuse V7's de-risking sells, exits and take-profit sells, and a chase
counts once; another copy of the bot on the account blocks new buys in warn mode too. The same executors and mock. Its fix round: an entry-only block keeps
the sells' chases (no orphaned sell and refused duplicate), a manual sell is refused only by a full halt, refused sells stay bounded at V0.10's 30 a day,
a chase's re-send after a refusal counts, the 9.9.5 twin rule holds in modes entry and stop, and stop mode turns a stored twin block into its halt.
B3 (S0-03, S0-04, S0-08): the user's manual lot through a mode change and the emergency sale (counted once, and gone with the BTC); a cap of one
order under the exchange minimum (sells and forced exits go out, set_risk refuses it, the harvest's resting buy is not re-sent under a cap); sizes
under the minimum checked at the order's own price with the fee (the harvest typed hv_no_cash, the depth split, dormant sleeves on the page) and
a refused range buy tried again in its window. The same executors and mock. Its fix round: a stored cap under a minimum that rose no longer refuses the
page's save (a lower dial goes through, only a changed cap is checked), a cut sell leaves no rest the exchange would refuse, a cap under one lot divides
by nothing, a live start ends the manual lot kept aside by an older shadow, dormant records go when their sleeve stops sizing buys (and at a release
and a mode change), and the harvest's pause stores its own code with fit_min on.
B4 (S0-05, S0-06, S0-09, S0-12): the harvest's release of the money it cannot use (the cash itself, once, by the reason's gate code, the budget kept
at what the open lots cost); one formula for the free dollars (the buys sent since the last balance read, a partly filled harvest buy counted once,
a harvest in shadow with real lots); the dollar books (usd_drift, a warning) and a hidden fee only when it is plausible; the gap from the paper twin
on V7's own part once money outside V7 is seen. The same executors and mock.
B5 (S0-13, S0-14, S0-15, S0-16): a safety part of the plan that fails (data quality, the market state, the Risk Authority, the lessons, the
allocator) blocks instead of vanishing, with a money-path alert; the on-chain hold survives a locked or unreadable core_hold.json (the core keeps
its target, never the reduced one by accident); the executor's 'except: pass' on plan parts fails closed for the sleeves other than the core; a
step whose guards raise pauses new buys and still saves, failing steps are told, the guardian watches each executor's step_ok, and a twin that
did not load is a money-path failure. The engine's own functions and the same executors and mock. Its fix round: a core_hold.json write that failed
keeps the newer target in memory over a file that still reads, an entry of the wrong shape is a hold that cannot be read, a lower AI or champion target
still goes through while the core keeps its target, a sale under the guards' pause only while the price interlocks check out on their own (and the
pause ends when its switch is turned off), failclosed_parts off drops the parts it recorded, a repaired lessons.json is read again without a restart
and never written over while unreadable (lessons.load_failclosed), and the last good stamp only while younger than x28_max_age_s.
B6 (S0-18, S0-19, S0-20, S0-21): a paper V5 that fails on a prep's first bar no longer takes the rest of the bar with it; the frozen arena is not
replayed every hour (and parts frozen on purpose are not 'stale'); a lesson never touches V7's core; the authority lowers risk by itself and
proposes what raises it (the AI's authority, the champion, an expanding lesson), applied only after your click and the 24-hour delay. Its fix
round: the ladder at level 2 that the V0.10 authority set itself goes back to level 1 (yours stays), the AI approved on the authority's card is
the authority's (cancelled or turned off with it, not applied while frozen), no proposal is approvable, shown or stored with the switch off, a new
preparation drops the paper accounts' last runs (a V5 that failed on its first bar is tried again), and every PaceSkip handler reads PXD.
B7 (S0-22, S0-23, S0-24, S0-25): one engine per bot folder (engine.lock) and the computer-wide guard taken before anything reads or writes state;
an earlier bot that did not answer is moved only when nothing says it still runs, as one transaction that a crash cannot split; a folder's
real-account files come only from the same main account; the recomputed paper ledgers and the hash-chained decision record are not mixed.
Real engine starts in throwaway folders, and this package's upgrade.py and lineage.py on mock folders with mock keys and amounts.
Its fix round: the rollback no longer moves this folder's keys and learn/ into a keyless earlier folder (a step whose aside was never done is not
undone; the plan is checked before anything moves), the source's engine.lock is held for the whole move, Windows reads only EACCES/EDEADLOCK as a held
lock, a port another program answers on no longer holds a continue for good and a confirmed stop that did not finish in time is retried (dropped
once this folder has keys of its own: continuity.pending_retry), a journal that cannot be written never leaves a split, an unfinished rollback is
kept and tried again, and upgrade.py --move-back holds this folder's lock.
B8 (S0-26, S0-27): the guardian counts a bar as decided only when the account's plan for real money was made (each live account on its own
bars, by when the line was written, read back past 16 KB and into last month's file), and a stale heartbeat is no stall while fresh plans
for real money are written after it stopped; the engine's heartbeat comes from a thread of its own (which also watches heartbeat_loop), each
minute task runs in its own thread with a limit, and the minute's reserve sync no longer waits out an executor's lock. The real guardian.py
against the mock CEX.IO and fake clients per account, and the engine's own loop code with stub tasks. Its fix round: an account's episode ends when it
gets its plans again (a second stop of it is handled, also while another account's episode goes on), a stop of the whole engine cancels in every
live account once per stop, the executors of the accounts that still get their plans stay watched, a harvest request of the wrong shape is
logged and skipped as in V0.10, and a pass that waits out several stuck tasks is slow, not 'heartbeat_loop stuck'.
B9 (RISK-1, RISK-2, RISK-3: the report's section 2.ב): the one decision's real route only lowers the core's exposure below V7 until your click came
through the 24 hours (and never by more than the approval covers); the margin ladder no longer moves to real money or to full size by itself; every
HTTP route and code path that can raise real-money exposure is classified and driven (no approval or a forged body flag changes nothing). Its fix
round: leaving real (or approve: false) and the cancel of a waiting request are one step under the governance lock, and a request whose cancel failed
is not applied (the route not in real, or the approval taken back after it was asked); the approval never turns the route to real and is asked only
in real; a save or a record that fails takes the approval back; "turn off all real money" and the main account's emergency sale end a waiting
request, which is not applied during a stop; the control page with the switch off is V0.10's; the margin ladder's "ready" is said once per step
across restarts, the click it asks for opens at its half size and full size is a click too; pre_approve(true) is refused cleanly; the route
list also sees the "in (...)" form and classes the execution check (two real minimum orders) and the restore."""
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
ai_req(); ent_ = threading.Event(); cx_ = {}; pid2_ = E._gov_load()['pending']['ai_authority']['id']
def sa_slow(on, confirm=None, loop_verdict=None):
    ent_.set(); time.sleep(.8); return SA0(on, confirm, loop_verdict)
def do_cancel():
    ent_.wait(10); t0_ = time.time(); cx_.update(E.gov_cancel('ai_authority', 'בוטל בדף בקרה')); cx_['dt'] = round(time.time() - t0_, 2)
E.AIB.set_authority = sa_slow; th_ = threading.Thread(target=do_cancel, daemon=True); th_.start(); n0 = len(SENT); E.gov_tick(); th_.join(10); E.AIB.set_authority = SA0
s2_ = SENT[n0:]; r2_ = [d_.get('result') for d_ in (E._gov_load().get('done') or []) if d_.get('id') == pid2_]
# B0 fix round: the apply and its record are one step under the governance lock, so a cancel from another thread that comes while set_authority
# runs waits for it, then finds nothing waiting and says so; without the lock it answered "cancelled" and the apply was undone after the fact
check('R1b. a cancel from another thread during the apply waits for the apply (the governance lock), then answers truly: not waiting (cancelled false), the authority on, '
      'recorded once as applied, "נכנס לתוקף" and nothing about the harvest (V0.10: "cancelled" while the authority went on)',
      not th_.is_alive() and cx_.get('cancelled') is False and (cx_.get('dt') or 0) >= .5 and au() and r2_ == ['הופעל']
      and any('נכנס לתוקף' in s_ for s_ in s2_) and not any('הקציר' in s_ for s_ in s2_), (cx_, au(), r2_, s2_))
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
# B0 fix round: a cancel between the minute's due list and the apply; a save that fails after the apply; set_authority's own save failing
ai_req(); calls6_ = []; cf6_ = {}; RM0 = E.gov_retry_min
def sa_count(on, confirm=None, loop_verdict=None):
    calls6_.append(on); return SA0(on, confirm, loop_verdict)
def rm_cancel():          # gov_tick asks this right after it read the due list, before it applies any
    cf6_.update(E.gov_cancel('ai_authority', 'בוטל רגע לפני ההפעלה')); return RM0()
E.AIB.set_authority = sa_count; E.gov_retry_min = rm_cancel; n0 = len(SENT)
try: E.gov_tick()
finally: E.gov_retry_min = RM0; E.AIB.set_authority = SA0
s6_ = SENT[n0:]
check('R1f. a cancel that lands after the minute read its due list and before the apply: nothing is applied, not even for a moment (set_authority is not called), '
      'the cancel says "cancelled", no "applied" message (V0.10: applied anyway, "הופעל בזמן שהבקשה בוטלה")',
      cf6_.get('cancelled') is True and calls6_ == [] and not au() and last('ai_authority').get('result') == 'בוטל' and not any('הופעל' in s_ or 'נכנס לתוקף' in s_ for s_ in s6_), (cf6_, calls6_, au(), s6_))
ai_req(); GS0 = E._gov_save; gsn_ = [0]
def gs_once(G_):
    gsn_[0] += 1
    if gsn_[0] == 1: raise OSError('mock: disk full')
    return GS0(G_)
E._gov_save = gs_once; n0 = len(SENT)
try: E.gov_tick(); ex7_ = None
except Exception as e_: ex7_ = repr(e_)
finally: E._gov_save = GS0
s7_ = SENT[n0:]; d7_ = last('ai_authority')
check('R1g. the governance file cannot be saved once, right after the apply: the authority goes back to off, the request is recorded as failed with the error, '
      'Telegram says "not applied" (V0.10: gov_tick raised, with the authority on and the request still waiting)',
      ex7_ is None and gsn_[0] >= 2 and not au() and d7_.get('result') == 'נכשל' and 'disk full' in str(d7_.get('error')) and not pend('ai_authority') and any('לא הופעל' in s_ for s_ in s7_),
      (ex7_, au(), d7_, s7_))
def ai_save_fails():
    """a due AI-authority request whose set_authority cannot save the brain's file once (it turned the authority on in memory first)"""
    ai_req(); svn_ = [0]; SV0_ = E.AIB.save
    def sv_once():
        svn_[0] += 1
        if svn_[0] == 1: raise OSError('mock: disk full')
        return SV0_()
    E.AIB.save = sv_once; n_ = len(SENT)
    try: E.gov_tick(); ex_ = None
    except Exception as e_: ex_ = repr(e_)
    finally: E.AIB.__dict__.pop('save', None)
    return ex_, au(), last('ai_authority'), SENT[n_:], svn_[0]
ex8_, au8_, d8_, s8_, n8_ = ai_save_fails()
check('R1h. set_authority\'s own save fails (the authority already on in memory, which real_target reads): the authority goes back to off in memory, the request is recorded '
      'as failed with the error, Telegram says "not applied" (V0.10: the authority stayed on in memory while governance said "failed" and Telegram "not applied")',
      ex8_ is None and n8_ >= 2 and not au8_ and d8_.get('result') == 'נכשל' and 'disk full' in str(d8_.get('error')) and not pend('ai_authority') and any('לא הופעל' in s_ for s_ in s8_),
      (ex8_, au8_, d8_, s8_))
sw('gov_ai_atomic', False); ex9_, au9_, d9_, s9_, n9_ = ai_save_fails(); sw('gov_ai_atomic', None)
check('R1i. switch engine_safety.gov_ai_atomic off: V0.10 exactly (the save fails, the authority stays on in memory, the request recorded as failed)',
      ex9_ is None and au9_ and d9_.get('result') == 'נכשל', (ex9_, au9_, d9_))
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
# B0 fix round: a number too big for its cast (OverflowError: a depth of Infinity, a max loss of 10^400) is a bad value too
ml5_ = H4().get('max_loss_pct'); dp5_ = H4().get('depth')
o1_ = post('/api/live/harvest?acct=h4', dict(acct='h4', depth=float('inf'))); o2_ = post('/api/live/harvest?acct=h4', dict(acct='h4', max_loss_pct=10 ** 400))
o3_ = post('/api/live/harvest?acct=h4', dict(acct='h4', mode='real', confirm=CLICK, depth=float('inf'))); p5_ = pend('harvest_real:h4'); E.gov_cancel('harvest_real:h4', 'test')
check('R4g. a value too big for its cast (a depth of Infinity, a max loss of 10^400: OverflowError) answers code bad_value with a sentence and changes nothing; the 24-hour request '
      'with one is refused when asked (V0.10: a bare "OverflowError", and the request queued)',
      all(v_.get('ok') is False and v_.get('code') == 'bad_value' for v_ in (o1_, o2_)) and o3_.get('ok') is False and 'אינו' in (o3_.get('error') or '') and not p5_
      and H4().get('max_loss_pct') == ml5_ and H4().get('depth') == dp5_, (o1_, o2_, o3_, p5_))
# B0 fix round: a request refused for any reason leaves nothing of itself (live.safety.hv_refuse_whole); V0.10 kept what it had read before the refusal
ml6_ = H4().get('max_loss_pct'); b6_ = post('/api/live/harvest?acct=h4', dict(acct='h4', max_loss_pct=44, budget='zz')); ml6b_ = H4().get('max_loss_pct')
h6_ = mk_bot('h6'); H6 = lambda: h6_.st['harvest']; r6a_ = h6_.set_harvest(mode='real', confirm=CLICK); c6_ = (H6()['real'].get('cash'), H6()['real'].get('budget_in'), H6().get('budget'))
h6_.st['mode'] = 'shadow'; r6b_ = h6_.set_harvest(budget=40, mode='real', max_loss_pct=44, depth=3); c6b_ = (H6()['real'].get('cash'), H6()['real'].get('budget_in'), H6().get('budget'))
check('R4h. a refused request changes nothing: a max loss sent with a budget that is not a number (bad_budget) is not set; a budget raise sent with mode real on an account that '
      'is not live (not_live) leaves the real ladder\'s cash, its budget, the max loss and the depth as they were (V0.10: max loss 44, and the ladder had 10$ more cash on a refused request)',
      b6_.get('code') == 'bad_budget' and ml6b_ == ml6_ != 44. and r6a_.get('ok') and r6b_.get('code') == 'not_live' and c6b_ == c6_ and H6().get('max_loss_pct') != 44. and H6().get('depth') != 3
      and H6().get('confirmed') is True, (b6_, ml6b_, r6b_, c6_, c6b_, H6().get('max_loss_pct'), H6().get('depth')))
h4_.cfg['safety']['hv_bad_value'] = False
try: rx_ = h4_.set_harvest(max_loss_pct=27, depth='x')
except Exception as e_: rx_ = dict(raised=type(e_).__name__)
h4_.cfg['safety'].pop('hv_bad_value', None)
check('R4i. ...also when it raises (live.safety.hv_bad_value off: V0.10\'s bare ValueError on the depth): the max loss read before it is not kept', rx_.get('raised') == 'ValueError' and H4().get('max_loss_pct') == ml6_, (rx_, H4().get('max_loss_pct'), ml6_))
h6_.cfg['safety']['hv_refuse_whole'] = False; r6c_ = h6_.set_harvest(budget=40, mode='real'); c6c_ = (H6()['real'].get('cash'), H6()['real'].get('budget_in'), H6().get('budget'))
h4_.cfg['safety']['hv_refuse_whole'] = False; b6d_ = post('/api/live/harvest?acct=h4', dict(acct='h4', max_loss_pct=44, budget='zz')); ml6d_ = H4().get('max_loss_pct')
h6_.cfg['safety'].pop('hv_refuse_whole', None); h4_.cfg['safety'].pop('hv_refuse_whole', None)
check('R4j. switch live.safety.hv_refuse_whole off: V0.10 exactly (the refused budget raise adds its 10$ to the ladder\'s cash; the max loss 44 is kept after bad_budget)',
      r6c_.get('code') == 'not_live' and c6c_ == (c6_[0] + 10., 40., 40.) and b6d_.get('code') == 'bad_budget' and ml6d_ == 44., (r6c_, c6c_, b6d_, ml6d_))
E.ACCTS.pop('h4', None); E.ACCTS.pop('h6', None)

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
ESW = ('gov_ai_atomic', 'gov_halt_warn_follows', 'gov_page_pre_check'); LSW = ('hv_reserve_nolock', 'hv_bad_value', 'hv_refuse_whole')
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
    a_ = (b2_.st['core']['btc'], cid_ in b2_.st['orders'], [e_['text'] for e_ in b2_.st['events'] if e_['kind'] == 'warn' and cid_ in e_['text']]); steps1(b2_, 4, dt=60.); z_ = [e_['text'] for e_ in b2_.st['events'] if e_['kind'] == 'warn' and cid_ in e_['text']]
    check('S0-01e. ...but when the balance shows something else too (0.0001 BTC more), nothing is booked for five minutes and one warning names it; then it is booked by the exchange\'s own record, and the rest of the difference is told (live.safety.own_fill_book)',
          a_[0] < 1e-12 and not a_[1] and len(a_[2]) == 1 and abs(b2_.st['core']['btc'] - .0003) < 1e-9 and (b2_.st['orders'].get(cid_) or {}).get('recovered') and len(z_) == 2 and '+0.00010000' in z_[1], (a_, b2_.st['core']['btc'], z_))
    b2_, cid_ = orphan(extra_btc=0.0001, sw=dict(own_fill_book=False))
    check('S0-01e2. ...live.safety.own_fill_book off: as before, nothing is booked and a warning names it',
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
        mreset(); b_ = bot1(safety=sw, enforce=dict(lookup_before_resend='on' if sw is None else 'off')); live1(b_); steps1(b_); hv_real(b_, 40.)      # V0.11 S2C (M8): the lookup before a resend is a switch of its own (tests/test_v011_s2c.py)
        b_.st['orders']['blha100000000000011'] = dict(cid='blha100000000000011', sleeve='harvest', side='buy', qty=0.0003, price=47000., filled=0., status='lost', final=True, lost=True, lost_t=clock() - 200, placed=clock() - 400)
        b_._harvest(b_.last_quote); return b_
    hb_ = hv_lost()
    check('S0-10e. the harvest: no new buy while its previous buy is lost and unresolved (no_buy lost_wait; V0.10 bought again at once)', not mopen('blha', 'BUY') and hb_.st['harvest'].get('no_buy_code') == 'lost_wait', (mopen('blha'), hb_.st['harvest'].get('no_buy')))
    hb_ = hv_lost(dict(lost_hold=False))
    check('S0-10f. switch live.safety.lost_hold off: V0.10 (the harvest buys again at once)', len(mopen('blha', 'BUY')) == 1, mopen('blha'))
    check('S0-10g. a lost sale never holds its sleeve (an exit is never blocked), and a lost buy holds for lost_hold_h hours only',
          not hb_._lost_wait(dict(side='sell', lost=True, lost_t=clock())) and bot1()._lost_wait(dict(side='buy', lost=True, lost_t=clock() - 3600))
          and not bot1()._lost_wait(dict(side='buy', lost=True, lost_t=clock() - 2.1 * 3600)))
    def late_(sw=None):          # (_late_home of stage 2 asks for the same with live.safety.late_fill_book on; this one holds without it)
        mreset(); b_ = bot1(safety=sw); live1(b_); b_.st['core']['pending'] = False; b_._late_fill(dict(cid='blco100000000000012', sleeve='core', side='buy', qty=0.0003, filled=0.0003), 0.); return b_.st['core']['pending']
    b0_, ln_, lf_ = b_, late_(), late_(dict(lost_hold=False)); b_ = b0_
    check('S0-10d2. a late fill of a lost core buy asks the core to trade back by itself, whatever live.safety.late_fill_book says; live.safety.lost_hold off: V0.10, it does not', ln_ is True and lf_ is False, (ln_, lf_))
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


# ---- B1 fix round: what an adversarial check of B1 found. Each check fails on B1 as it was and passes on the fix; each new switch off gives B1 back.
def lost_pre(pre, hide_s):
    """the first order of this prefix is accepted and filled by the mock, its answer is lost (a timeout), and the exchange hides it for hide_s seconds"""
    H_ = dict(cid=None, until=0.); on_ = CXm.CexSpot.new_order; oo_ = CXm.CexSpot.orders
    def new_to(self, account, cid, *a, **k):
        d_ = on_(self, account, cid, *a, **k)
        if str(cid).startswith(pre) and H_['cid'] is None:
            with MK.LK:
                o_ = MK.ST['orders'].get(cid)
                if o_ and o_['status'] == 'NEW': MK.fill(o_, float(o_['amountCcy1']) - float(o_.get('executedAmountCcy1') or 0), float(o_['price']))
            H_['cid'] = cid; H_['until'] = clock() + hide_s; raise CXm.CexError('timeout', retry=True)
        return d_
    def orders_h(self, *a, **k):
        r_ = oo_(self, *a, **k)
        if H_['cid'] and clock() < H_['until']: r_ = [x for x in (r_ or []) if x.get('clientOrderId') != H_['cid']]
        return r_
    CXm.CexSpot.new_order = new_to; CXm.CexSpot.orders = orders_h
    def undo(): CXm.CexSpot.new_order = on_; CXm.CexSpot.orders = oo_
    return H_, undo
def nbuys(pre='blco'):
    with MK.LK: return len({f_[0] for f_ in MK.ST.get('fills', []) if str(f_[0]).startswith(pre) and f_[1] == 'BUY'})
def evtxt(b_, s_, n=15): return any(s_ in e_.get('text', '') for e_ in b_.st['events'][-n:])


# S0-10: the core's lost buy is left out once (not by the core and again by its chase), and the core looks at its target again when the hold ends
def b1x_10():
    def run(sw=None):
        mreset(usd=200.); b_ = bot1(sleeves=True, safety=sw); live1(b_); steps1(b_); b_.st['halt_mode'] = 'warn'
        tgt_ = 0.0009 * 48500. / b_.eq_used(b_.last_quote); pl_ = dict(PLAN1, twin=dict(core_target=tgt_, decision_day='2099-01-01'))
        lc_ = f'blco{int(clock() * 1000) - 200000}77'          # a core buy of 0.0003 declared lost (the exchange never shows it)
        b_.st['orders'][lc_] = dict(cid=lc_, sleeve='core', side='buy', type='Limit', qty=0.0003, price=48500., filled=0., status='lost', final=True, lost=True, lost_t=clock(), lost_check=clock(), placed=clock() - 200, chase=None)
        steps1(b_, 1, plan=pl_); steps1(b_, 10, dt=30., plan=pl_)
        mid_ = (round(b_.st['core']['btc'], 8), len(b_.st['chases']), nbuys())
        steps1(b_, 1, dt=2.1 * 3600, plan=pl_); steps1(b_, 10, dt=30., plan=pl_)
        return b_, mid_
    b_, mid_ = run()
    check('B1x-10a. the core wants 0.0009 while a core buy of 0.0003 is lost: during the hold it buys the other 0.0006 once (one buy, the chase done) '
          '(B1: the lost amount was left out twice, by the core and again by its chase: 0.0003 bought and the chase kept waiting)',
          abs(mid_[0] - 0.0006) < 1e-8 and mid_[1] == 0 and mid_[2] == 1, mid_)
    check('B1x-10b. ...and when the hold ends without the lost buy turning up, the core looks at its target again and buys the rest (0.0009 in all) '
          '(B1: nothing set the core pending, it stayed 0.0003 under V7\'s target until the next daily target)',
          abs(b_.st['core']['btc'] - 0.0009) < 5e-6, (b_.st['core'], b_.st['chases']))
sect('B1x-10', b1x_10)


# S0-10: a sale is never held while an earlier sale of the same lot is lost (an exit is never blocked), so both can fill; the books follow the exchange.
# (A lot the user keeps outside the bot holds BTC too, so the 8.2.1 repair, which needs the core to hold all the exchange's BTC, does not apply.)
def b1x_10s():
    def run(b_first, sw=None):
        mreset(usd=80., btc=0.0009); b_ = bot1(safety=sw, enforce=dict(lookup_before_resend='off')); live1(b_); b_.st['halt_mode'] = 'warn'; steps1(b_)      # V0.11 S2C (M8): with the lookup on, the balance shows the lost sale filled and no second one goes out (tests/test_v011_s2c.py); here both fill, as stage 1 sends them
        b_.st['manual'].update(lot=0.0003, keep=0.0003); b_.st['core']['btc'] = 0.0003
        hv_real(b_, 30., lots=[dict(id=1, t=clock(), q=0.0003, ent=48000., lv=48000., tp=60000., amt=14.6, vol=.02)]); b_.st['harvest']['mode'] = 'paused'
        H_, undo = lost_pre('blha', 400); bs_ = []
        try:
            steps1(b_, 1)                                            # the lot's sale (A) fills at once on the exchange, its answer is lost, the exchange hides it
            steps1(b_, 6, dt=30.)                                    # lost at 120 s: the lot is sent for sale again (B, resting at its target); never held
            bs_ = [c_ for c_ in mopen('blha', 'SELL') if c_ != H_['cid']]
            def fill_b():
                if bs_:
                    with MK.LK: o_ = MK.ST['orders'][bs_[0]]; MK.fill(o_, float(o_['amountCcy1']), float(o_['price']))
            if b_first: fill_b(); steps1(b_, 1, dt=30.)
            CLK[0] = H_['until'] + 1; steps1(b_, 2, dt=61.)          # A shows up filled
            if not b_first: fill_b(); steps1(b_, 1, dt=30.)          # then B fills too
            steps1(b_, 2, dt=61.)
        finally: undo()
        return b_, H_['cid'], bs_
    b_, a_, bs_ = run(True)
    check('B1x-10c. two sales of one harvest lot both filled (the first was lost, the second filled, then the first showed up): the late fill is booked against the core '
          '(core 0, the kept lot 0.0003 = the exchange, reconcile ok, a message), not dropped (B1: the books kept 0.0003 BTC the exchange no longer had)',
          len(bs_) == 1 and b_.st['core']['btc'] < 1e-9 and abs(mbtc() - 0.0003) < 1e-9 and rec_ok(b_) and (b_.st['orders'].get(a_) or {}).get('sold_core') and evtxt(b_, 'נרשמו כמכירה מהליבה', 40),
          (bs_, b_.st['core'], mbtc(), b_.st.get('reconcile'), (b_.st['orders'].get(a_) or {}).get('status')))
    b_, a_, bs_ = run(True, dict(lost_sell_book=False))
    check('B1x-10d. switch live.safety.lost_sell_book off: B1 (the late fill is dropped: the core still says 0.0003, reconcile not ok)', len(bs_) == 1 and abs(b_.st['core']['btc'] - 0.0003) < 1e-9 and not rec_ok(b_), (b_.st['core'], mbtc(), b_.st.get('reconcile')))
    b_, a_, bs_ = run(False)
    check('B1x-10e. the lost sale shows up filled first (it closes the lot), then the second sale fills: the second is booked against the core (core 0, reconcile ok) '
          '(B1: dropped, the books kept 0.0003 BTC the exchange no longer had)',
          len(bs_) == 1 and b_.st['core']['btc'] < 1e-9 and abs(mbtc() - 0.0003) < 1e-9 and rec_ok(b_) and not (b_.st['harvest'].get('real') or {}).get('lots') and (b_.st['orders'].get(bs_[0]) or {}).get('sold_core'),
          (bs_, b_.st['core'], mbtc(), b_.st.get('reconcile')))
    def sw1(sw=None):
        mreset(); b_ = bot1(safety=sw); live1(b_); steps1(b_); b_.st['core']['btc'] = 0.0006; b_.st['swing'].update(state='idle', lot=0.)
        c_ = f'blsw{int(clock() * 1000) - 900000}31'
        r_ = b_.st['orders'][c_] = dict(cid=c_, sleeve='swing', side='sell', type='Limit', qty=0.0003, price=50000., filled=0.0003, status='filled', final=True, lost_t=clock() - 600, placed=clock() - 900, chase=None)
        b_._apply_fill(r_, 0.0003, 50000., 0.); return b_
    b_ = sw1(); b2_ = sw1(dict(lost_sell_book=False))
    check('B1x-10f. a swing sale that was lost fills after the swing\'s lot was already sold: booked against the core (0.0006 -> 0.0003, pending); switch off: B1 (dropped)',
          abs(b_.st['core']['btc'] - 0.0003) < 1e-9 and b_.st['core'].get('pending') and abs(b2_.st['core']['btc'] - 0.0006) < 1e-9, (b_.st['core'], b2_.st['core']))
sect('B1x-10s', b1x_10s)


# S0-17 / S0-01: books read from an older copy with real money on: the archive is read at the first step and no new buy goes out before the backstop ran
def b1x_gen():
    def run(sw=None, sent_rec=False):
        m8_ = dict(lookup_before_resend='on' if sw is None else 'off')      # V0.11 S2C (M8): on, the balance shows the replacement's fill and the chase does not buy again, also with the hold off (tests/test_v011_s2c.py)
        mreset(usd=200.); b_ = bot1(sleeves=True, safety=sw, enforce=m8_); live1(b_); steps1(b_); b_.st['halt_mode'] = 'warn'
        tgt_ = 0.0003 * 48500. / b_.eq_used(b_.last_quote); pl_ = dict(PLAN1, twin=dict(core_target=tgt_, decision_day='2099-01-01'))
        steps1(b_, 1, plan=pl_)                                      # the core's chase: its buy (A) rests
        k_, ch_ = next(iter(b_.st['chases'].items())); a_ = ch_['cid']; ch_['urgent'] = True
        if sent_rec:                                                 # an order still in flight in that copy (the backstop waits for it)
            d0_ = f'blco{int(clock() * 1000) + 1}55'; b_.st['orders'][d0_] = dict(cid=d0_, sleeve='core', side='sell', type='Limit', qty=0.0003, price=60000., filled=0., status='sent', final=False, placed=clock(), chase=None)      # (+ 1: in the same millisecond it was the resting buy's own id, once in 90 runs)
        CLK[0] += 1; b_.st['_ext_scan'] = clock(); b_.save(); d_ = b_.dir
        shutil.copy(f'{d_}/state.json', f'{d_}/state.json.1')        # the older copy: the chase and its resting buy, the archive just read
        b_._cancel(b_.st['orders'][a_]); CLK[0] += 2
        rb_ = b_._place('core', 'buy', 0.0003, b_.last_quote['ask'] * 1.003, tif='IOC', chase=k_); b_.st['chases'][k_]['cid'] = rb_['cid']; b_.save()      # its replacement (B) fills
        open(f'{d_}/state.json', 'w').close(); CLK[0] += 1            # a power cut leaves state.json empty; the books come from state.json.1
        b2_ = bot1(home=b_.home, sleeves=True, safety=sw, enforce=m8_); steps1(b2_, 1, plan=pl_)
        # the note is looked for in all of this run's events (not the last 15: a slow machine can add events at the first step), and the
        # first step's last events go with the result, so a failure on CI shows which block held the buy
        one_ = (round(b2_.st['core']['btc'], 8), nbuys(), evtxt(b2_, 'הספרים נקראו מעותק קודם של קובץ המצב', 400), [e_.get('text', '')[:48] for e_ in b2_.st['events'][-8:]])
        steps1(b2_, 4, dt=70., plan=pl_)
        return b2_, one_, rb_['cid']
    b2_, one_, rb_ = run()
    check('B1x-17a. books read from state.json.1 while a chase\'s replacement had filled after it: its fill is booked at the first step (the archive read at once), '
          'no other buy (one buy in all, core 0.0003) (B1: the chase sent its buy again before the backstop: two buys)',
          one_[0] == 0.0003 and one_[1] == 1 and nbuys() == 1 and abs(b2_.st['core']['btc'] - 0.0003) < 1e-9 and rb_ in b2_.st['orders'], (one_, nbuys(), b2_.st['core']))
    b2_, one_, rb_ = run(sent_rec=True)
    check('B1x-17b. ...and while the backstop still waits (an order in flight), new buys wait too (state_fallback, sells go on); once it ran: one buy, core 0.0003',
          one_[1] == 1 and one_[2] and nbuys() == 1 and abs(b2_.st['core']['btc'] - 0.0003) < 1e-9, (one_[:3], nbuys(), round(b2_.st['core']['btc'], 8), one_[3]))
    b2_, one_, rb_ = run(dict(state_gen_hold=False), sent_rec=True)
    check('B1x-17c. switch live.safety.state_gen_hold off: B1 (the chase buys again at the first step: two buys)', one_[1] == 2, (one_, nbuys()))
sect('B1x-17gen', b1x_gen)


# S0-17: '{}' is no state; a switch the safety page set is read at the start; after a restore by its id, not by file times
def b1x_17():
    mreset(); b_ = bot1(); live1(b_); steps1(b_); d_ = b_.dir
    hv_real(b_, 30., lots=[dict(id=1, t=clock(), q=0.0003, ent=48000., lv=48000., tp=50000., amt=14.6, vol=.02)]); b_.save()
    shutil.copy(f'{d_}/state.json', f'{d_}/state.json.1'); open(f'{d_}/state.json', 'w').write('{}')
    b2_ = bot1(home=b_.home)
    check('B1x-17d. a state.json of \'{}\' (valid JSON, no mode): the books come from state.json.1 (mode live, the harvest lot) (B1: an empty account, mode off)',
          b2_.st['mode'] == 'live' and (b2_.st['harvest'].get('real') or {}).get('lots'), (b2_.st['mode'], b2_._restored))
    mreset(); b_ = bot1(); live1(b_); steps1(b_); d_ = b_.dir; r_ = b_.set_safety('state_unreadable_halt', False, 'בדיקה: כיבוי בדף')
    sl_ = json.load(open(f'{d_}/safety_load.json', encoding='utf-8')) if os.path.exists(f'{d_}/safety_load.json') else None
    for n_x in ('state.json', 'state.json.1', 'state.json.2'): open(f'{d_}/{n_x}', 'w').write('{')
    b3_ = bot1(home=b_.home)
    check('B1x-17e. state_unreadable_halt turned off on the safety page (config.json untouched): no copy readable starts as V0.10 (an empty account, no stop), '
          'the page\'s value kept in safety_load.json (B1: the stop came anyway: the page\'s value lives inside the unreadable file)',
          r_.get('ok') and sl_ == dict(state_unreadable_halt=False) and b3_.st['mode'] == 'off' and not b3_.st['halts'] and b3_.safe('state_unreadable_halt', True) is False, (r_, sl_, b3_.st['halts']))
    hr_ = tempfile.mkdtemp(prefix='b1x_'); B1H.append(hr_); sr_ = os.path.join(hr_, 'state', 'live'); os.makedirs(sr_)
    json.dump(dict(mode='live', orders={}), open(os.path.join(sr_, 'state.json'), 'w')); json.dump(dict(port=1), open(os.path.join(hr_, 'config.json'), 'w'))
    zb_, _ = E.TL.make_backup(hr_, '0.11'); E.TL.stage_restore(hr_, zb_); rr_ = E.TL.apply_pending_restore(hr_, '0.11', log=lambda *a: None)
    rp_ = os.path.join(hr_, 'state', 'restored.json'); rid_ = json.load(open(rp_, encoding='utf-8')).get('id')
    b6_ = LB.LiveBot(hr_, notify=lambda m: None, log=lambda *a: None); m6_ = b6_.st['mode']; b6_.st['mode'] = 'live'; b6_.save()       # real money turned on again after the restore
    rt_ = os.path.getmtime(rp_); os.utime(os.path.join(sr_, 'state.json'), (rt_ - 3600, rt_ - 3600))                                   # then the clock moved back
    b7_ = LB.LiveBot(hr_, notify=lambda m: None, log=lambda *a: None)
    check('B1x-17f. a live state file written after the restore but with an older file time (a clock moved back, a copy that does not keep times) stays live: '
          'it carries the restore\'s id (restore_seen) (B1: real money turned off at the restart by the file times)',
          rr_.get('ok') and rid_ and m6_ == 'off' and b7_.st['mode'] == 'live' and json.load(open(os.path.join(sr_, 'state.json'), encoding='utf-8')).get('restore_seen') == rid_, (rr_, rid_, m6_, b7_.st['mode']))
    json.dump(dict(mode='live', orders={}, restore_seen='0123456789abcdef'), open(os.path.join(sr_, 'state.json'), 'w'))       # from before this restore, newer by its file time
    b8_ = LB.LiveBot(hr_, notify=lambda m: None, log=lambda *a: None)
    check('B1x-17g. ...and a live state file that saw another restore starts with real money off even when its file time is newer (B1: live, by the file times)', b8_.st['mode'] == 'off', b8_.st['mode'])
    hf_ = tempfile.mkdtemp(prefix='b1f_'); B1H.append(hf_); os.makedirs(os.path.join(hf_, 'state', 'live')); os.makedirs(os.path.join(hf_, 'learn'))
    json.dump(dict(mode='live', orders={}), open(os.path.join(hf_, 'state', 'live', 'state.json'), 'w')); json.dump(dict(port=1), open(os.path.join(hf_, 'config.json'), 'w'))
    for i_ in range(5): open(os.path.join(hf_, 'learn', f'm{i_}.json'), 'w').write('{}')
    zb_, _ = E.TL.make_backup(hf_, '0.11'); E.TL.stage_restore(hf_, zb_); W_ = []; w0_ = E.TL._wbytes
    def wrec(path, data, atomic): W_.append((os.path.relpath(path, hf_).replace(os.sep, '/'), bool(atomic))); return w0_(path, data, atomic)
    E.TL._wbytes = wrec
    try: rr_ = E.TL.apply_pending_restore(hf_, '0.11', log=lambda *a: None)
    finally: E.TL._wbytes = w0_
    at_ = dict(W_); ln_ = [k_ for k_ in at_ if k_.startswith('learn/')]
    check('B1x-17h. a restore flushes the state files one by one (fsync) and writes the other files without a flush each (B1: a flush per extracted file: a full backup restored slowly)',
          rr_.get('ok') and at_.get('state/live/state.json') is True and len(ln_) == 5 and not any(at_[k_] for k_ in ln_), W_)
sect('B1x-17', b1x_17)


# S0-01: the small gaps (one wal_fail message per sleeve in 10 minutes, the stop checked under the lock, the range buy placed again while resting)
def b1x_01():
    mreset(btc=0.0003); b_ = bot1(); live1(b_); steps1(b_)
    def boom(*a, **k): raise OSError('disk full (test)')
    p0_ = b_._persist; b_._persist = boom; CLK[0] = (int(CLK[0] // 600) + 1) * 600 + 1
    try:
        for _ in range(3): b_._place('core', 'buy', 0.0003, b_.last_quote['ask'] * 1.003, tif='IOC'); CLK[0] += 5
    finally: b_._persist = p0_
    nw_ = sum(1 for e_ in b_.st['events'] if 'לא ניתן היה לשמור את הספרים' in e_['text'])
    check('B1x-01a. books that cannot be written: three buys refused, one wal_fail message (once per sleeve in 10 minutes) (B1: one message per try, a chase tries every step)',
          nw_ == 1 and not mopen('blco', 'BUY'), nw_)
    mreset(); b_ = bot1(); live1(b_); steps1(b_); n0_ = len(MK.ST['sent']); out_ = {}
    b_.lock.acquire()
    try:
        t_ = threading.Thread(target=lambda: out_.update(r=b_.verify_execution()), daemon=True); t_.start(); time.sleep(.5)      # a step holds the lock: the check waits
        b_.st['halts'].append(dict(kind='manual', reason='test', t=clock()))                                                     # the account is stopped meanwhile
    finally: b_.lock.release()
    t_.join(60)
    check('B1x-01b. a stop that comes while the execution check waits for the lock is seen: no order is sent (B1: the stop was read before the lock, both test orders went out)',
          len(MK.ST['sent']) == n0_ and (out_.get('r') or {}).get('ok') is False, (len(MK.ST['sent']) - n0_, out_.get('r')))
    wnd_ = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(clock())); plb_ = dict(PLAN1, twin=dict(value=1000., capital=1000., bid=dict(state=1, placed=wnd_, level=46000., notional=300., hold_days=2)))
    mreset(); b_ = bot1(); b_.cfg['sleeves']['bid'] = True; live1(b_); steps1(b_); b_.plan = plb_; b_._bid(b_.last_quote); b_.save(); a_ = b_.st['bid'].get('cid')      # the range buy rests
    with MK.LK: MK.ST['orders'][a_]['status'] = 'CANCELLED'                      # the exchange cancels it
    CLK[0] += 1; b_._sync(); b_._bid(b_.last_quote); n_ = b_.st['bid'].get('cid')  # placed again in its window; the process stops before its save
    b2_ = bot1(home=b_.home); b2_.cfg['sleeves']['bid'] = True; steps1(b2_, 2, plan=plb_)
    check('B1x-01c. a range buy placed again in its window (the exchange had cancelled the first) just before a crash: after the restart that same buy still rests, alone, '
          'and the range buy rests on it (B1: it was cancelled and placed a third time)',
          a_ and n_ and n_ != a_ and mopen('blbi', 'BUY') == [n_] and b2_.st['bid'].get('cid') == n_ and b2_.st['bid'].get('state') == 'resting', (a_, n_, mopen('blbi', 'BUY'), b2_.st['bid']))
sect('B1x-01', b1x_01)

# ---- B1 fix round: the new switches (live.safety, V006_SAFE, _doc_V0.11) and the new gate code
import gapaudit as GA1x
cx1x_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv1x_ = cx1x_.get('_doc_V0.11') or {}
LSW1X = dict(state_gen_hold=True, state_gen_hold_min=30, lost_sell_book=True)
check('B1x. the fix round\'s switches: live.safety (V006_SAFE, the safety page) with their defaults in config.example.json and explained in _doc_V0.11; gate code state_fallback registered',
      all(cx1x_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv1x_ for k_, v_ in LSW1X.items()) and 'state_fallback' in GA1x.GATES,
      [k_ for k_, v_ in LSW1X.items() if cx1x_['live']['safety'].get(k_) != v_])


# ======================================================================================================================================
# B2 (S0-02, S0-07, S0-11): one entry gate for every sleeve and the end of entry-only blocks, the daily order caps and the exits, and another
# copy of the bot on the account in warn mode. The same real executors against the mock CEX.IO; every amount is a mock value. Each check fails
# on V0.10 and passes on the fix; each switch off gives V0.10 back (checked too). Each section sets the halt mode itself (run_all: stop).
def bot2(safety=None, usd=80., btc=0., **cfg):
    mreset(usd=usd, btc=btc); b_ = bot1(safety=safety, **cfg); live1(b_); steps1(b_)
    if btc: b_.st['core']['btc'] = btc            # the books hold what the mock account holds (the reconciliation stays quiet)
    return b_
def mord(cid, side, q, p):
    o_ = dict(clientOrderId=cid, symbol='BTC-USD', side=side, orderType='Limit', amountCcy1=f'{q:.8f}', price=f'{p:.1f}', timeInForce='GTC', orderId=str(900 + len(MK.ST['orders'])),
              status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
    with MK.LK: MK.ST['orders'][cid] = o_
    return cid
def mstat(cid):
    with MK.LK: return (MK.ST['orders'].get(cid) or {}).get('status')
def kinds(b_): return [h['kind'] for h in b_.st['halts']]
def ok_rec(r_): return bool(r_) and r_.get('status') != 'rejected'


# ---- B2 / S0-02 (E01 + E33 + E34): the harvest stopped for good by an entry-only block that had ended; the kill switch did not stop it
def s02():
    b_ = bot2(); b_.st['halt_mode'] = 'entry'; hv_real(b_, 40.)
    b_.halt('balance', 'בדיקה: הספרים והבורסה לא תואמים'); steps1(b_, 1); h_ = b_.st['harvest']
    f1_ = (not mopen('blha', 'BUY'), h_.get('no_buy_code') if 'no_buy_code' in h_ else None, h_.get('no_buy'))
    check('S0-02f. while an entry-only block of mode entry holds, the harvest sends no new buy either (the same gate as the core)', f1_[0] and b_.blocked(entry=True, sleeve='core'), f1_)
    CLK[0] += 7200; steps1(b_, 2); h_ = b_.st['harvest']
    check('S0-02a. mode entry, 2 hours after the cause of a balance block was last seen: the block is removed (with a message), the harvest has no reason and its buy rests on the exchange '
          '(V0.10: the core bought again while the harvest stayed on "עצירה של החשבון" until the user pressed resume, and the block stayed listed)',
          'balance' not in kinds(b_) and h_.get('no_buy') is None and len(mopen('blha', 'BUY')) == 1 and any('חסימת הקניות הסתיימה' in e_['text'] for e_ in b_.st['events'][-12:]),
          (kinds(b_), h_.get('no_buy'), mopen('blha')))
    b_ = bot2(); b_.st['halt_mode'] = 'entry'; hv_real(b_, 40.)
    b_.st['halts'].append(dict(kind='kill', reason='מתג עצירה אוטומטי: בדיקה', t=clock(), last=clock(), entry_only=True)); steps1(b_, 1)
    g_ = b_._entry_gate('harvest', pauses=False, sync=False)
    check('S0-02b. a fresh kill-switch block stops the harvest\'s new buys too (code kill_switch), as it stops the core (V0.10: the core was blocked and the harvest placed a BUY)',
          not mopen('blha', 'BUY') and g_ and g_[0] == 'kill_switch' and b_.st['harvest'].get('no_buy') and b_.blocked(entry=True, sleeve='core'), (mopen('blha'), g_, b_.st['harvest'].get('no_buy')))
    b_.st['halts'] = [dict(kind='expect', reason='בדיקה', t=clock() - 7200, last=clock() - 7200, entry_only=True)]
    w_ = b_._entry_why('core')
    check('S0-02d. an entry-only expectation block that ended 2 hours ago is no reason any more: the gate is open and the skip text does not name the floor (V0.10: "רצפת הציפייה")',
          b_._entry_gate('core') is None and not b_.blocked(entry=True, sleeve='core') and 'רצפת הציפייה' not in w_, (w_, b_.st['halts']))
    # E33: a stop-mode expectation halt (live.safety.expect_lift, off by default: stop mode waits for the user)
    for on_ in (True, False):
        b_ = bot2(safety=dict(expect_lift=True) if on_ else None); b_.st['halt_mode'] = 'stop'; b_.st['started_at'] = clock() - 3 * 86400
        b_.halt('expect', 'בדיקה: מתחת לרצפת הציפייה', cancel=False); steps1(b_, 1); CLK[0] += 3700; steps1(b_, 1); g2_ = b_.st.get('guard') or {}
        if on_:
            check('S0-02c. live.safety.expect_lift on, stop mode: an expectation halt is lifted after an hour with the value above the warning line, with a message, and core entries are allowed (V0.10: it stayed for days)',
                  'expect' not in kinds(b_) and not b_.blocked(entry=True, sleeve='core') and g2_.get('ratio', 0) >= (g2_.get('warn_floor') or 9) and any('רצפת הציפייה: השווי מעל קו האזהרה' in e_['text'] for e_ in b_.st['events'][-8:]), (kinds(b_), g2_))
        else:
            check('S0-02g. expect_lift off (the default): the stop-mode expectation halt waits for the user, as in V0.10', 'expect' in kinds(b_) and b_.blocked(entry=True, sleeve='core'), kinds(b_))
    b_ = bot2(safety=dict(one_gate=False, prune_entry_halts=False)); b_.st['halt_mode'] = 'entry'; hv_real(b_, 40.)
    b_.halt('balance', 'בדיקה'); CLK[0] += 7200; steps1(b_, 2)
    check('S0-02e. switches live.safety.one_gate and prune_entry_halts off: V0.10 (the balance block that ended is still listed and keeps the harvest on "עצירה של החשבון", no buy)',
          'balance' in kinds(b_) and b_.st['harvest'].get('no_buy') == 'עצירה של החשבון' and not mopen('blha', 'BUY'), (kinds(b_), b_.st['harvest'].get('no_buy')))
    b_.st['halts'] = [dict(kind='kill', reason='מתג עצירה אוטומטי: בדיקה', t=clock(), last=clock(), entry_only=True)]; steps1(b_, 1)
    check('S0-02e2. ...and with only a fresh kill-switch block the harvest places its buy (V0.10)', len(mopen('blha', 'BUY')) == 1, mopen('blha'))
sect('S0-02', s02)


# ---- B2 / S0-07 (E23 + E24): the daily order caps and V7's de-risking sells, the exits, the harvest's take-profit sells, and a chase's re-prices
def s07():
    b_ = bot2(usd=40., btc=0.0012); d_ = b_._count_today(); b_.st['day'][d_] = 30; q_ = b_.last_quote
    rs_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.05, 1)); rb_ = b_._place('bid', 'sell', 0.0003, round(q_['ask'] * 1.06, 1))
    ry_ = b_._place('core', 'buy', 0.0003, round(q_['bid'] * .95, 1)); p_ = 'daycap' in b_.st['pauses']
    rs2_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.07, 1))
    check('S0-07a. 30 orders counted today: a core sell (V7 lowering exposure) and a range-buy exit still go out; a new buy is refused and pauses daycap; a sell placed under that pause still goes out '
          '(V0.10: both sells refused, and the pause held every order of every sleeve until midnight)', ok_rec(rs_) and ok_rec(rb_) and ry_ is None and p_ and ok_rec(rs2_), (rs_ and rs_.get('status'), rb_ and rb_.get('status'), ry_, b_.st['pauses']))
    b_.st['day'][d_] = 90; r9_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.08, 1))
    b_.cfg['safety']['daycap_sell_x'] = 0; r0_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.09, 1))
    check('S0-07e. sells keep a runaway cap of their own, daycap_sell_x (3) times the daily cap: the 91st order of the day, a sell, is refused; daycap_sell_x = 0 removes it', r9_ is None and ok_rec(r0_), (r9_, r0_ and r0_.get('status')))
    b_ = bot2(usd=40., btc=0.0006); hv_real(b_, 30.); d_ = b_._count_today(); b_.st.setdefault('hv_day', {})[d_] = 40; q_ = b_.last_quote
    rt_ = b_._place('harvest', 'sell', 0.0003, round(q_['ask'] * 1.02, 1)); rh_ = b_._place('harvest', 'buy', 0.0003, round(q_['bid'] * .98, 1))
    check('S0-07b. the harvest\'s cap of 40 reached: a lot\'s take-profit sell is placed, a new harvest buy is refused (hv_daycap) (V0.10: the sell was refused until midnight)', ok_rec(rt_) and rh_ is None, (rt_ and rt_.get('status'), rh_))
    for on_ in (True, False):
        if clock() % 86400 > 86400 - 900: CLK[0] += 1200          # (B4: the test clock is days ahead by now; these 14 steps must not cross 00:00 UTC, a new day of the cap)
        b_ = bot2(safety=None if on_ else dict(daycap_decisions=False), chase_max_hours=2.); d_ = b_._count_today(); b_.st['day'][d_] = 29
        with MK.LK: n0_ = len(MK.ST['sent'])
        b_._new_chase('core', 'buy', 0.0003)
        for _ in range(14):
            with MK.LK: MK.ST['px_fix'] += 25.
            steps1(b_, 1, dt=7.)
        with MK.LK: sent_ = [s_['clientOrderId'] for s_ in MK.ST['sent'][n0_:] if str(s_.get('clientOrderId') or '').startswith('blco')]
        with MK.LK: MK.ST['px_fix'] = 48500.
        if on_:
            check('S0-07c. one core chase that took the last slot of the day (29 -> 30) is re-priced as the price runs: 6 orders or more, the day\'s count goes up by exactly 1 and nothing pauses '
                  '(V0.10: every re-price counted, the first re-price hit the cap and the chase stood at a stale price with pause daycap)', len(sent_) >= 6 and b_.st['day'][d_] == 30 and 'daycap' not in b_.st['pauses'],
                  (len(sent_), b_.st['day'], b_.st['pauses']))
        else:
            check('S0-07d. switch live.safety.daycap_decisions off: V0.10 (one order, then the re-price is refused and pauses daycap)', len(sent_) == 1 and 'daycap' in b_.st['pauses'], (len(sent_), b_.st['day'], b_.st['pauses']))
    b_ = bot2(safety=dict(daycap_sells_free=False, daycap_decisions=False), usd=40., btc=0.0006); hv_real(b_, 30.); d_ = b_._count_today(); b_.st['day'][d_] = 30; b_.st.setdefault('hv_day', {})[d_] = 40; q_ = b_.last_quote
    rs_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.05, 1)); rt_ = b_._place('harvest', 'sell', 0.0003, round(q_['ask'] * 1.02, 1))
    check('S0-07f. switches live.safety.daycap_sells_free and daycap_decisions off: V0.10 (the core sell refused with pause daycap, the harvest take-profit refused)', rs_ is None and rt_ is None and 'daycap' in b_.st['pauses'], (rs_, rt_))
sect('S0-07', s07)


# ---- B2 / S0-11 (E36): another copy of the bot on the same account, in warn mode
def s11():
    b_ = bot2(btc=0.0006); b_.st['halt_mode'] = 'warn'; q_ = b_.last_quote
    ry_ = b_._place('core', 'buy', 0.0003, round(q_['bid'] * .95, 1)); rs_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.05, 1))
    b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
    hk_ = [(h['kind'], bool(h.get('entry_only'))) for h in b_.st['halts']]; bl_ = b_.blocked(entry=True, sleeve='core'); bx_ = b_.blocked()
    rs2_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.06, 1)); steps1(b_, 1)
    check('S0-11a. warn mode: another copy on the account blocks new buys (an entry-only twin block, the bot\'s resting buy cancelled), sells go on and its resting sell stays; '
          'the next step does not turn it into a warning (V0.10: a warning only, and both copies kept buying on one balance)',
          hk_ == [('twin', True)] and bl_ and not bx_ and ok_rec(rs2_) and kinds(b_) == ['twin'] and mstat(ry_['cid']) == 'CANCELLED' and mstat(rs_['cid']) == 'NEW',
          (hk_, bl_, bx_, kinds(b_), mstat(ry_['cid']), mstat(rs_['cid'])))
    r_ = b_.resume()
    check('S0-11c. "המשך מסחר" lifts it with no phrase (outside stop mode)', r_.get('ok') and not b_.st['halts'] and not b_.blocked(entry=True, sleeve='core'), (r_, kinds(b_)))
    # the other copy's orders: a NEW one keeps the block, the ones it left resting when it closed do not
    b_ = bot2(btc=0.0006); b_.st['halt_mode'] = 'warn'; q_ = b_.last_quote; CLK[0] += 200
    ca_ = mord(f'blha{int(CLK[0] * 1000)}11', 'SELL', 0.0002, round(q_['ask'] * 1.05, 1)); steps1(b_, 1); h1_ = kinds(b_)
    CLK[0] += 20 * 60; cb_ = mord(f'blco{int(CLK[0] * 1000)}12', 'BUY', 0.0002, round(q_['bid'] * .9, 1)); steps1(b_, 1)
    CLK[0] += 20 * 60; steps1(b_, 1); h2_ = kinds(b_)
    check('S0-11b. the other copy\'s orders (seen after this copy started) raise the block, and its NEW order 20 minutes later keeps it: 40 minutes after the first the block still holds; '
          'neither order is cancelled (V0.10 warn mode: no block at all)', h1_ == ['twin'] and h2_ == ['twin'] and mstat(ca_) == 'NEW' and mstat(cb_) == 'NEW', (h1_, h2_, mstat(ca_), mstat(cb_)))
    CLK[0] += 11 * 60; steps1(b_, 1)
    check('S0-11e. the other copy closed and left its orders resting (a take-profit sell): 31 minutes after its last new order the block ends by itself, the orders still rest',
          'twin' not in kinds(b_) and mstat(ca_) == 'NEW' and mstat(cb_) == 'NEW' and not b_.blocked(entry=True, sleeve='core'), (kinds(b_), mstat(ca_), mstat(cb_)))
    # this copy's own leftover from before its start, found while an entry-only twin block holds in warn mode, is still handled as stale (B2 fix
    # round: in mode entry the 9.9.5 rule of V0.10 holds again, see B2x-5a: such an order may as well be the other copy's, sent while this copy was down)
    fx_ = []
    for hm_ in ('warn',):
        b_ = bot2(); b_.st['halt_mode'] = hm_; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
        cl_ = mord(f'blco{int((b_._boot - 3600) * 1000)}37', 'BUY', 0.0002, round(b_.last_quote['bid'] * .9, 1)); b_._boot -= 2000; b_._twin_after -= 2000; steps1(b_, 2)
        fx_.append((hm_, mstat(cl_), cl_ in (b_.st.get('twin_ext') or []), [(h['kind'], bool(h.get('entry_only'))) for h in b_.st['halts']]))
        with MK.LK: MK.ST['orders'].pop(cl_, None)
    check('S0-11f. an order of this bot sent an hour before this copy started, found while an entry-only twin block holds in warn mode, is cancelled as stale and is not taken for '
          'the other copy\'s (the time rule of V0.10\'s warn mode), and the block holds', all(x_[1] == 'CANCELLED' and not x_[2] and x_[3] == [('twin', True)] for x_ in fx_), fx_)
    b_ = bot2(safety=dict(twin_entry_always=False)); b_.st['halt_mode'] = 'warn'; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
    check('S0-11d. switch live.safety.twin_entry_always off: V0.10 (warn mode: a warning only, no block)', not b_.st['halts'] and 'twin' in (b_.st.get('warnings') or {}) and not b_.blocked(entry=True, sleeve='core'), (kinds(b_), list(b_.st.get('warnings') or {})))
    b_.st['halts'] = [dict(kind='twin', reason='עותק', t=clock() - 60)]; b_.cfg['safety']['twin_entry_always'] = True; steps1(b_, 1)
    check('S0-11g. a twin halt stored by stop mode becomes an entry-only block in warn mode (not a warning)', [(h['kind'], bool(h.get('entry_only'))) for h in b_.st['halts']] == [('twin', True)], b_.st['halts'])
sect('S0-11', s11)

# ---- B2: the switches are in config.example.json (live.safety), explained in _doc_V0.11, and on the safety page (V006_SAFE)
cx2_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv2_ = cx2_.get('_doc_V0.11') or {}
LSW2 = dict(one_gate=True, prune_entry_halts=True, expect_lift=False, expect_lift_h=1.0, daycap_sells_free=True, daycap_sell_x=3.0, daycap_decisions=True, twin_entry_always=True)
check('B2. the new switches: live.safety (V006_SAFE, the safety page) with their defaults in config.example.json and explained in _doc_V0.11; the gate codes kill_switch, halt_entry registered',
      all(cx2_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv2_ for k_, v_ in LSW2.items()) and 'kill_switch' in GA1.GATES and 'halt_entry' in GA1.GATES,
      [k_ for k_, v_ in LSW2.items() if cx2_['live']['safety'].get(k_) != v_ or ('live.safety.' + k_) not in dv2_])


# ---- B2 fix round: what an adversarial check of B2 found. Each check fails on B2 as it was and passes on the fix; each new switch off gives B2
# (and V0.10) back. The same executors and mock; mock amounts only.
def hk2(b_): return [(h['kind'], bool(h.get('entry_only'))) for h in b_.st['halts']]
def bid_exit2(safety=None, btc=0.0008, lot=0.0008):
    """a range-buy lot whose hold ended (it exits by a sell chase), warn mode"""
    b_ = bot2(safety=safety, btc=btc, chase_max_hours=2.); b_.st['halt_mode'] = 'warn'; b_.cfg['sleeves']['bid'] = True
    b_.st['core']['btc'] = 0.; b_.st['bid'] = dict(state='holding', lot=lot, exit_at=clock() - 1, last_window='w', window='w', entry=48000., level=48000., hold_days=2)
    return b_
def bisells():
    with MK.LK: return [(o['clientOrderId'], o['status']) for o in MK.ST['orders'].values() if str(o['clientOrderId']).startswith('blbi') and o['side'] == 'SELL']


# B2x-1 (live.safety.keep_sell_chases): an entry-only block dropped every chase, the sells' too: the exit's resting sell was orphaned and a second sell
# for the same BTC was refused again and again (S0-11 brought this to warn mode; mode entry and the kill switch had it since V0.06)
def b2x_1():
    res_ = {}
    for on_ in (True, False):
        b_ = bid_exit2(safety=None if on_ else dict(keep_sell_chases=False))
        for _ in range(4):
            steps1(b_, 1, dt=2.)
            if mopen('blbi', 'SELL'): break
        s0_ = mopen('blbi', 'SELL'); b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)'); kept_ = b_._chase_of('bid') is not None
        with MK.LK: MK.ST['px_fix'] = 47900.
        pl_ = dict(PLAN1, px=47900.)
        for _ in range(20): steps1(b_, 1, dt=30., plan=pl_)
        with MK.LK: MK.ST['px_fix'] = 48500.
        ch_ = b_._chase_of('bid'); so_ = bisells()
        res_[on_] = dict(s0=len(s0_), kept=kept_, rej=sum(1 for x_ in so_ if x_[1] == 'REJECTED'), open=mopen('blbi', 'SELL'), cid=(ch_ or {}).get('cid'), halts=hk2(b_))
    a_ = res_[True]
    check('B2x-1a. warn mode, a range-buy exit resting when another copy is found, the price falls for 10 minutes: the exit\'s chase stays and re-prices its one sell, no sell is refused '
          '(B2: the chase was dropped, its sell orphaned, and a second sell for the same BTC refused 16 times in 10 minutes, with a push message each and the kill switch)',
          a_['s0'] == 1 and a_['kept'] and a_['rej'] == 0 and len(a_['open']) == 1 and a_['open'] == [a_['cid']], a_)
    o_ = res_[False]
    check('B2x-1b. switch live.safety.keep_sell_chases off: B2 and V0.10 (the chase dropped, the sells that follow refused)', not o_['kept'] and o_['rej'] >= 3, o_)
    # the core's sell (V7 lowering exposure) under the kill switch's cancel: its chase stays, the buy's chase goes (its order cancelled, the core asked again)
    b_ = bot2(btc=0.0008, chase_max_hours=2.); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.; b_.st['bid'].update(state='exiting', lot=0.0008)
    b_._new_chase('core', 'buy', 0.0003); b_._new_chase('bid', 'sell', 0.0008); steps1(b_, 1, dt=2.); b_.st['core']['pending'] = False
    ob_ = (b_._chase_of('core') or {}).get('cid'); os_ = (b_._chase_of('bid') or {}).get('cid')
    b_._cancel_all_bot('מתג עצירה אוטומטי (בדיקה)', keep=lambda r: r.get('side') == 'sell'); ck_ = [(c_['sleeve'], c_['side']) for c_ in b_.st['chases'].values()]
    s1_ = (mstat(ob_), mstat(os_), bool(b_.st['core'].get('pending'))); r_ = b_.cancel_all_bot_orders('יציאה (בדיקה)')
    check('B2x-1c. the cancel of an entry-only block (here the kill switch\'s): the sell\'s chase and its order stay, the buy\'s chase goes (its order cancelled, the core asked again when '
          'buys are allowed); the orderly exit still cancels the chased sell and drops its chase (V0.10)', ob_ and os_ and ck_ == [('bid', 'sell')] and s1_ == ('CANCELLED', 'NEW', True)
          and not b_.st['chases'] and mstat(os_) == 'CANCELLED', (ck_, s1_, list(b_.st['chases']), mstat(os_)))
    # V7's de-risking sell of the core: the chase stays, and the core is not asked again (which would cancel the sell and start its wait again)
    b_ = bot2(btc=0.0012); b_.st['halt_mode'] = 'warn'; b_._new_chase('core', 'sell', 0.0006); steps1(b_, 1, dt=2.); b_.st['core']['pending'] = False
    c0_ = (b_._chase_of('core') or {}).get('cid'); b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)'); steps1(b_, 3, dt=5.)
    with MK.LK: rj_ = [x_['clientOrderId'] for x_ in MK.ST['orders'].values() if str(x_['clientOrderId']).startswith('blco') and x_['status'] == 'REJECTED']
    check('B2x-1d. a core sell chase (V7 lowering exposure) when another copy is found in warn mode: the chase and its sell stay, the core is not asked again, nothing is refused '
          '(B2: the chase dropped and core.pending set: a new sell for the same BTC, refused)', c0_ and b_._chase_of('core') is not None and mstat(c0_) == 'NEW' and not b_.st['core'].get('pending')
          and not rj_, (c0_, list(b_.st['chases']), b_.st['core'].get('pending'), rj_))
sect('B2x-1', b2x_1)


# B2x-2 (live.safety.manual_sell_free): a manual sell from the page was refused by any stored block of a stopping kind, entry-only too (S0-11 keeps one
# in warn mode, refreshed by every new order of the other copy); with prune_entry_halts off, even after the block had ended
def b2x_2():
    b_ = bot2(btc=0.0006); b_.st['halt_mode'] = 'warn'; q_ = b_.last_quote; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
    r1_ = b_.manual_order('sell', 'limit', btc=0.0003, price=round(q_['ask'] * 1.05, 1)); r2_ = b_.manual_order('sell', 'market', btc=0.00025)
    r3_ = b_.manual_order('buy', 'limit', usd=15., price=round(q_['bid'] * .9, 1))
    check('B2x-2a. warn mode, another copy found (an entry-only twin block): a manual sell from the page goes out (limit and market); a manual buy is refused while the block holds, '
          'saying that a sell is allowed (B2: both sells refused with "המסחר עצור")', hk2(b_) == [('twin', True)] and r1_.get('ok') and r2_.get('ok') and r3_.get('ok') is False and 'מכירה מותרת' in str(r3_.get('error')),
          (hk2(b_), r1_, r2_, r3_))
    b_ = bot2(safety=dict(prune_entry_halts=False), btc=0.0006); b_.st['halt_mode'] = 'warn'; q_ = b_.last_quote; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
    CLK[0] += 1900; steps1(b_, 1)
    r4_ = b_.manual_order('buy', 'limit', usd=15., price=round(q_['bid'] * .9, 1)); r5_ = b_.manual_order('sell', 'limit', btc=0.0003, price=round(q_['ask'] * 1.05, 1))
    check('B2x-2b. with prune_entry_halts off the block stays listed after it ended (32 minutes without a new order): manual orders, a buy too, go out (B2: every manual order refused until "המשך מסחר")',
          hk2(b_) == [('twin', True)] and r4_.get('ok') and r5_.get('ok'), (hk2(b_), r4_, r5_))
    b_ = bot2(btc=0.0006); b_.st['halt_mode'] = 'stop'; q_ = b_.last_quote; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
    r6_ = b_.manual_order('sell', 'limit', btc=0.0003, price=round(q_['ask'] * 1.05, 1))
    b_ = bot2(safety=dict(manual_sell_free=False), btc=0.0006); b_.st['halt_mode'] = 'warn'; q_ = b_.last_quote; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
    r7_ = b_.manual_order('sell', 'limit', btc=0.0003, price=round(q_['ask'] * 1.05, 1))
    check('B2x-2c. a halt that stops everything (stop mode) still refuses a manual sell; switch live.safety.manual_sell_free off: B2 and V0.10 (refused under the entry-only block)',
          r6_.get('ok') is False and r7_.get('ok') is False and 'המסחר עצור' in str(r7_.get('error')), (r6_, r7_))
sect('B2x-2', b2x_2)


# B2x-3 (live.safety.daycap_sell_rejects): sells past the daily cap (S0-07) let a loop of refused sells run up to 90 a day (V0.10: 30), a push message each
def b2x_3():
    rr_ = {}
    for on_ in (True, False):
        b_ = bot2(safety=None if on_ else dict(daycap_sell_rejects=False), usd=40., btc=0.0006); d_ = b_._count_today(); q_ = b_.last_quote
        rj_ = [b_._place('bid', 'sell', 0.002, round(q_['ask'] * (1.05 + i_ * .001), 1)) for i_ in range(30)]          # more BTC than the account holds: refused
        b_.st['day'][d_] = 0                                                                                             # (the order count alone would allow anything now)
        r31_ = b_._place('bid', 'sell', 0.0003, round(q_['ask'] * 1.1, 1)); rf_ = b_._place('core', 'sell', 0.00021, round(q_['ask'] * 1.11, 1), force=True)
        rh_ = b_._place('harvest', 'sell', 0.00021, round(q_['ask'] * 1.12, 1)); rb_ = b_._place('core', 'buy', 0.0003, round(q_['bid'] * .9, 1))
        rr_[on_] = dict(nrej=sum(1 for r_ in rj_ if r_ and r_['status'] == 'rejected'), r31=r31_ and r31_['status'], rf=rf_ and rf_['status'], rh=rh_ and rh_['status'], rb=rb_ and rb_['status'], rs=b_.st.get('rej_sells'))
    a_ = rr_[True]
    check('B2x-3a. 30 sells refused by the exchange today: the next sell is refused until midnight (V0.10\'s bound on refusals), a forced sell still goes out, the harvest\'s sells have their own '
          'count, buys are not touched (B2: the 31st went out, and on up to 90)', a_['nrej'] == 30 and a_['r31'] is None and a_['rf'] == 'open' and a_['rh'] == 'open' and a_['rb'] == 'open', a_)
    check('B2x-3b. switch live.safety.daycap_sell_rejects off: B2 (the 31st sell goes out)', rr_[False]['nrej'] == 30 and rr_[False]['r31'] == 'open', rr_[False])
    # the loop itself: the books hold a range-buy lot of 0.0008 BTC, the account 0.0002 (every exit sell refused; warn mode trades on)
    ll_ = {}
    for on_ in (True, False):
        CLK[0] = (int(CLK[0] // 86400) + 1) * 86400 + 60.          # (just after midnight UTC: the bound is per day, and a run that crossed midnight counted two days' refusals)
        b_ = bid_exit2(safety=dict(exit_backoff=False) if on_ else dict(daycap_sell_rejects=False, exit_backoff=False), btc=0.0002); n0_ = len(NOTES); d_ = b_._count_today()
        for _ in range(60): steps1(b_, 1, dt=30.)
        so_ = bisells(); ll_[on_] = dict(rej=sum(1 for x_ in so_ if x_[1] == 'REJECTED'), pushes=len(NOTES) - n0_, rs=b_.st.get('rej_sells'))
    check('B2x-3c. a range-buy exit the exchange refuses every time, 30 minutes of steps: at most 30 refused sells, then it waits for midnight (switch off, B2: more than 30, on to 90 a day)',
          0 < ll_[True]['rej'] <= 30 and ll_[False]['rej'] > 30, ll_)
sect('B2x-3', b2x_3)


# B2x-4 (live.safety.daycap_decisions): a chase's re-sends after the exchange refused its order were neither counted nor capped, so with the kill switch off
# nothing bounded them (V0.10: 30 a day). Post-only refusals are made here by hand (the mock answers postOnly with HTTP 422)
def b2x_4():
    rr_ = {}
    for nm_, sf_ in (('on', dict(kill_switch=False)), ('off', dict(kill_switch=False, daycap_decisions=False))):
        if clock() % 86400 > 86400 - 900: CLK[0] += 1200          # (the 40 steps must not cross 00:00 UTC, a new day of the cap)
        b_ = bot2(safety=sf_, chase_max_hours=2.); d_ = b_._count_today(); n0_ = int(b_.st['day'].get(d_, 0))
        with MK.LK: k0_ = len(MK.ST['sent'])
        k_ = b_._new_chase('core', 'buy', 0.0003); steps1(b_, 1, dt=2.)
        for _ in range(40):
            ch_ = b_.st['chases'].get(k_)
            if not ch_: break
            r_ = b_.st['orders'].get(ch_.get('cid') or '')
            if r_ and not r_.get('final'):
                r_.update(status='rejected', final=True, post_only=True, note='post-only order would take liquidity')
                with MK.LK:
                    if r_['cid'] in MK.ST['orders']: MK.ST['orders'][r_['cid']]['status'] = 'CANCELLED'
            steps1(b_, 1, dt=2.)
        with MK.LK: sent_ = [s_['clientOrderId'] for s_ in MK.ST['sent'][k0_:] if str(s_.get('clientOrderId') or '').startswith('blco')]
        rr_[nm_] = dict(sent=len(sent_), n0=n0_, day=b_.st['day'].get(d_), pauses=list(b_.st['pauses']))
    check('B2x-4. a chase whose every order the exchange refuses as post-only (kill switch off): each re-send after a refusal counts, so the daily cap stops it at 30 with pause daycap, as V0.10 '
          '(daycap_decisions off) does (B2: 41 orders in 40 steps, counted once, no bound)', rr_['on']['sent'] == 30 - rr_['on']['n0'] and rr_['on']['day'] == 30 and 'daycap' in rr_['on']['pauses']
          and rr_['off']['sent'] == 30 - rr_['off']['n0'] and rr_['off']['day'] == 30, rr_)
    # a refusal that is not post-only (the chase stops after 3): each of its 3 orders counts, as in V0.10
    b_ = bot2(safety=dict(kill_switch=False), chase_max_hours=2.); d_ = b_._count_today(); n0_ = int(b_.st['day'].get(d_, 0))
    k_ = b_._new_chase('core', 'buy', 0.0003); steps1(b_, 1, dt=2.); nn_ = []
    for _ in range(6):
        ch_ = b_.st['chases'].get(k_)
        if not ch_: break
        r_ = b_.st['orders'].get(ch_.get('cid') or '')
        if r_ and not r_.get('final'):
            r_.update(status='rejected', final=True, note='Insufficient funds')
            with MK.LK:
                if r_['cid'] in MK.ST['orders']: MK.ST['orders'][r_['cid']]['status'] = 'CANCELLED'
        steps1(b_, 1, dt=2.); nn_.append(int(b_.st['day'].get(d_, 0)) - n0_)
    check('B2x-4b. a chase whose orders the exchange refuses (not post-only): its 3 orders count 3 against the daily cap before it stops (B2: counted once)', k_ not in b_.st['chases'] and nn_ and nn_[-1] == 3, nn_)
sect('B2x-4', b2x_4)


# B2x-5 (live.safety.twin_entry_always): the time rule for the bot's own prefix only in warn mode (B2 applied it in mode entry too), and stop mode turns a
# stored entry-only twin block into its halt when the other copy is seen again
def b2x_5():
    fx_ = []
    for hm_ in ('entry', 'warn'):
        b_ = bot2(); b_.st['halt_mode'] = hm_; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)')
        cl_ = mord(f'blco{int((b_._boot - 3600) * 1000)}51', 'BUY', 0.0002, round(b_.last_quote['bid'] * .9, 1)); b_._boot -= 2000; b_._twin_after -= 2000; steps1(b_, 2)
        fx_.append((hm_, mstat(cl_), cl_ in (b_.st.get('twin_ext') or []), hk2(b_)))
        with MK.LK: MK.ST['orders'].pop(cl_, None)
    check('B2x-5a. mode entry, a twin block stored and this copy started again: an order of the bot\'s prefix sent while it was down (it may be the other copy\'s) is left alone, as in V0.10 '
          '(9.9.5: nothing is cancelled while a twin halt holds); in warn mode it is stale, as in V0.10\'s warn mode (B2: cancelled in mode entry too)',
          fx_[0][1] == 'NEW' and fx_[0][2] and fx_[1][1] == 'CANCELLED' and not fx_[1][2] and all(x_[3] == [('twin', True)] for x_ in fx_), fx_)
    rr_ = {}
    for on_ in (True, False):
        b_ = bot2(safety=None if on_ else dict(twin_entry_always=False), btc=0.0006); b_.st['halt_mode'] = 'warn' if on_ else 'entry'; q_ = b_.last_quote
        rs_ = b_._place('core', 'sell', 0.0003, round(q_['ask'] * 1.05, 1)); b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)'); h0_ = hk2(b_)
        b_.st['halt_mode'] = 'stop'; CLK[0] += 300; cb_ = mord(f'blco{int(CLK[0] * 1000)}52', 'BUY', 0.0002, round(q_['bid'] * .9, 1)); steps1(b_, 1)
        rr_[on_] = dict(h0=h0_, h1=hk2(b_), own=mstat(rs_['cid']), twin=mstat(cb_), blocked=b_.blocked())
        with MK.LK: MK.ST['orders'].pop(cb_, None)
    check('B2x-5b. a twin block made in warn mode, then stop mode: a NEW order of the other copy turns it into the stop-mode halt (everything stops, this copy\'s own sell cancelled, the copy\'s '
          'order left alone), as V0.10\'s stop mode did with the same evidence (B2: it stayed a buy block)', rr_[True]['h0'] == [('twin', True)] and rr_[True]['h1'] == [('twin', False)]
          and rr_[True]['own'] == 'CANCELLED' and rr_[True]['twin'] == 'NEW' and rr_[True]['blocked'], rr_[True])
    check('B2x-5c. switch live.safety.twin_entry_always off: V0.10 (a block of mode entry stays a buy block in stop mode)', rr_[False]['h1'] == [('twin', True)] and not rr_[False]['blocked'], rr_[False])
    b_ = bot2(); b_.st['halt_mode'] = 'warn'; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)'); b_.st['halt_mode'] = 'stop'; b_.halt('twin', 'עותק על המחשב הזה (בדיקה)'); h2_ = hk2(b_)
    b_ = bot2(); b_.st['halt_mode'] = 'warn'; b_.halt('twin', 'עותק נוסף של הבוט (בדיקה)'); b_.st['halt_mode'] = 'stop'
    cl_ = mord(f'blco{int((b_._boot - 3600) * 1000)}53', 'BUY', 0.0002, round(b_.last_quote['bid'] * .9, 1)); b_._boot -= 2000; b_._twin_after -= 2000; steps1(b_, 2); h3_ = (hk2(b_), mstat(cl_))
    with MK.LK: MK.ST['orders'].pop(cl_, None)
    check('B2x-5d. stop mode: the engine\'s twins check (halt twin) turns the stored block into the halt too; an order sent before this copy started is no such evidence (the block stays, '
          'the order is left alone as while any twin halt holds)', h2_ == [('twin', False)] and h3_ == ([('twin', True)], 'NEW'), (h2_, h3_))
sect('B2x-5', b2x_5)

# ---- B2 fix round: the new switches (live.safety, V006_SAFE, _doc_V0.11)
LSW2x = dict(keep_sell_chases=True, manual_sell_free=True, daycap_sell_rejects=True)
check('B2x. the new switches: live.safety (V006_SAFE, the safety page) with their defaults in config.example.json and explained in _doc_V0.11',
      all(cx2_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv2_ for k_, v_ in LSW2x.items()),
      [k_ for k_, v_ in LSW2x.items() if cx2_['live']['safety'].get(k_) != v_ or ('live.safety.' + k_) not in dv2_])


# ======================================================================================================================================
# B3 (S0-03, S0-04, S0-08): the manual lot through a mode change and the emergency sale, max_order_usd under the exchange minimum, and sizes
# under the minimum (the harvest's lot at the ask with the fee, the depth split, a sleeve too small for the account, a refused range buy). The
# same real executors against the mock CEX.IO; every amount is a mock value. Each check fails on V0.10 and passes on the fix; each switch off
# gives V0.10 back (checked too). Each section sets the halt mode itself (run_all: stop).
import glob as _glob
def blk3(b_, code=None):
    out_ = []
    for p_ in _glob.glob(f'{b_.dir}/blocks/*.jsonl'):
        with open(p_, encoding='utf-8') as f_: out_ += [json.loads(l_) for l_ in f_ if l_.strip()]
    return [x_ for x_ in out_ if code is None or x_.get('code') == code]
def msent3(pre):
    with MK.LK: return [s_['clientOrderId'] for s_ in MK.ST['sent'] if str(s_.get('clientOrderId') or '').startswith(pre)]
def rc3(b_): return b_.st.get('reconcile') or {}
def manual3(safety=None):
    """mock 40$ and 0.0006 BTC; the books: core 0.0003 + the user's manual lot 0.0003 (kept, bought on the bot's page)"""
    b_ = bot2(safety=safety, usd=40., btc=0.0006); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.0003; b_.st['manual'] = dict(lot=0.0003, keep=0.0003); steps1(b_, 1); return b_
def near3(a_, b_, tol=1e-9): return a_ is not None and b_ is not None and abs(float(a_) - float(b_)) <= tol


# ---- B3 / S0-03 (E12 + E13): the manual lot through a mode change and the emergency sale
def s03():
    b_ = manual3(None); ok0_ = rec_ok(b_); b_.set_mode('off'); steps1(b_, 1); live1(b_); steps1(b_, 3); r_ = rc3(b_)
    check('S0-03a. off -> live with the user\'s kept manual lot: the books equal the exchange (0.0006), the manual lot and its keep stay 0.0003 and the core holds the rest, no balance block '
          '(V0.10: core = all the BTC plus the manual lot, books 0.0009 against 0.0006 and a balance block for good)',
          ok0_ and near3(r_.get('books_btc'), 0.0006) and r_.get('ok') and near3(b_.st['manual']['lot'], 0.0003) and near3(b_.st['manual']['keep'], 0.0003) and near3(b_.st['core']['btc'], 0.0003) and 'balance' not in kinds(b_),
          (r_, b_.st['manual'], b_.st['core']['btc'], kinds(b_)))
    b_ = manual3(None); s_ = b_.set_mode('shadow'); steps1(b_, 1); sh_ = (dict(b_.st['manual']), b_.st['core']['btc'], dict(b_.st.get('manual_live') or {}))
    live1(b_); steps1(b_, 3); r_ = rc3(b_)
    check('S0-03b. live -> shadow -> live: the shadow copy does not count the manual lot twice, the live one waits aside and comes back: manual 0.0003 kept, core 0.0003, books = exchange',
          s_.get('ok') and near3(sh_[0].get('lot'), 0.0003) and near3(sh_[1], 0.0003) and near3(sh_[2].get('keep'), 0.0003) and 'manual_live' not in b_.st
          and near3(b_.st['manual']['lot'], 0.0003) and near3(b_.st['manual']['keep'], 0.0003) and near3(b_.st['core']['btc'], 0.0003) and r_.get('ok'), (s_, sh_, b_.st['manual'], r_))
    b_ = manual3(None); b_.st['manual'] = dict(lot=0.0009, keep=0.0009); b_.set_mode('off'); live1(b_); steps1(b_, 2); r_ = rc3(b_)
    check('S0-03f. a stale manual lot bigger than the exchange holds is capped by it at the next start (0.0009 -> 0.0006, the core 0), the books equal the exchange',
          near3(b_.st['manual']['lot'], 0.0006) and b_.st['manual']['keep'] <= b_.st['manual']['lot'] + 1e-12 and near3(b_.st['core']['btc'], 0.) and r_.get('ok'), (b_.st['manual'], b_.st['core']['btc'], r_))
    b_ = manual3(None); b_.st['lab']['lots'] = {'r1': 0.0001}; l_ = b_.liquidate('מכור הכול'); b_.st.pop('liq_pending', None); steps1(b_, 4); r_ = rc3(b_)
    check('S0-03c. "sell everything": the exchange holds 0 BTC and so do the books: the manual lot is 0 (keep 0) and the lab\'s lots are gone, the reconciliation is ok '
          '(V0.10: the 0.0003 manual lot stayed in the books, a mismatch for good)',
          l_.get('ok') and mbtc() < 1e-9 and near3(b_.st['manual']['lot'], 0.) and near3(b_.st['manual'].get('keep'), 0.) and b_.st['lab'].get('lots') == {} and r_.get('ok'), (l_, mbtc(), b_.st['manual'], b_.st['lab'], r_))
    b_ = bot2(usd=40., btc=0.0006); b_.st['halt_mode'] = 'entry'; b_.st['manual'] = dict(lot=0., keep=0.); q_ = b_.last_quote
    w_ = mord('web4471', 'SELL', 0.0001, round(q_['ask'] * 1.5, 1)); steps1(b_, 2); ex_ = (b_.st['orders'].get(w_) or {}).get('external')
    l_ = b_.liquidate('מכור הכול'); b_.st.pop('liq_pending', None); steps1(b_, 4); r_ = rc3(b_); st_ = mstat(w_)
    check('S0-03d. a website sell holding 0.0001 BTC is kept by the emergency sale; that BTC is the manual lot afterwards, so the books equal the exchange '
          '(V0.10: the core was zeroed and the held BTC was in no book: books 0 against 0.0001)', ex_ and st_ == 'NEW' and near3(mbtc(), 0.0001) and near3(b_.st['manual']['lot'], 0.0001) and r_.get('ok'),
          (ex_, st_, mbtc(), b_.st['manual'], r_))
    b_ = manual3(dict(manual_reset=False)); b_.set_mode('off'); live1(b_); steps1(b_, 3); r1_ = rc3(b_)
    b_ = manual3(dict(manual_reset=False)); b_.liquidate('מכור הכול'); b_.st.pop('liq_pending', None); steps1(b_, 4); r2_ = rc3(b_)
    check('S0-03e. switch live.safety.manual_reset off: V0.10 (off -> live books 0.0009 against 0.0006; after "sell everything" the manual lot stays and the reconciliation is not ok)',
          near3(r1_.get('books_btc'), 0.0009) and not r1_.get('ok') and near3(b_.st['manual']['lot'], 0.0003) and not r2_.get('ok'), (r1_, b_.st['manual'], r2_))
sect('S0-03', s03)


# ---- B3 / S0-04 (E05): max_order_usd under the exchange minimum (mock minimum 10$)
def s04():
    b_ = bot2(usd=80., btc=0.0012, max_order_usd=9.); b_.st['pauses'] = {}; q_ = b_.last_quote
    # (B3 fix round: 0.0005 BTC, so the rest after one minimum order is itself over the minimum; a smaller rest goes out with it: B3x-4)
    # (stage 2: the forced exit is 0.0006 for the same reason. With 0.0003 that later rule sent it whole too, and a cut of forced exits went unnoticed)
    rt_ = b_._place('harvest', 'sell', 0.0005, round(q_['ask'] * 1.01, 1)); rf_ = b_._place('swing', 'sell', 0.0006, round(q_['bid'] * .99, 1), force=True)
    ry_ = b_._place('core', 'buy', 0.0003, round(q_['bid'] * .95, 1))
    check('S0-04a. cap 9$ under the 10$ minimum: a take-profit sell goes out as one minimum order (>= 10$), a forced exit goes out whole (0.0006), a buy keeps the user\'s cap (refused) '
          '(V0.10: both sells refused as under the minimum on every step, stops and V7\'s de-risking sells included)',
          ok_rec(rt_) and float(rt_['qty']) * float(rt_['price']) >= 10. and float(rt_['qty']) < 0.00025 and ok_rec(rf_) and near3(rf_['qty'], 0.0006) and ry_ is None,
          (rt_ and (rt_['qty'], rt_['price'], rt_.get('status')), rf_ and (rf_['qty'], rf_.get('status')), ry_))
    d0_ = b_.dial(); r1_ = b_.set_risk(max_order_usd=1.); r2_ = b_.set_risk(risk_dial=.5, max_order_usd=5.); c_ = (b_.cfg.get('max_order_usd'), b_.dial())
    r3_ = b_.set_risk(max_order_usd=0.); r5_ = b_.set_risk(max_order_usd=10.2); r4_ = b_.set_risk(max_order_usd=20.)
    check('S0-04b. set_risk refuses a cap under the minimum (1$, 5$) with the minimum in the answer, before anything changes (the dial sent with it is not applied); 0 (no cap), 10.20$ and 20$ are taken',
          r1_.get('ok') is False and '10.20' in str(r1_.get('error')) and r2_.get('ok') is False and c_ == (9., d0_) and r3_.get('ok') and r5_.get('ok') and r4_.get('ok') and b_.cfg.get('max_order_usd') == 20.,
          (r1_, r2_, c_, r3_.get('ok'), r5_.get('ok'), r4_.get('ok')))
    for on_ in (True, False):
        b_ = bot2(safety=None if on_ else dict(cap_min_floor=False), usd=80., max_order_usd=12.); hv_real(b_, 30.); n0_ = len(msent3('blha')); steps1(b_, 8, dt=10.); n_ = len(msent3('blha')) - n0_
        if on_:
            check('S0-04c. the harvest under a binding cap (12$, its lot 15$): one buy rests for 8 steps (V0.10 cancelled it and sent it again every other step: 4 buys in 8 steps)', n_ == 1 and len(mopen('blha', 'BUY')) == 1, (n_, mopen('blha')))
        else: hc_ = n_
    b_ = bot2(safety=dict(cap_min_floor=False), usd=80., btc=0.0006, max_order_usd=9.); b_.st['pauses'] = {}; q_ = b_.last_quote
    rt_ = b_._place('harvest', 'sell', 0.0003, round(q_['ask'] * 1.01, 1)); rf_ = b_._place('swing', 'sell', 0.0003, round(q_['bid'] * .99, 1), force=True); r1_ = b_.set_risk(max_order_usd=1.)
    check('S0-04d. switch live.safety.cap_min_floor off: V0.10 (both sells refused, set_risk takes 1$, the harvest\'s buy re-sent under the cap)', rt_ is None and rf_ is None and r1_.get('ok') and hc_ > 1, (rt_, rf_, r1_.get('ok'), hc_))
sect('S0-04', s04)


# ---- B3 / S0-08 (E04 + E06 + E09 + E10 + E26): sizes under the exchange minimum, sleeves dormant in silence, a refused range buy
def s08():
    LOT3 = lambda: [dict(id=1, t=clock(), q=0.0003, ent=48500. * 1.03, lv=48500. * 1.03, tp=60000., amt=15., vol=.02)]
    b_ = bot2(usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; hv_real(b_, 10.02, lots=LOT3()); b_.st['harvest']['real']['budget_in'] = 25.; steps1(b_, 3); h_ = b_.st['harvest']
    bl_ = [x_['code'] for x_ in blk3(b_) if x_.get('sleeve') == 'harvest' and x_.get('side') == 'buy']
    check('S0-08a. the harvest\'s cash (10.02$) covers the minimum at the mid but its order at the ask with the fee is 9.99$: typed as no cash for a lot (hv_no_cash), recorded dormant, no exch_min line '
          '(V0.10: "the lot is under the minimum" as exch_min every step, money the release never saw)', h_.get('no_buy_code') == 'hv_no_cash' and 'hv_no_cash' in bl_ and 'exch_min' not in bl_
          and (b_.st.get('dormant') or {}).get('harvest') and not mopen('blha', 'BUY') and 'harvest' in (b_.status.get('dormant') or {}), (h_.get('no_buy'), h_.get('no_buy_code'), bl_, b_.st.get('dormant')))
    d0_ = 'harvest' in (b_.st.get('dormant') or {}); hv_real(b_, 10.10, lots=LOT3()); b_.st['harvest']['real']['budget_in'] = 25.; n0_ = len(msent3('blha'))
    steps1(b_, 1); ob_ = [c_ for c_ in msent3('blha')[n0_:] if (b_.st['orders'].get(c_) or {}).get('side') == 'buy']; r_ = b_.st['orders'].get(ob_[0]) if ob_ else {}
    check('S0-08a2. ...with 10.10$ the same lot is sent (one BUY of at least 10$) and the dormant record goes', d0_ and len(ob_) == 1 and r_.get('side') == 'buy' and float(r_['qty']) * float(r_['price']) >= 10.
          and b_.st['harvest'].get('no_buy_code') != 'hv_no_cash' and 'harvest' not in (b_.st.get('dormant') or {}), (ob_, r_ and (r_.get('qty'), r_.get('price')), b_.st['harvest'].get('no_buy'), b_.st.get('dormant')))
    b_ = bot2(usd=80., exec_split=True); b_.st['halt_mode'] = 'entry'
    b_.venue.learned['baseMin'] = 0.00026; b_.venue.learned['baseMin_t'] = time.time(); b_.venue._lim = None; b_.depth_fn = lambda side: 0.0002
    r_ = b_._place('core', 'buy', 0.000516, b_.last_quote['bid'])
    check('S0-08b. the depth split with a learned minimum (0.00026 BTC, 12.61$): a 25$ core buy is sent whole, not cut to a 12.51$ slice under the minimum (V0.10: refused every time)',
          ok_rec(r_) and near3(r_['qty'], 0.000516), r_ and (r_.get('qty'), r_.get('status')))
    b_ = bot2(usd=45., lab_rules=['r1']); b_.st['halt_mode'] = 'entry'; b_.cfg['sleeves']['lab'] = True; pl_ = dict(PLAN1, lab=[dict(id='r1', target=1.)]); steps1(b_, 3, plan=pl_)
    dl_ = blk3(b_, 'sleeve_dormant'); d1_ = dict((b_.st.get('dormant') or {}).get('lab') or {}); sd_ = dict(b_.status.get('dormant') or {})
    with MK.LK: MK.ST['bal']['USD'] = 300.
    steps1(b_, 3, plan=pl_)
    check('S0-08c. a lab rule at 100% on a 45$ account (its share 4.50$): dormant on the page and one sleeve_dormant line, no order; with 300$ the lab trades and the record goes '
          '(V0.10: nothing traded and nothing said so)', d1_.get('want') == 4.5 and d1_.get('min') == 10. and len(dl_) == 1 and 'lab' in sd_ and 'lab' not in (b_.st.get('dormant') or {}) and len(msent3('blla')) >= 1,
          (d1_, len(dl_), sd_, b_.st.get('dormant'), msent3('blla')))
    w_ = time.strftime('%Y-%m-%dT%H:00:00', time.gmtime(clock()))
    plb_ = dict(PLAN1, twin=dict(value=80., capital=80., core_target=0., decision_day='2099-01-01', bid=dict(state=1, placed=w_, level=48000., notional=20., hold_days=2)))
    for on_ in (True, False):
        b_ = bot2(safety=None if on_ else dict(bid_window_retry=False), usd=80.); b_.st['halt_mode'] = 'entry'; b_.cfg['sleeves']['bid'] = True; n0_ = len(msent3('blbi'))
        with MK.LK: MK.ST['real_base_min'] = 0.01                     # the exchange refuses once, naming a minimum too big to be believed (not learned)
        steps1(b_, 1, plan=plb_); b1_ = dict(b_.st['bid'])
        with MK.LK: MK.ST['real_base_min'] = None
        CLK[0] += 300; steps1(b_, 1, plan=plb_); n1_ = len(msent3('blbi')) - n0_
        CLK[0] += 360; steps1(b_, 2, plan=plb_); n2_ = len(msent3('blbi')) - n0_; b2_ = dict(b_.st['bid'])
        if on_:
            check('S0-08d. a range buy refused once is tried again in its window 10 minutes later (not before), and the window is marked used only when it rests; one bid_retry line '
                  '(V0.10: one refusal used up the whole day\'s window)', b1_.get('last_window') != w_ and (b1_.get('win_try') or {}).get('w') == w_ and n1_ == 1 and n2_ == 2
                  and b2_.get('state') == 'resting' and b2_.get('last_window') == w_ and 'win_try' not in b2_ and len(blk3(b_, 'bid_retry')) == 1, (b1_, n1_, n2_, b2_))
            bb_ = b_.st['bid']; bb_.update(state='idle', last_window=None); bb_.pop('win_try', None); w2_ = '2099-01-01T00:00:00'
            b_._bid_retry(bb_, w2_, None, dict(status='rejected', note='Insufficient funds'), 0.0004, 48000., clock()); f1_ = dict(bb_); bb_['last_window'] = None
            b_._bid_retry(bb_, w2_, None, dict(status='rejected', note='x'), 0.0004, 48000., clock()); b_._bid_retry(bb_, w2_, None, dict(status='rejected', note='x'), 0.0004, 48000., clock()); f2_ = dict(bb_)
            b_._bid_retry(bb_, w2_, None, dict(status='rejected', note='x'), 0.0004, 48000., clock()); f3_ = dict(bb_)
            check('S0-08e. ...a refusal for missing funds uses the window at once; other refusals are tried at most 3 times in a window, then it is used', 'win_try' not in f1_ and f1_.get('last_window') is None
                  and (f2_.get('win_try') or {}).get('n') == 2 and 'win_try' not in f3_, (f1_, f2_, f3_))
        else:
            check('S0-08f. switch live.safety.bid_window_retry off: V0.10 (the refused range buy used its window; no second try)', b1_.get('last_window') == w_ and n2_ == 1, (b1_, n2_))
    sw3_ = dict(fit_min=False, hv_release_v2=False)          # (B4: the release's switch stores the harvest's gate code too)
    b_ = bot2(safety=sw3_, usd=80., btc=0.0003); hv_real(b_, 10.02, lots=LOT3()); b_.st['harvest']['real']['budget_in'] = 25.; steps1(b_, 2); h_ = b_.st['harvest']
    b2_ = bot2(safety=sw3_, usd=80., exec_split=True); b2_.venue.learned['baseMin'] = 0.00026; b2_.venue.learned['baseMin_t'] = time.time(); b2_.venue._lim = None; b2_.depth_fn = lambda side: 0.0002
    r_ = b2_._place('core', 'buy', 0.000516, b2_.last_quote['bid'])
    b3_ = bot2(safety=sw3_, usd=45., lab_rules=['r1']); b3_.cfg['sleeves']['lab'] = True; steps1(b3_, 3, plan=dict(PLAN1, lab=[dict(id='r1', target=1.)]))
    check('S0-08g. switch live.safety.fit_min off (and hv_release_v2, which keeps the gate code too): V0.10 (the harvest\'s lot written as exch_min with no code, the split cut under the minimum and refused, the lab silent with no dormant record)',
          'exch_min' in [x_['code'] for x_ in blk3(b_)] and 'no_buy_code' not in h_ and r_ is None and not b3_.st.get('dormant') and not blk3(b3_, 'sleeve_dormant') and 'dormant' not in b3_.status,
          (h_.get('no_buy'), r_, b3_.st.get('dormant')))
sect('S0-08', s08)

# ---- B3: the switches are in config.example.json (live.safety), explained in _doc_V0.11, and on the safety page (V006_SAFE); the gate codes are registered
cx3_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv3_ = cx3_.get('_doc_V0.11') or {}
LSW3 = dict(manual_reset=True, cap_min_floor=True, fit_min=True, bid_window_retry=True)
check('B3. the new switches: live.safety (V006_SAFE, the safety page) with their defaults in config.example.json and explained in _doc_V0.11; the gate codes sleeve_dormant, bid_retry registered',
      all(cx3_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv3_ for k_, v_ in LSW3.items()) and 'sleeve_dormant' in GA1.GATES and 'bid_retry' in GA1.GATES,
      [k_ for k_, v_ in LSW3.items() if cx3_['live']['safety'].get(k_) != v_ or ('live.safety.' + k_) not in dv3_])


# ---- B3 fix round: the adversarial verifier's findings on S0-03, S0-04 and S0-08. Each check fails on the code before the round and passes now;
# the switches are the same (live.safety.manual_reset, cap_min_floor, fit_min). Mock amounts only (the mock minimum 10$ at 48,500$).
def s3x():
    PAGE3 = dict(risk_dial=.5, max_equity_usd=0., max_order_usd=12., lab_trial_share=.1, reprice_minutes=15., use_post_only=True, use_exchange_stop=False, exec_split=False)
    b_ = bot2(usd=80., btc=0.0006, max_order_usd=12.)
    b_.venue.learned['baseMin'] = 0.00026; b_.venue.learned['baseMin_t'] = time.time(); b_.venue._lim = None; mn_ = b_._min_usd_now()
    r1_ = b_.set_risk(**PAGE3); d1_ = b_.dial(); p1_ = b_.st['core'].get('pending'); c1_ = b_.cfg.get('max_order_usd')
    r2_ = b_.set_risk(**dict(PAGE3, risk_dial=.4, max_order_usd=12.5)); d2_ = b_.dial(); r3_ = b_.set_risk(**dict(PAGE3, max_order_usd=13.))
    check('B3x-1. a cap valid when it was saved (12$), then the minimum rises (a learned 0.00026 BTC: 12.61$): the page\'s save with the same cap and a lower dial goes through '
          '(the dial 0.5, the core resized now, a warning names the minimum); a cap that changes and is still under it is refused (the dial asked with it not applied); 13$ is taken '
          '(before: every save from the page refused, the dial stayed 1, de-risking blocked)',
          mn_ and mn_ > 12.36 and r1_.get('ok') and d1_ == .5 and p1_ and '12.87' in str(r1_.get('warn')) and c1_ == 12.
          and r2_.get('ok') is False and '12.87' in str(r2_.get('error')) and d2_ == .5 and r3_.get('ok') and b_.cfg.get('max_order_usd') == 13.,
          (mn_, r1_.get('ok'), r1_.get('warn') or r1_.get('error'), d1_, p1_, r2_, d2_, r3_.get('ok'), b_.cfg.get('max_order_usd')))
    b_ = bot2(usd=80.); hv_real(b_, 30.); steps1(b_, 2, dt=10.); cid_ = (b_.st['harvest'].get('buy') or {}).get('cid'); b_.cfg['max_order_usd'] = 0.0001; err_ = None
    try: b_._harvest(b_.last_quote)
    except Exception as e: err_ = repr(e)
    check('B3x-2. a cap under one lot (0.0001$ from a file: the cut size is 0) with a harvest buy resting: no division by zero; the buy, over the cap, is cancelled '
          '(before: ZeroDivisionError in the harvest\'s buy part on every step)', cid_ and err_ is None and not mopen('blha', 'BUY'), (cid_, err_, mopen('blha')))
    b_ = bot2(usd=40., btc=0.0006); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.0003; b_.st['manual'] = dict(lot=0.0003, keep=0.0003); steps1(b_, 1)
    b_.set_mode('shadow'); steps1(b_, 1); ml_ = dict(b_.st.get('manual_live') or {})
    b_.cfg['safety']['manual_reset'] = False; live1(b_); steps1(b_, 1); gone_ = 'manual_live' not in b_.st
    b_.st['manual'] = dict(lot=0., keep=0.); b_.st['core']['btc'] = 0.0006; steps1(b_, 1)
    b_.cfg['safety']['manual_reset'] = True; b_.set_mode('shadow'); steps1(b_, 1); live1(b_); steps1(b_, 2); r_ = rc3(b_)
    check('B3x-3. live -> shadow (switch on) -> live with manual_reset off ends the live manual lot kept aside; a later live -> shadow -> live (on) brings back the manual lot of '
          'that time (0), and the core keeps its 0.0006 (before: the old 0.0003 came back and BTC the core managed was the user\'s kept lot again)',
          near3(ml_.get('lot'), 0.0003) and gone_ and near3(b_.st['manual']['lot'], 0.) and near3(b_.st['core']['btc'], 0.0006) and r_.get('ok'), (ml_, gone_, b_.st['manual'], b_.st['core']['btc'], r_))
    b_ = bot2(usd=80., btc=0.0015, max_order_usd=9.); b_.st['pauses'] = {}; q_ = b_.last_quote
    a_ = b_._place('core', 'sell', 0.0004, round(q_['ask'] * 1.01, 1)); c_ = b_._place('harvest', 'sell', 0.0005, round(q_['ask'] * 1.02, 1))
    b_.cfg['max_order_usd'] = 20.; d_ = b_._place('core', 'sell', 0.0006, round(q_['ask'] * 1.03, 1))
    b2_ = bot2(safety=dict(cap_min_floor=False), usd=80., btc=0.0006, max_order_usd=20.); b2_.st['pauses'] = {}; e_ = b2_._place('core', 'sell', 0.0006, round(q_['ask'] * 1.03, 1))
    check('B3x-4. a cut sell leaves no rest under one minimum order: 0.0004 BTC under a 9$ cap goes whole (one minimum order would leave 0.00019, which the exchange refuses '
          'alone), 0.0005 is still cut to one minimum order, 0.0006 (about 29$) under a 20$ cap goes whole; switch off: V0.10 (cut to 20$) (before: the de-risking chase ended on an unsellable rest)',
          ok_rec(a_) and near3(a_['qty'], 0.0004) and ok_rec(c_) and float(c_['qty']) < 0.00025 and float(c_['qty']) * float(c_['price']) >= 10. and ok_rec(d_) and near3(d_['qty'], 0.0006)
          and ok_rec(e_) and float(e_['qty']) * float(e_['price']) <= 20.01, [r__ and (r__['qty'], r__.get('status')) for r__ in (a_, c_, d_, e_)])
    b_ = bot2(usd=45., lab_rules=['r1']); b_.st['halt_mode'] = 'entry'; b_.cfg['sleeves']['lab'] = True; pl_ = dict(PLAN1, lab=[dict(id='r1', target=1.)]); steps1(b_, 2, plan=pl_)
    d0_ = 'lab' in (b_.st.get('dormant') or {}); b_.set_risk(lab_rules=[]); steps1(b_, 2, plan=pl_)
    c2_ = b_.st.get('dormant') or {}; s2_ = b_.status.get('dormant') or {}
    b_.set_risk(lab_rules=['r1'], confirm=LB.LAB_CONFIRM); steps1(b_, 1, plan=pl_); d3_ = 'lab' in (b_.st.get('dormant') or {}); b_.set_mode('off'); m3_ = b_.st.get('dormant') or {}
    check('B3x-5. the lab\'s dormant record goes when its rules are removed (the books and the page), it comes back with the rule, and a mode change ends it '
          '(before: the old record stayed on the page for good)', d0_ and 'lab' not in c2_ and 'lab' not in s2_ and d3_ and not m3_, (d0_, c2_, s2_, d3_, m3_))
    LOT3 = lambda: [dict(id=1, t=clock(), q=0.0003, ent=48500. * 1.03, lv=48500. * 1.03, tp=60000., amt=15., vol=.02)]
    b_ = bot2(usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; hv_real(b_, 10.02, lots=LOT3()); b_.st['harvest']['real']['budget_in'] = 25.; steps1(b_, 2)
    d0_ = 'harvest' in (b_.st.get('dormant') or {}); b_.st['pauses'] = {'hold': 'בדיקה'}; steps1(b_, 2); d1_ = 'harvest' in (b_.st.get('dormant') or {})
    b_.st['pauses'] = {}; steps1(b_, 2, plan=dict(PLAN1, harvest=dict(PLAN1['harvest'], gate=False))); d2_ = 'harvest' in (b_.st.get('dormant') or {})
    b_.set_harvest(mode='paused'); steps1(b_, 2, plan=PLAN1); d3_ = 'harvest' in (b_.st.get('dormant') or {})
    b_.set_harvest(mode='real'); steps1(b_, 2, plan=PLAN1); d4_ = 'harvest' in (b_.st.get('dormant') or {}); n4_ = sum(1 for e_ in b_.st['events'] if e_.get('kind') == 'skip' and 'רדום' in str(e_.get('text')))
    hr_ = b_._harvest; b_._harvest = lambda q: 1 / 0; steps1(b_, 1, plan=PLAN1); b_._harvest = hr_; d5_ = 'harvest' in (b_.st.get('dormant') or {})
    rl_ = b_.hv_release_cash(); d6_ = 'harvest' in (b_.st.get('dormant') or {}); steps1(b_, 1, plan=PLAN1); d7_ = 'harvest' in (b_.st.get('dormant') or {})
    check('B3x-6. the harvest\'s dormant record (10.02$, its lot 9.99$) stays through a pause, a closed gate and a step that raised (they say nothing of its size), goes when the '
          'harvest is paused, comes back when it is real again with no second sleeve_dormant line the same day, and goes when its cash is released to the core '
          '(before: kept when paused or released, for good)', d0_ and d1_ and d2_ and not d3_ and d4_ and n4_ == 1 and d5_ and rl_.get('ok') and not d6_ and not d7_, (d0_, d1_, d2_, d3_, d4_, n4_, d5_, rl_, d6_, d7_))
    b_ = bot2(safety=dict(hv_release_v2=False), usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; hv_real(b_, 10.02, lots=LOT3()); b_.st['harvest']['real']['budget_in'] = 25.; steps1(b_, 2)
    h_ = b_.st['harvest']; e0_ = 'harvest' in (b_.st.get('dormant') or {}); h_.update(no_buy='המבחן שנקבע מראש (R3) לא עובר', blocked_kind='test', blocked_since=clock() - 25 * 3600)
    rr_ = b_._hv_release(); e1_ = 'harvest' in (b_.st.get('dormant') or {})
    check('B3x-6b. ...with hv_release_v2 off (V0.10\'s release, by the budget) the automatic release ends the record too', e0_ and (rr_ or {}).get('ok') and not e1_, (e0_, rr_, e1_))
    b_ = bot2(usd=80.); b_.st['dormant'] = dict(swing=dict(want=5., min=10., since=clock(), t=clock() - 27 * 3600, day='x'), bid=dict(want=5., min=10., since=clock(), t=clock(), day='x'))
    b_.cfg['sleeves'].update(swing=True, bid=True); steps1(b_, 1); k1_ = dict(b_.st.get('dormant') or {}); b_.cfg['sleeves']['bid'] = False; steps1(b_, 1); k2_ = dict(b_.st.get('dormant') or {})
    check('B3x-7. a range buy or swing record (sized once per window or signal) goes after 26 hours without a new one, or when the sleeve is turned off; a fresh one stays '
          '(before: kept for good)', 'swing' not in k1_ and 'bid' in k1_ and 'bid' not in k2_, (k1_, k2_))
    b_ = bot2(usd=80.); b_.st['halt_mode'] = 'entry'; b_.st['pauses'] = {}; b_.st['dormant'] = {k_: dict(want=5., min=10., since=clock(), t=clock(), day='x') for k_ in ('bid', 'swing')}
    with MK.LK: MK.ST['real_base_min'] = 0.01                         # the exchange refuses this one (a minimum too big to be believed)
    rj_ = b_._place('bid', 'buy', 0.0003, round(b_.last_quote['bid'] * .98, 1)); j1_ = set(b_.st.get('dormant') or {})
    with MK.LK: MK.ST['real_base_min'] = None
    ra_ = b_._place('bid', 'buy', 0.0003, round(b_.last_quote['bid'] * .98, 1)); j2_ = set(b_.st.get('dormant') or {})
    check('B3x-7b. a range buy the exchange takes ends its own dormant record at once, not 26 hours later; a refused one does not, and the swing\'s record stays '
          '(the harvest\'s and the lab\'s records go in the same step anyway, so only these two show it)', (rj_ or {}).get('status') == 'rejected' and j1_ == {'bid', 'swing'} and ok_rec(ra_) and j2_ == {'swing'},
          ((rj_ or {}).get('status'), j1_, (ra_ or {}).get('status'), j2_))
    for sw_, want_ in ((dict(hv_release_v2=False), 'pause_hold'), (dict(hv_release_v2=False, fit_min=False), None)):
        b_ = bot2(safety=sw_, usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; hv_real(b_, 10.02, lots=LOT3()); b_.st['harvest']['real']['budget_in'] = 25.; steps1(b_, 2)
        c0_ = b_.st['harvest'].get('no_buy_code'); b_.st['pauses'] = {'hold': 'בדיקה'}; steps1(b_, 1); c1_ = b_.st['harvest'].get('no_buy_code')
        if want_: check('B3x-8. with fit_min on and hv_release_v2 off, a pause stores its own code in place of the earlier reason (hv_no_cash -> pause_hold) (before: the old code stayed)', c0_ == 'hv_no_cash' and c1_ == want_, (c0_, c1_))
        else: check('B3x-8b. ...both switches off: V0.10 (no code at all)', c0_ is None and c1_ is None, (c0_, c1_))
sect('B3x', s3x)


# ======================================================================================================================================
# B4 (S0-05, S0-06, S0-09, S0-12): the harvest's release of money it cannot use, the free dollars every sleeve sizes from, the dollar books and
# hidden fees, and the gap from the paper twin. The same real executors against the mock CEX.IO; every amount is a mock value. Each check fails
# on V0.10 and passes on the fix; each switch off gives V0.10 back (checked too). Each section sets the halt mode itself where it matters.
def ev4(b_, s_): return [e_ for e_ in (b_.st['harvest'].get('events') or []) if s_ in e_.get('text', '')]
def lot4(q=0.0003, amt=15., ent=48500. * 1.03, tp=60000.): return [dict(id=1, t=clock(), q=q, ent=ent, lv=ent, tp=tp, amt=amt, vol=.02)]
def shadow4(safety=None):
    """mock 80$ and 0.0003 BTC; the harvest holds the BTC as a real lot (cost 14.60$) and 30$ of real cash (budget 45$), then goes to shadow"""
    b_ = bot2(safety=safety, usd=80., btc=0.0003); b_.st['core']['btc'] = 0.; hv_real(b_, 30., lots=lot4(amt=14.6, ent=48000.))
    b_.st['harvest']['real']['budget_in'] = 45.; b_.st['harvest']['budget'] = 45.; r_ = b_.set_harvest(mode='shadow'); steps1(b_, 1)
    return b_, r_, b_.hv_reserved(), b_.free_usd()


# ---- B4 / S0-05 (E02 + E03): the harvest's release of the money it cannot use
def s05():
    def e02(safety=None):
        """a paused harvest in profit: budget 46$, cash 48$, paused for 2 hours; the release, then the same an hour later"""
        b_ = bot2(safety=safety, usd=80.); hv_real(b_, 48.); h_ = b_.st['harvest']; h_['real']['budget_in'] = 46.; h_['budget'] = 46.; h_['mode'] = 'paused'
        h_['blocked_since'] = clock() - 7200; h_['blocked_kind'] = 'paused'; b_.st['core']['pending'] = False
        b_._hv_release(); c1_ = h_['real']['cash']; bi1_ = h_['real']['budget_in']; p1_ = b_.st['core']['pending']
        b_.st['core']['pending'] = False; CLK[0] += 3700; b_._hv_release()
        return b_, c1_, bi1_, p1_, h_['real']['cash'], b_.st['core']['pending'], len(ev4(b_, 'הוחזרו'))
    def lcap(safety=None):
        """a real harvest with 40$ whose loss cap stops its buys, 26 hourly steps"""
        b_ = bot2(safety=safety, usd=80.); b_.st['halt_mode'] = 'entry'; hv_real(b_, 40.); b_.st['harvest']['stop_buys'] = 'תקרת ההפסד (בדיקה)'
        for _ in range(26): steps1(b_, 1, dt=3600.)
        return b_
    b_, c1_, bi1_, p1_, c2_, p2_, n_ = e02()
    check('S0-05a. a paused harvest in profit (budget 46$, cash 48$): the release moves all 48$ to the core once (cash 0, budget 0, the core sized again); an hour later nothing '
          'moves, nothing is said and the core\'s chase is not restarted (V0.10: 2.00$ of profit left behind, "returned" again every hour with core.pending set again)',
          c1_ < .01 and bi1_ == 0. and p1_ and abs(c2_ - c1_) < 1e-9 and not p2_ and n_ == 1, (c1_, bi1_, p1_, c2_, p2_, n_))
    b_ = lcap(); h_ = b_.st['harvest']; ev_ = ev4(b_, 'הוחזרו')
    check('S0-05b. the loss cap stops the harvest\'s buys for 26 hours: its 40$ go back to the core once, by the gate code (hv_stop), and the message names the reason '
          '(V0.10: only a message with the letters "R3" released, so the 40$ stayed for good)', h_['real']['cash'] < .5 and len(ev_) == 1 and h_.get('no_buy_code') == 'hv_stop'
          and (h_.get('released') or {}).get('why') == 'other' and 'תקרת ההפסד' in ev_[0]['text'], (h_['real']['cash'], h_.get('no_buy_code'), h_.get('released'), len(ev_)))
    b_ = bot2(usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.; hv_real(b_, 10.02, lots=lot4()); R_ = b_.st['harvest']['real']; R_['budget_in'] = 20.; b_.st['harvest']['budget'] = 20.
    for _ in range(27): steps1(b_, 1, dt=3600.)
    check('S0-05c. no cash for a lot at the order\'s price (10.02$, hv_no_cash) for 26 hours: released, and the budget becomes what the open lot cost (15$, so its loss cap still means '
          'something), not budget - cash (9.98$); the lot keeps its take-profit sell (V0.10: never released)', R_['cash'] < .5 and R_['budget_in'] == 15. and (b_.st['harvest'].get('released') or {}).get('why') == 'other'
          and len(ev4(b_, 'הוחזרו')) == 1 and len(R_.get('lots') or []) == 1 and len(mopen('blha', 'SELL')) == 1, (R_['cash'], R_['budget_in'], b_.st['harvest'].get('released'), mopen('blha')))
    b_, r_, hr_, fu_ = shadow4()
    for _ in range(3): steps1(b_, 1, dt=1800.)
    h_ = b_.st['harvest']; ev_ = ev4(b_, 'הוחזרו')
    check('S0-05d. a harvest moved to shadow while it holds a real lot: its 30$ of real cash count as paused and go back to the core after an hour; it stays in shadow and the lot stays '
          '(V0.10: never released, the cash idle for good)', r_.get('ok') and h_['real']['cash'] < .5 and h_['mode'] == 'shadow' and len(h_['real'].get('lots') or []) == 1 and len(ev_) == 1
          and 'לא בכסף אמיתי' in ev_[0]['text'] and h_['real']['budget_in'] == 15., (h_['real']['cash'], h_['mode'], h_['real'].get('budget_in'), [e_['text'][:80] for e_ in ev_]))
    b_ = bot2(usd=80.); b_.st['halt_mode'] = 'entry'; hv_real(b_, 40.)
    for _ in range(26): b_.st['harvest']['buy_backoff_until'] = clock() + 7200; steps1(b_, 1, dt=3600.)
    check('S0-05e. a reason that passes by itself (the backoff after a refused buy, kept 26 hours here) releases nothing', b_.st['harvest']['real']['cash'] > 39.9
          and b_.st['harvest'].get('no_buy_code') == 'hv_backoff' and not ev4(b_, 'הוחזרו'), (b_.st['harvest']['real']['cash'], b_.st['harvest'].get('no_buy_code')))
    b_ = bot2(usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.; hv_real(b_, 10.02, lots=lot4()); b_.st['harvest']['real']['budget_in'] = 20.; steps1(b_, 1)
    c0_ = b_.st['harvest'].get('no_buy_code')
    for _ in range(27): steps1(b_, 1, dt=3600., plan=dict(PLAN1, px=52000.))          # the price check pauses new orders (CEX.IO 7% from the reference) for 27 hours
    check('S0-05e2. a pause after a lasting reason (no cash for a lot, then the price-check pause for 27 hours): the code becomes the pause\'s, so nothing is released',
          c0_ == 'hv_no_cash' and b_.st['harvest'].get('no_buy_code') == 'pause_price' and b_.st['harvest']['real']['cash'] > 10. and not ev4(b_, 'הוחזרו'), (c0_, b_.st['harvest'].get('no_buy_code'), b_.st['harvest']['real']['cash']))
    L_ = [b_._hv_lasting(c_) for c_ in ('hv_stop', 'hv_no_cash', 'exch_min', 'hv_test_fail', 'halt_balance', 'risk_block', 'halt_entry')]
    N_ = [b_._hv_lasting(c_) for c_ in (None, 'hv_all_lots', 'hv_gate_closed', 'hv_no_vol', 'pause_api', 'hv_backoff', 'hv_daycap', 'sync_unconfirmed', 'lost_wait')]
    b_.cfg['safety']['hv_release_gate'] = True; G_ = [b_._hv_lasting(c_) for c_ in ('hv_gate_closed', 'hv_no_vol', 'hv_all_lots')]
    check('S0-05f. lasting: the loss cap, no cash, the minimum, the test, a halt, the Risk Authority; not lasting: a full ladder (it works), a pause, a backoff, the daily cap, an unconfirmed '
          'sync, a lost order; a closed D gate or missing volatility only with live.safety.hv_release_gate (off by default)', all(L_) and not any(N_) and G_ == [True, True, False], (L_, N_, G_))
    b_ = bot2(usd=80.); hv_real(b_, 48.); b_.st['harvest']['real']['budget_in'] = 46.; b_.set_harvest('paused'); b_.st['core']['pending'] = False
    r1_ = b_.hv_release_cash(); p1_ = b_.st['core']['pending']; b_.st['core']['pending'] = False; r2_ = b_.hv_release_cash()
    import authority as AU4
    check('S0-05g. one helper moves the cash (the release and the authority\'s demotion): all 48$, the budget 0, the core sized again; a second call moves nothing and does not touch the core',
          r1_.get('ok') and r1_.get('usd') == 48. and b_.st['harvest']['real']['cash'] < .01 and b_.st['harvest']['real']['budget_in'] == 0. and p1_ and r2_.get('ok') is False
          and not b_.st['core']['pending'] and AU4._rel_v2(b_) and open(os.path.join(APP, 'authority.py'), encoding='utf-8').read().count('b.hv_release_cash(cut) if _rel_v2(b)') == 2, (r1_, r2_))
    b_, c1_, bi1_, p1_, c2_, p2_, n_ = e02(dict(hv_release_v2=False)); b2_ = lcap(dict(hv_release_v2=False))
    check('S0-05h. switch live.safety.hv_release_v2 off: V0.10 (2.00$ of profit left behind and "returned" again an hour later with core.pending; the loss cap never releases)',
          abs(c1_ - 2.) < 1e-6 and n_ == 2 and p2_ and b2_.st['harvest']['real']['cash'] > 39.9 and not AU4._rel_v2(b2_), (c1_, n_, p2_, b2_.st['harvest']['real']['cash']))
sect('S0-05', s05)


# ---- B4 / S0-06 (E07 + E08 + E31): the free dollars every sleeve sizes its buys from
def s06():
    def e07(safety=None):
        """a real harvest with 40$ of 80$ sends its buy (13.30$, resting) after this step's balance read"""
        b_ = bot2(safety=safety, usd=80.); hv_real(b_, 40.); steps1(b_, 1)
        rec_ = b_.st['orders'].get((b_.st['harvest'].get('buy') or {}).get('cid') or '')
        fr_ = b_.venue.balances(); return b_, rec_, b_.free_usd(), fr_['USD']['total'] - fr_['USD']['hold'] - b_.hv_reserved()
    b_, rec_, fu_, tf_ = e07()
    check('S0-06a. right after the harvest\'s buy (13.30$), before the next balance read: the other sleeves\' free dollars are the true ones (40.00$) '
          '(V0.10: 53.33$, from a balance read before the buy, so their buys were refused for missing funds)', rec_ is not None and not rec_.get('final') and abs(fu_ - tf_) < .05 and abs(fu_ - 40.) < .05,
          (fu_, tf_, rec_ and rec_.get('status')))
    Q_, P_ = float(rec_['qty']), float(rec_['price'])
    with MK.LK: MK.fill(MK.ST['orders'][rec_['cid']], round(Q_ / 2, 8), P_)
    steps1(b_, 1, dt=31.); r2_ = b_.st['orders'][rec_['cid']]
    check('S0-06b. that buy half filled on the exchange (booked, a fresh balance read): the other sleeves\' free dollars stay 80$ - 40$ (the spent half counted once, the open half held) '
          '(V0.10: the spent half counted twice, 6.6$ short)', 0 < float(r2_.get('filled') or 0) < Q_ and not r2_.get('final') and abs(b_.free_usd() - 40.) < .05,
          (r2_.get('filled'), r2_.get('status'), b_.free_usd(), b_.hv_reserved()))
    b_, r_, hr_, fu_ = shadow4()
    check('S0-06c. a harvest in shadow with a real lot and 30$ of real cash: that cash is the harvest\'s (hv_reserved 30$), not free for the other sleeves (50$ of 80$) '
          '(V0.10: hv_reserved 0 and 80$ free, while the core\'s equity already left it out)', r_.get('ok') and abs(hr_ - 30.) < .01 and fu_ <= 50.01, (r_.get('ok'), hr_, fu_))
    b_, rec_, fu_, tf_ = e07(); k1_ = rec_.get('bal_n'); b2_ = bot1(home=b_.home); steps1(b2_, 1)
    check('S0-06d. a buy is stamped with the process and the balance read it was sent after; after a restart that resting buy is in the new read and not counted again',
          str(k1_).startswith(b_._bal_id + '.') and b2_._bal_id != b_._bal_id and b2_._unbooked_buys() < .01 and abs(b2_.free_usd() - 40.) < .05, (k1_, b2_._bal_key(), b2_._unbooked_buys(), b2_.free_usd()))
    b_, rec_, fu_, tf_ = e07(dict(one_free_usd=False)); b3_, r3_, hr3_, fu3_ = shadow4(dict(one_free_usd=False))
    check('S0-06e. switch live.safety.one_free_usd off: V0.10 (53.33$ free right after the harvest\'s buy; a harvest in shadow with a real lot holds nothing: 80$ free)',
          fu_ > tf_ + 10 and 'bal_n' not in rec_ and hr3_ == 0. and fu3_ > 79.9, (fu_, tf_, hr3_, fu3_))
sect('S0-06', s06)


# ---- B4 / S0-09 (E15 + E21): the dollar books and the hidden fee
def s09():
    def e21(safety=None):
        """an IOC core buy filled (its 0.25% fee reported), then 0.05$ leave the account in the same balance window"""
        b_ = bot2(safety=safety, usd=80.); steps1(b_, 1); q_ = b_.last_quote
        rec_ = b_._place('core', 'buy', 0.0003, round(q_['ask'] * 1.003, 1), tif='IOC'); b_._sync()
        with MK.LK: MK.ST['bal']['USD'] -= 0.05
        C0_ = dict(b_.st.get('fee_check') or {}); steps1(b_, 1); return b_, b_.st['orders'][rec_['cid']], C0_, dict(b_.st.get('fee_check') or {})
    def e15(safety=None):
        """0.40$ leave the account with no fill (under the 0.50$ flow threshold), then 3 balance reads"""
        b_ = bot2(safety=safety, usd=80.); steps1(b_, 1)
        with MK.LK: MK.ST['bal']['USD'] -= 0.40
        n0_ = len(b_.st['events']); steps1(b_, 3, dt=31.); return b_, [e_['text'] for e_ in b_.st['events'][n0_:] if e_['kind'] in ('flow', 'warn', 'halt')]
    def wn(b_, n0_=0): return [e_ for e_ in b_.st['events'][n0_:] if 'הדולרים בבורסה שונים' in e_['text']]
    b_, r_, C0_, C1_ = e21()
    check('S0-09a. a 0.05$ withdrawal in the window of a core fill: not a hidden fee of the bot\'s fill ("unclear": 0.59% implied against the 0.25% taker rate), and the 0.05$ are in the '
          'dollar books (usd_drift -0.05$) (V0.10: booked as a hidden exchange fee on the fill, which moved the measured fee rate)',
          int(C1_.get('unclear') or 0) == int(C0_.get('unclear') or 0) + 1 and int(C1_.get('hidden') or 0) == int(C0_.get('hidden') or 0) and not r_.get('fee_hidden')
          and abs(float(b_.st.get('usd_drift') or 0.) + .05) < .005, (C1_, r_.get('fee_hidden'), b_.st.get('usd_drift')))
    b_, ev_ = e15(); rc_ = rc3(b_); ln_ = blk3(b_, 'usd_drift')
    check('S0-09b. 0.40$ vanish with no fill: the dollar books show -0.40$ (reconcile.usd_drift), one warning and one line in the block ledger (code usd_drift); nothing is halted or paused '
          '(V0.10: no flow, no warning, no dollar check at all)', abs(float(b_.st.get('usd_drift') or 0) + .4) < .005 and rc_.get('usd_drift') == -0.4 and len(ev_) == 1 and '-0.40' in ev_[0]
          and len(ln_) == 1 and not b_.st['halts'] and not b_.st['pauses'], (b_.st.get('usd_drift'), rc_, ev_, len(ln_), b_.st['halts'], b_.st['pauses']))
    steps1(b_, 3, dt=31.)
    check('S0-09b2. ...said once a day (3 more balance reads: no second warning)', len(wn(b_)) == 1, len(wn(b_)))
    b_ = bot2(usd=80.); steps1(b_, 1); px_ = round(b_.last_quote['bid'] * .99, 1); r_ = b_._place('core', 'buy', 0.0003, px_); steps1(b_, 1, dt=31.)
    with MK.LK: MK.fill(MK.ST['orders'][r_['cid']], 0.0003, px_)
    b_.last_bal = b_.venue.balances(); b_._bal_n += 1; b_._bal_t = clock(); b_._flows_check(b_.last_quote, b_.last_bal); c_ = dict(b_.st.get('usd_carry') or {})       # the balance before the order poll
    n0_ = len(b_.st['events']); steps1(b_, 3, dt=31.)
    check('S0-09c. a resting buy whose fill the balance shows before the order poll books it: that window is carried to the next one (the booking brings it back): no drift and no warning '
          '(a plain dollar residual per window would warn of -14.5$ here)', c_.get('n') == 1 and abs(float(b_.st.get('usd_drift') or 0.)) < .02 and not wn(b_, n0_), (c_, b_.st.get('usd_drift')))
    b_ = bot2(usd=80.); steps1(b_, 1)
    with MK.LK: MK.ST['bal']['USD'] -= 10.; MK.ST['bal']['BTC'] += 0.0002          # a trade outside the bot's books (no order of its own)
    steps1(b_, 5, dt=31.); ud_ = b_.st.get('usd_drift'); w_ = len(wn(b_)); r_ = b_.rebase()
    check('S0-09d. a trade outside the books (10$ for 0.0002 BTC, no order): carried for 3 windows, then its dollars are drift (-10$) and warned; "align the books" (rebase) starts them again',
          abs(float(ud_ or 0.) + 10.) < .02 and w_ == 1 and r_.get('ok') and 'usd_drift' not in b_.st and 'usd_carry' not in b_.st, (ud_, w_, r_, b_.st.get('usd_drift')))
    b_ = bot2(usd=80.); steps1(b_, 1); c9_ = 'blco%d01' % int(clock() * 1000)
    b_.st['orders'][c9_] = dict(cid=c9_, sleeve='core', side='buy', type='Limit', qty=0.0002, price=50000., tif='GTC', placed=clock(), status='unknown', filled=0., avg=None, fee=0., final=False, chase=None, cancel_req=False)
    with MK.LK: MK.ST['bal']['USD'] -= 10.; MK.ST['bal']['BTC'] += 0.0002          # as if that order (sent, no answer) had filled
    steps1(b_, 6, dt=31.); n6_ = (b_.st.get('usd_carry') or {}).get('n'); ud6_ = b_.st.get('usd_drift'); w6_ = len(wn(b_))
    b_.st['orders'][c9_].update(status='cancelled', final=True, lost=False); steps1(b_, 1, dt=31.)
    check('S0-09d2. ...while an order\'s outcome is unknown (sent with no answer, then lost) the unmatched window keeps waiting for its booking (6 windows, no drift, no warning); once it is '
          'resolved without a fill the dollars are drift', (n6_ or 0) >= 6 and not ud6_ and w6_ == 0 and abs(float(b_.st.get('usd_drift') or 0.) + 10.) < .02, (n6_, ud6_, w6_, b_.st.get('usd_drift')))
    off_ = dict(usd_reconcile=False, hidden_fee_strict=False); b_, r_, C0_, C1_ = e21(off_); b2_, ev2_ = e15(off_)
    check('S0-09e. switches live.safety.usd_reconcile and hidden_fee_strict off: V0.10 (the 0.05$ booked as a hidden fee on the fill; 0.40$ vanish with no warning and no dollar books)',
          int(C1_.get('hidden') or 0) == int(C0_.get('hidden') or 0) + 1 and float(r_.get('fee_hidden') or 0) > .04 and not ev2_ and 'usd_drift' not in b2_.st and 'usd_drift' not in rc3(b2_),
          (C1_, r_.get('fee_hidden'), ev2_, b2_.st.get('usd_drift')))
sect('S0-09', s09)


# ---- B4 / S0-12 (E38): the gap from the paper twin
def s12():
    def tw4(px=48500.): return dict(PLAN1, px=px, twin=dict(value=100., capital=100., core_target=0., decision_day='2099-01-01', bid=dict(state=0)))
    def setpx(p_):
        with MK.LK: MK.ST['px_fix'] = p_
    def divev(b_, n0_): return [e_['text'] for e_ in b_.st['events'][n0_:] if 'פער של' in e_['text']]
    def hv12(safety=None):
        """mock 51.50$ and 0.001 BTC at 48,500$ (100$): the harvest holds the BTC as a lot (cost 48.50$) and 1.50$; the core holds dollars only, as the flat twin does"""
        b_ = bot2(safety=safety, usd=51.5, btc=0.001); b_.st['core']['btc'] = 0.
        hv_real(b_, 1.5, lots=lot4(q=0.001, amt=48.5, ent=48500., tp=70000.)); b_.st['harvest']['real']['budget_in'] = 50.; b_.st['harvest']['budget'] = 50.
        b_.st['start_equity'] = 100.; b_.st['flows'] = []; b_.st.pop('_div', None); steps1(b_, 1, plan=tw4()); return b_
    def core12(safety=None, hv=True):
        """the core holds 0.001 BTC (48.50$) of 100$, a paused harvest 20$ of the dollars; the price falls 10% against a flat twin"""
        b_ = bot2(safety=safety, usd=51.5, btc=0.001)
        if hv: hv_real(b_, 20.); b_.st['harvest']['mode'] = 'paused'
        b_.st['start_equity'] = 100.; b_.st['flows'] = []; b_.st.pop('_div', None); steps1(b_, 1, plan=tw4())
        setpx(43650.); n0_ = len(b_.st['events']); steps1(b_, 2, dt=31., plan=tw4(43650.)); return b_, divev(b_, n0_)
    b_ = hv12(); d0_ = b_.st.get('divergence_pct'); setpx(53350.); n0_ = len(b_.st['events']); steps1(b_, 2, dt=31., plan=tw4(53350.)); d1_ = b_.st.get('divergence_pct'); ev1_ = divev(b_, n0_)
    check('S0-12a. the harvest\'s lot gains 4.85$ (+10%) while the core holds dollars as the flat twin does: the gap from the twin stays 0, no alert '
          '(V0.10: the whole account against V7: +4.9 points and "פער של +4.9 נקודות מול התאום על נייר")', d0_ is not None and abs(float(d0_)) < .2 and d1_ is not None and abs(float(d1_)) < .2 and not ev1_
          and b_.st.get('divergence_core') is True, (d0_, d1_, ev1_))
    s_ = b_.hv_sell_all('מכור'); steps1(b_, 4, dt=31., plan=tw4(53350.)); nl_ = len(b_.st['harvest']['real'].get('lots') or []); o_ = b_.set_harvest(mode='off')
    b_.st.pop('_div', None); n0_ = len(b_.st['events']); steps1(b_, 3, dt=31., plan=tw4(53350.)); d2_ = b_.st.get('divergence_pct')
    check('S0-12a2. then the harvest sells its lot and is turned off (no money outside V7 any more): the core-only gap stays in use, so the harvest\'s result does not come back as a jump '
          '(a switch back to the whole account would show +4.6 points and the alert)', s_.get('ok') and nl_ == 0 and o_.get('ok') and b_.st['harvest']['mode'] == 'off'
          and d2_ is not None and abs(float(d2_)) < .2 and not divev(b_, n0_), (s_, nl_, b_.st['harvest']['mode'], d2_, divev(b_, n0_)))
    b_, ev_ = core12()
    check('S0-12b. the core\'s own 0.001 BTC falls 10% (4.85$ of the 80$ it plans on) against a flat twin while a paused harvest holds 20$: the gap is -6.1 points (the core alone) and the alert '
          'says so (V0.10: -4.9, the harvest\'s idle cash diluting it)', abs(float(b_.st.get('divergence_pct') or 0) + 6.06) < .3 and ev_ and 'ליבה בלבד' in ev_[0], (b_.st.get('divergence_pct'), ev_))
    b_, ev_ = core12(hv=False)
    check('S0-12c. with no money outside V7 the gap is the whole account\'s, exactly as V0.10 (-4.85), not marked core-only', abs(float(b_.st.get('divergence_pct') or 0) + 4.85) < .01 and ev_
          and 'ליבה בלבד' not in ev_[0] and not (b_.st.get('core_idx') or {}).get('on') and not b_.st.get('divergence_core'), (b_.st.get('divergence_pct'), ev_, b_.st.get('core_idx')))
    b_ = bot2(usd=80.); hv_real(b_, 20.); b_.st['harvest']['mode'] = 'paused'; b_.st['start_equity'] = 80.; b_.st['flows'] = []; steps1(b_, 1, plan=tw4())
    r_ = b_._place('core', 'buy', 0.001, round(b_.last_quote['ask'] * 1.01, 1), tif='IOC'); steps1(b_, 2, dt=31., plan=tw4()); fp_ = float(r_.get('avg') or r_['price'])
    w_ = (0.001 * (48500. - fp_) - float(r_.get('fee') or 0.)) / 60. * 100
    check('S0-12e. a core buy (IOC) filled inside an interval: its cost against the mid (the half spread and the fee, about 0.13$ of the 60$ the core plans on) is in the core\'s gap '
          '(about -0.2 point; a fill left out of the index would show 0)', ok_rec(r_) and float(r_.get('filled') or 0) > 0 and abs(float(b_.st.get('divergence_pct') or 0) - w_) < .03 and w_ < -.15,
          (b_.st.get('divergence_pct'), w_, r_.get('status')))
    b_ = hv12(dict(div_core_only=False)); setpx(53350.); n0_ = len(b_.st['events']); steps1(b_, 2, dt=31., plan=tw4(53350.))
    check('S0-12d. switch live.safety.div_core_only off: V0.10 (the harvest\'s +4.85$ is a +4.9-point gap with the alert; no core index kept)',
          abs(float(b_.st.get('divergence_pct') or 0) - 4.85) < .05 and divev(b_, n0_) and 'core_idx' not in b_.st, (b_.st.get('divergence_pct'), divev(b_, n0_)))
    setpx(48500.)
sect('S0-12', s12)

# ---- B4: the switches are in config.example.json (live.safety), explained in _doc_V0.11, and on the safety page (V006_SAFE); the gate code is registered
cx4_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv4_ = cx4_.get('_doc_V0.11') or {}
LSW4 = dict(hv_release_v2=True, hv_release_gate=False, one_free_usd=True, usd_reconcile=True, hidden_fee_strict=True, div_core_only=True)
check('B4. the new switches: live.safety (V006_SAFE, the safety page) with their defaults in config.example.json and explained in _doc_V0.11; the gate code usd_drift registered',
      all(cx4_['live']['safety'].get(k_) == v_ and LB.V006_SAFE.get(k_, (None,))[0] == v_ and ('live.safety.' + k_) in dv4_ for k_, v_ in LSW4.items()) and 'usd_drift' in GA1.GATES,
      [k_ for k_, v_ in LSW4.items() if cx4_['live']['safety'].get(k_) != v_ or ('live.safety.' + k_) not in dv4_])


# ---- B4 fix round: the adversarial verifier's findings on S0-05, S0-06 and S0-09. Each check fails on the code before the round and passes now;
# the switches off still give V0.10 (no new switch: each fix sits behind the switch of the change it corrects). Mock amounts only.
import authority as AU4x
def ps4x(safety=None, cash=10.02, bi=40.):
    """a paused harvest (mock 80$ and 0.0006 BTC): one lot (0.0006 BTC at 48,500$, cost 29.10$) whose take-profit sell (49,000$) the exchange
    has filled half (booked: hv_pending_usd about +14.66$, not in the ladder's cash yet), its cash and budget"""
    b_ = bot2(safety=safety, usd=80., btc=0.0006); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.
    hv_real(b_, cash, lots=lot4(q=0.0006, amt=29.1, ent=48500., tp=49000.)); R_ = b_.st['harvest']['real']; R_['budget_in'] = bi; b_.st['harvest']['budget'] = bi
    steps1(b_, 1); scid_ = b_.st['harvest']['real']['lots'][0].get('sell_cid')
    with MK.LK: MK.fill(MK.ST['orders'][scid_], 0.0003, 49000.)
    steps1(b_, 1, dt=31.); b_.set_harvest('paused'); steps1(b_, 1, dt=31.)
    return b_, scid_
def b4x_1():
    def run(safety=None):
        b_, scid_ = ps4x(safety); pu_ = b_.hv_pending_usd()
        for _ in range(3): steps1(b_, 1, dt=1800.)          # paused an hour and more: the release
        h_ = b_.st['harvest']; R_ = h_['real']; a_ = (round(R_['cash'], 4), R_['budget_in'], (h_.get('released') or {}).get('usd'), h_.get('stop_buys'))
        with MK.LK: MK.fill(MK.ST['orders'][scid_], 0.0003, 49000.)
        for _ in range(3): steps1(b_, 1, dt=31.)            # the sell completes: its lot closes
        R_ = b_.st['harvest']['real']; z_ = (round(R_['cash'], 4), R_['budget_in'], len(R_.get('lots') or []), b_.hv_view(b_.last_quote)['real']['pnl_usd'], b_.st['harvest'].get('stop_buys'))
        return pu_, a_, z_
    pu_, a_, z_ = run()
    check('B4x-1a. S0-05 + S0-06: a release while a lot\'s take-profit sell is half filled moves only the cash the ladder holds (10.02$): its cash never goes under 0 and the budget is '
          '40$ - 10.02$; no loss-cap stop; after the sell completes the cash is its proceeds and the result is the true one (V0.10 + B4: the sell\'s 14.66$ taken out too, cash -14.66$, '
          'the lot\'s whole cost kept in the budget, a false loss-cap stop, then a budget of 14.44$ shown as a loss with no money behind it)',
          pu_ > 14. and -1e-6 < a_[0] < .01 and a_[1] == 29.98 and a_[2] == 10.02 and not a_[3] and z_[0] > 29. and z_[1] == 29.98 and z_[2] == 0
          and abs(z_[3] - (z_[0] - 29.98)) < .01 and not z_[4], (pu_, a_, z_))
    pm_, am_, zm_ = run(dict(hv_release_v2=False))
    check('B4x-1a2. ...with hv_release_v2 off and one_free_usd on (the budget path): the same, the cash never under 0 (B4: set_harvest\'s cut took the sell\'s dollars too)',
          -1e-6 < am_[0] < .01 and am_[1] == 29.98 and not am_[3] and zm_[0] > 29., (pm_, am_, zm_))
    p0_, a0_, z0_ = run(dict(hv_release_v2=False, one_free_usd=False))
    check('B4x-1a3. ...both switches off: V0.10 (10.02$ released through the budget, 29.98$ left)', -1e-6 < a0_[0] < .01 and a0_[1] == 29.98 and z0_[0] > 29., (p0_, a0_, z0_))
    b_, scid_ = ps4x(cash=20., bi=50.); hr_ = b_.hv_reserved(); hb_ = b_.hv_reserved(booked=True); ac_ = AU4x._hv_cut(b_)
    r1_ = b_.set_harvest(budget=20.); c1_ = b_.st['harvest']['real']['cash']; r2_ = b_.set_harvest(budget=30.); c2_ = b_.st['harvest']['real']['cash']
    r3_ = b_.hv_release_cash(); c3_ = b_.st['harvest']['real']['cash']
    check('B4x-1b. a budget cut by hand (and the authority\'s demotion, and hv_release_cash) while a lot\'s sell is half filled: at most the 20$ of cash the ladder holds (the sell\'s 14.66$ '
          'stay the harvest\'s, not free for the other sleeves); a cut of 30$ is refused (cut_max) and changes nothing, a cut of 20$ leaves 0, and then nothing more moves (B4: 34.66$ '
          'allowed, the cash -10$)', hr_ > 34. and abs(hb_ - 20.) < 1e-6 and abs(ac_ - 20.) < 1e-6 and r1_.get('code') == 'cut_max' and abs(c1_ - 20.) < 1e-9 and r2_.get('ok')
          and abs(c2_) < 1e-9 and r3_.get('ok') is False and abs(c3_) < 1e-9, (hr_, hb_, ac_, r1_.get('code'), c1_, r2_.get('ok'), c2_, r3_, c3_))
sect('B4x-1', b4x_1)

def b4x_2():
    def run(safety=None):
        """a paused harvest in profit: budget 45$, cash 40$, one lot (0.0003 BTC) that cost 15$ (10$ of realized profit); the release after an hour"""
        b_ = bot2(safety=safety, usd=80., btc=0.0003); b_.st['halt_mode'] = 'entry'; b_.st['core']['btc'] = 0.
        hv_real(b_, 40., lots=lot4(amt=15.)); b_.st['harvest']['real']['budget_in'] = 45.; b_.st['harvest']['budget'] = 45.; b_.st['harvest']['mode'] = 'paused'; steps1(b_, 1)
        px_ = float(b_.last_quote['mid']); bk0_ = E.hv_book(b_.st['harvest']['real'], px_); pn0_ = b_.hv_view(b_.last_quote)['real']['pnl_usd']
        for _ in range(3): steps1(b_, 1, dt=1800.)
        R_ = b_.st['harvest']['real']; bk1_ = E.hv_book(R_, px_); pn1_ = b_.hv_view(b_.last_quote)['real']['pnl_usd']
        h4_ = tempfile.mkdtemp(prefix='b4x_'); B1H.append(h4_); L_ = E.LP.Loop(h4_, clock=clock); L_.st['envelope'].update(on=True, max_dd_pct=20., max_day_loss_usd=3.)
        L_.hv_limits({'main': bk0_}, '2026-12-01'); lim_ = L_.hv_limits({'main': bk1_}, '2026-12-02')
        class B_: pass
        sb_ = B_(); sb_.st = dict(harvest=dict(b_.st['harvest'], mode='real')); sb_.last_quote = dict(mid=px_); sb_.set_harvest = lambda **k: dict(ok=False, error='stub')
        L_.st.setdefault('autonomy', {})['steps'] = {'main': dict(step=1, since='2026-01-01', off=0, budget=45.)}; acts_ = []
        L_._ladder('hv_shadow', dict(verdict='מועמד לקידום', label='קציר'), 'main', sb_, sb_.st['harvest'], {'main': sb_}, 0., False, {}, '2026-12-02', acts_)
        return R_, pn0_, pn1_, lim_, acts_, (b_.st['harvest'].get('released') or {}).get('usd')
    R_, pn0_, pn1_, lim_, acts_, ru_ = run()
    check('B4x-2a. S0-05: the release of a ladder in profit (all 40$ move; the budget stays at the lot\'s 15$) pays its 10$ of profit out to the core (paid_out): the harvest\'s result on the page '
          'is unchanged (+9.55$), the envelope books no day loss and no drawdown, and the loop\'s ladder does not call the sleeve worth less than what was put in (B4: a 10$ day loss, '
          '18% drawdown, the envelope breached, the result -0.45$)', ru_ == 40. and R_['cash'] < .01 and R_['budget_in'] == 15. and abs(float(R_.get('paid_out') or 0) - 10.) < 1e-6
          and abs(pn1_ - pn0_) < .01 and lim_.get('day_loss_usd') == 0. and lim_.get('dd_pct') == 0. and not lim_.get('breach')
          and not any('השרוול שווה' in a_['text'] for a_ in acts_) and acts_, (R_.get('cash'), R_.get('budget_in'), R_.get('paid_out'), pn0_, pn1_, lim_, [a_['text'][:80] for a_ in acts_]))
    R0_, p00_, p01_, lim0_, acts0_, ru0_ = run(dict(hv_release_v2=False))
    check('B4x-2b. ...switch hv_release_v2 off: V0.10 (the budget path: budget 5$, nothing paid out, the books unchanged too)', R0_['budget_in'] == 5. and 'paid_out' not in R0_
          and abs(p01_ - p00_) < .01 and lim0_.get('day_loss_usd') == 0., (R0_.get('budget_in'), R0_.get('paid_out'), p00_, p01_, lim0_))
sect('B4x-2', b4x_2)

def b4x_3():
    def run(safety=None):
        """the balance shows a buy of 14.44$ for 0.0003 BTC that the order poll has not booked; steps of 10 s with no new balance read, then the booking"""
        b_ = bot2(safety=safety, usd=80.); steps1(b_, 1); n0_ = len(b_.st['events']); ref_ = dict(usd=80., btc=0.); k0_ = b_._bal_key()
        b_._usd_drift(False, ref_, 65.56, 0.0003, 0., 0., None)                                   # the balance read that saw it
        for _ in range(4): b_._usd_drift(False, dict(usd=65.56, btc=0.0003), 65.56, 0.0003, 0., 0., None)          # 4 steps, the same read
        c1_ = dict(b_.st.get('usd_carry') or {}); d1_ = b_.st.get('usd_drift')
        b_._usd_drift(False, dict(usd=65.56, btc=0.0003), 65.56, 0.0003, -14.44, 0.0003, None)                 # the order poll books it
        d2_ = b_.st.get('usd_drift'); k1_ = b_._bal_key()
        b_._usd_drift(False, ref_, 65.56, 0.0003, 0., 0., None); n_ = []
        for _ in range(4): b_._bal_n += 1; b_._usd_drift(False, dict(usd=65.56, btc=0.0003), 65.56, 0.0003, 0., 0., None); n_.append((b_.st.get('usd_carry') or {}).get('n'))
        return k0_ == k1_, c1_, d1_, d2_, n_, b_.st.get('usd_drift')
    same_, c1_, d1_, d2_, n_, d3_ = run()
    check('B4x-3. S0-09: an unmatched window waits 3 balance reads, not 3 steps: 5 steps on the same read keep it carried (n 1, no drift), the booking brings it back to 0; with a new read '
          'each time it still becomes drift at the 4th read (B4: drift -14.44$ and a false warning after 4 steps, about 40 s, while the balance is read every 30 s)',
          same_ and c1_.get('n') == 1 and not d1_ and abs(float(d2_ or 0.)) < 1e-6 and n_[:2] == [2, 3] and abs(float(d3_ or 0.) + 14.44) < 1e-6, (same_, c1_, d1_, d2_, n_, d3_))
sect('B4x-3', b4x_3)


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
        # the executor with that plan: no buy (a core target of 50% on an empty core), an entry block; the V0.10 plan (no dq, no risk) buys
        p_ = dict(PLAN1, cycle_id='c13', twin=twin5(), dq=dq_, risk=rk_['accounts']['main'], parts=ex_['parts']); steps1(b_, 2, plan=p_)
        check('S0-13c. the executor given that plan sends no buy: the failed check blocks new entries (dq_entry, like the clock), it does not pause everything',
              not mbuys() and 'איכות הנתונים נכשלה' in str(b_.st.get('dq_entry')) and 'dq' not in b_.st['pauses'], (mbuys(), b_.st.get('dq_entry'), b_.st['pauses']))
        b2_ = bot2(sleeves=True); steps1(b2_, 2, plan=dict(PLAN1, cycle_id='c13o', twin=twin5()))
        check('S0-13c2. ...while the plan V0.10 made in that bar (no dq, no risk) buys the core', len(mbuys()) == 1, mbuys())
        b3_ = bot2(sleeves=True, btc=.0006); steps1(b3_, 2, plan=dict(p_, cycle_id='c13s', twin=twin5(0.)))
        check('S0-13c3. under the same failed plan V7\'s core sells (100% -> 0%): a failed safety part never holds a de-risking sale', [q_ for _, q_ in msells()] == [.0006] and not mbuys(), (msells(), b3_.st['pauses']))
        b4_ = bot2(sleeves=True, safety=dict(plan_parts_gate=False)); steps1(b4_, 2, plan=dict(p_, cycle_id='c13p'))
        check('S0-13c4. switch live.safety.plan_parts_gate off: the executor of V0.10 reads dq_error as any other block (a full pause dq)', 'dq' in b4_.st['pauses'] and not mbuys(), b4_.st['pauses'])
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
        mreset(usd=40., btc=.0007, px=px_); h_ = tempfile.mkdtemp(prefix='b5h_'); B1H.append(h_)       # an account of its own name (no AI, champion or one-route branch of 'main')
        b_ = LB.LiveBot(h_, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01, sleeves=dict(core=True, bid=False, swing=False, lab=False)), notify=NOTES.append, log=lambda *a: None,
                        clock=clock, api_factory=api1, name='b5hold')
        b_.save_keys(MK.KEY, MK.SECRET, 'sub1'); b_.set_plan(dict(PLAN1)); live1(b_); steps1(b_)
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

# ---- B5 fix round: the adversarial verifier's findings on S0-13..S0-16. Each check fails on the code before the round and passes now; the
# switches off still give V0.10 (one new switch, lessons.load_failclosed; the other fixes sit behind the switch of the change they correct).
# The engine's own functions (oc_hold, live_plan_one, x28_extra, plan_parts, lessons.Loop) and real executors against the mock CEX.IO. Mock amounts only.
import lessons as LS6x
NOW5x = time.time(); D5x = 86400.
def och5x(body=None, obj=None):
    """core_hold.json afresh (a text body, an object, or none) and no copy in memory"""
    E.OCHM.update(H=None, alert_day=None, rel={}, dirty=False)
    try: os.remove(E.OCH_PATH())
    except OSError: pass
    if body is not None: open(E.OCH_PATH(), 'w', encoding='utf-8').write(body)
    elif obj is not None: json.dump(obj, open(E.OCH_PATH(), 'w', encoding='utf-8'))
def stub_rt5x(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
    D = pd.DataFrame(dict(target=[.5, 0.]), index=pd.to_datetime([YDAY5, TODAY5]).tz_localize('UTC'))     # the new day's V7 target in reduced mode: 0%
    return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=D, cash=40., btc=.0007, bid_btc=0., short_btc=0., short_entry=None, gate=True,
                L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
PR5x = dict(day=TODAY5, onchain=dict(on=True, source='live', mode='reduced', age_days=3.2, why='mock: Coin Metrics 3.2 days old'), d=None)
def hold5x(name='b5hold', body='{', core_t=.5):
    """an executor of its own (mock 40$ and 0.0007 BTC, its core at core_t since yesterday) and core_hold.json as body (unreadable by default)"""
    mreset(usd=40., btc=.0007, px=48500.); h_ = tempfile.mkdtemp(prefix='b5x_'); B1H.append(h_)
    b_ = LB.LiveBot(h_, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01, sleeves=dict(core=True, bid=False, swing=False, lab=False)), notify=NOTES.append, log=lambda *a: None,
                    clock=clock, api_factory=api1, name=name)
    b_.save_keys(MK.KEY, MK.SECRET, 'sub1'); b_.set_plan(dict(PLAN1)); live1(b_); steps1(b_)
    b_.st['core'].update(btc=.0007, target=core_t, day=YDAY5, pending=False); b_.save(); och5x(body=body)
    return b_
def plan5x(b_, M5):
    E.live_plan_one(b_, M5, PR5x, dict(b5=M5), None, float(M5.close.iloc[-1]), int(M5.index[-1].timestamp()), labt=[], extra=dict(cycle_id='c5x')); return (b_.plan or {}).get('twin') or {}

def b5x_1():
    real_w = E.wjson
    def locked_w(path, obj, **kw):
        if str(path).endswith('core_hold.json'): raise PermissionError(13, 'mock: the file is open in another program', path)
        return real_w(path, obj, **kw)
    full_ = dict(mode='full', age_days=.5); red_ = dict(mode='reduced', age_days=3.2)
    try:
        och5x(obj={'b5x': dict(target=.5, day='2026-12-14', t=round(NOW5x - D5x))}); E.wjson = locked_w
        r1_ = E.oc_hold('b5x', full_, .3, '2026-12-15', NOW5x); r2_ = E.oc_hold('b5x', full_, .3, '2026-12-15', NOW5x + 600)
        r3_ = E.oc_hold('b5x', red_, 0., '2026-12-16', NOW5x + D5x, kept_day='2026-12-15')
        check('B5x-1a. S0-14: core_hold.json reads but cannot be replaced (the Explorer preview): a new full-data target (30%) is kept in memory over the older one in the file (50%), and the '
              'next day in reduced mode holds 30%, not 50% (B5: each read put the file back over memory, so the core moved up from 30% to 50% on stale data: a buy)',
              r1_[0] == .3 and r2_[0] == .3 and r3_[0] == .3 and (r3_[1] or {}).get('held') is True, (r1_, r2_, r3_, E.OCHM.get('H')))
        E.wjson = real_w; r4_ = E.oc_hold('b5x', full_, .4, '2026-12-17', NOW5x + 2 * D5x); f4_ = json.load(open(E.OCH_PATH(), encoding='utf-8')).get('b5x') or {}
        check('B5x-1b. ...once a write goes through the file has the newest target, and the file is read as before', r4_[0] == .4 and f4_.get('target') == .4 and not E.OCHM.get('dirty'), (r4_, f4_, E.OCHM.get('dirty')))
        och5x(); E.wjson = locked_w
        r5_ = E.oc_hold('b5x', full_, .3, '2026-12-15', NOW5x); r6_ = E.oc_hold('b5x', red_, 0., '2026-12-16', NOW5x + D5x, kept_day='2026-12-15')
        check('B5x-1c. ...and with no file at all (its first write failed): the reduced day holds the full-data 30% kept in memory (B5: the reduced 0%, sell everything)',
              r5_[0] == .3 and r6_[0] == .3 and (r6_[1] or {}).get('held') is True, (r5_, r6_))
    finally:
        E.wjson = real_w; och5x()
sect('B5x-1', b5x_1)

def b5x_2():
    red_ = dict(mode='reduced', age_days=3.2); out_ = []
    try:
        for obj_ in ({'b5x': 'garbage'}, {'b5x': dict(target='x', day='2026-12-14', t=1)}, {'b5x': dict(target=.5, day='2026-12-14', t='soon')}):
            och5x(obj=obj_)
            try: out_.append(E.oc_hold('b5x', red_, 0., TODAY5, NOW5x, kept_day=YDAY5))
            except Exception as e_: out_.append(type(e_).__name__)
        check('B5x-2a. S0-14: an entry of core_hold.json that parses but has the wrong shape (not an object, a target or a time that is not a number) is a hold that cannot be read: in reduced mode no '
              'target for real money (the core keeps its own) and a hold error (B5: AttributeError / ValueError out of oc_hold)',
              len(out_) == 3 and all(isinstance(r_, tuple) and r_[0] is None and (r_[1] or {}).get('error') for r_ in out_), out_)
        och5x(obj={'b5x': 'garbage', 'other': dict(target=.4, day=YDAY5, t=round(NOW5x))})
        try: r_ = E.oc_hold('b5x', dict(mode='full', age_days=.5), .6, TODAY5, NOW5x)
        except Exception as e_: r_ = type(e_).__name__
        f_ = json.load(open(E.OCH_PATH(), encoding='utf-8'))
        check('B5x-2b. ...in full mode the entry is written again, the other accounts\' entries kept', r_ == (.6, None) and (f_.get('b5x') or {}).get('target') == .6 and (f_.get('other') or {}).get('target') == .4, (r_, f_))
        sv_ = dict(decide_rt=E.decide_rt, harvest_inputs=E.harvest_inputs, oc_hold=E.oc_hold)
        try:
            E.decide_rt = stub_rt5x; E.harvest_inputs = lambda pr: None; M5 = mins5()
            b_ = hold5x(); E.OCHM['H'] = {'b5hold': 'garbage'}; E.oc_hold = raiser('mock: a bug in the hold'); E.SF.clear(); E.SFN.clear()
            try: tw_ = plan5x(b_, M5); e_ = None
            except Exception as x_: tw_ = {}; e_ = repr(x_)
            check('B5x-2c. ...and when oc_hold raises, the caller\'s fallback reads the copy in memory defensively: an entry of the wrong shape there gives no target and a hold error, and the account still '
                  'gets its plan (B5: AttributeError again, no plan for the account)',
                  e_ is None and 'core_target' in tw_ and tw_.get('core_target') is None and (tw_.get('onchain_hold') or {}).get('error') and 'onchain_hold' in E.SF, (e_, tw_.get('core_target'), tw_.get('onchain_hold')))
        finally: restore5(E, sv_); E.SF.clear(); E.SFN.clear()
    finally: och5x()
sect('B5x-2', b5x_2)

def b5x_3():
    sv_ = dict(decide_rt=E.decide_rt, harvest_inputs=E.harvest_inputs, loop_exposure=E.loop_exposure)
    ai0_ = json.loads(json.dumps({k_: E.AIB.st.get(k_) for k_ in ('authority', 'decisions', 'rt_hist', 'rt_why')}, default=str))
    au0_ = json.loads(json.dumps(E.LOOP.st.get('authority'), default=str)) if 'authority' in E.LOOP.st else KeyError
    def ai_on(x_):
        E.AIB.st['authority'] = dict(on=True, at='mock'); E.AIB.st['rt_hist'] = []
        E.AIB.st['decisions'] = [dict(id=f'd5x{x_:g}', t=time.time(), exposure=x_, source='claude', next_h=24, harvest=None)]
    try:
        E.decide_rt = stub_rt5x; E.harvest_inputs = lambda pr: None; E.AIB.check_authority = lambda v_: False; M5 = mins5()
        ai_on(.2); b_ = hold5x('main'); E.SF.clear(); E.SFN.clear(); tw_ = plan5x(b_, M5); steps1(b_, 2, plan=dict(b_.plan))
        check('B5x-3a. S0-14: the main core\'s hold cannot be read (no V7 target this bar) and the AI brain, with authority, wants 20% against the 50% the core keeps: the lower target goes through at '
              'once (aibrain derisk_free) and the core sells down to it (B5: the brain was skipped, the core kept 50% for up to onchain_hold_days + 1 days)',
              tw_.get('core_target') == .2 and tw_.get('ai') is True and b_.st['core'].get('target') == .2 and len(msells()) >= 1 and not mbuys(),
              (tw_.get('core_target'), tw_.get('ai'), b_.st['core'].get('target'), msells(), mbuys()))
        ai_on(.8); b_ = hold5x('main'); tw_ = plan5x(b_, M5); h_ = list(E.AIB.st.get('rt_hist') or [])
        check('B5x-3b. ...a higher AI target (80%) is not applied (the core keeps its 50%), and the brain\'s clamp record holds the 50% in force, never the 80%',
              tw_.get('core_target') is None and not tw_.get('ai') and (not h_ or abs(h_[-1][1] - .5) < 1e-9) and not any(abs(x_[1] - .8) < 1e-9 for x_ in h_), (tw_.get('core_target'), h_))
        E.AIB.st['authority'] = dict(on=False); E.AIB.st['decisions'] = []
        A_ = E.AUTH.A; A_.update(on=True, frozen=None); A_['champion'] = dict(f='mock_family', t=1., step=3, since=YDAY5, off=0, approved=True)
        E.loop_exposure = lambda f_: .1; b_ = hold5x('main'); tw_ = plan5x(b_, M5)
        check('B5x-3c. ...the champion the authority follows (exposure 10%) lowers the core from the 50% it keeps, within its daily step: 25% (B5: skipped too)',
              tw_.get('core_target') == .25 and (tw_.get('champion') or {}).get('hold_down') is True, (tw_.get('core_target'), tw_.get('champion')))
        A_['champion'] = dict(f='mock_family', t=1., step=3, since=YDAY5, off=0, approved=True, applied=.4, applied_day=YDAY5); c0_ = dict(A_['champion'])
        E.loop_exposure = lambda f_: .9; b_ = hold5x('main'); tw_ = plan5x(b_, M5)
        check('B5x-3d. ...a champion target above it (65%) is not applied, and the champion\'s record is left as it was', tw_.get('core_target') is None and A_['champion'] == c0_, (tw_.get('core_target'), A_['champion'], c0_))
    finally:
        restore5(E, sv_); E.AIB.__dict__.pop('check_authority', None); E.AIB.st.update(ai0_); E.SF.clear(); E.SFN.clear(); och5x()
        if au0_ is KeyError: E.LOOP.st.pop('authority', None)
        else: E.LOOP.st['authority'] = au0_
sect('B5x-3', b5x_3)

def b5x_4():
    b_ = bot2(sleeves=True, btc=.0006); b_.px_live = (48500., clock()); b_._guards = raiser('mock: a bug in the guards')
    with MK.LK: MK.ST['px_fix'] = 40000.        # CEX.IO 17% under the live Bitstamp price
    steps1(b_, 2, plan=dict(PLAN1, px=48500., cycle_id='b5x4', twin=twin5(0.))); s1_ = msells(); p1_ = dict(b_.st['pauses'])
    check('B5x-4a. S0-16: the guards raise before their price check while CEX.IO is 17% under Bitstamp: V7\'s de-risking sale waits as well (the interlocks checked on their own), forced exits '
          'would still go (B5: the sale of 0.0006 BTC went out at the deviant price)', not s1_ and 'מכירות ממתינות' in str(p1_.get('guards')), (s1_, p1_))
    with MK.LK: MK.ST['px_fix'] = 48500.
    for _ in range(3): b_.px_live = (48500., clock() + 1.); steps1(b_, 1, plan=dict(PLAN1, px=48500., cycle_id='b5x4b', twin=twin5(0.)))
    check('B5x-4b. ...when the prices agree again (the guards still raising) the sale goes, and buys still wait', [q_ for _, q_ in msells()] == [.0006] and 'guards' in b_.st['pauses'] and not mbuys(),
          (msells(), b_.st['pauses']))
    b2_ = bot2(sleeves=True, btc=.0006); b2_.px_live = (48500., clock()); b2_._hv_cash_check = raiser('mock: a bug after the interlocks')
    steps1(b2_, 2, plan=dict(PLAN1, px=48500., cycle_id='b5x4c', twin=twin5(0.)))
    check('B5x-4c. ...the guards raising after their interlocks with the prices in line: the de-risking sale goes at once (never held for nothing)',
          [q_ for _, q_ in msells()] == [.0006] and 'guards' in b2_.st['pauses'] and 'מכירות ממתינות' not in b2_.st['pauses']['guards'], (msells(), b2_.st['pauses']))
sect('B5x-4', b5x_4)

def b5x_5():
    b_ = bot2(sleeves=True, btc=.0006); b_.px_live = None
    steps1(b_, 1, plan=dict(PLAN1, px='48500', cycle_id='b5x5a')); p0_ = dict(b_.st['pauses'])          # the guards raise (a plan price that is text): pause guards
    b_.cfg['safety']['guards_failclosed'] = False
    steps1(b_, 2, plan=dict(PLAN1, px=48500., cycle_id='b5x5', twin=twin5(0.)))
    check('B5x-5. S0-16: live.safety.guards_failclosed turned off while its pause is on: the pause ends (V0.10 has none) and V7\'s de-risking sale goes (B5: the pause stayed, and every '
          'non-forced order with it, V7\'s sales too, until an override)', 'guards' in p0_ and 'guards' not in b_.st['pauses'] and [q_ for _, q_ in msells()] == [.0006], (p0_, b_.st['pauses'], msells()))
sect('B5x-5', b5x_5)

LD5x = f'{home}/state/lessons'
def fresh5x():
    E.X28.update(loop=None, extra=None, extra_t=0., parts=None)
    os.makedirs(LD5x, exist_ok=True)
    for f_ in os.listdir(LD5x): os.remove(os.path.join(LD5x, f_))
def blocks5x(ex_): return [(x_.get('id'), x_.get('sleeve')) for x_ in ((ex_ or {}).get('lessons') or {}).get('blocks') or []]
def lesson5x(lid, **kw): return dict(dict(id=lid, key='mock:' + lid, src='gap', value=None, kind='tighten', text='mock: ' + lid, status='promoted', samples={}, created=1, last_seen=1, seen=1), **kw)

def b5x_6():
    try:
        fresh5x(); lo_ = E.x28_loop(); lo_.plan = raiser('mock: a lesson cannot be resolved'); E.x28_extra(force=True); p1_ = dict(E.X28.get('parts') or {})
        del lo_.plan; sw('failclosed_parts', False); ex_ = E.x28_extra(); pp_ = E.plan_parts({'dq': 'ok'})
        b_ = bot2(sleeves=True); b_.set_plan(dict(PLAN1, cycle_id='b5x6', twin=twin5(), parts=pp_, **(ex_ or {}))); bl_ = b_.blocked(entry=True, sleeve='harvest')
        check('B5x-6. S0-15/S0-13: engine_safety.failclosed_parts turned off after a lessons failure, the lessons fine again: no parts.lessons failed in the plan, no cached fail-closed part, and the '
              'executor no longer blocks the harvest (B5: plan_parts kept merging lessons failed, so plan_parts_gate kept blocking bid, swing, harvest and lab; and for a minute the cached '
              'lessons_error blocks too)',
              p1_.get('lessons') == 'failed' and pp_.get('lessons') is None and pp_.get('dq') == 'ok' and ('lessons_error', 'harvest') not in blocks5x(ex_) and bl_ is False, (p1_, pp_, blocks5x(ex_), bl_))
    finally: sw('failclosed_parts', None); fresh5x()
sect('B5x-6', b5x_6)

def b5x_7():
    lj_ = f'{LD5x}/lessons.json'; BADL = '{"mode": "c", "lessons": {"L1": {'; L1 = lesson5x('L1', effect='block_entry', sleeve='harvest')
    def nbad(): return len([f_ for f_ in os.listdir(LD5x) if f_.startswith('lessons.json.bad-')])
    try:
        fresh5x(); open(lj_, 'w').write(BADL); ex1_ = E.x28_extra(force=True); p1_ = (E.X28.get('parts') or {}).get('lessons')
        E.x28_loop().save(); body_ = open(lj_, encoding='utf-8').read()
        check('B5x-7a. S0-15: a lessons.json that cannot be read: the fail-closed part, a copy kept aside, and the loop\'s save does not write its empty state over the file (B5: the next save wrote '
              'over it, so after a restart the lessons were gone, with no alert)', p1_ == 'failed' and ('lessons_error', 'harvest') in blocks5x(ex1_) and body_ == BADL and nbad() == 1, (p1_, blocks5x(ex1_), body_[:40], nbad()))
        json.dump(dict(mode='c', lessons={'L1': L1}, seq=1, log=[], alerts=[]), open(lj_, 'w')); ex2_ = E.x28_extra(force=True); p2_ = (E.X28.get('parts') or {}).get('lessons')
        check('B5x-7b. ...once the file is repaired, the same running engine reads it again: its lesson is in force (L1 blocks the harvest) and the fail-closed part ends (B5: failed until a restart)',
              p2_ == 'ok' and blocks5x(ex2_) == [('L1', 'harvest')] and E.x28_loop().load_error is None, (p2_, blocks5x(ex2_)))
        fresh5x(); sw('load_failclosed', False, 'lessons'); open(lj_, 'w').write(BADL)
        ex3_ = E.x28_extra(force=True); p3_ = (E.X28.get('parts') or {}).get('lessons'); E.x28_loop().save()
        try: ok3_ = isinstance(json.load(open(lj_, encoding='utf-8')), dict)
        except Exception: ok3_ = False
        check('B5x-7c. switch lessons.load_failclosed off: V0.10 (no lessons and no block, no copy aside, and the save writes over the file)', p3_ == 'ok' and not blocks5x(ex3_) and nbad() == 0 and ok3_,
              (p3_, blocks5x(ex3_), nbad(), ok3_))
    finally: sw('load_failclosed', None, 'lessons'); fresh5x()
sect('B5x-7', b5x_7)

def b5x_8():
    lj_ = f'{LD5x}/lessons.json'; L2 = lesson5x('L2', src='measure', effect='min_edge', value=.1, sleeve='bid')
    ST_ = dict(at='mock', best=None, worst=None, sizes=None, by_sleeve={'bid': dict(by_size={'100': dict(edge_net=.5)})}); fp0_ = E.STM.for_plan
    try:
        fresh5x(); json.dump(dict(mode='c', lessons={'L2': L2}, seq=2, log=[], alerts=[]), open(lj_, 'w'))
        E.STM.for_plan = lambda *a, **k: dict(ST_); ex1_ = E.x28_extra(force=True)
        E.STM.for_plan = raiser('mock: the stamp broke'); ex2_ = E.x28_extra(force=True)
        E.X28['stamp_last_t'] = time.time() - 1000; ex3_ = E.x28_extra(force=True); P3_ = dict(E.X28.get('parts') or {})
        sw('x28_max_age_s', 0); ex4_ = E.x28_extra(force=True); sw('x28_max_age_s', None)
        check('B5x-8a. S0-15: a stamp that keeps failing: the lessons use the last good stamp (the range buy\'s measured edge 0.5% over the lesson\'s 0.1%) only while it is younger than '
              'engine_safety.x28_max_age_s (900 s); older, the min_edge lesson blocks the range buy (its edge is not known now) (B5: the last good stamp of any age kept it open)',
              not blocks5x(ex1_) and not blocks5x(ex2_) and blocks5x(ex3_) == [('L2', 'bid')] and P3_.get('stamp') == 'failed' and float(P3_.get('stamp_age_s') or 0) >= 1000,
              (blocks5x(ex1_), blocks5x(ex2_), blocks5x(ex3_), P3_))
        check('B5x-8b. engine_safety.x28_max_age_s 0: no limit (the last good stamp of any age, as the cache of V0.10)', not blocks5x(ex4_), blocks5x(ex4_))
    finally: E.STM.for_plan = fp0_; sw('x28_max_age_s', None); fresh5x()
sect('B5x-8', b5x_8)

# ---- B5 fix round: the new switch (lessons.DEF, the section and its _doc, _doc_V0.11)
cx5x_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('B5x. the new switch lessons.load_failclosed: on in lessons.DEF and in config.example.json, explained in the section\'s _doc and in _doc_V0.11',
      LS6x.DEF.get('load_failclosed') is True and cx5x_['lessons'].get('load_failclosed') is True and 'load_failclosed' in cx5x_['lessons'].get('_doc', '') and 'lessons.load_failclosed' in (cx5x_.get('_doc_V0.11') or {}),
      (LS6x.DEF.get('load_failclosed'), cx5x_['lessons'].get('load_failclosed')))


# ======================================================================================================================================
# B6 (S0-18, S0-19, S0-20, S0-21): the paper accounts V5 and V6 after a failed run, the frozen arena replayed every hour, a lesson on V7's core,
# and the authority that raised risk by itself (the AI's consent phrase it supplied, outside the 24-hour governance delay). The real engine's
# own code (the V5/V6 lines of mainloop compiled as they are, replay_job, liveness_off, the authority's routes and gov_tick), lessons.Loop, and
# real executors against the mock CEX.IO; every amount is a mock value. Each check fails on V0.10 and passes on the fix; each switch off gives
# V0.10 back (checked too).
import inspect as _insp, textwrap as _tw, lessons as LS6

# ---- B6 / S0-18 (engine F9): NameError in the V5/V6 PaceSkip path skipped the rest of the bar
def s18():
    s_ = _insp.getsource(E.mainloop); iv5_ = s_.index('# V5: the main account'); i0_ = s_.rfind('\n', 0, s_.rfind('try:     # 9.9.2', 0, iv5_)) + 1; i1_ = s_.find('\n', s_.index("tk('V6')", i0_)) + 1
    body_ = _tw.dedent(s_[i0_:i1_])           # the V5 and V6 blocks of mainloop exactly as they are, run as one function
    exec(compile('def bar_v56(m,pr,run,I_,Fb,px,bar,pday_,prev5,N5,base5,prev6,N6,base6,t3):\n    V5v=V6v=None\n' + _tw.indent(body_, '    ') + '    return V5v,V6v\n', 'mainloop-v5v6', 'exec'), E.__dict__)
    cols_ = ['time', 'track', 'side', 'price', 'btc', 'usd']
    def ok5(m, pr, start, I_, F, *a): pr.setdefault('v5_trips', {}); return dict(L=pd.DataFrame(columns=cols_), cash=50., btc=.001, bid_btc=0., order=None, RT=[], choices=[], interest=0.)
    def bad5(m, pr, start, I_, F, *a): pr.setdefault('v5_trips', {}); return dict(L=pd.DataFrame(columns=cols_))     # as decide_v5: the trips first, then the ledger write fails
    sv_ = dict(decide_v5=E.decide_v5, decide_v6=E.decide_v6, LED5=E.LED5, LED6=E.LED6)
    M6 = mins5(1); bar_ = int(M6.index[-1].timestamp()); px_ = 48500.
    a_ = dict(m=M6, pr=dict(day='2026-12-15'), run=dict(v5_start='2026-01-01', v6_start='2026-01-01'), I_=None, Fb=None, px=px_, bar=bar_, pday_=7, prev5=None, N5=0, base5=None, prev6=None, N6=0, base6=None, t3=None)
    def bar(i, px=px_):
        E.SF.clear(); E.CYC['stages'] = {}
        try: return E.bar_v56(**dict(a_, bar=bar_ + 300 * i, px=px)), None
        except Exception as e_: return None, e_
    try:
        E.decide_v6 = lambda m, pr, start, I_, F, *a: dict(ok5(m, pr, start, I_, F), cash=40.); E.LED6 = f'{home}/state/ledger_v6_b6.csv'
        def fresh(): E.PXD.pop('v5', None); E.PXD.pop('v6', None); E.PACE.setdefault('day', {}).pop('old', None); a_['pr'] = dict(day='2026-12-15')
        fresh(); E.decide_v5 = bad5; E.LED5 = f'{home}/no_such_dir/ledger_v5.csv'
        r1_, e1_ = bar(0); sf1_ = sorted(E.SF); r2_, e2_ = bar(1); sf2_ = sorted(E.SF)
        E.decide_v5 = ok5; E.LED5 = f'{home}/state/ledger_v5_b6.csv'; r3_, e3_ = bar(2); r4_, e4_ = bar(3, px=50000.)
        check('S0-18a. V5 fails on the first bar of a prep (its ledger cannot be written): on the next bar of the same prep the block returns, V5 is tried again and reported (stage_fail V5), V6 is marked from its own '
              'last run (V0.10: UnboundLocalError out of the V5 block: V6, paper V7, CUR, the history and the daily jobs skipped until the next prep)',
              e1_ is None and 'V5' in sf1_ and e2_ is None and 'V5' in sf2_ and r2_[1] == 40. + .001 * px_ and 'v6' in E.PXD, (e1_, sf1_, e2_, sf2_, r2_))
        check('S0-18b. once V5 runs again it is kept (PXD v5) and the bars after it in the prep are marked to the price from it',
              e3_ is None and e4_ is None and 'v5' in E.PXD and r3_[0] == 50. + .001 * px_ and abs(r4_[0] - (50. + .001 * 50000.)) < 1e-9 and r4_[1] == 40. + .001 * 50000., (e3_, e4_, r3_, r4_))
        sw('pace_skip_pxd', False); fresh(); E.decide_v5 = bad5; E.LED5 = f'{home}/no_such_dir/ledger_v5.csv'; bar(0); r5_, e5_ = bar(1); sw('pace_skip_pxd', None)
        check('S0-18c. switch engine_safety.pace_skip_pxd off: V0.10 (the second bar raises NameError out of the block)', isinstance(e5_, NameError), repr(e5_))
    finally:
        sw('pace_skip_pxd', None); restore5(E, sv_); E.PXD.pop('v5', None); E.PXD.pop('v6', None); E.SF.clear(); E.__dict__.pop('bar_v56', None)
sect('S0-18', s18)


# ---- B6 / S0-19 (engine F15): the frozen arena was still replayed every hour for up to 600 s
def s19():
    ix_ = pd.date_range(pd.Timestamp('2018-01-01', tz='UTC'), pd.Timestamp.now(tz='UTC').floor('h'), freq='1h')
    c_ = 15000. * np.exp(np.cumsum(np.random.default_rng(1).normal(0, .006, len(ix_))))
    h0_ = E.BHX.get('h'); rc0_ = E.conf.get('replay'); fz0_ = dict(E.conf.get('freeze') or {})
    def fresh():
        E.RPX.update(r=None, busy=False)
        for f_ in ('state/replay.json',): shutil.rmtree(f'{home}/{f_}', ignore_errors=True) if os.path.isdir(f'{home}/{f_}') else (os.path.exists(f'{home}/{f_}') and os.remove(f'{home}/{f_}'))
    def rows(): r_ = E.replay(); return len(r_.st.get('arena') or []), [g_.get('part') for g_ in (r_.st.get('gates') or {}).get('parts', [])]
    try:
        E.BHX['h'] = pd.DataFrame(dict(open=c_, high=c_ * 1.002, low=c_ * .998, close=c_, volume=1.), index=ix_)
        E.conf['replay'] = dict(start='2018-01-01', vault_days=365, budget_s=2)        # 600 s in config.example.json
        fresh(); t0_ = time.time(); E.replay_job(); dt1_ = time.time() - t0_; n1_, g1_ = rows()
        check('S0-19a. the arena frozen (freeze.arena, the default): the hourly replay steps no arena day and runs no arena gate, in no time (V0.10: day after day for budget_s, every hour, and gate_arena daily)',
              E.FRZ('arena') and n1_ == 0 and 'arena' not in g1_ and dt1_ < 2., (n1_, g1_, round(dt1_, 2)))
        sw('replay_follows_freeze', False); fresh(); E.replay_job(); n2_, g2_ = rows(); sw('replay_follows_freeze', None)
        check('S0-19b. switch engine_safety.replay_follows_freeze off: V0.10 (the frozen arena replayed: arena rows and its gate)', n2_ > 0 and 'arena' in g2_, (n2_, g2_))
        E.conf.setdefault('freeze', {})['arena'] = False; fresh(); E.replay_job(); n3_, g3_ = rows(); E.conf['freeze'] = dict(fz0_)
        check('S0-19c. the arena unfrozen by the user (freeze.arena false): replayed as before', n3_ > 0 and 'arena' in g3_, (n3_, g3_))
        lo_ = set(E.liveness_off()); sw('replay_follows_freeze', False); lo0_ = set(E.liveness_off()); sw('replay_follows_freeze', None)
        check('S0-19d. parts frozen on purpose are not reported "stale" (the arena, the replay that the arena\'s hourly save kept fresh, the coins, the scenario engine); switch off: V0.10',
              {'arena', 'replay', 'multi', 'scen'} <= lo_ and not ({'arena', 'replay', 'multi'} & lo0_), (sorted(lo_), sorted(lo0_)))
    finally:
        sw('replay_follows_freeze', None); E.BHX['h'] = h0_; E.conf['freeze'] = fz0_
        if rc0_ is None: E.conf.pop('replay', None)
        else: E.conf['replay'] = rc0_
        fresh()
sect('S0-19', s19)


# ---- B6 / S0-20 (learning F3): a '*' min_edge lesson blocked V7's own core buys
def s20():
    def loop6(**cfg):
        h_ = tempfile.mkdtemp(prefix='b6l_'); B1H.append(h_); L_ = LS6.Loop(h_, cfg=cfg)
        L_.feed_measure(dict(since='2026-12-01', rows=[dict(tf='1h', usd=100, holds=False, p=.4, mean_net=-.1, n=40, promised=.4)]))      # mock: a measured percent that did not hold
        L_.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'mock: core lots lose'); L_.observe('errors', 'errors:x:*', 'size_mult', .5, '*', 'mock: lots of an unknown track lose')
        L_.observe('gap', 'gap:blk', 'block_entry', None, '*', 'mock: every entry'); L_.observe('gap', 'gap:core', 'block_entry', None, 'core', 'mock: core entries')
        for x_ in L_.st['lessons'].values(): x_['status'] = 'promoted'
        return L_
    P_ = loop6().plan(stamp=None); sl_ = sorted({b_['sleeve'] for b_ in P_['blocks']})
    check('S0-20a. a \'*\' min_edge lesson with no measured edge (every frame today), a \'*\' block and a core block, all in force: entry blocks for bid, swing, harvest and lab, never the core, and never \'*\' '
          '(V0.10: core, bid, swing, harvest and lab, plus \'*\' and core blocks: V7\'s core buy waited)', sl_ == ['bid', 'harvest', 'lab', 'swing'] and P_['enforce'] is True, sl_)
    check('S0-20b. a size lesson on the core is kept and listed but not in the plan; a \'*\' size lesson is a factor for the four other sleeves (V0.10: core 0.5 and \'*\' 0.5, applied to the core)',
          P_['size'] == {s_: .5 for s_ in ('bid', 'swing', 'harvest', 'lab')} and 'core' not in P_['min_edge'] and '*' not in P_['min_edge'], (P_['size'], P_['min_edge']))
    P0_ = loop6(core_exempt=False).plan(stamp=None); sl0_ = sorted({b_['sleeve'] for b_ in P0_['blocks']})
    check('S0-20c. switch lessons.core_exempt off: V0.10 (the core and \'*\' blocked, the core and \'*\' size factors)', 'core' in sl0_ and '*' in sl0_ and P0_['size'] == {'core': .5, '*': .5}, (sl0_, P0_['size']))
    # the executor (live on the mock): a plan of V0.10 (a '*' block, a '*' size of 0, a core block) and a core target of 50% on an empty core
    LZ = dict(mode='a', enforce=True, blocks=[dict(id='L1', sleeve='*', why='mock'), dict(id='L2', sleeve='core', why='mock')], size={'*': 0., 'core': 0.}, relax=[], ids=['L1', 'L2'])
    b_ = bot2(sleeves=True); steps1(b_, 2, plan=dict(PLAN1, cycle_id='c20', twin=twin5(), lessons=LZ))
    check('S0-20d. the executor given such a plan still buys V7\'s core (its whole size); the other sleeves stay blocked (V0.10: the core buy waited on the lesson)',
          len(mbuys()) == 1 and b_._lesson_block('core') is None and b_.blocked(entry=True, sleeve='bid') and b_._entry_usd('core', 50.)[0] == 50. and b_._entry_usd('bid', 50.)[0] == 0., (mbuys(), b_.st['core'].get('blocked_why')))
    b0_ = bot2(sleeves=True, safety=dict(lessons_no_core=False)); steps1(b0_, 2, plan=dict(PLAN1, cycle_id='c20o', twin=twin5(), lessons=LZ))
    check('S0-20e. switch live.safety.lessons_no_core off: V0.10 (no core buy, the core\'s size cut to 0)', not mbuys() and b0_._lesson_block('core') is not None and b0_._entry_usd('core', 50.)[0] == 0., mbuys())
    b1_ = bot2(sleeves=True, btc=.0006); steps1(b1_, 2, plan=dict(PLAN1, cycle_id='c20s', twin=twin5(0.), lessons=LZ))
    check('S0-20f. a lesson never touches a sale: under the same plan V7\'s core sells (100% -> 0%)', [q_ for _, q_ in msells()] == [.0006] and not mbuys(), msells())
sect('S0-20', s20)


# ---- B6 / S0-21 (learning F28): the authority gave the AI authority over the real core with the AI's consent phrase it supplied itself
def s21():
    k0_ = {k_: json.loads(json.dumps(E.LOOP.st.get(k_), default=str)) for k_ in ('authority', 'verdicts', 'ledger')}; lp_ = E.x28_loop(); ls0_ = json.loads(json.dumps(lp_.st, default=str)); lo0_ = getattr(lp_, 'authority_on', False)
    acc0_ = dict(E.ACCTS); day_ = time.strftime('%Y-%m-%d', time.gmtime()); SA6 = E.AIB.set_authority
    def setup():
        SA6(False); E.ACCTS.clear()
        for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_.startswith('authority:') or k_ == 'ai_authority']: E.gov_cancel(k_, 'בדיקה')
        E.LOOP.st['authority'] = dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[]); lp_.authority_on = True      # as AUTH.set(True) leaves it
        E.LOOP.st['verdicts'] = {'ai': dict(verdict='מועמד לקידום'), 'brain': dict(verdict='מועמד לקידום', vs_bench=dict(t=2.8))}
        E.LOOP.st['ledger'] = dict(E.LOOP.st.get('ledger') or {}, brain=[['2026-12-10', 1000., 80.], ['2026-12-11', 1010., 80.]])
        lp_.st['lessons'] = {'L71': dict(id='L71', key='gap:event_window', src='gap', kind='expand', effect='gate_relax', value='event_window', status='ready', text='mock: lifting the event-window gate would have helped',
                                         sleeve='*', tf=None, code=None, created=0, samples={}, evidence={}, shadow={}, repeat={}, events=[], seen=1)}
    try:
        setup(); E.auth_sync(); n0_ = len(SENT); acts_ = E.AUTH.daily({}, day_, aib=E.AIB, lessons=lp_, routes={}); pr_ = E.AUTH.A.get('proposals') or {}
        check('S0-21a. the loop calls the AI a candidate and a gate-lifting lesson is ready: the authority does neither by itself; it proposes both (on the card, one message each) and nothing waits in the governance list '
              '(V0.10: the AI\'s authority over the real core turned on with the phrase the authority supplied, the gate lifted, no 24 hours)',
              not (E.AIB.st.get('authority') or {}).get('on') and lp_.st['lessons']['L71']['status'] == 'ready' and {'ai', 'lesson:L71', 'follow'} <= set(pr_) and not E.AUTH.A.get('champion')
              and not [k_ for k_ in (E._gov_load().get('pending') or {}) if k_.startswith('authority:') or k_ == 'ai_authority'] and sum('סמכות:' in t_ for t_ in SENT[n0_:]) == 3, (sorted(pr_), SENT[n0_:]))
        r1_ = post('/api/loop/authority', dict(action='approve', kind='follow', confirm=CLICK)); r2_ = post('/api/loop/authority', dict(action='approve', kind='lesson:L71', confirm=CLICK))
        r3_ = post('/api/loop/authority', dict(action='approve', kind='ai', confirm=CLICK)); r4_ = post('/api/loop/authority', dict(action='approve', kind='nope', confirm=CLICK))
        check('S0-21b. your click on a proposal is a request of 24 hours (the AI\'s is the AI page\'s own request); nothing changes now; an unknown proposal is refused',
              r1_.get('pending') and r2_.get('pending') and r3_.get('pending') and r4_.get('ok') is False and pend('authority:follow') and pend('authority:lesson:L71') and pend('ai_authority')
              and not E.AUTH.A.get('champion') and lp_.st['lessons']['L71']['status'] == 'ready' and not (E.AIB.st.get('authority') or {}).get('on'), (r1_, r2_, r3_, r4_))
        for k_ in ('authority:follow', 'authority:lesson:L71', 'ai_authority'): due(k_)
        E.gov_tick(); c_ = E.AUTH.champion_target(.5, lambda f_: .8)
        check('S0-21c. when they come due they apply: the champion approved and the core moves 25% of the way (57.5%), the lesson promoted (the gate lifted), the AI\'s authority on; each recorded as applied',
              (E.AUTH.A.get('champion') or {}).get('approved') is True and c_ and abs(c_['target'] - .575) < 1e-9 and lp_.st['lessons']['L71']['status'] == 'promoted' and (E.AIB.st.get('authority') or {}).get('on')
              and last('authority:follow').get('result') == 'הופעל' and last('authority:lesson:L71').get('result') == 'הופעל', (E.AUTH.A.get('champion'), c_, last('authority:follow'), last('authority:lesson:L71')))
        setup(); E.AUTH.daily({}, day_, aib=E.AIB, lessons=lp_, routes={}); post('/api/loop/authority', dict(action='approve', kind='follow', confirm=CLICK))
        E.LOOP.st['authority']['frozen'] = dict(t='x', why='mock'); due('authority:follow'); E.gov_tick(); fz_ = dict(last('authority:follow')); E.LOOP.st['authority']['frozen'] = None
        post('/api/loop/authority', dict(action='approve', kind='follow', confirm=CLICK)); r5_ = post('/api/loop/authority', dict(action='off'))
        check('S0-21d. checked again when due: frozen meanwhile, it is not applied; turning the authority off cancels the approvals it waits on',
              fz_.get('result') == 'נכשל' and not E.AUTH.A.get('champion') and r5_.get('ok') and not pend('authority:follow') and last('authority:follow').get('result') == 'בוטל', (fz_, r5_, last('authority:follow')))
        # (V0.11 S2E, the owner's decision: enforce.raise_by_owner ships on and holds these raises whatever this switch says; V0.10 = both off)
        rb_ = E.conf.setdefault('enforce', {}).get('raise_by_owner'); setup(); sw('authority_reduce_only', False); E.auth_sync(); on_ = [a_.get('action') for a_ in E.AUTH.daily({}, day_, aib=E.AIB, lessons=lp_, routes={})]; held_ = not (E.AIB.st.get('authority') or {}).get('on') and not E.AUTH.A.get('champion')
        E.conf['enforce']['raise_by_owner'] = 'off'; setup(); sw('authority_reduce_only', False); E.auth_sync(); acts0_ = E.AUTH.daily({}, day_, aib=E.AIB, lessons=lp_, routes={}); iv_ = E.influence_view(); sw('authority_reduce_only', None)
        E.conf['enforce'].pop('raise_by_owner'); E.conf['enforce'].update({} if rb_ is None else dict(raise_by_owner=rb_)); E.auth_sync()
        check('S0-21e0. authority_reduce_only off with enforce.raise_by_owner as shipped (on): the AI\'s authority and the champion still wait for you', held_ and 'ai_on' not in on_ and E.EN('raise_by_owner') == 'on', on_)
        check('S0-21e. switch engine_safety.authority_reduce_only off: V0.10 (the AI\'s authority on at once with the phrase the authority supplies, the champion followed, the lesson promoted, no proposals)',
              (E.AIB.st.get('authority') or {}).get('on') and E.AUTH.A.get('champion') and lp_.st['lessons']['L71']['status'] == 'promoted' and not E.AUTH.A.get('proposals')
              and any(a_.get('action') == 'ai_on' for a_ in acts0_), [a_.get('action') for a_ in acts0_])
        setup(); E.AUTH.daily({}, day_, aib=E.AIB, lessons=lp_, routes={}); br_ = next(r_ for r_ in E.influence_view()['rows'] if r_['key'] == 'brain'); br0_ = next(r_ for r_ in iv_['rows'] if r_['key'] == 'brain')
        check('S0-21f. the influence map says a candidate waits for your approval and moves no money yet; switch off: V0.10 (it moves money now)',
              not br_['moves_money_now'] and 'האישור שלך' in (br_.get('needs') or '') and br0_['moves_money_now'], (br_, br0_))
        js_ = open(os.path.join(APP, 'auth.js'), encoding='utf-8').read()
        c_ = http.client.HTTPConnection('127.0.0.1', port_, timeout=30); c_.request('GET', '/api/loop'); la_ = (json.loads(c_.getresponse().read()) or {}).get('authority') or {}; c_.close()
        check('S0-21g. the authority card (/api/loop) has the proposals and says the authority only lowers risk by itself; it shows each with an approve button that posts its kind with the click approval',
              la_.get('reduce_only') is True and {'ai', 'follow', 'lesson:L71'} <= set(la_.get('proposals') or {}) and "action: action, kind: kind, confirm: 'אישור בלחיצה'" in js_ and "btn('אשר: '" in js_
              and 'Object.keys(props)' in js_ and 'A.reduce_only' in js_, (la_.get('reduce_only'), list(la_.get('proposals') or {})))
    finally:
        sw('authority_reduce_only', None); E.auth_sync(); SA6(False); E.ACCTS.clear(); E.ACCTS.update(acc0_)
        for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_.startswith('authority:') or k_ == 'ai_authority']: E.gov_cancel(k_, 'בדיקה')
        for k_, v_ in k0_.items():
            if v_ is None: E.LOOP.st.pop(k_, None)
            else: E.LOOP.st[k_] = v_
        lp_.st = ls0_; lp_.authority_on = lo0_; lp_.save()
sect('S0-21', s21)

# ---- B6: the switches are in config.example.json, on, explained in _doc_V0.11 (and in their sections), and on the safety page
cx6_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv6_ = cx6_.get('_doc_V0.11') or {}; ESW6 = ('pace_skip_pxd', 'replay_follows_freeze', 'authority_reduce_only')
check('B6. the new switches: engine_safety (ENGINE_V006) pace_skip_pxd, replay_follows_freeze, authority_reduce_only; lessons.core_exempt (lessons.DEF, the section\'s _doc); live.safety.lessons_no_core (V006_SAFE); '
      'all on in config.example.json and explained in _doc_V0.11',
      all(cx6_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv6_ for k_ in ESW6) and cx6_['lessons'].get('core_exempt') is True and LS6.DEF.get('core_exempt') is True
      and 'core_exempt' in (cx6_['lessons'].get('_doc') or '') and 'lessons.core_exempt' in dv6_ and cx6_['live']['safety'].get('lessons_no_core') is True and LB.V006_SAFE.get('lessons_no_core', (None,))[0] is True
      and 'live.safety.lessons_no_core' in dv6_, [k_ for k_ in ESW6 if cx6_['engine_safety'].get(k_) is not True or ('engine_safety.' + k_) not in dv6_])

# ---- B6 fix round: what an adversarial check of B6 found. Each check fails on B6 as it was and passes on the fix; each switch off gives V0.10
# (one new switch, engine_safety.pace_skip_prep; the authority's fixes sit behind engine_safety.authority_reduce_only, the switch of the change
# they correct). The authority and the loop of this package on mock folders, the engine's own routes and gov_tick, and the V5/V6 lines of
# mainloop compiled as they are. Mock amounts only.
import re as _re6x


def loop6x(xa, T_):
    """a loop and an authority of this package in a mock folder, on the test clock T_ (expand_auto = xa)"""
    h_ = tempfile.mkdtemp(prefix='b6x_'); B1H.append(h_); os.makedirs(h_ + '/state', exist_ok=True)
    L_ = E.LP.Loop(h_, log=lambda *a: None, notify=lambda t: None, clock=lambda: T_[0]); m_ = []
    return L_, E.AUT.Authority(L_, notify=m_.append, log=lambda *a: None, clock=lambda: T_[0], limits=dict(expand_auto=xa)), m_


def ladder6x(acts): return [a_['action'] for a_ in acts].count('ladder_down')


# B6x-1 (S0-21): the loop's ladder at level 2 that the V0.10 authority set itself stayed after the upgrade: the loop kept raising the harvest by itself
def b6x_1():
    T_ = [1.8e9]
    L1, A1, m1 = loop6x(True, T_); A1.set(True, equity=56.); lv0_ = L1.level(); T_[0] += 3 * 86400; A1.lim['expand_auto'] = False; n1_ = len(m1)
    a1_ = A1.daily({}, '2027-01-04'); T_[0] += 86400; a1b_ = A1.daily({}, '2027-01-05')
    check('B6x-1a. a V0.10 install with the authority on (the ladder at level 2 with the phrase the authority supplied), after the upgrade: the next daily puts the ladder back at level 1 '
          '(the envelope stays: the loop still lowers by itself), once, with one message (B6: level 2 kept, the loop raised the harvest by itself)',
          lv0_ == 2 and L1.level() == 1 and L1.st['envelope']['on'] and ladder6x(a1_) == 1 and not ladder6x(a1b_) and sum('סולם האוטונומיה' in t_ for t_ in m1[n1_:]) == 1, (lv0_, L1.level(), [a_['action'] for a_ in a1_], m1[n1_:]))
    L2, A2, _ = loop6x(True, T_); A2.set(True, equity=56.); T_[0] += 86400; A2.daily({}, '2027-01-01', ratio=1.); T_[0] += 86400; A2.daily({}, '2027-01-02', ratio=.75); fz_ = (bool(A2.A.get('frozen')), L2.level())
    T_[0] += 7200; A2.release(); lr_ = L2.level(); A2.lim['expand_auto'] = False; T_[0] += 86400; a2_ = A2.daily({}, '2027-01-03', ratio=.75)
    check('B6x-1b. a V0.10 release of a freeze (the ladder back at level 2 then, hours after the authority was turned on): back at level 1 too', fz_ == (True, 1) and lr_ == 2 and L2.level() == 1 and ladder6x(a2_) == 1,
          (fz_, lr_, L2.level(), [a_['action'] for a_ in a2_]))
    L3, A3, _ = loop6x(False, T_); A3.set(True, equity=56.); r3_ = L3.set_autonomy(2, E.LP.AUTO_CONFIRM); T_[0] += 86400; a3_ = A3.daily({}, '2027-01-06')
    L4, A4, _ = loop6x(True, T_); A4.set(True, equity=56.); T_[0] += 3600; L4.set_autonomy(2, E.LP.AUTO_CONFIRM); A4.lim['expand_auto'] = False; T_[0] += 86400; a4_ = A4.daily({}, '2027-01-07')
    T_[0] += 7200; A3.A['frozen'] = dict(t='x', why='mock'); A3.release(); T_[0] += 86400; a3b_ = A3.daily({}, '2027-01-08')
    check('B6x-1c. a level 2 you confirmed yourself on the loop page stays: in the same minute as an "on" that set no ladder, an hour after a V0.10 "on", and after a release that set no ladder',
          r3_['ok'] and L3.level() == 2 and not ladder6x(a3_) and L4.level() == 2 and not ladder6x(a4_) and not ladder6x(a3b_), (L3.level(), L4.level(), [a_['action'] for a_ in a3_ + a4_ + a3b_]))
    L5, A5, _ = loop6x(False, T_); A5.set(True, equity=56.); L5.st['autonomy'].update(level=2, confirmed_at=None); T_[0] += 86400; a5_ = A5.daily({}, '2027-01-09')
    check('B6x-1d. level 2 with no confirmation time (no click of yours: set_autonomy always writes it) goes back too', L5.level() == 1 and ladder6x(a5_) == 1, (L5.level(), [a_['action'] for a_ in a5_]))
    L6, A6, _ = loop6x(True, T_); A6.set(True, equity=56.); T_[0] += 86400; a6_ = A6.daily({}, '2027-01-10')
    check('B6x-1e. expand_auto True (engine_safety.authority_reduce_only off): V0.10 (level 2 stays, no ladder record, no on_reduce_only mark)', L6.level() == 2 and not ladder6x(a6_) and 'on_reduce_only' not in A6.A,
          (L6.level(), [a_['action'] for a_ in a6_]))
sect('B6x-1', b6x_1)


def setup6x(lp_):
    """the engine's authority on, the loop calling the AI a candidate, no AI authority and nothing waiting (as s21's setup)"""
    E.AIB.set_authority(False); E.ACCTS.clear()
    for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_.startswith('authority:') or k_ == 'ai_authority']: E.gov_cancel(k_, 'בדיקה')
    E.LOOP.st['authority'] = dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[]); lp_.authority_on = True
    E.LOOP.st['verdicts'] = {'ai': dict(verdict='מועמד לקידום'), 'brain': dict(verdict='מועמד לקידום', vs_bench=dict(t=2.8))}
    E.LOOP.st['ledger'] = dict(E.LOOP.st.get('ledger') or {}, brain=[['2026-12-10', 1000., 80.], ['2026-12-11', 1010., 80.]])
    lp_.st['lessons'] = {}; E.auth_sync(); E.AUTH.daily({}, time.strftime('%Y-%m-%d', time.gmtime()), aib=E.AIB, lessons=lp_, routes={})


def aion6x(): return bool((E.AIB.st.get('authority') or {}).get('on'))


# B6x-2 (S0-21): the AI's authority approved on the authority's card was a plain request: turning the authority off did not cancel it (it applied
# 24 hours later) or turn it off once applied (ai_by_authority was never set), and it applied while the authority was frozen
def b6x_2():
    k0_ = {k_: json.loads(json.dumps(E.LOOP.st.get(k_), default=str)) for k_ in ('authority', 'verdicts', 'ledger')}; lp_ = E.x28_loop(); ls0_ = json.loads(json.dumps(lp_.st, default=str))
    lo0_ = getattr(lp_, 'authority_on', False); acc0_ = dict(E.ACCTS)
    try:
        setup6x(lp_); r1_ = post('/api/loop/authority', dict(action='approve', kind='ai', confirm=CLICK)); by1_ = ((E._gov_load().get('pending') or {}).get('ai_authority') or {}).get('args', {}).get('by')
        r2_ = post('/api/loop/authority', dict(action='off'))
        check('B6x-2a. the AI approved on the authority\'s card waits as the authority\'s (by="authority"); turning the authority off cancels it (B6: it stayed and applied 24 hours later)',
              r1_.get('pending') and by1_ == 'authority' and r2_.get('ok') and not pend('ai_authority') and last('ai_authority').get('result') == 'בוטל', (r1_, by1_, r2_, last('ai_authority')))
        setup6x(lp_); post('/api/loop/authority', dict(action='approve', kind='ai', confirm=CLICK)); due('ai_authority'); E.gov_tick(); on1_ = aion6x(); ab_ = E.AUTH.A.get('ai_by_authority')
        r3_ = post('/api/loop/authority', dict(action='off')); on2_ = aion6x()
        check('B6x-2b. when it comes due it applies and belongs to the authority (ai_by_authority); turning the authority off turns it off with the rest (B6: it stayed on)',
              on1_ and ab_ is True and last('ai_authority').get('result') == 'הופעל' and r3_.get('ok') and not on2_, (on1_, ab_, last('ai_authority'), on2_))
        setup6x(lp_); post('/api/loop/authority', dict(action='approve', kind='ai', confirm=CLICK)); E.LOOP.st['authority']['frozen'] = dict(t='x', why='mock'); due('ai_authority'); E.gov_tick()
        fz_ = dict(last('ai_authority')); on3_ = aion6x(); E.LOOP.st['authority']['frozen'] = None
        check('B6x-2c. frozen meanwhile: it is not applied, as the authority\'s other approvals (AUTH.apply) (B6: the AI\'s authority went on under the freeze)',
              fz_.get('result') == 'נכשל' and fz_.get('code') == 'authority' and not on3_, (fz_, on3_))
        setup6x(lp_); r4_ = post('/api/aibrain/authority', dict(on=True, confirm=CLICK, by='authority')); by4_ = ((E._gov_load().get('pending') or {}).get('ai_authority') or {}).get('args', {}).get('by')
        post('/api/loop/authority', dict(action='off')); p4_ = pend('ai_authority'); E.gov_cancel('ai_authority', 'בדיקה')
        check('B6x-2d. the AI page\'s own request stays yours: turning the authority off leaves it waiting, and a "by" in its body is not written into it', r4_.get('pending') and by4_ is None and p4_, (r4_, by4_, p4_))
        setup6x(lp_); sw('gov_delay', False); r5_ = post('/api/loop/authority', dict(action='approve', kind='ai', confirm=CLICK)); on5_ = aion6x(); ab5_ = E.AUTH.A.get('ai_by_authority'); sw('gov_delay', None)
        post('/api/loop/authority', dict(action='off')); on6_ = aion6x()
        check('B6x-2e. with the governance delay off it applies at once and belongs to the authority the same way (off turns it off)', r5_.get('ok') and on5_ and ab5_ is True and not on6_, (r5_, on5_, ab5_, on6_))
    finally:
        sw('gov_delay', None); E.AIB.set_authority(False); E.ACCTS.clear(); E.ACCTS.update(acc0_)
        for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_.startswith('authority:') or k_ == 'ai_authority']: E.gov_cancel(k_, 'בדיקה')
        for k_, v_ in k0_.items():
            if v_ is None: E.LOOP.st.pop(k_, None)
            else: E.LOOP.st[k_] = v_
        lp_.st = ls0_; lp_.authority_on = lo0_; lp_.save(); E.auth_sync()
sect('B6x-2', b6x_2)


# B6x-3 (S0-21): with engine_safety.authority_reduce_only off, proposals stored while it was on were still approvable and on the card, and the
# next daily left 'proposals': {} in the state (V0.10 had neither)
def b6x_3():
    k0_ = {k_: json.loads(json.dumps(E.LOOP.st.get(k_), default=str)) for k_ in ('authority', 'verdicts', 'ledger')}; lp_ = E.x28_loop(); ls0_ = json.loads(json.dumps(lp_.st, default=str))
    lo0_ = getattr(lp_, 'authority_on', False); acc0_ = dict(E.ACCTS)
    try:
        # (V0.11 S2E: V0.10 = enforce.raise_by_owner off too; it ships on by the owner's decision, and then the raises stay proposals)
        rb_ = E.conf.setdefault('enforce', {}).get('raise_by_owner'); E.conf['enforce']['raise_by_owner'] = 'off'
        setup6x(lp_); st0_ = set(E.LOOP.st['authority'].get('proposals') or {}); sw('authority_reduce_only', False); E.auth_sync()
        r1_ = post('/api/loop/authority', dict(action='approve', kind='follow', confirm=CLICK)); p1_ = pend('authority:follow')
        c_ = http.client.HTTPConnection('127.0.0.1', port_, timeout=30); c_.request('GET', '/api/loop'); la_ = (json.loads(c_.getresponse().read()) or {}).get('authority') or {}; c_.close()
        vw_ = E.AUTH.view(); E.AUTH.daily({}, time.strftime('%Y-%m-%d', time.gmtime()), aib=E.AIB, lessons=lp_, routes={}); kept_ = 'proposals' in E.LOOP.st['authority']
        check('B6x-3a. switch engine_safety.authority_reduce_only off: V0.10: a proposal stored while it was on is not approvable ("unknown action", nothing waits), not on the card (/api/loop, the '
              'authority\'s view), and the next daily leaves no "proposals" in the state (B6: approvable until the next daily, then {})',
              {'follow', 'ai'} <= st0_ and r1_.get('ok') is False and r1_.get('error') == 'פעולה לא מוכרת' and not p1_ and 'proposals' not in la_ and 'proposals' not in vw_ and 'reduce_only' not in vw_ and not kept_,
              (sorted(st0_), r1_, p1_, sorted(la_), kept_))
    finally:
        E.conf['enforce'].pop('raise_by_owner', None); E.conf['enforce'].update({} if rb_ is None else dict(raise_by_owner=rb_))
        sw('authority_reduce_only', None); E.auth_sync(); E.AIB.set_authority(False); E.ACCTS.clear(); E.ACCTS.update(acc0_)
        for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_.startswith('authority:') or k_ == 'ai_authority']: E.gov_cancel(k_, 'בדיקה')
        for k_, v_ in k0_.items():
            if v_ is None: E.LOOP.st.pop(k_, None)
            else: E.LOOP.st[k_] = v_
        lp_.st = ls0_; lp_.authority_on = lo0_; lp_.save()
sect('B6x-3', b6x_3)


# B6x-4 (S0-18): a V5 that failed on the first bar of a new preparation, while PXD held the run of the one before, was marked from those holdings
# all day and never tried again (D, V3 and V4 the same since V0.06). Now a new preparation drops the last runs (paper_prep; engine_safety.pace_skip_prep)
def b6x_4():
    s_ = _insp.getsource(E.mainloop); iv5_ = s_.index('# V5: the main account'); i0_ = s_.rfind('\n', 0, s_.rfind('try:     # 9.9.2', 0, iv5_)) + 1; i1_ = s_.find('\n', s_.index("tk('V6')", i0_)) + 1
    exec(compile('def bar_v56x(m,pr,run,I_,Fb,px,bar,pday_,prev5,N5,base5,prev6,N6,base6,t3):\n    V5v=V6v=None\n' + _tw.indent(_tw.dedent(s_[i0_:i1_]), '    ') + '    return V5v,V6v\n', 'mainloop-v5v6x', 'exec'), E.__dict__)
    cols_ = ['time', 'track', 'side', 'price', 'btc', 'usd']
    def ok5(cash):
        def f_(m, pr, start, I_, F, *a): pr.setdefault('v5_trips', {}); return dict(L=pd.DataFrame(columns=cols_), cash=cash, btc=.001, bid_btc=0., order=None, RT=[], choices=[], interest=0.)
        return f_
    def bad5(m, pr, start, I_, F, *a): pr.setdefault('v5_trips', {}); return dict(L=pd.DataFrame(columns=cols_))
    sv_ = dict(decide_v5=E.decide_v5, decide_v6=E.decide_v6, LED5=E.LED5, LED6=E.LED6); ppr0_ = dict(E.PPR); M6 = mins5(1); bar_ = int(M6.index[-1].timestamp()); px_ = 48500.
    a_ = dict(m=M6, pr=None, run=dict(v5_start='2026-01-01', v6_start='2026-01-01'), I_=None, Fb=None, px=px_, bar=bar_, pday_=None, prev5=None, N5=0, base5=None, prev6=None, N6=0, base6=None, t3=None)
    def bar(i):
        E.SF.clear(); E.CYC['stages'] = {}
        try: return E.bar_v56x(**dict(a_, bar=bar_ + 300 * i, pday_=E.PPR['n'])), sorted(E.SF), None
        except Exception as e_: return None, sorted(E.SF), e_
    def run():
        E.PXD.pop('v5', None); E.PXD.pop('v6', None); E.PACE.setdefault('day', {}).pop('old', None)
        p7_ = dict(day='2026-12-15'); E.paper_prep(p7_); a_['pr'] = p7_; E.decide_v5 = ok5(50.); E.LED5 = f'{home}/state/ledger_v5_b6x.csv'; r0_ = bar(0)
        p8_ = dict(day='2026-12-16'); E.paper_prep(p8_); a_['pr'] = p8_; E.decide_v5 = bad5; E.LED5 = f'{home}/no_such_dir/ledger_v5.csv'; r1_ = bar(1); r2_ = bar(2)
        E.decide_v5 = ok5(60.); E.LED5 = f'{home}/state/ledger_v5_b6x.csv'; r3_ = bar(3); return r0_, r1_, r2_, r3_
    try:
        E.decide_v6 = lambda m, pr, start, I_, F, *a: dict(ok5(40.)(m, pr, start, I_, F)); E.LED6 = f'{home}/state/ledger_v6_b6x.csv'
        r0_, r1_, r2_, r3_ = run()
        check('B6x-4a. V5 ran in the preparation before (50$ + 0.001 BTC) and fails on the first bar of a new one: on the next bar it is tried again and reported (stage_fail V5), not marked from the holdings '
              'of the preparation before; once it runs again it is marked from its new run; V6, which ran in this preparation, from its own (B6 and V0.10: marked all day from yesterday\'s run, no retry)',
              r0_[0] and r0_[0][0] == 50. + .001 * px_ and 'V5' in r1_[1] and r2_[2] is None and 'V5' in r2_[1] and r2_[0][0] is None and r2_[0][1] == 40. + .001 * px_ and r3_[0][0] == 60. + .001 * px_,
              (r0_, r1_, r2_, r3_))
        sw('pace_skip_prep', False); r0b_, r1b_, r2b_, _ = run(); sw('pace_skip_prep', None)
        check('B6x-4b. switch engine_safety.pace_skip_prep off: V0.10 (the second bar of the new preparation is marked from the run of the preparation before, V5 not tried again)',
              r2b_[2] is None and 'V5' not in r2b_[1] and r2b_[0][0] == 50. + .001 * px_, (r1b_, r2b_))
        P_ = dict(E.PXD); p9_ = dict(day='2026-12-17'); E.PXD.update(d=1, v3=1, v4=1, v5=dict(c5=1., b5=0.), v6=dict(c6=1., b6=0.)); E.paper_prep(p9_); left_ = sorted(E.PXD); E.PXD.clear(); E.PXD.update(P_)
        check('B6x-4c. a new preparation drops the last runs of D, V3, V4, V5 and V6 (mainloop counts it with paper_prep(pr))', not left_ and 'paper_prep(pr)' in s_ and "if PPR['pr'] is not pr" not in s_, left_)
    finally:
        sw('pace_skip_prep', None); restore5(E, sv_); E.PXD.pop('v5', None); E.PXD.pop('v6', None); E.SF.clear(); E.__dict__.pop('bar_v56x', None); E.PPR.update(ppr0_)
sect('B6x-4', b6x_4)


# B6x-5 (S0-18): every 'except PaceSkip:' handler of mainloop reads the last run from PXD, and every skip checks that PXD has it (the plan's
# static check: V0.10's V5 and V6 handlers read c5/b5_, c6/b6_, which exist only after a run of this process succeeded)
def b6x_5():
    s_ = _insp.getsource(E.mainloop); hs_ = [m_.start() for m_ in _re6x.finditer(r'except PaceSkip:', s_)]; gs_ = [l_.strip() for l_ in s_.split('\n') if 'raise PaceSkip()' in l_]
    bad_ = [s_[i_:i_ + 80] for i_ in hs_ if 'PXD[' not in s_[i_:s_.find('except Exception', i_)]]
    check('B6x-5. mainloop: the five paper accounts\' PaceSkip handlers (D, V3, V4, V5, V6) each read PXD, and each skip checks PXD first', len(hs_) == 5 and not bad_ and len(gs_) == 5 and all('in PXD' in l_ for l_ in gs_),
          (len(hs_), bad_, gs_))
sect('B6x-5', b6x_5)

# ---- B6 fix round: the new switch (engine_safety, ENGINE_V006, _doc_V0.11) and the documented fix round of authority_reduce_only
check('B6x. the new switch engine_safety.pace_skip_prep is on in config.example.json, on the safety page (ENGINE_V006) and explained in _doc_V0.11; the fix round is in authority_reduce_only\'s explanation',
      cx6_['engine_safety'].get('pace_skip_prep') is True and 'pace_skip_prep' in E.ENGINE_V006 and 'engine_safety.pace_skip_prep' in dv6_ and 'תיקון B6' in dv6_.get('engine_safety.authority_reduce_only', ''),
      cx6_['engine_safety'].get('pace_skip_prep'))

# ======================================================================================================================================
# B7 (S0-22, S0-23, S0-24, S0-25): the start-up and the continuity. One engine per bot folder (engine.lock) and the computer-wide guard
# before anything reads or writes state; an earlier bot that did not answer is moved only when nothing says it still runs, as one
# transaction that a crash cannot split; a folder's real-account files come only from the same main account; the recomputed paper ledgers
# and the hash-chained decision record are not mixed. Real engine starts (python app/engine.py of this package in a throwaway folder
# without frozen/, so a start that gets past the start-up stops at the frozen check with 7) and this package's upgrade.py and lineage.py.
# Mock folders, mock keys and mock amounts only. Each check fails on V0.10 and passes on the fix; each switch off gives V0.10 back.
import subprocess, socket, errno as _en7, glob as _gl7, csv as _csv7
from http.server import BaseHTTPRequestHandler as _BH7, ThreadingHTTPServer as _TS7
UP7 = E.UPG; LN7 = E.LIN; T7 = []; ENG7 = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
def tmp7(): d_ = tempfile.mkdtemp(prefix='b7_'); T7.append(d_); return d_
def W7(root, rel, data):
    p_ = os.path.join(root, *rel.split('/')); os.makedirs(os.path.dirname(p_), exist_ok=True)
    open(p_, 'wb' if isinstance(data, bytes) else 'w', **({} if isinstance(data, bytes) else dict(encoding='utf-8'))).write(data); return p_
def hold7(folder):
    """the test's own OS lock on <folder>/engine.lock (fcntl / msvcrt directly, not instlock): an engine of V0.11 running in that folder"""
    fh_ = open(os.path.join(folder, 'engine.lock'), 'a+')
    try:
        if os.name == 'nt':
            import msvcrt; fh_.seek(0); msvcrt.locking(fh_.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl; fcntl.flock(fh_.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: fh_.close(); raise
    return fh_
def can_lock7(folder):
    try: hold7(folder).close(); return True
    except OSError: return False
def age7(p_, s_):
    t_ = time.time() - s_; os.utime(p_, (t_, t_))
def busy7():
    """a bot that runs but is too busy to answer: its port accepts connections (the kernel does that) and never answers HTTP"""
    s_ = socket.socket(); s_.bind(('127.0.0.1', 0)); s_.listen(16); cs_ = []
    def acc_():
        while True:
            try: c_, _ = s_.accept(); cs_.append(c_)
            except Exception: return
    threading.Thread(target=acc_, daemon=True).start(); return s_, s_.getsockname()[1]
def closed_port7():
    s_ = socket.socket(); s_.bind(('127.0.0.1', 0)); p_ = s_.getsockname()[1]; s_.close(); return p_
def bf7(root, name, version, state=True, keys=None, hb_age=3600, port=None, cfg=None):
    """a bot folder as test_v003_continue's: app/engine.py with its version, a state with a real account (mock), optional keys"""
    f_ = os.path.join(root, name, 'BTC_Bot_Live'); W7(f_, 'app/engine.py', f"PKG='BTC_Bot_Live_v{version}.zip'\n")
    W7(f_, 'config.example.json', json.dumps(dict(port=8765, continuity=dict(auto=True))))
    if state:
        W7(f_, 'state/run.json', json.dumps(dict(start='2026-12-09', v7_start='2026-12-08'))); W7(f_, 'state/live/state.json', json.dumps(dict(mode='live', orders={})))
        W7(f_, 'data/record/2026-12-10_book10s.csv.gz', b'x' * 100); W7(f_, 'learn/forecasts.csv', 'made,h\n2026-12-09,1\n')
        W7(f_, 'config.json', json.dumps(dict(cfg or {}, port=8770, mine=True))); W7(f_, 'state/heartbeat.csv', '1796842080\n')
        for q_ in ('heartbeat.csv', 'run.json'): age7(os.path.join(f_, 'state', q_), hb_age)
        if port: W7(f_, 'state/port.txt', str(port))
    if keys: W7(f_, 'secrets/cex_keys.json', json.dumps(dict(key=keys[0], secret='s', account_id=keys[1])))
    return f_
def where7(old_, new_): return {d_: ('new' if os.path.exists(os.path.join(new_, d_)) else '') + ('old' if os.path.exists(os.path.join(old_, d_)) else '') for d_ in UP7.MOVE}
def stay7(old_, new_):
    """nothing moved: every part is still in the old folder, and the new one holds none of it (its own state, if any, is its own)"""
    return all(os.path.exists(os.path.join(old_, d_)) for d_ in UP7.MOVE) and not os.path.exists(os.path.join(new_, 'state', 'run.json')) and not any(os.path.exists(os.path.join(new_, d_)) for d_ in ('data', 'learn', 'secrets', 'config.json'))
NL7 = lambda *a: None


# ---- B7 / S0-22 (engine F34): the start-up changes state before the single-instance guard
def eng_home7(cfg=None, parent=None):
    """a throwaway bot folder with this package's app/ and config.example.json, no frozen/ (a start past the start-up stops with 7)"""
    h_ = os.path.join(parent or tmp7(), 'new', 'BTC_Bot_Live'); os.makedirs(h_)
    shutil.copytree(APP, h_ + '/app', ignore=shutil.ignore_patterns('__pycache__')); shutil.copy(os.path.join(APP, '..', 'config.example.json'), h_ + '/config.example.json')
    if cfg: json.dump(cfg, open(h_ + '/config.json', 'w', encoding='utf-8'))
    return h_
def stage_mig7(h_):
    """this folder's state (an open order of the copy that runs) and a migration staged from another folder (what a second copy applied)"""
    W7(h_, 'state/run.json', json.dumps(dict(v7_start='2026-12-10'))); W7(h_, 'state/live/state.json', json.dumps(dict(mode='off', orders={'blFIRST1': dict(side='buy', status='open')})))
    src_ = tmp7(); W7(src_, 'state/run.json', json.dumps(dict(v7_start='2026-11-01'))); W7(h_, 'state/migrate_from.json', json.dumps(dict(src=src_, version='0.08')))
def run7(h_, extra=None, drop=(), code=None, timeout=300):
    env_ = {k_: v_ for k_, v_ in os.environ.items() if k_ != 'BOT_TEST_BASE'}
    env_.update(BOT_HOME=h_, BOT_PORT='9', BOT_NO_CONTINUE='1', BOT_MULTI='1', BOT_OPEN='0', PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', BOT_WS_URL='ws://127.0.0.1:9',
                BOT_REST_URL='http://127.0.0.1:9/x', BOT_INSTALL_ROOTS='')
    env_.update(extra or {})
    for k_ in drop: env_.pop(k_, None)
    a_ = [sys.executable, '-X', 'utf8', h_ + '/app/engine.py'] if code is None else [sys.executable, '-X', 'utf8', '-c', code]
    p_ = subprocess.run(a_, env=env_, cwd=h_, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return p_.returncode, (p_.stdout + p_.stderr)
def mig7(h_): return bool(_gl7.glob(h_ + '/state_before_migrate_*')) or not os.path.exists(h_ + '/state/migrate_from.json')
def guard7():
    """the computer-wide guard as another bot holds it: (socket we hold or None, held by someone)"""
    g_ = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try: g_.bind(('127.0.0.1', 58765)); g_.listen(1); return g_, True
    except OSError: g_.close(); return None, True
def s22():
    # S1: this folder's engine.lock is held (the copy that runs): the second start ends with 3 and touches nothing
    h_ = eng_home7(); stage_mig7(h_); run0_ = open(h_ + '/state/run.json').read(); lk_ = hold7(h_)
    try: rc_, out_ = run7(h_)
    finally: lk_.close()
    check('S0-22a. a second start of a folder whose engine runs (engine.lock held) ends with 3 before anything: the staged migration is not applied, the running copy\'s state and order stay (V0.10: 7, state moved aside)',
          rc_ == 3 and not mig7(h_) and open(h_ + '/state/run.json').read() == run0_ and 'blFIRST1' in open(h_ + '/state/live/state.json').read() and 'engine.lock' in out_, (rc_, out_[-600:]))
    # S2: the lock is free: the start goes on as before (the migration applied), and the OS frees the lock when the process ends
    h2_ = eng_home7(); stage_mig7(h2_); rc2_, out2_ = run7(h2_)
    check('S0-22b. with the folder free the start goes on as before (migration applied, stops at the frozen check with 7), and engine.lock is free once the process ended',
          rc2_ == 7 and mig7(h2_) and os.path.isfile(h2_ + '/engine.lock') and can_lock7(h2_), (rc2_, out2_[-600:]))
    # S3: the switch off gives V0.10 (no lock: the second copy applies the migration under the running one)
    h3_ = eng_home7(cfg=dict(engine_safety=dict(startup_lock=False))); stage_mig7(h3_); lk_ = hold7(h3_)
    try: rc3_, out3_ = run7(h3_)
    finally: lk_.close()
    check('S0-22c. engine_safety.startup_lock false: V0.10 (no folder lock: the start applies the staged migration although engine.lock is held)', rc3_ == 7 and mig7(h3_), (rc3_, out3_[-400:]))
    # S4: the engine imported as a module (evaluate.py baseline, a wrapper) in a folder whose bot runs: it stops before any change
    h4_ = eng_home7(); stage_mig7(h4_); lk_ = hold7(h4_)
    try: rc4_, out4_ = run7(h4_, code=f"import os,sys; os.environ['BOT_HOME']={h4_!r}; sys.path.insert(0,{h4_ + '/app'!r}); sys.argv=['engine.py']; import engine")
    finally: lk_.close()
    check('S0-22d. an import of the engine in a folder whose bot runs (evaluate.py) stops before it changes anything (V0.10: it applied the migration)', rc4_ not in (0, 7) and not mig7(h4_), (rc4_, out4_[-400:]))
    check('S0-22e. the engine imported here (this test) holds its own folder\'s lock for its life: a start of that folder now would end with 3',
          getattr(E, 'STARTLK', {}).get('on') is True and E.STARTLK.get('lock') not in (None, E.ILK.UNAVAILABLE) and not can_lock7(home), getattr(E, 'STARTLK', None))
    # a lock file that cannot be opened (here: engine.lock is a folder; a read-only folder on a PC): told, and the start goes on as V0.10
    h5_ = eng_home7(); stage_mig7(h5_); os.makedirs(h5_ + '/engine.lock'); rc5_, out5_ = run7(h5_)
    check('S0-22f. engine.lock that cannot be opened: the start says so and goes on as V0.10 (it is not refused: 7, the migration applied); held() answers None (the port and heartbeat decide)',
          rc5_ == 7 and mig7(h5_) and 'could not be opened' in out5_ and hasattr(E, 'ILK') and E.ILK.held(h5_) is None, (rc5_, out5_[-400:]))
    # a continue cut by a power cut (its journal says 'moving'): the next start undoes it right after the folder lock, before anything reads state
    h8_ = eng_home7(); s8_ = tmp7(); W7(s8_, 'state/run.json', json.dumps(dict(v7_start='2026-11-01'))); W7(s8_, 'learn/x.txt', 'x')
    pl8_ = [[os.path.join(s8_, 'state'), os.path.join(h8_, 'state')], [os.path.join(s8_, 'learn'), os.path.join(h8_, 'learn')]]
    os.rename(*pl8_[0]); json.dump(dict(status='moving', src=s8_, t=time.time() - 5, plan=pl8_, done=[pl8_[0]]), open(h8_ + '/continue_tx.json', 'w'))
    rc8_, out8_ = run7(h8_); tx8_ = json.load(open(h8_ + '/continue_tx.json')) if os.path.exists(h8_ + '/continue_tx.json') else {}
    check('S0-22j. a continue cut in the middle (journal "moving") is undone at the next start before anything reads state: the earlier folder has its parts back (V0.10: left split)',
          rc8_ == 7 and os.path.isfile(s8_ + '/state/run.json') and os.path.isfile(s8_ + '/learn/x.txt') and tx8_.get('status') == 'rolled_back' and 'continue recovery' in out8_, (rc8_, tx8_.get('status'), out8_[-400:]))
    # S5: the computer-wide guard is held by another bot, this folder has its own state (nothing to hand over): ends with 3 before the restore
    g_, _ = guard7()
    try:
        h6_ = eng_home7(); W7(h6_, 'state/run.json', json.dumps(dict(v7_start='2026-12-10'))); W7(h6_, 'restore/pending.zip', b'PK not a real backup')
        rc6_, out6_ = run7(h6_, drop=('BOT_MULTI',))
    finally:
        if g_: g_.close()
    check('S0-22g. another bot on this computer holds the guard and there is nothing to hand over: the start ends with 3 before the restore (restore/pending.zip untouched; V0.10: the restore ran first)',
          rc6_ == 3 and os.path.isfile(h6_ + '/restore/pending.zip') and open(h6_ + '/restore/pending.zip', 'rb').read() == b'PK not a real backup', (rc6_, out6_[-500:]))
    # S6: the V0.03 flow under the early guard: the new folder (no state) stops the old bot, which held the guard, and continues it
    g_ = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try: g_.bind(('127.0.0.1', 58765)); g_.listen(1); gok_ = True
    except OSError: g_.close(); gok_ = False
    if gok_:
        par_ = tmp7(); hn_ = eng_home7(parent=par_)
        class FH_(_BH7):
            def log_message(self, *a): pass
            def do_GET(self):
                b_ = b'{"ok":true,"bot":"BTC_Bot_Live"}'; self.send_response(200); self.send_header('Content-Length', str(len(b_))); self.end_headers(); self.wfile.write(b_)
            def do_POST(self):
                self.rfile.read(int(self.headers.get('Content-Length') or 0)); b_ = b'{"ok":true}'
                self.send_response(200); self.send_header('Content-Length', str(len(b_))); self.end_headers(); self.wfile.write(b_)
                if self.path.startswith('/api/tools/shutdown'):
                    def off_():
                        time.sleep(.5); g_.close(); fs_.shutdown(); fs_.server_close()
                    threading.Thread(target=off_, daemon=True).start()
        fs_ = _TS7(('127.0.0.1', 0), FH_); threading.Thread(target=fs_.serve_forever, daemon=True).start()
        old_ = bf7(par_, 'old', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=fs_.server_address[1]); W7(old_, 'state/token.txt', 'tok')
        try: rc7_, out7_ = run7(hn_, extra=dict(BOT_CONTINUE_ANY_OS='1'), drop=('BOT_MULTI', 'BOT_NO_CONTINUE'))
        finally:
            try: g_.close(); fs_.shutdown(); fs_.server_close()
            except Exception: pass
        check('S0-22h. the V0.03 flow still works under the early guard: the new folder stops the old bot (which held the guard), continues it, and goes on (7)',
              rc7_ == 7 and os.path.isfile(hn_ + '/state/continued.json') and os.path.isfile(hn_ + '/state/run.json') and not os.path.exists(old_ + '/state'), (rc7_, out7_[-700:]))
    else: print('SKIP S0-22h: 127.0.0.1:58765 is held by another program here')
    i_ = lambda s_: ENG7.index(s_)
    check('S0-22i. in engine.py the folder lock, the recovery of a cut continue and the early guard come before numpy and before the restore, the continue, the migration and the history merge; one_instance() keeps the early guard',
          i_('ILK.acquire(HOME') < i_('UPG.recover_tx(HOME') < i_("STARTLK['guard']=ILK.guard()") < i_('import numpy as np') < i_('TL.apply_pending_restore(HOME') < i_('CONTINUED=UPG.auto_continue(HOME,print)')
          < i_('MIGRATED=UPG.apply_migration(HOME,print)') < i_('LINEAGE=LIN.merge_all(HOME') and i_('UPG.recover_tx(HOME') < i_("for d in ('data/historical','data/updates','state','learn'): os.makedirs")
          and 'if ILK.GUARD[0] is not None: GUARD[0]=ILK.GUARD[0]; return True' in ENG7)
sect('S0-22', s22)


# ---- B7 / S0-23 (engine F35): auto_continue moves a running bot's folders when its ping times out, with no rollback
def s23():
    os.environ['BOT_INSTALL_ROOTS'] = ''; rs0_ = getattr(UP7, 'REQUIRE_STOPPED', False); TXF7 = getattr(UP7, 'TX_FILE', 'continue_tx.json')
    try:
        # A1: the source runs but is busy: its port accepts connections, the ping gets no answer
        r_ = tmp7(); srv_b, pb_ = busy7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=pb_); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        try: a1_ = UP7.auto_continue(new_, log=NL7, wait_s=3)
        finally: srv_b.close()
        check('S0-23a. a source that runs but is busy (its port accepts connections, the ping got no answer) is not moved: pending, everything stays in the old folder (V0.10: moved from under it)',
              a1_ and a1_.get('pending') and a1_.get('alive') == 'port' and set(where7(old_, new_).values()) == {'old'} and not os.path.exists(new_ + '/state/run.json'), (a1_, where7(old_, new_)))
        # A1b: closed by hand a minute ago (nothing listens, heartbeat fresh): pending, and the next start continues by itself (staged)
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=60, port=closed_port7()); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        a1b_ = UP7.auto_continue(new_, log=NL7, wait_s=3); st_ = json.load(open(new_ + '/state/continue_from.json')) if os.path.exists(new_ + '/state/continue_from.json') else {}
        check('S0-23b. a source whose heartbeat is a minute old (closed by hand, or busy starting) is not moved; the continue is staged, so the next start retries it (it does not become a fresh start for good)',
              a1b_ and a1b_.get('pending') and a1b_.get('alive') == 'heartbeat' and a1b_.get('retry') is True and stay7(old_, new_) and st_.get('src') == os.path.abspath(old_), (a1b_, st_))
        # A2: a source of V0.11 whose engine.lock is held (no port.txt, heartbeat an hour old)
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False); lk_ = hold7(old_)
        try: a2_ = UP7.auto_continue(new_, log=NL7, stop=lambda *a: None)
        finally: lk_.close()
        check('S0-23c. a source whose engine.lock is held (its engine runs) is not moved even with no port and an old heartbeat: pending (lock)',
              a2_ and a2_.get('pending') and a2_.get('alive') == 'lock' and set(where7(old_, new_).values()) == {'old'}, a2_)
        # a free engine.lock is the answer only where that folder takes it (engine_safety.startup_lock); the port is asked in every case
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=60, cfg=dict(engine_safety=dict(startup_lock=False))); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(old_, 'engine.lock', '1 x\n'); a2b_ = UP7.auto_continue(new_, log=NL7, stop=lambda *a: None)
        r2_ = tmp7(); old2_ = bf7(r2_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=60); new2_ = bf7(r2_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(old2_, 'engine.lock', '1 x\n'); a2c_ = UP7.auto_continue(new2_, log=NL7, stop=lambda *a: None)
        check('S0-23d. a free engine.lock of a folder whose lock is switched off says nothing (its fresh heartbeat keeps it pending); of a folder that takes its lock it is the answer (moved)',
              a2b_ and a2b_.get('alive') == 'heartbeat' and stay7(old_, new_) and a2c_ and a2c_.get('ok') is True and set(where7(old2_, new2_).values()) == {'new'}, (a2b_, a2c_))
        # A3: stopped an hour ago, nothing listens: continued as before, the journal removed
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600, port=closed_port7()); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        a3_ = UP7.auto_continue(new_, log=NL7, wait_s=3)
        check('S0-23e. a source stopped an hour ago is continued as before: every part moved, MOVED_TO.txt written, no journal left',
              a3_ and a3_.get('ok') is True and set(a3_['moved']) == set(UP7.MOVE) and set(where7(old_, new_).values()) == {'new'} and os.path.isfile(old_ + '/' + UP7.MOVED_NOTE)
              and not os.path.exists(new_ + '/' + TXF7), a3_)
        # A4: a rename fails in the middle (Windows: a file open in learn/): every part goes back, this folder's own state too
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(new_, 'state/continue_from.json', json.dumps(dict(src=old_))); W7(new_, 'state/mine.json', '"own fresh state"')
        rn0_, ct0_ = os.rename, shutil.copytree; bad_ = os.path.join(old_, 'learn')
        def rn_(a, b, *k, **kw):
            if os.path.abspath(a) == bad_: raise PermissionError(13, 'The process cannot access the file because it is being used by another process', a)
            return rn0_(a, b, *k, **kw)
        def ct_(a, b, *k, **kw):
            if os.path.abspath(a) == bad_: raise PermissionError(13, 'in use', a)
            return ct0_(a, b, *k, **kw)
        os.rename, shutil.copytree = rn_, ct_
        try:
            try: a4_ = UP7.auto_continue(new_, log=NL7, stop=lambda *a: True)
            except Exception as e_: a4_ = dict(exception=f'{type(e_).__name__}: {e_}'[:120])
        finally: os.rename, shutil.copytree = rn0_, ct0_
        tx_ = json.load(open(new_ + '/' + TXF7)) if os.path.exists(new_ + '/' + TXF7) else {}
        check('S0-23f. a rename that fails in the middle puts every part back where it was (and this folder\'s own state back), the journal says rolled_back, no MOVED_TO.txt (V0.10: an exception and a split)',
              a4_.get('ok') is False and a4_.get('pending') and all(os.path.exists(os.path.join(old_, d_)) for d_ in UP7.MOVE) and not any(os.path.exists(os.path.join(new_, d_)) for d_ in ('data', 'learn', 'secrets', 'config.json'))
              and os.path.isfile(new_ + '/state/mine.json') and not _gl7.glob(new_ + '/*_before_continue_*')
              and tx_.get('status') == 'rolled_back' and not os.path.exists(old_ + '/' + UP7.MOVED_NOTE), (a4_, where7(old_, new_), tx_.get('status')))
        # A4b: another drive (a rename cannot move it): refused cleanly with the reason
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        def rx_(a, b, *k, **kw):
            if os.path.abspath(a).startswith(os.path.abspath(old_) + os.sep): raise OSError(_en7.EXDEV, 'Invalid cross-device link', a)
            return rn0_(a, b, *k, **kw)
        os.rename = rx_
        try:
            try: a4b_ = UP7.auto_continue(new_, log=NL7, stop=lambda *a: True)
            except Exception as e_: a4b_ = dict(exception=f'{type(e_).__name__}: {e_}'[:120])
        finally: os.rename = rn0_
        check('S0-23g. a new folder on another drive: nothing moves, the page says to put the new folder on the same drive', a4b_.get('pending') and 'כונן אחר' in (a4b_.get('error') or '') and set(where7(old_, new_).values()) == {'old'}, a4b_)
        # A5: a journal left 'moving' (a crash or a power cut in the middle): undone at the next start
        def plan7(old_, new_, stamp_='X'):
            st_ = []; sh_ = os.path.join(new_, 'state')
            if os.path.isdir(sh_) and os.listdir(sh_): st_.append((sh_, os.path.join(new_, f'state_before_continue_{stamp_}')))
            for d_ in UP7.MOVE:
                a_, b_ = os.path.join(old_, d_), os.path.join(new_, d_)
                if not os.path.exists(a_): continue
                if os.path.exists(b_) and not (d_ == 'state' and st_): st_.append((b_, os.path.join(new_, f'{d_}_before_continue_{stamp_}')))
                st_.append((a_, b_))
            return st_
        rec_ = getattr(UP7, 'recover_tx', None); res5_ = {}
        for case_ in ('recorded', 'makedirs', 'unrecorded'):
            r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
            if case_ == 'makedirs': W7(new_, 'state/run.json', '{"mine": 1}'); W7(new_, 'learn/own.txt', 'own')
            pl_ = plan7(old_, new_); tx_ = dict(status='moving', src=old_, t=time.time(), plan=[list(x) for x in pl_], done=[])
            json.dump(tx_, open(os.path.join(new_, 'continue_tx.json'), 'w'))
            n_ = {'recorded': 2, 'makedirs': 1, 'unrecorded': 3}[case_]
            for k_, (a_, b_) in enumerate(pl_[:n_]):
                rn0_(a_, b_)
                if case_ != 'unrecorded' or k_ < 2: tx_['done'].append([a_, b_]); json.dump(tx_, open(os.path.join(new_, 'continue_tx.json'), 'w'))
            if case_ == 'makedirs':          # the next start makes these before anything (V0.10's engine, line 'os.makedirs'): empty folders
                for d_ in ('data/historical', 'data/updates', 'state', 'learn'): os.makedirs(os.path.join(new_, d_), exist_ok=True)
            out_ = rec_(new_, NL7) if rec_ else None
            res5_[case_] = (out_, where7(old_, new_), os.path.isfile(new_ + '/state/run.json') if case_ == 'makedirs' else None,
                            os.path.isfile(new_ + '/learn/own.txt') if case_ == 'makedirs' else None, sorted(x for x in os.listdir(new_) if '_before_continue_' in x))
        ok5_ = lambda c_, own_=False: ((res5_[c_][0] or {}).get('recovered') and (res5_[c_][0] or {}).get('status') == 'rolled_back' and not res5_[c_][4]
                                       and (all('old' in v_ for v_ in res5_[c_][1].values()) and res5_[c_][2] and res5_[c_][3] if own_ else set(res5_[c_][1].values()) == {'old'}))
        check('S0-23h. a continue cut by a crash (journal "moving") is undone at the next start: every part back in the old folder', bool(rec_) and ok5_('recorded'), res5_.get('recorded'))
        check('S0-23i. also after the next start made its empty folders first, with this folder\'s own state set aside (it comes back)', bool(rec_) and ok5_('makedirs', True), res5_.get('makedirs'))
        check('S0-23j. also when the power failed between a rename and its record (the plan is undone from the disk, not only the recorded steps)', bool(rec_) and ok5_('unrecorded'), res5_.get('unrecorded'))
        # A6: the switch off gives V0.10 (the busy source is moved)
        r_ = tmp7(); srv_b, pb_ = busy7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=pb_); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(new_, 'config.example.json', json.dumps(dict(port=8765, continuity=dict(auto=True, safe_move=False))))
        try: a6_ = UP7.auto_continue(new_, log=NL7, wait_s=3)
        finally: srv_b.close()
        check('S0-23k. continuity.safe_move false: V0.10 (the busy source is moved, no journal)', a6_ and a6_.get('ok') is True and set(where7(old_, new_).values()) == {'new'} and not os.path.exists(new_ + '/' + TXF7), a6_)
        # A7: the page's confirmed stop (staged): continues at once although the heartbeat is fresh; not when the source ran again since
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=closed_port7()); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(new_, 'state/continue_from.json', json.dumps(dict(src=os.path.abspath(old_), stopped=True, stopped_t=time.time())))
        a7_ = UP7.auto_continue(new_, log=NL7, wait_s=3)
        r2_ = tmp7(); old2_ = bf7(r2_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=closed_port7()); new2_ = bf7(r2_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(new2_, 'state/continue_from.json', json.dumps(dict(src=os.path.abspath(old2_), stopped=True, stopped_t=time.time() - 60)))
        for q_ in ('heartbeat.csv', 'run.json'): age7(os.path.join(old2_, 'state', q_), 20)        # written 40 s after the page's stop: it runs again
        a7b_ = UP7.auto_continue(new2_, log=NL7, wait_s=3)
        check('S0-23l. a stop the page confirmed (staged with the continue) moves at once although the heartbeat is fresh; a source that ran again after that stop is not moved',
              a7_ and a7_.get('ok') is True and set(where7(old_, new_).values()) == {'new'} and a7b_ and a7b_.get('pending') and stay7(old2_, new2_), (a7_, a7b_))
        # the page's continue route records whether the stop is sure (stop_confirmed), with the staged continue
        r_ = tmp7(); srv_b, pb_ = busy7(); ob_ = bf7(r_, 'b', '0.09', hb_age=30, port=pb_); oc_ = bf7(r_, 'c', '0.09', hb_age=30, port=closed_port7()); ol_ = bf7(r_, 'l', '0.09', hb_age=30); lk_ = hold7(ol_)
        scf_ = getattr(UP7, 'stop_confirmed', lambda f_, r_: None)
        try: sc_ = (scf_(ob_, None), scf_(oc_, None), scf_(ol_, None), scf_(ob_, True), scf_(oc_, False))
        finally: srv_b.close(); lk_.close()
        try: UP7.stage_continue(r_, oc_, stopped=True); sj_ = json.load(open(os.path.join(r_, 'state', 'continue_from.json')))
        except TypeError: sj_ = {}
        check('S0-23m. the page\'s continue: a stop is sure when the bot said so, or it did not answer and neither its lock nor its port says it runs; the route stages it with the continue',
              sc_ == (False, True, False, True, False) and sj_.get('stopped') is True and abs(sj_.get('stopped_t', 0) - time.time()) < 60
              and 'r_s=UPG.stop_running(src_[' in ENG7 and 'stopped=st_)' in ENG7 and "UPG.stop_confirmed(src_['folder'],r_s,home=HOME) if cfgv('continuity','safe_move',True) else None" in ENG7, (sc_, sj_))
        # REQUIRE_STOPPED (the engine found the computer-wide guard held): only a confirmed stop moves
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        UP7.REQUIRE_STOPPED = True
        try: a8_ = UP7.auto_continue(new_, log=NL7, stop=lambda *a: None)
        finally: UP7.REQUIRE_STOPPED = rs0_
        check('S0-23n. when another bot holds the computer-wide guard, a source that did not answer is not moved (only a confirmed stop is)', a8_ and a8_.get('pending') and a8_.get('alive') == 'unconfirmed' and set(where7(old_, new_).values()) == {'old'}, a8_)
        # the move back: not into a folder whose bot runs again; as one transaction
        r_ = tmp7(); old_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); new_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        a9_ = UP7.auto_continue(new_, log=NL7, stop=lambda *a: True); W7(old_, 'state/heartbeat.csv', '1\n')        # the old folder was started again
        mb_ = UP7.move_back(new_, NL7); shutil.rmtree(old_ + '/state'); mb2_ = UP7.move_back(new_, NL7)
        check('S0-23o. move back: not into a folder whose bot was started again (pending); once it is not running, every part goes back as one transaction',
              a9_.get('ok') and mb_.get('ok') is False and mb_.get('pending') and mb2_.get('ok') is True and set(where7(old_, new_).values()) == {'old'} and not os.path.exists(new_ + '/' + TXF7), (mb_, mb2_))
        # UPGRADE.cmd: upgrade_in_place does not replace the program of a bot that did not answer but still runs
        r_ = tmp7(); srv_b, pb_ = busy7(); oi_ = bf7(r_, 'old', '0.09', hb_age=30, port=pb_); ni_ = bf7(r_, 'new', '0.10', state=False); outs_ = []
        try: ui_ = UP7.upgrade_in_place(ni_, oi_, yes=True, out=outs_.append)
        finally: srv_b.close()
        check('S0-23p. UPGRADE.cmd: the program of an old bot that did not answer but still runs (its port accepts connections) is not replaced (3)', ui_ == 3 and open(oi_ + '/app/engine.py').read() == "PKG='BTC_Bot_Live_v0.09.zip'\n", (ui_, outs_[-2:]))
        # UPGRADE.cmd runs upgrade.py with python -I (the app folder is not on the import path): the liveness check still sees engine.lock
        r_ = tmp7(); src_ = bf7(r_, 'old', '0.09', state=False); tree_ = os.path.join(r_, 'new', 'BTC_Bot_Live'); os.makedirs(tree_)
        shutil.copytree(APP, tree_ + '/app', ignore=shutil.ignore_patterns('__pycache__')); W7(tree_, 'state/run.json', '{}'); W7(tree_, 'learn/x.txt', 'x')
        W7(tree_, 'state/continued.json', json.dumps(dict(src=os.path.abspath(src_), moved=['state', 'learn']))); lk_ = hold7(tree_)
        try: p_ = subprocess.run([sys.executable, '-I', tree_ + '/app/upgrade.py', '--move-back'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, cwd=r_, env=dict(os.environ, BOT_INSTALL_ROOTS=''))
        finally: lk_.close()
        check('S0-23q. python -I app/upgrade.py --move-back (UPGRADE.cmd) loads the lock check without an import error and refuses while this folder\'s engine runs (3, nothing moved)',
              p_.returncode == 3 and 'Error' not in p_.stderr and os.path.isfile(tree_ + '/state/run.json') and not os.path.exists(src_ + '/state'), (p_.returncode, p_.stdout[-300:], p_.stderr[-300:]))
        # the startup audit tells a continue that waits
        c0_ = E.CONTINUED; E.CONTINUED = dict(ok=False, pending=True, alive='heartbeat', error='הבוט בתיקייה הקודמת כנראה עדיין רץ')
        try:
            au_ = [x_ for x_ in E.startup_audit().get('items') or [] if 'ממתין' in x_.get('text', '')]
            sw('safe_move', False, sec='continuity'); au0_ = [x_ for x_ in E.startup_audit().get('items') or [] if 'ממתין' in x_.get('text', '')]
        finally: sw('safe_move', None, sec='continuity'); E.CONTINUED = c0_
        check('S0-23r. the startup audit tells a continue that waits (warn); switch off: V0.10 (nothing)', len(au_) == 1 and au_[0]['level'] == 'warn' and not au0_, (au_, au0_))
    finally:
        os.environ.pop('BOT_INSTALL_ROOTS', None); UP7.REQUIRE_STOPPED = rs0_
sect('S0-23', s23)


# ---- B7 / S0-24 (engine F32): a keyless new folder merges the real-account files of every known-series folder
def eq7(t0_, base_, n_=5): return 't,equity,usd,btc,price,start_equity\n' + ''.join(f'{t0_ + 3600 * i},{base_ + i},{base_ + i},0,60000,{base_}\n' for i in range(n_))
def acct7(root_, name_, key_, base_, t0_, cid_):
    f_ = bf7(root_, name_, '0.09', keys=key_, hb_age=7200)
    W7(f_, 'state/live/equity.csv', eq7(t0_, base_)); W7(f_, 'state/predictions.csv', f'key,made\nk_{name_},2026-12-01\n')
    W7(f_, 'state/live/journal.csv', f't,mode,kind,sleeve,side,qty,price,usd,fee,cid,note,cycle\n2026-12-01 1{len(name_) % 10}:00:00,live,fill,core,buy,0.001,60000,60,0,{cid_},,\n'); return f_
def rows7(h_, rel_='state/live/equity.csv'):
    p_ = os.path.join(h_, *rel_.split('/'))
    return list(_csv7.DictReader(open(p_, encoding='utf-8'))) if os.path.exists(p_) else []
def s24():
    r_ = tmp7(); A_ = acct7(r_, 'main', ('MOCKKEY-A', 'sub-main'), 1000, 1796000000, 'blMAIN1'); B_ = acct7(r_, 'subacct', ('MOCKKEY-B', 'sub-2'), 56, 1796001800, 'blSUB1')
    N_ = bf7(r_, 'n', '0.10', state=False); run_ = LN7.merge_all(N_, log=NL7, srcs=[('folder', A_), ('folder', B_)])
    pr_ = open(os.path.join(N_, 'state', 'predictions.csv')).read()
    check('S0-24a. a folder with no keys takes no account\'s real-account files (value log, journal) from two folders of two accounts; the rest (forecasts) is merged (V0.10: both accounts in one value log, a 94% drawdown)',
          not rows7(N_) and not rows7(N_, 'state/live/journal.csv') and all((s_.get('added') or {}).get('_live_skipped') == 1 for s_ in run_['sources']) and 'k_main' in pr_ and 'k_subacct' in pr_, run_)
    # B2: the loop's 'real' families of another account (a home with its own loop.json)
    r_ = tmp7(); A_ = bf7(r_, 'main', '0.09', keys=('MOCKKEY-A', 'sub-main'), hb_age=7200)
    W7(A_, 'state/loop.json', json.dumps(dict(ledger=dict(v7=[['2026-12-01', 1000.], ['2026-12-02', 1010.]], real=[['2026-12-01', 1000.], ['2026-12-02', 990.]]))))
    N_ = bf7(r_, 'n', '0.10', state=False, keys=('MOCKKEY-B', 'sub-2'))
    W7(N_, 'state/loop.json', json.dumps(dict(ledger=dict(v7=[['2026-12-09', 1000.]], real=[['2026-12-09', 56.]]))))
    LN7.merge_all(N_, log=NL7, srcs=[('folder', A_)]); L_ = json.load(open(os.path.join(N_, 'state', 'loop.json')))
    check('S0-24b. another account\'s real days do not join this folder\'s loop ledger (its "real" family unchanged), while the paper families get the earlier days (V0.10: merged even with live_ok false)',
          L_['ledger']['real'] == [['2026-12-09', 56.]] and len(L_['ledger']['v7']) == 3, L_['ledger'])
    # B2b: a fresh folder (no loop.json yet, as at the first start): not the real family, its anchor, nor the approvals to move real money
    W7(A_, 'state/loop.json', json.dumps(dict(ledger=dict(v7=[['2026-12-01', 1000.], ['2026-12-02', 1010.]], real=[['2026-12-01', 1000.], ['2026-12-02', 990.]], real_sub=[['2026-12-01', 5.]]),
                                         real_twr_anchor=dict(main=990.), envelope=dict(on=True, total_usd=500, per_family_usd=100), autonomy=dict(level=2, confirmed_at='2026-12-01'), hv_books=[['2026-12-01', 1., 1., 1., 0.]])))
    N2_ = bf7(r_, 'n2', '0.10', state=False, keys=('MOCKKEY-B', 'sub-2')); LN7.merge_all(N2_, log=NL7, srcs=[('folder', A_)]); L2_ = json.load(open(os.path.join(N2_, 'state', 'loop.json')))
    check('S0-24c. a fresh folder of another account gets the paper families only: not the real families, the real index anchor, the harvest books, the envelope or the autonomy (V0.10: a copy of all of it, real money approved)',
          'v7' in L2_['ledger'] and not any(f_ == 'real' or f_.startswith('real_') for f_ in L2_['ledger']) and not any(k_ in L2_ for k_ in ('real_twr_anchor', 'envelope', 'autonomy', 'hv_books')), L2_)
    # B3, B4: the same main account (by key), or the folder this one continued (no keys here yet)
    r_ = tmp7(); A_ = acct7(r_, 'main', ('MOCKKEY-A', 'sub-main'), 1000, 1796000000, 'blMAIN1'); B_ = acct7(r_, 'subacct', ('MOCKKEY-B', 'sub-2'), 56, 1796001800, 'blSUB1')
    N_ = bf7(r_, 'n', '0.10', state=False, keys=('MOCKKEY-A', 'sub-main')); LN7.merge_all(N_, log=NL7, srcs=[('folder', A_), ('folder', B_)])
    N4_ = bf7(r_, 'n4', '0.10', state=False); W7(N4_, 'state/continued.json', json.dumps(dict(src=os.path.abspath(A_)))); LN7.merge_all(N4_, log=NL7, srcs=[('folder', A_), ('folder', B_)])
    check('S0-24d. the same main account (by its key) gets its own real-account rows and not the other account\'s; a folder with no keys gets those of the folder it continued only',
          [float(x['equity']) for x in rows7(N_)] == [1000. + i for i in range(5)] and [x['cid'] for x in rows7(N_, 'state/live/journal.csv')] == ['blMAIN1']
          and [float(x['equity']) for x in rows7(N4_)] == [1000. + i for i in range(5)], (rows7(N_)[:2], rows7(N4_)[:2]))
    # B5: a backup carries the main key's fingerprint; its real-account files go only into a folder of the same main account
    zb_, man_ = E.TL.make_backup(A_, 'x'); zp_ = os.path.join(tmp7(), 'backup_main.zip'); open(zp_, 'wb').write(zb_)
    kf_ = man_.get('key_fp') or {}; ha_ = bf7(r_, 'za', '0.10', state=False, keys=('MOCKKEY-A', 'sub-main')); hb_ = bf7(r_, 'zb', '0.10', state=False, keys=('MOCKKEY-B', 'sub-2')); hn_ = bf7(r_, 'zn', '0.10', state=False)
    for h_ in (ha_, hb_, hn_): LN7.merge_all(h_, log=NL7, srcs=[('zip', zp_)])
    check('S0-24e. a backup says which main account it is (key_fp: 12-character fingerprints, never a key); its value log joins a folder of that account only (not another account, not a folder with no keys)',
          isinstance(kf_, dict) and len(kf_.get('cex_keys.json') or '') == 12 and 'MOCKKEY-A' not in json.dumps(man_) and len(rows7(ha_)) == 5 and not rows7(hb_) and not rows7(hn_), (kf_, len(rows7(ha_)), len(rows7(hb_)), len(rows7(hn_))))
    # B7: a home that trades main=A and a second account sub=B: a folder whose MAIN account is B gives no state/live/* (that is main's folder)
    r_ = tmp7(); H_ = bf7(r_, 'h', '0.10', state=False, keys=('MOCKKEY-A', 'sub-main')); W7(H_, 'secrets/cex_keys_sub.json', json.dumps(dict(key='MOCKKEY-B', secret='s', account_id='sub-2')))
    W7(H_, 'state/live/equity.csv', eq7(1796000000, 1000, 3)); S_ = acct7(r_, 'subfolder', ('MOCKKEY-B', 'sub-2'), 56, 1796001800, 'blSUB1')
    LN7.merge_all(H_, log=NL7, srcs=[('folder', S_)])
    check('S0-24f. main account A plus a second account B here: a folder whose main account is B adds nothing to the main account\'s value log (V0.10: any key in common was enough)',
          [float(x['equity']) for x in rows7(H_)] == [1000., 1001., 1002.], [x['equity'] for x in rows7(H_)])
    # B6: the switch off gives V0.10 (a folder with no keys takes both accounts' rows)
    r_ = tmp7(); A_ = acct7(r_, 'main', ('MOCKKEY-A', 'sub-main'), 1000, 1796000000, 'blMAIN1'); B_ = acct7(r_, 'subacct', ('MOCKKEY-B', 'sub-2'), 56, 1796001800, 'blSUB1')
    N_ = bf7(r_, 'n', '0.10', state=False); W7(N_, 'config.json', json.dumps(dict(continuity=dict(live_strict=False)))); LN7.merge_all(N_, log=NL7, srcs=[('folder', A_), ('folder', B_)])
    W7(A_, 'config.json', json.dumps(dict(port=8770, continuity=dict(live_strict=False)))); zb0_, man0_ = E.TL.make_backup(A_, 'x')
    check('S0-24g. continuity.live_strict false: V0.10 (a folder with no keys takes both accounts\' rows; a backup has no key_fp)', len(rows7(N_)) == 10 and 'key_fp' not in man0_, len(rows7(N_)))
sect('S0-24', s24)


# ---- B7 / S0-25 (engine F33): the history merge interleaves hash-chained decision records and merges recomputed paper ledgers
def s25():
    import decisions as DCL7, liveness as LVN7
    def two7(cfg_=None):
        r_ = tmp7(); cur_ = bf7(r_, 'cur', '0.10', keys=('MOCKKEY-A', 'sub1'), hb_age=0, cfg=cfg_); old_ = bf7(r_, 'old', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=7200)
        for h_, t0_, tag_ in ((old_, 1796900000, 'old'), (cur_, 1796900150, 'cur')):       # the two folders decided interleaved bars (the old one ran until this one started)
            T_ = [t0_]; dl_ = DCL7.DecisionLog(h_, fsync=False, clock=lambda: T_[0])
            for i in range(6): dl_.append(dict(cycle_id=f'{tag_}{i}', bar=T_[0], t=T_[0])); T_[0] += 300
        hd_ = 'time,track,side,price,btc,usd\n'
        W7(old_, 'state/ledger_v7.csv', hd_ + '2026-12-01 00:05:00+00:00,CORE,BUY,60000,0.01,600\n2026-12-03 00:05:00+00:00,CORE,SELL,61000,0.005,305\n')
        W7(cur_, 'state/ledger_v7.csv', hd_ + '2026-12-09 00:05:00+00:00,CORE,BUY,62000,0.008,496\n')
        return cur_, old_, hd_
    cur_, old_, hd_ = two7(); v0_ = (DCL7.verify(cur_)['ok'], DCL7.verify(old_)['ok'])
    rep_ = LN7.merge_source(cur_, LN7.Source(old_), live_ok=True); v_ = DCL7.verify(cur_)
    check('S0-25a. after a merge this folder\'s decision record still verifies (6 lines, its own chain); V0.10: interleaved, "the chain was cut"', v0_ == (True, True) and v_['ok'] is True and v_['n'] == 6, (v0_, v_))
    im_ = _gl7.glob(os.path.join(cur_, 'state', 'decisions', 'imported', '*', '2026-12.jsonl')); e_ = tmp7()
    if len(im_) == 1: W7(e_, 'state/decisions/2026-12.jsonl', open(im_[0], 'rb').read())
    check('S0-25b. the other folder\'s record is kept as it is under state/decisions/imported/<folder>/, and verifies on its own', len(im_) == 1 and DCL7.verify(e_)['ok'] is True and DCL7.verify(e_)['n'] == 6, (im_, DCL7.verify(e_)))
    check('S0-25c. the recomputed paper ledger (ledger_v7.csv) keeps exactly this folder\'s rows (no false "previous decisions changed" at the first bar)',
          open(os.path.join(cur_, 'state', 'ledger_v7.csv')).read() == hd_ + '2026-12-09 00:05:00+00:00,CORE,BUY,62000,0.008,496\n' and not any('ledger' in k_ for k_ in rep_), rep_)
    rd_ = DCL7.DecisionLog(cur_, fsync=False).read(100)
    check('S0-25d. the decision record reads only this folder\'s lines (the imported one stays aside)', len(rd_) == 6 and all(str(x_.get('cycle_id')).startswith('cur') for x_ in rd_), len(rd_))
    # the liveness of the decision record counts this engine's own lines, not the record the merge imported
    fut_ = time.time() + 3600; os.utime(im_[0], (fut_, fut_)) if im_ else None; own_ = os.path.getmtime(os.path.join(cur_, 'state', 'decisions', '2026-12.jsonl'))
    st_on_ = LVN7._stamp(cur_, 'state/decisions'); W7(cur_, 'config.json', json.dumps(dict(continuity=dict(safe_chains=False)))); st_off_ = LVN7._stamp(cur_, 'state/decisions')
    check('S0-25e. the liveness of the decision record is this engine\'s own file, not the imported one; switch off: V0.10 (sub-folders count)', bool(im_) and st_on_ == own_ and st_off_ == fut_, (st_on_, own_, st_off_))
    cur2_, old2_, _ = two7(cfg_=dict(continuity=dict(safe_chains=False))); LN7.merge_source(cur2_, LN7.Source(old2_), live_ok=True)
    check('S0-25f. continuity.safe_chains false: V0.10 (the chains are interleaved and verify fails; the ledger rows are merged)',
          DCL7.verify(cur2_)['ok'] is False and open(os.path.join(cur2_, 'state', 'ledger_v7.csv')).read().count('\n') == 4, DCL7.verify(cur2_))
sect('S0-25', s25)

# ---- B7 fix round: what an adversarial check of B7 found. Each check fails on B7 as it was and passes on the fix (the ones marked 'guard' hold on
# both); the new switch continuity.pending_retry off gives B7 back. Mock folders, mock keys (MOCKKEY-*) and mock amounts only.
import types as _ty7x
class Die7x(BaseException): pass
def snap7x(*roots):
    """every file of these bot folders (the journal, MOVED_TO.txt and app/ left out) with its bytes, by its path from the folders' parent"""
    out_ = {}
    for r_ in roots:
        for a_, ds_, fs_ in os.walk(r_):
            for f_ in fs_:
                p_ = os.path.join(a_, f_)
                if f_.startswith('continue_tx') or f_ == UP7.MOVED_NOTE or (os.sep + 'app' + os.sep) in p_ + os.sep: continue
                out_[os.path.relpath(p_, os.path.dirname(os.path.dirname(r_)))] = open(p_, 'rb').read()
    return out_
def kl7x():
    """this folder trades live with its own (mock) keys and has a continue staged (stop confirmed) from a keyless earlier folder: its secrets/
    is the empty folder LiveBot makes in every folder"""
    r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', hb_age=7200); os.makedirs(O_ + '/secrets')
    N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
    W7(N_, 'state/run.json', '{"mine": 1}'); W7(N_, 'state/live/state.json', json.dumps(dict(mode='live', orders={'blMOCK1': dict(side='sell', status='open')})))
    W7(N_, 'secrets/cex_keys.json', json.dumps(dict(key='MOCKKEY-N', secret='s', account_id='subN'))); W7(N_, 'learn/own.csv', 'own\n'); W7(N_, 'data/own.csv', 'own\n')
    W7(N_, 'config.json', '{"own": 1}'); UP7.stage_continue(N_, O_, stopped=True)
    return O_, N_
def keys_home7x(O_, N_):
    """this folder's key file is still here, and the earlier folder's secrets/ is still the empty one"""
    return 'MOCKKEY-N' in (open(N_ + '/secrets/cex_keys.json').read() if os.path.isfile(N_ + '/secrets/cex_keys.json') else '') and os.path.isdir(O_ + '/secrets') and not os.listdir(O_ + '/secrets')
def rn_fail7x(bad_):
    rn0_ = os.rename
    def rn_(a, b, *k, **kw):
        if os.path.abspath(a) == os.path.abspath(bad_): raise PermissionError(13, 'The process cannot access the file because it is being used by another process', a)
        return rn0_(a, b, *k, **kw)
    return rn_
def txj7x(h_):
    try: return json.load(open(os.path.join(h_, 'continue_tx.json')))
    except Exception: return {}


def b7x_1():
    # S0-23 (serious): the rollback read a step (a -> b) as done whenever b was there and a was an empty folder, without asking whether b's own
    # earlier aside step was done. A keyless earlier folder has an empty secrets/ (LiveBot makes it): a continue that failed or was cut moved
    # THIS folder's keys and learn/ into the earlier folder, even before anything had moved, and called it rollback_incomplete.
    res_ = {}
    for case_ in ('first', 'learn'):
        O_, N_ = kl7x(); b0_ = snap7x(O_, N_); rn0_ = os.rename
        os.rename = rn_fail7x(os.path.join(N_, 'state') if case_ == 'first' else os.path.join(O_, 'learn'))
        try:
            try: a_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
            except Exception as e_: a_ = dict(exception=f'{type(e_).__name__}: {e_}'[:120])
        finally: os.rename = rn0_
        res_[case_] = (a_.get('pending') and a_.get('rolled_back') is True and keys_home7x(O_, N_) and snap7x(O_, N_) == b0_ and txj7x(N_).get('status') == 'rolled_back',
                       a_, os.listdir(O_ + '/secrets'), txj7x(N_).get('status'))
    check('B7x-1a. a continue whose FIRST rename fails (this folder\'s own state, a file open) moves nothing of this folder: its live keys stay here, the keyless earlier folder\'s '
          'secrets/ stays empty, every file where it was, rolled_back (B7: this folder\'s keys went to the earlier folder, rollback_incomplete)', res_['first'][0], res_['first'][1:])
    check('B7x-1b. the same when the rename fails on the earlier folder\'s learn/ (S0-23f with keys here and an empty secrets/ there)', res_['learn'][0], res_['learn'][1:])
    # a crash (the process dies) at each rename, with and without its record, then the next start's recover_tx: everything back, every time
    fails_ = []; died_ = 0
    for k_ in range(0, 12):
        for unrec_ in (False, True):
            O_, N_ = kl7x(); b0_ = snap7x(O_, N_); rn0_ = os.rename; tw0_ = UP7._tx_write; cnt_ = [0]; dn_ = [False]
            def rn_(a, b, *x, **kw):
                if cnt_[0] >= k_: raise Die7x()
                rn0_(a, b, *x, **kw); cnt_[0] += 1
                if unrec_ and cnt_[0] == k_: dn_[0] = True
            def tw_(h_, tx_):
                if dn_[0] and tx_.get('status') == 'moving' and tx_.get('done'): raise Die7x()
                return tw0_(h_, tx_)
            os.rename = rn_; UP7._tx_write = tw_
            try:
                try: UP7.auto_continue(N_, log=NL7, stop=lambda *a: True); died_k_ = False
                except Die7x: died_k_ = True
            finally: os.rename = rn0_; UP7._tx_write = tw0_
            if not died_k_: continue
            died_ += 1; rec_ = UP7.recover_tx(N_, NL7, min_age_s=0)
            if snap7x(O_, N_) != b0_ or not keys_home7x(O_, N_): fails_.append((k_, unrec_, (rec_ or {}).get('status')))
    check('B7x-1c. a crash at each of the move\'s renames (with and without its record) and then the next start: every file back where it was and this folder\'s keys here, at every point '
          '(B7: at several points this folder\'s keys and learn/ ended in the earlier folder, even a crash before any rename)', died_ >= 20 and not fails_, (died_, fails_[:6]))
    # the plan is checked before anything moves: a target that is already there (an aside name in use) starts nothing (B7: started, failed, and the
    # rollback then moved this folder's keys to the earlier folder's empty secrets/)
    r_ = tmp7(); N_ = os.path.join(r_, 'n'); O_ = os.path.join(r_, 'o'); W7(N_, 'secrets/cex_keys.json', json.dumps(dict(key='MOCKKEY-N'))); os.makedirs(O_ + '/secrets')
    Y_ = os.path.join(N_, 'secrets_before_continue_X'); os.makedirs(Y_)
    try: mv_ = UP7._tx_run(N_, [(N_ + '/secrets', Y_), (O_ + '/secrets', N_ + '/secrets')], NL7, 'continue', O_)
    except Exception as e_: mv_ = dict(ok=None, exception=str(e_)[:100])
    check('B7x-1d. a plan whose aside target is already there starts nothing (not_started): this folder\'s keys stay, the earlier folder\'s secrets/ stays empty',
          mv_.get('ok') is False and mv_.get('status') == 'not_started' and keys_home7x(O_, N_) and not os.listdir(Y_), (mv_, os.listdir(O_ + '/secrets')))
sect('B7x-1', b7x_1)


def b7x_2():
    # S0-23 (minor): the source was checked once (source_alive) and the renames came after: an engine of the source that started in between took
    # its lock and read a state being renamed. Now the source's engine.lock is held by the move for its whole length (where the source has one).
    r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
    W7(O_, 'engine.lock', '1 x\n'); seen_ = []; rn0_ = os.rename
    def rn_(a, b, *k, **kw): seen_.append(can_lock7(O_)); return rn0_(a, b, *k, **kw)
    os.rename = rn_
    try: a_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
    finally: os.rename = rn0_
    seen2_ = []
    def rn2_(a, b, *k, **kw): seen2_.append(can_lock7(O_)); return rn0_(a, b, *k, **kw)
    os.rename = rn2_
    try: mb_ = UP7.move_back(N_, NL7) if a_.get('ok') else {}
    finally: os.rename = rn0_
    check('B7x-2a. while the parts move (continue and move back) the earlier folder\'s engine.lock is held, so its engine cannot start in the middle; free again after (B7: free all along)',
          a_.get('ok') is True and seen_ and not any(seen_) and mb_.get('ok') is True and seen2_ and not any(seen2_) and can_lock7(O_), (a_.get('ok'), seen_, mb_.get('ok'), seen2_))
    # an engine of the source started right after the check (its lock is free at the check, held at the move): nothing moves, pending 'lock'
    r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
    lk_ = hold7(O_); h0_ = E.ILK.held; ab_ = os.path.abspath(O_)
    E.ILK.held = lambda f_: False if os.path.abspath(f_) == ab_ else h0_(f_)
    try: a2_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: None)
    finally: E.ILK.held = h0_; lk_.close()
    check('B7x-2b. a source whose engine took its lock between the check and the move is not moved: pending (lock), every part in the earlier folder (B7: moved under it)',
          a2_.get('pending') and a2_.get('alive') == 'lock' and set(where7(O_, N_).values()) == {'old'}, a2_)
    r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
    a3_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
    check('B7x-2c. (guard) a source of a version before V0.11 (no engine.lock) is moved as before, and no lock file is made in it', a3_.get('ok') is True and not os.path.exists(O_ + '/engine.lock'), a3_)
sect('B7x-2', b7x_2)


def b7x_3():
    # S0-22 (minor): on Windows every OSError of msvcrt.locking was read as 'held by another process': on a file system without byte-range locks
    # the engine ended with 3 at every start (instead of going on without the lock, as on Linux), and held() kept every such source pending
    import errno as en_
    bz_ = E.ILK._busy
    try: nt_ = (bz_(OSError(en_.EINVAL, 'Invalid argument'), nt=True), bz_(PermissionError(en_.EACCES, 'locked'), nt=True), bz_(OSError(getattr(en_, 'EDEADLOCK', en_.EDEADLK), 'deadlock'), nt=True),
                bz_(BlockingIOError(en_.EAGAIN, 'busy'), nt=False), bz_(OSError(en_.EINVAL, 'x'), nt=False))
    except TypeError as e_: nt_ = ('TypeError', str(e_)[:80])
    check('B7x-3a. Windows rules: only EACCES and EDEADLOCK mean "held"; EINVAL (no byte-range locks there) does not (B7: every error was "held"); Linux as before',
          nt_ == (False, True, True, True, False), nt_)
    # acquire() and held() under Windows rules with a lock call that fails with EINVAL (simulated: os.name 'nt', msvcrt's call replaced)
    d_ = tmp7(); W7(d_, 'engine.lock', '1 x\n'); L_ = E.ILK; os0_, lk0_, held0_ = L_.os, L_._lock, L_.HELD
    def lk_(fh): raise OSError(en_.EINVAL, 'Invalid argument')
    L_.os = _ty7x.SimpleNamespace(name='nt', path=os.path, getpid=os.getpid); L_._lock = lk_; L_.HELD = [None]
    try: aq_ = L_.acquire(d_, wait_s=0); hd_ = L_.held(d_)
    finally: L_.os, L_._lock, L_.HELD = os0_, lk0_, held0_
    check('B7x-3b. on such a file system acquire() answers unavailable (the start says so and goes on as V0.10) and held() None (the port and heartbeat decide); B7: None ("already runs": exit 3) and True',
          aq_ == L_.UNAVAILABLE and hd_ is None, (aq_, hd_))
sect('B7x-3', b7x_3)


def foreign7x(status=404, body=b'<html>not found</html>'):
    """another program that took the earlier bot's port: it answers HTTP at once, not as the bot"""
    class FH_(_BH7):
        def log_message(self, *a): pass
        def do_GET(self):
            self.send_response(status); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    fs_ = _TS7(('127.0.0.1', 0), FH_); threading.Thread(target=fs_.serve_forever, daemon=True).start(); return fs_, fs_.server_address[1]
def b7x_4():
    # S0-23 (minor): pending results that never retried. (1) another program on the earlier bot's last port kept every continue pending ('port')
    # for good, and the page's stop check failed on it too (V0.10 continued); (2) a stop the bot confirmed whose port, lock or guard did not go
    # free in time was not staged again: the new folder started on its own for good. Switch: continuity.pending_retry.
    cw0_ = getattr(UP7, 'CONFIRM_WAIT_S', 30.)
    try:
        out_ = {}
        for st_, bd_ in ((404, b'<html>not found</html>'), (200, b'<html>another app</html>'), (403, b'')):
            r_ = tmp7(); fs_, pf_ = foreign7x(st_, bd_); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600, port=pf_)
            N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
            try:
                try: sc_ = UP7.stop_confirmed(O_, None, home=N_)
                except TypeError: sc_ = 'TypeError'
                a_ = UP7.auto_continue(N_, log=NL7, wait_s=3)
            finally: fs_.shutdown(); fs_.server_close()
            out_[st_] = (a_.get('ok'), a_.get('alive'), sc_, set(where7(O_, N_).values()))
        check('B7x-4a. another program on the earlier bot\'s last port (it answers 404, or 200 with a page that is not the bot) does not keep the continue pending: moved, and the page\'s stop check says stopped '
              '(B7: pending "port" for good)', out_[404][:3] == (True, None, True) and out_[404][3] == {'new'} and out_[200][:3] == (True, None, True), out_)
        check('B7x-4b. (guard) an answer that may be the bot (its guard\'s 403) still holds it: pending "port", and the page\'s check does not say stopped',
              out_[403][:2] == (False, 'port') and out_[403][2] is not True and out_[403][3] == {'old'}, out_[403])
        # (2) the bot confirmed its stop, its port is still taken after the wait (a short wait here): pending, and staged for the next start
        UP7.CONFIRM_WAIT_S = 1.
        r_ = tmp7(); srv_b, pb_ = busy7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=pb_); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        try: a2_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
        finally: srv_b.close()
        sj_ = json.load(open(N_ + '/state/continue_from.json')) if os.path.exists(N_ + '/state/continue_from.json') else {}
        check('B7x-4c. a confirmed stop whose port is still taken after the wait: nothing moves, and the continue is staged for the next start as the bot\'s own retry (B7: not staged, the folder started on its own for good)',
              a2_.get('pending') and a2_.get('alive') == 'port' and a2_.get('retry') is True and sj_.get('auto_retry') is True and sj_.get('src') == os.path.abspath(O_) and stay7(O_, N_), (a2_, sj_))
        # (3) the bot's own retry is dropped once this folder has keys of its own (it began on its own since): the page asks; a continue staged on the page still goes
        r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False, keys=('MOCKKEY-N', 'subN'))
        W7(N_, 'state/run.json', '{"mine": 1}'); W7(N_, 'state/continue_from.json', json.dumps(dict(src=os.path.abspath(O_), auto_retry=True)))
        a3_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: None)
        r2_ = tmp7(); O2_ = bf7(r2_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N2_ = bf7(r2_, 'BTC_Bot_Live_v0.10', '0.10', state=False, keys=('MOCKKEY-N', 'subN'))
        W7(N2_, 'state/run.json', '{"mine": 1}'); W7(N2_, 'state/continue_from.json', json.dumps(dict(src=os.path.abspath(O2_))))
        a4_ = UP7.auto_continue(N2_, log=NL7, stop=lambda *a: None)
        check('B7x-4d. the bot\'s own retry is dropped once this folder has keys of its own: nothing moves, its keys and state stay, the page asks (B7: its live state and keys set aside by the retry); '
              'a continue staged on the page still goes', a3_.get('ok') is False and a3_.get('ask') and all('old' in v_ for v_ in where7(O_, N_).values()) and 'MOCKKEY-N' in open(N_ + '/secrets/cex_keys.json').read()
              and open(N_ + '/state/run.json').read() == '{"mine": 1}' and not os.path.exists(N_ + '/state/continue_from.json') and a4_.get('ok') is True, (a3_, a4_.get('ok')))
        # the switch off gives B7 back: the foreign port holds, no retry after a confirmed stop, the bot's retry applies over this folder's keys
        off_ = json.dumps(dict(continuity=dict(pending_retry=False)))
        r_ = tmp7(); fs_, pf_ = foreign7x(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600, port=pf_); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False); W7(N_, 'config.json', off_)
        try: o1_ = UP7.auto_continue(N_, log=NL7, wait_s=3); o1s_ = UP7.stop_confirmed(O_, None, home=N_)
        finally: fs_.shutdown(); fs_.server_close()
        r_ = tmp7(); srv_b, pb_ = busy7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=30, port=pb_); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False); W7(N_, 'config.json', off_)
        try: o2_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
        finally: srv_b.close()
        r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False, keys=('MOCKKEY-N', 'subN'))
        W7(N_, 'state/run.json', '{"mine": 1}'); W7(N_, 'config.json', off_); W7(N_, 'state/continue_from.json', json.dumps(dict(src=os.path.abspath(O_), auto_retry=True)))
        o3_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: None)
        check('B7x-4e. continuity.pending_retry false: B7 (the foreign port keeps it pending and the page\'s check fails, no retry after a confirmed stop, the bot\'s retry applies over this folder\'s keys)',
              o1_.get('alive') == 'port' and o1s_ is False and o2_.get('pending') and o2_.get('retry') is False and o3_.get('ok') is True, (o1_.get('alive'), o1s_, o2_.get('retry'), o3_.get('ok')))
    finally: UP7.CONFIRM_WAIT_S = cw0_
sect('B7x-4', b7x_4)


def b7x_5():
    # S0-23 (minor): a journal write that failed after a rename (a full disk) went out of auto_continue with the parts split until the next start,
    # and a rollback_incomplete journal was overwritten by the next move (its record lost) and never tried again
    import errno as en_
    def own7x():
        r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
        W7(N_, 'state/continue_from.json', json.dumps(dict(src=os.path.abspath(O_)))); W7(N_, 'state/mine.json', '"own fresh state"'); return O_, N_
    def back7x(O_, N_):
        return (all(os.path.exists(os.path.join(O_, d_)) for d_ in UP7.MOVE) and not any(os.path.exists(os.path.join(N_, d_)) for d_ in ('data', 'learn', 'secrets', 'config.json'))
                and os.path.isfile(N_ + '/state/mine.json') and not _gl7.glob(N_ + '/*_before_continue_*'))
    res_ = {}
    for n_ in (1, 2):           # 1: the plan itself cannot be written; 2: the record after the first rename cannot
        O_, N_ = own7x(); tw0_ = UP7._tx_write; cnt_ = [0]
        def tw_(h_, tx_):
            cnt_[0] += 1
            if cnt_[0] >= n_: raise OSError(en_.ENOSPC, 'No space left on device')
            return tw0_(h_, tx_)
        UP7._tx_write = tw_
        try:
            try: a_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
            except Exception as e_: a_ = dict(exception=f'{type(e_).__name__}: {e_}'[:120])
        finally: UP7._tx_write = tw0_
        disk_ = txj7x(N_).get('status'); rec_ = UP7.recover_tx(N_, NL7)
        res_[n_] = (a_.get('pending') is True and 'exception' not in a_ and back7x(O_, N_), a_, disk_, (rec_ or {}).get('status'), back7x(O_, N_))
    check('B7x-5a. the journal cannot be written at all (a full disk): nothing moves, the continue waits, no error goes out of auto_continue (B7: OSError out of it)', res_[1][0], res_[1][1:])
    check('B7x-5b. the record after a rename cannot be written: that rename is undone at once (every part back, this folder\'s own state too), no error goes out, and the next start\'s recovery '
          'of the journal left on the disk changes nothing (B7: OSError out, the parts split until the next start)', res_[2][0] and res_[2][2] == 'moving' and res_[2][3] == 'rolled_back' and res_[2][4], res_[2][1:])
    # a rollback that did not finish: its journal is kept (nothing moves on top of it), and the next start tries it again
    r_ = tmp7(); O_ = bf7(r_, 'BTC_Bot_Live_v0.09', '0.09', keys=('MOCKKEY-A', 'sub1'), hb_age=3600); N_ = bf7(r_, 'BTC_Bot_Live_v0.10', '0.10', state=False)
    X_ = tmp7(); pl_ = [[X_ + '/learn', X_ + '/moved_learn']]; W7(X_, 'moved_learn/f.csv', 'x\n')
    json.dump(dict(status='rollback_incomplete', kind='continue', src=X_, t=time.time() - 60, plan=pl_, done=pl_, missing=[X_ + '/learn']), open(N_ + '/continue_tx.json', 'w'))
    a_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True); tx_ = txj7x(N_)
    check('B7x-5c. a journal whose rollback did not finish is kept as it is and nothing moves on top of it: the continue waits (B7: the new move went on and its record was lost)',
          a_.get('pending') and stay7(O_, N_) and tx_.get('status') == 'rollback_incomplete' and tx_.get('plan') == pl_, (a_, tx_.get('status')))
    rec_ = UP7.recover_tx(N_, NL7); a2_ = UP7.auto_continue(N_, log=NL7, stop=lambda *a: True)
    check('B7x-5d. the next start tries that rollback again (it goes through once the file is free), and the continue then goes on (B7: rollback_incomplete was never tried again)',
          (rec_ or {}).get('status') == 'rolled_back' and os.path.isfile(X_ + '/learn/f.csv') and (a2_ or {}).get('ok') is True and set(where7(O_, N_).values()) == {'new'}, (rec_, a2_))
sect('B7x-5', b7x_5)


def b7x_6():
    # S0-23 (minor): python app/upgrade.py --move-back moved the parts without this folder's engine.lock: an engine start of the folder in the middle
    # took the free lock and undid the move (recover_tx) while the command still moved it. Now the command holds the lock, and undoes a cut move first.
    r_ = tmp7(); src_ = bf7(r_, 'old', '0.09', state=False); tree_ = os.path.join(r_, 'new', 'BTC_Bot_Live'); os.makedirs(tree_)
    shutil.copytree(APP, tree_ + '/app', ignore=shutil.ignore_patterns('__pycache__')); W7(tree_, 'state/run.json', '{}'); W7(tree_, 'learn/x.txt', 'x')
    W7(tree_, 'state/continued.json', json.dumps(dict(src=os.path.abspath(src_), moved=['state', 'learn'])))
    W7(tree_, 'cut_dst/y.txt', 'y'); pc_ = [[tree_ + '/cut_src', tree_ + '/cut_dst']]
    json.dump(dict(status='moving', kind='continue', src=src_, t=time.time() - 5, plan=pc_, done=pc_), open(tree_ + '/continue_tx.json', 'w'))
    mk_ = os.path.join(r_, 'held.txt'); up_ = tree_ + '/app/upgrade.py'
    code_ = (f"import os,sys,runpy\nsys.path.insert(0,{tree_ + '/app'!r})\nimport instlock\nrn0=os.rename\n"
             f"def rn(a,b,*k,**kw):\n    open({mk_!r},'a').write(str(instlock.HELD[0] is not None)+'\\n'); return rn0(a,b,*k,**kw)\n"
             f"os.rename=rn\nsys.argv=[{up_!r},'--move-back']\nrunpy.run_path({up_!r},run_name='__main__')\n")
    p_ = subprocess.run([sys.executable, '-c', code_], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, cwd=r_, env=dict(os.environ, BOT_INSTALL_ROOTS=''))
    mks_ = open(mk_).read().split() if os.path.exists(mk_) else []
    check('B7x-6. upgrade.py --move-back holds this folder\'s engine.lock through every rename (an engine start in the middle waits and ends with 3), undoes a move cut earlier first, '
          'and gives the lock back at the end (B7: no lock: a start in the middle undid the move while it ran)',
          p_.returncode == 0 and mks_ and all(m_ == 'True' for m_ in mks_) and os.path.isfile(tree_ + '/cut_src/y.txt') and os.path.isfile(src_ + '/state/run.json') and can_lock7(tree_),
          (p_.returncode, mks_, p_.stdout[-300:], p_.stderr[-300:]))
sect('B7x-6', b7x_6)
cx7x_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('B7x. the round\'s switch continuity.pending_retry: on in config.example.json, explained in _doc_V0.11 and in the continuity section',
      cx7x_['continuity'].get('pending_retry') is True and 'continuity.pending_retry' in (cx7x_.get('_doc_V0.11') or {}) and 'pending_retry' in (cx7x_['continuity'].get('_doc') or ''), cx7x_['continuity'].get('pending_retry'))

# ---- B7: the switches are in config.example.json, on, explained in _doc_V0.11 and in their sections, and on the safety page (ENGINE_V006)
cx7_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv7_ = cx7_.get('_doc_V0.11') or {}; cd7_ = cx7_['continuity'].get('_doc') or ''
check('B7. the new switches: engine_safety.startup_lock (ENGINE_V006); continuity.safe_move, live_strict, safe_chains; all on in config.example.json, explained in _doc_V0.11 and in the continuity section',
      cx7_['engine_safety'].get('startup_lock') is True and 'startup_lock' in E.ENGINE_V006 and 'engine_safety.startup_lock' in dv7_
      and all(cx7_['continuity'].get(k_) is True and ('continuity.' + k_) in dv7_ and k_ in cd7_ for k_ in ('safe_move', 'live_strict', 'safe_chains')), [k_ for k_ in ('safe_move', 'live_strict', 'safe_chains') if ('continuity.' + k_) not in dv7_])
for d_ in T7: shutil.rmtree(d_, ignore_errors=True)

# ======================================================================================================================================
# B8 (S0-26, S0-27): the guardian counted a bar whose money path failed as decided (and read only the newest 16 KB of the newest month, by the
# bar's label on the exchange's clock), and the heartbeat shared a thread with the engine's minute tasks (a slow task, or an executor's lock
# held across CEX.IO calls, looked like a dead engine, and the guardian cancelled the buys of a healthy one). The real guardian.py against the
# mock CEX.IO (a real CexSpot) and against fake exchange clients per account; the engine's own heartbeat_loop, pulse_loop, ops_call, hbl_watch
# and gov_tick. Mock amounts only. Each check fails on V0.10 and passes on the fix unless it says it is a guard; each switch off gives V0.10.
import types as _ty8
NOW8 = time.time(); G8H = []; M8 = []; FAK8 = {}
def B8_(k): return int(NOW8 // 300 * 300 - k * 300)
def ISO8(t): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))
def line8(k, status, money_ok, plans=None, pad=0, w=None, off=0):
    """a decision line as cycle_end and DecisionLog.append write it (the fields the guardian reads): bar k bars ago (its label off seconds
    ahead on the exchange's clock), written w seconds ago (default: 90 s after the bar, never after now); plans: the accounts whose plan
    carries the bar's cycle id (default: main when money_ok, none otherwise)"""
    b_ = B8_(k); wr_ = min(b_ + 90, NOW8 - 1) if w is None else NOW8 - w
    pl_ = (('main',) if money_ok else ()) if plans is None else plans
    r_ = dict(cycle_id=f'c8_{k}', bar=ISO8(b_ + off), written=ISO8(wr_), status=status, money_ok=money_ok, stages={'live_plan': .4},
              fails={'live_plan': 'RuntimeError: mock'} if money_ok is False else {}, plans={n_: dict(t=ISO8(b_), cycle_id=f'c8_{k}') for n_ in pl_}, version='mock')
    if pad: r_['pad'] = 'x' * pad
    return r_
def gh8(lines=(), hb_age_s=30, files=None, accts=(('main', 'live'),)):
    """a guardian folder: the accounts (name, mode) with mock keys, the heartbeat hb_age_s old, decision lines in this month's file (or files)"""
    h_ = tempfile.mkdtemp(prefix='b8g_'); G8H.append(h_)
    for d_ in ('state/decisions', 'secrets'): os.makedirs(f'{h_}/{d_}', exist_ok=True)
    for n_, mode_ in accts:
        f_ = 'live' if n_ == 'main' else f'live_{n_}'; os.makedirs(f'{h_}/state/{f_}', exist_ok=True); json.dump(dict(mode=mode_), open(f'{h_}/state/{f_}/state.json', 'w'))
        json.dump(dict(key=MK.KEY if n_ == 'main' else 'mockkey_' + n_, secret=MK.SECRET, account_id=MK.ACC), open(f'{h_}/secrets/' + ('cex_keys.json' if n_ == 'main' else f'cex_keys_{n_}.json'), 'w'))
    open(f'{h_}/state/heartbeat.csv', 'w').write(f'{int(NOW8 - hb_age_s) // 60 * 60}\n')
    for fn_, L_ in (files or {time.strftime('%Y-%m', time.gmtime(NOW8)) + '.jsonl': lines}).items():
        open(f'{h_}/state/decisions/{fn_}', 'w').write(''.join(json.dumps(r_, sort_keys=True, separators=(',', ':')) + '\n' for r_ in L_))
    return h_
def G8(h_, fake=False, **cfg): return GD5.Guardian(h_, cfg=cfg, api_factory=fa8 if fake else api1, notify=M8.append, clock=lambda: NOW8)
class FA8:
    """a fake exchange client of one account (its key): a resting bot buy and a bot sell"""
    def __init__(self): self.cancelled = []
    def orders(self, acct): return [dict(clientOrderId='blco8', side='BUY', status='NEW'), dict(clientOrderId='blha8', side='SELL', status='NEW')]
    def cancel(self, cid): self.cancelled.append(cid)
def fa8(k, s): return FAK8.setdefault(k, FA8())
def rest8():
    """the bot's resting buy and its sell on the mock (mock amounts)"""
    mreset(usd=80., btc=.002); mord('blco_t8', 'BUY', .0005, 40000.); mord('blha_t8', 'SELL', .0005, 99000.)
def grec8(h_):
    try: return [json.loads(l_) for l_ in open(f'{h_}/state/guardian.jsonl', encoding='utf-8') if l_.strip()]
    except FileNotFoundError: return []
MON8 = time.strftime('%Y-%m', time.gmtime(NOW8)) + '.jsonl'

# ---- B8 / S0-26 (engine F7): a bar is decided only when the account's plan for real money was made
def s26():
    FAILING = [line8(12, 'ok', True)] + [line8(k, 'partial', False) for k in range(11, -1, -1)]          # an hour ago, then 55 minutes of live_plan failing
    h_ = gh8(FAILING); rest8(); M8.clear(); r_ = G8(h_).step()
    check('S0-26a. 55 minutes of "partial" bars whose plan for real money failed (money_ok false): a stall; the bot\'s resting buy is cancelled on the exchange, its sell stays '
          '(V0.10: a partial bar counted as decided, nothing was cancelled)',
          r_ is not None and ('main', 'blco_t8') in r_['cancelled'] and mstat('blco_t8') == 'CANCELLED' and mstat('blha_t8') == 'NEW' and 'לולאת ההחלטות' in r_['why'] and len(M8) == 1, (r_, M8))
    rest8(); g0_ = G8(h_, money_ok=False)
    check('S0-26b. guardian.money_ok false: V0.10 (a partial bar counts as decided; no stall, nothing cancelled)', g0_.stalled() is None and g0_.step() is None and mstat('blco_t8') == 'NEW', g0_.stalled())
    h_ = gh8([line8(12, 'ok', True)] + [line8(k, 'partial', True) for k in range(11, -1, -1)])
    check('S0-26c. (guard) "partial" bars where only a paper account failed (money_ok true, main in plans) are decided: no stall', G8(h_).stalled() is None, G8(h_).stalled())
    h_ = gh8([line8(12, 'ok', True)] + [line8(k, 'failed', True) for k in range(11, -1, -1)])
    check('S0-26d. bars that failed after the plans were delivered (status failed, money_ok true) are decided: no stall (V0.10: ignored, a false stall after 25 minutes)',
          G8(h_).stalled() is None, G8(h_).stalled())
    h_ = gh8([line8(60, 'ok', True)] + [line8(k, 'failed_pre_money', None, pad=600) for k in range(40, -1, -1)])
    check('S0-26e. 41 failed bars after the last decided one (more than the 16 KB V0.10 read): a stall (V0.10: none in the tail = "no stall"); last_decision() by default is V0.10\'s',
          os.path.getsize(f'{h_}/state/decisions/{MON8}') > 16384 and 'לולאת ההחלטות' in str(G8(h_).stalled()) and GD5.last_decision(h_) is None, (G8(h_).stalled(), GD5.last_decision(h_)))
    pm_ = time.strftime('%Y-%m', time.gmtime(NOW8 - 40 * 86400)) + '.jsonl'
    h_ = gh8(files={pm_: [line8(7, 'ok', True)], MON8: [line8(1, 'failed_pre_money', None), line8(0, 'failed_pre_money', None)]})
    h2_ = gh8(files={pm_: [line8(1, 'ok', True)], MON8: [line8(0, 'failed_pre_money', None)]})
    check('S0-26f. early on the 1st of a month: the last decided bar (30 minutes old) is in last month\'s file, this month\'s file has only failed bars: a stall; a fresh one there: none '
          '(V0.10: this month\'s file only, None, no stall)', 'לולאת ההחלטות' in str(G8(h_).stalled()) and G8(h2_).stalled() is None, (G8(h_).stalled(), G8(h2_).stalled()))
    h_ = gh8([line8(k, 'partial', False) for k in range(11, 0, -1)] + [line8(0, 'ok', True)])
    check('S0-26g. (guard) one decided bar after the failures ends it', G8(h_).stalled() is None, G8(h_).stalled())
    src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
    check('S0-26h. (guard) the contract the guardian reads: cycle_end writes money_ok and plans, money_path_done sets money_ok', "money_ok=CYC.get('money_ok')" in src_ and "CYC['money_ok']=bool(ok)" in src_ and ',plans=plans,' in src_)
    # the exchange's clock: bar labels 40 minutes ahead of this computer (an offset the engine accepts), the last decided line written 30 minutes ago
    h_ = gh8([line8(6, 'ok', True, w=1800, off=2400)] + [line8(k, 'failed_pre_money', None, off=2400) for k in range(5, -1, -1)])
    check('S0-26i. the time of a line is when it was written on this computer (the bar\'s label follows the exchange\'s clock): decided 30 minutes ago with a label 40 minutes ahead is a stall '
          '(V0.10: the label in the future looked fresh, no stall)', 'לולאת ההחלטות' in str(G8(h_).stalled()), G8(h_).stalled())
    # each live account on its own bars: main's plan fails, x gets its plans
    TWO = [line8(12, 'ok', True, plans=('main', 'x'))] + [line8(k, 'partial', False, plans=('x',)) for k in range(11, -1, -1)]
    h_ = gh8(TWO, accts=(('main', 'live'), ('x', 'live'))); FAK8.clear(); M8.clear(); g_ = G8(h_, fake=True); r_ = g_.step(); r2_ = g_.step()
    cm_ = list(fa8(MK.KEY, '').cancelled); cx_ = list(fa8('mockkey_x', '').cancelled)
    check('S0-26j. two live accounts, main\'s plan for real money fails every bar and x gets its plans: only main\'s resting buy is cancelled (once), x\'s stays; the message names main '
          '(V0.10: nothing cancelled)', r_ is not None and cm_ == ['blco8'] and cx_ == [] and r2_ is None and 'main' in r_['why'] and len(M8) == 1, (r_, cm_, cx_, r2_, M8))
    open(f'{h_}/state/decisions/{MON8}', 'a').write(''.join(json.dumps(line8(k, 'failed_pre_money', None, w=60 - k)) + '\n' for k in range(3)))
    open(f'{h_}/state/heartbeat.csv', 'a').write(f'{int(NOW8 + 30 * 60) // 60 * 60}\n'); g_.clock = lambda: NOW8 + 30 * 60      # 30 minutes on, the engine alive
    r3_ = g_.step(); cx2_ = list(fa8('mockkey_x', '').cancelled)
    open(f'{h_}/state/decisions/{MON8}', 'a').write(json.dumps(dict(line8(0, 'ok', True, plans=('main', 'x')), written=ISO8(NOW8 + 30 * 60 - 20))) + '\n'); r4_ = g_.step()
    ev_ = [x_.get('ev') for x_ in grec8(h_)]
    check('S0-26j2. ...when x\'s plans stop too, later in the same episode, x\'s buy is cancelled then (once per episode per account); a decided bar for both ends the episode',
          r3_ is not None and cx2_ == ['blco8'] and r4_ is None and g_.episode is None and ev_ == ['stall', 'stall', 'resumed'], (r3_, cx2_, r4_, ev_))
    PAPERMAIN = [line8(k, 'partial', False, plans=('x',)) for k in range(12, -1, -1)]
    h_ = gh8(PAPERMAIN, accts=(('main', 'paper'), ('x', 'live'))); FAK8.clear(); r_ = G8(h_, fake=True).step()
    check('S0-26k. (guard) main on paper whose plan keeps failing (money_ok false on every line) while the live account x gets its plans: no stall, x\'s buy stays',
          r_ is None and fa8('mockkey_x', '').cancelled == [], (r_, fa8('mockkey_x', '').cancelled))
sect('S0-26', s26)

# ---- B8 fix round (S0-26 x S0-16): the episodes per account end when the account gets its plans again; a stop of the whole engine cancels in
# every live account once per stop, whatever was cancelled before; the executors of the accounts that still get their plans stay watched
def hb8(h_, t): open(f'{h_}/state/heartbeat.csv', 'a').write(f'{int(t)}\n')
def ln8(h_, t, plans, status='partial', money_ok=False):
    """a decision line written at t (this computer's clock; its bar's label: the 5 minutes it falls in) whose plans carry the accounts in plans"""
    open(f'{h_}/state/decisions/{MON8}', 'a').write(json.dumps(dict(line8(0, status, money_ok, plans=plans), written=ISO8(t), bar=ISO8(t // 300 * 300))) + '\n')
def evs8(h_): return [(x_.get('ev'), x_.get('acct') or x_.get('what')) for x_ in grec8(h_)]
def s26r():
    A2 = (('main', 'live'), ('x', 'live'))
    def crash2(**cfg):
        """the engine stops (heartbeat and plans 21 minutes old), restarts 25 minutes later where only main gets its plans (x's plan fails
        every bar), then stops again"""
        h_ = gh8([line8(k, 'ok', True, plans=('main', 'x'), w=21 * 60 + 300 * k) for k in range(4, -1, -1)], hb_age_s=21 * 60, accts=A2)
        FAK8.clear(); M8.clear(); g_ = G8(h_, fake=True, **cfg); r1_ = g_.step()
        for t_ in (NOW8 + 25 * 60, NOW8 + 30 * 60 - 30): hb8(h_, t_)
        for t_ in (NOW8 + 26 * 60, NOW8 + 29 * 60): ln8(h_, t_, ('main',))
        g_.clock = lambda: NOW8 + 30 * 60; r2_ = g_.step()
        g_.clock = lambda: NOW8 + 51 * 60 + 30; r3_ = g_.step()
        return h_, g_, r1_, r2_, r3_, list(fa8(MK.KEY, '').cancelled), list(fa8('mockkey_x', '').cancelled)
    h_, g_, r1_, r2_, r3_, cm_, cx_ = crash2()
    check('S0-26m. (fix round) the engine stops: both live accounts\' buys cancelled; it runs again with only main getting its plans (x\'s episode goes on, main\'s ends: '
          '"resumed" for the engine and for main); it stops again: every live account\'s buys are cancelled again (B8: the open episode of x hid the second stop, main\'s buy stayed)',
          r1_ is not None and r1_['cancelled'] == [('main', 'blco8'), ('x', 'blco8')] and r2_ is None and r3_ is not None and 'דופק' in r3_['why']
          and sorted(r3_['cancelled']) == [('main', 'blco8'), ('x', 'blco8')] and cm_ == ['blco8', 'blco8'] and cx_ == ['blco8', 'blco8']
          and evs8(h_) == [('stall', None), ('resumed', 'engine'), ('resumed', 'main'), ('stall', None)] and len(M8) == 2, (r1_, r2_, r3_, cm_, cx_, evs8(h_)))
    h_, g_, r1_, r2_, r3_, cm_, cx_ = crash2(money_ok=False)
    check('S0-26m2. (guard) guardian.money_ok false: V0.10 (the "partial" bars count, the episode ends when the engine runs again, the second stop cancels again)',
          r1_ is not None and r2_ is None and r3_ is not None and cm_ == ['blco8', 'blco8'] and cx_ == ['blco8', 'blco8'] and evs8(h_) == [('stall', None), ('resumed', None), ('stall', None)],
          (r1_, r2_, r3_, evs8(h_)))
    # main's plans stop, come back, and stop again while x's plan fails all along (the episode of x stays open)
    h_ = gh8([line8(12, 'ok', True, plans=('main', 'x'))] + [line8(k, 'partial', False, plans=()) for k in range(11, -1, -1)], accts=A2)
    FAK8.clear(); M8.clear(); g_ = G8(h_, fake=True); r1_ = g_.step()
    hb8(h_, NOW8 + 9 * 60 + 30); ln8(h_, NOW8 + 9 * 60, ('main',)); g_.clock = lambda: NOW8 + 10 * 60; r2_ = g_.step()
    for k_ in range(14, 36, 5): ln8(h_, NOW8 + k_ * 60, ())
    hb8(h_, NOW8 + 36 * 60 - 30); g_.clock = lambda: NOW8 + 36 * 60; r3_ = g_.step()
    cm_ = list(fa8(MK.KEY, '').cancelled); cx_ = list(fa8('mockkey_x', '').cancelled)
    check('S0-26n. (fix round) main\'s plans stop (its buy cancelled), come back (its episode ends while x\'s goes on) and stop again 27 minutes later: main\'s buy is cancelled again, '
          'x\'s is not touched twice (B8: main stayed in the open episode, its second stop cancelled nothing)',
          r1_ is not None and sorted(r1_['cancelled']) == [('main', 'blco8'), ('x', 'blco8')] and r2_ is None and r3_ is not None and r3_['cancelled'] == [('main', 'blco8')]
          and cm_ == ['blco8', 'blco8'] and cx_ == ['blco8'] and evs8(h_) == [('stall', None), ('resumed', 'main'), ('stall', None)] and len(M8) == 2, (r1_, r2_, r3_, cm_, cx_, evs8(h_)))
    # x's plan fails every bar while main's executor has not finished a step for 30 minutes (S0-16)
    def exw8(**cfg):
        h_ = gh8([line8(k, 'ok', True, plans=('main',)) for k in range(24, -1, -1)], accts=A2)
        open(f'{h_}/state/port.txt', 'w').write('1'); os.utime(f'{h_}/state/port.txt', (NOW8 - 7200, NOW8 - 7200))
        for f_ in ('live', 'live_x'): open(f'{h_}/state/{f_}/step_ok', 'w').write(''); os.utime(f'{h_}/state/{f_}/step_ok', (NOW8 - 1800, NOW8 - 1800))
        FAK8.clear(); M8.clear(); g_ = G8(h_, fake=True, **cfg); r1_ = g_.step(); r2_ = g_.step()
        return r1_, r2_, list(fa8(MK.KEY, '').cancelled), list(fa8('mockkey_x', '').cancelled)
    r1_, r2_, cm_, cx_ = exw8()
    check('S0-26o. (fix round) while x\'s plans for real money fail every bar (its buy cancelled), main\'s executor that has not finished a step for 30 minutes is still acted on: '
          'its buy cancelled, with a message (B8: the executor watch stopped for every account while one was stale); x is not handled twice, and once each',
          r1_ is not None and r1_.get('cancelled') == [('x', 'blco8')] and [e_['acct'] for e_ in r1_.get('executor') or []] == ['main'] and cm_ == ['blco8'] and cx_ == ['blco8']
          and r2_ is None and len(M8) == 2, (r1_, r2_, cm_, cx_, M8))
    r1_, r2_, cm_, cx_ = exw8(watch_executor=False)
    check('S0-26o2. (guard) guardian.watch_executor false: only the money stall of x is handled (V0.10 has no executor watch)', r1_ is not None and 'executor' not in r1_ and cm_ == [] and cx_ == ['blco8'], (r1_, cm_, cx_))
sect('S0-26 fix round', s26r)

# ---- B8 / S0-27 (engine F8), the guardian: a stale heartbeat is no stall while fresh plans for real money are written
def s27g():
    DECIDED = [line8(k, 'ok', True) for k in range(6, -1, -1)]
    h_ = gh8(DECIDED, hb_age_s=25 * 60); rest8(); M8.clear(); g_ = G8(h_); r1_ = g_.step(); r2_ = g_.step(); ev_ = [x_.get('ev') for x_ in grec8(h_)]
    check('S0-27a. heartbeat 25 minutes old while every bar of the last 30 minutes got its plan for real money: nothing cancelled, one "heartbeat_only" record and one message '
          '(V0.10: the healthy engine\'s resting buy was cancelled)', r1_ is None and r2_ is None and mstat('blco_t8') == 'NEW' and ev_ == ['heartbeat_only'] and len(M8) == 1, (r1_, ev_, M8))
    h_ = gh8([line8(k, 'ok', True, w=1800 + 300 * k) for k in range(1, -1, -1)], hb_age_s=21 * 60)
    check('S0-27b. (guard) a real stop (heartbeat 21 minutes old and the last plan 30 minutes old) is found at the same time as V0.10 (stall_min after the heartbeat)',
          'דופק' in str(G8(h_).stalled()), G8(h_).stalled())
    h_ = gh8([line8(k, 'ok', True, w=1050 + 300 * k, off=1050 + 300 * k) for k in range(3, -1, -1)], hb_age_s=21 * 60); rest8(); M8.clear(); r_ = G8(h_).step()
    check('S0-27b2. (guard) a dead engine whose last plan was written after its last heartbeat (a slow pass before the crash, or the exchange\'s clock ahead): no excuse once that plan '
          'is 17 minutes old; the buy is cancelled, no "heartbeat_only"',
          r_ is not None and 'דופק' in r_['why'] and mstat('blco_t8') == 'CANCELLED' and 'heartbeat_only' not in [x_.get('ev') for x_ in grec8(h_)], (r_, grec8(h_)))
    h_ = gh8(DECIDED, hb_age_s=25 * 60); rest8(); r_ = G8(h_, hb_needs_decision=False).step()
    check('S0-27c. guardian.hb_needs_decision false: V0.10 (a stale heartbeat alone cancels the resting buy)', r_ is not None and mstat('blco_t8') == 'CANCELLED', r_)
    h_ = gh8(DECIDED, hb_age_s=25 * 60, accts=(('main', 'live'), ('x', 'live'))); rest8(); r_ = G8(h_).step()
    check('S0-27c2. (guard) the excuse needs a fresh plan for every live account: x got none, so the stale heartbeat cancels as in V0.10', r_ is not None and 'דופק' in r_['why'], r_)
    cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}
    check('S0-26/27 switches. guardian.money_ok and guardian.hb_needs_decision: on in guardian.DEF and in config.example.json, explained in _doc_V0.11 and in the guardian section',
          all(GD5.DEF.get(k_) is True and cx_['guardian'].get(k_) is True and ('guardian.' + k_) in dv_ and k_ in cx_['guardian'].get('_doc', '') for k_ in ('money_ok', 'hb_needs_decision')),
          {k_: (GD5.DEF.get(k_), cx_['guardian'].get(k_)) for k_ in ('money_ok', 'hb_needs_decision')})
sect('S0-27 guardian', s27g)

# ---- B8 / S0-27 (engine F8), the engine: the heartbeat in a thread of its own; each minute task in its own thread with a limit
REAL_SLEEP8 = time.sleep; STOPS8 = []; LOG8 = []; LOG8_0 = E.log
def loop8(name, **over):
    """the engine's own loop (E.<name>.__code__) in a thread, its globals copied with `over` put in: its sleep takes at most 0.05 s, OPS.heartbeat
    is counted, the minute tasks are stubs (no network, no files, no exit). Returns (heartbeats, stop); stop.set() ends it at its next sleep."""
    if not hasattr(E, name): return None, None
    hb_ = []; stop_ = threading.Event(); STOPS8.append(stop_)
    def sl_(x):
        if stop_.is_set(): raise SystemExit
        REAL_SLEEP8(min(x, .05))
    no_ = lambda *a, **k: None
    g_ = dict(E.__dict__)
    g_.update(OPS=_ty8.SimpleNamespace(heartbeat=lambda h: hb_.append(time.time())), time=_ty8.SimpleNamespace(time=time.time, sleep=sl_, strftime=time.strftime, gmtime=time.gmtime),
              LVW=_ty8.SimpleNamespace(step=no_), JOBS=_ty8.SimpleNamespace(thread=no_), scan_others=no_, ops_ping=no_, venue_meta_daily=no_, twins_tick=no_, perf_restart_auto=no_,
              _twins_perf=no_, slo_daily=no_, gov_tick=no_, venue_health_hourly=no_, stall_exit=no_, STARTED=time.time() - 7200, CUR={})
    g_.update(over); f_ = getattr(E, name)
    threading.Thread(target=_ty8.FunctionType(f_.__code__, g_, name, f_.__defaults__), daemon=True).start(); return hb_, stop_
def stop8():
    for x_ in STOPS8: x_.set()
    REAL_SLEEP8(.6)
def logs8(s_): return [l_ for l_ in LOG8 if s_ in l_]
class Bot8:
    """an executor stand-in with a real lock (RLock, as LiveBot's) and the reserve call that takes it"""
    def __init__(self): self.lock = threading.RLock(); self.calls = []
    def hv_set_reserve(self, on, budget=None):
        with self.lock: self.calls.append((on, budget))
def hold8(b_, secs):
    """a step holding the executor's lock for secs (another thread); returns when the lock is held"""
    in_ = threading.Event()
    def h_():
        with b_.lock: in_.set(); REAL_SLEEP8(secs)
    threading.Thread(target=h_, daemon=True).start(); in_.wait(5)
def s27e():
    sw('ops_task_limit_s', .3); HANG = threading.Event(); CALLS = []; n0_ = len(SENT)
    hbl_, _ = loop8('heartbeat_loop', venue_health_hourly=lambda: HANG.wait(30), gov_tick=lambda: CALLS.append('gov'))      # every wait is bounded: a break never hangs the test
    hbp_, _ = loop8('pulse_loop'); REAL_SLEEP8(2.)
    check('S0-27d. a minute task that never returns (venue health here): the heartbeat goes on, from its own thread (V0.10: one heartbeat, then none)',
          hbp_ is not None and len(hbp_) >= 10 and len(hbl_) <= 1, dict(pulse=hbp_ and len(hbp_), heartbeat_loop=len(hbl_)))
    st_ = SENT[n0_:]
    check('S0-27e. ...the other minute tasks go on (governance called again and again), and the stuck task is said once (log with its stack, and Telegram); the page shows it',
          CALLS.count('gov') >= 3 and sum('venue health' in t_ for t_ in st_) == 1 and bool(logs8('ops task stuck venue health')) and hasattr(E, 'ops_view') and (E.ops_view().get('venue health') or {}).get('stuck') is True,
          dict(gov=CALLS.count('gov'), sent=[t_[:60] for t_ in st_], stuck=logs8('stuck')[:2]))
    HANG.set(); REAL_SLEEP8(.6)
    check('S0-27f. ...and once more when it returns (log and Telegram)', bool(logs8('ops task returned venue health')) and any('venue health' in t_ and '✅' in t_ for t_ in SENT[n0_:]), logs8('returned'))
    stop8()
    # heartbeat_loop itself stuck (inline, outside the tasks): the pulse keeps the heartbeat and says it once, and once more when it moves
    sw('hb_loop_alert_s', .5); HANG3 = threading.Event(); E.HBL.update(t=None, late=None) if hasattr(E, 'HBL') else None; n1_ = len(SENT)
    # (V0.11 F4: the hang is the hourly backup's JOBS.thread call, which heartbeat_loop makes with backup.sure off; on, the backup has its own loop)
    sure0_ = E.TL.BACKUP_CFG.get('sure', True); E.TL.BACKUP_CFG['sure'] = False
    hbl3_, _ = loop8('heartbeat_loop', JOBS=_ty8.SimpleNamespace(thread=lambda *a, **k: HANG3.wait(30)))
    hbp3_, _ = loop8('pulse_loop'); REAL_SLEEP8(1.6); k3_ = len(hbp3_ or []); late_ = (E.ops_view().get('_heartbeat_loop') or {}).get('late') if hasattr(E, 'ops_view') else None
    s3_ = [t_ for t_ in SENT[n1_:] if 'לולאת משימות הרקע' in t_]
    HANG3.set(); REAL_SLEEP8(.6); s4_ = [t_ for t_ in SENT[n1_:] if 'לולאת משימות הרקע' in t_]; E.TL.BACKUP_CFG['sure'] = sure0_
    check('S0-27k. heartbeat_loop stuck inline (its stall guard, governance and liveness stop): the pulse keeps writing and says it once (log with its stack, Telegram, the page), '
          'and once more when it moves (V0.10 with the pulse: silent)',
          k3_ >= 10 and len(s3_) == 1 and bool(logs8('heartbeat loop stuck')) and late_ is True and len(s4_) == 2 and 'חזרה' in s4_[-1], dict(pulse=k3_, sent=s3_, after=s4_, late=late_))
    stop8(); sw('hb_loop_alert_s', None)
    # the minute's reserve sync waits at most 5 s for an executor's lock (a step waiting on CEX.IO)
    acc0_ = dict(E.ACCTS); G0_ = E._gov_load(); E._gov_save(dict(pending={}, done=[]))
    try:
        b_ = Bot8(); E.ACCTS.clear(); E.ACCTS['zz'] = b_
        hold8(b_, 9.); t0_ = time.time(); E.gov_tick(); dt_ = time.time() - t0_
        check('S0-27g. gov_tick does not wait out an executor that holds its lock (9 s here): it skips that account this minute and says so (V0.10: it waited the 9 s)',
              dt_ < 7. and bool(logs8('executor busy')), dict(gov_tick_s=round(dt_, 2)))
        REAL_SLEEP8(max(0., 9.3 - (time.time() - t0_))); n_ = len(b_.calls); E.gov_tick()
        check('S0-27h. (guard) ...and syncs it the next minute when the lock is free', len(b_.calls) == n_ + 1 and b_.calls[-1] == (False, None), b_.calls)
        sw('ops_isolated', False); hold8(b_, 1.5); t1_ = time.time(); E.gov_tick(); dt1_ = time.time() - t1_; sw('ops_isolated', None)
        check('S0-27h2. engine_safety.ops_isolated false: V0.10 (the minute waits for the lock)', dt1_ >= 1.3, round(dt1_, 2))
    finally:
        E.ACCTS.clear(); E.ACCTS.update(acc0_); E._gov_save(G0_)
    # ops_call: a copy still running is not run beside itself when the switch is turned off; tasks V0.10 ran silently stay silent
    if hasattr(E, 'ops_call'):
        sw('ops_task_limit_s', .2); ev_ = threading.Event(); E.ops_call('b8_t', lambda: ev_.wait(5)); ran_ = []
        sw('ops_isolated', False); E.ops_call('b8_t', lambda: ran_.append(1)); a_ = list(ran_); ev_.set(); REAL_SLEEP8(.2); E.ops_call('b8_t', lambda: ran_.append(1)); sw('ops_isolated', None)
        def bad8(): raise RuntimeError('mock')
        m0_ = len(LOG8); E.ops_call('b8_q', bad8, quiet=True); q_ = [l_ for l_ in LOG8[m0_:] if l_.startswith('b8_q')]; E.ops_call('b8_nq', bad8); nq_ = [l_ for l_ in LOG8[m0_:] if l_.startswith('b8_nq')]
        check('S0-27l. engine_safety.ops_isolated turned off while a task\'s thread has not returned: not run beside it (then inline again); a task V0.10 ran silently logs nothing, '
              'the others log under their name', a_ == [] and ran_ == [1] and q_ == [] and len(nq_) == 1, (a_, ran_, q_, nq_))
    else: check('S0-27l. ops_call exists (V0.10: no)', False)
    # off: V0.10's loop (the heartbeat between the tasks, the tasks inline)
    sw('hb_pulse', False); sw('ops_isolated', False); HANG2 = threading.Event()
    hbo_, _ = loop8('heartbeat_loop', venue_health_hourly=lambda: HANG2.wait(30)); hpo_, _ = loop8('pulse_loop'); REAL_SLEEP8(1.); HANG2.set()
    check('S0-27i. (guard) engine_safety.hb_pulse and ops_isolated false: V0.10 (heartbeat_loop writes the heartbeat and it stops while a task hangs; the pulse writes nothing)',
          len(hbo_) == 1 and (hpo_ is None or len(hpo_) == 0), (len(hbo_), hpo_ and len(hpo_)))
    stop8(); sw('hb_pulse', None); sw('ops_isolated', None); sw('ops_task_limit_s', None)
    src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(); cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}
    check('S0-27j. the pulse is started and kept like the other loops, the page shows the tasks; the switches are on the safety page (ENGINE_V006), on in config.example.json '
          '(ops_task_limit_s 120, hb_loop_alert_s 600) and explained in _doc_V0.11; test_v008\'s pinned line is kept',
          "('pulse',pulse_loop)" in src_ and 'ops_tasks=ops_view()' in src_ and 'twins_tick(); perf_restart_auto()' in src_ and all(k_ in E.ENGINE_V006 and cx_['engine_safety'].get(k_) is True for k_ in ('hb_pulse', 'ops_isolated'))
          and cx_['engine_safety'].get('ops_task_limit_s') == 120 and cx_['engine_safety'].get('hb_loop_alert_s') == 600
          and all(('engine_safety.' + k_) in dv_ for k_ in ('hb_pulse', 'ops_isolated', 'ops_task_limit_s', 'hb_loop_alert_s')))
# ---- B8 fix round (S0-27): a request of the wrong shape in governance.json; a pass that waits out several stuck tasks is slow, not stuck
def s27r():
    acc0_ = dict(E.ACCTS); G0_ = E._gov_load()
    try:
        ba_, bb_ = Bot8(), Bot8(); E.ACCTS.clear(); E.ACCTS['za'] = ba_; E.ACCTS['zb'] = bb_
        E._gov_save(dict(pending={'harvest_real:za': dict(kind='harvest_real:za', args='mock'), 'harvest_real:zb': dict(kind='harvest_real:zb', args=dict(budget=30.))}, done=[]))
        er_ = []; m0_ = len(LOG8)
        for w_ in (None, 5.):
            try: E._hv_reserve_sync(wait=w_)
            except Exception as x_: er_.append(repr(x_)[:120])
        lz_ = [l_ for l_ in LOG8[m0_:] if l_.startswith('harvest reserve za')]
        check('S0-27m. (fix round) a waiting harvest request of the wrong shape (its args not a dict): logged under its account and the next account is still synced, from a request '
              'and from the minute (B8: the error left _hv_reserve_sync, the other accounts were skipped and the minute\'s governance failed; V0.10 logged it and went on)',
              er_ == [] and bb_.calls == [(True, 30.), (True, 30.)] and ba_.calls == [] and len(lz_) == 2, (er_, bb_.calls, ba_.calls, lz_))
    finally:
        E.ACCTS.clear(); E.ACCTS.update(acc0_); E._gov_save(G0_)
    # all seven minute tasks stuck at once (a network outage): the pass waits out each one (ops_task_limit_s), and that is not "heartbeat_loop stuck"
    sw('ops_task_limit_s', .6); sw('hb_loop_alert_s', 2.4); HANG = threading.Event(); hang_ = lambda *a, **k: HANG.wait(30)          # (real seconds: one wait is a quarter of the alert, so a crowded machine does not look like a stuck loop; the whole pass, 4.2 s, is well over it)
    E.HBL.update(t=None, late=None); n0_ = len(SENT); m0_ = len(LOG8)
    loop8('heartbeat_loop', LVW=_ty8.SimpleNamespace(step=hang_), ops_ping=hang_, gov_tick=hang_, venue_meta_daily=hang_, venue_health_hourly=hang_, _twins_perf=hang_, slo_daily=hang_)
    hbp_, _ = loop8('pulse_loop'); REAL_SLEEP8(5.6)
    lp_ = [t_ for t_ in SENT[n0_:] if 'לולאת משימות הרקע' in t_]; tk_ = [t_ for t_ in SENT[n0_:] if 'משימת הרקע' in t_]; ls_ = [l_ for l_ in LOG8[m0_:] if 'heartbeat loop stuck' in l_]
    HANG.set(); REAL_SLEEP8(.4); stop8(); sw('ops_task_limit_s', None); sw('hb_loop_alert_s', None)
    check('S0-27n. (fix round) seven minute tasks stuck at once: each is told once, and heartbeat_loop, which moves on after each wait, is not told as stuck (B8: its pass took 60 s plus '
          '120 s per task, past hb_loop_alert_s, and a stuck / moving-again pair went out)', len(tk_) >= 7 and lp_ == [] and ls_ == [] and len(hbp_ or []) >= 10,
          dict(loop=lp_, tasks=len(tk_), log=ls_[:1], pulse=len(hbp_ or [])))
E.log = lambda *a, **k: LOG8.append(' '.join(str(x_) for x_ in a))
try:
    sect('S0-27 engine', s27e)
    sect('S0-27 engine fix round', s27r)
finally:
    stop8(); E.log = LOG8_0
for h_ in G8H: shutil.rmtree(h_, ignore_errors=True)

# ======================================================================================================================================
# B9 (RISK-1, RISK-2, RISK-3: the competitive-research report's section 2.ב, "no new rule trades real money without your approval").
# RISK-1: the one decision's real route (mode 'real' by default, a stake floor that evidence cannot remove) stepped ABOVE V7 with no approval
# on record; now it only lowers the core's exposure below V7 until the user's click came through the 24-hour governance, and never by more
# than the approval covers. RISK-2: the margin ladder (auto_live) moved a paper account to real money and a half-size one to full size by
# itself, with only freeze.margin_live in the way; now it says the step is ready and the step is the user's click. RISK-3: every HTTP route
# and every code path that can raise real-money exposure is listed (a new one fails here until it is classified) and each is driven: no
# approval or a forged body flag changes nothing, the approval it needs (the consent click or ticket, and the 24 hours where configured)
# does, and no automatic path raises by itself. The real engine (its HTTP routes with its token), real executors and margin accounts with
# no keys or fake ones (nothing can be sent), mock amounts only. Each check fails on V0.10 and passes on the fix; each switch off gives V0.10.
import tempfile as _tf9, re as _re9
T9 = []
P9 = E.one_paper(); ST9 = json.loads(json.dumps(P9.st, default=str)); CN9 = E.consensus_now; OX9 = dict(E.ONEX); ONE9 = json.loads(json.dumps(E.conf.get('one'), default=str)) if 'one' in E.conf else KeyError
LEAN9 = [1]
def board9(): return dict(rows=[dict(src='comb1', label='c1', group='short', lean=LEAN9[0]), dict(src='comb7', label='c7', group='week', lean=LEAN9[0])])
def route9(mode='real', aged=True, **k):
    """the route as a body {mode: ...} leaves it (V0.06's 24-hour clock already passed when aged), no approval, a fresh route_now"""
    r_ = dict(mode=mode, **k)
    if mode == 'real' and aged: r_['real_since_v006'] = round(time.time() - 25 * 3600)
    P9.st['route'] = r_; P9.st['route_now'] = {}; P9.st.pop('rel_dd_pts', None)
def age9(): P9.st['route']['real_since_v006'] = round(time.time() - 25 * 3600)
def tgt9(lean=1, fresh=False):
    """the real core target the one route gives V7's 50% when the voting parts lean up (1) or down (-1); None = V7 decides"""
    LEAN9[0] = lean; E.ONEX.update(rec=[], rec_t=time.time())
    if fresh: P9.st['route_now'] = {}
    r_ = E.one_route(.5); return None if r_ is None else r_['target']
def gone9():
    for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_ == 'one_real']: E.gov_cancel(k_, 'בדיקה')
def apv9(): return E.CNS.approved(P9.st.get('route'))


# ---- B9 / RISK-1: the one decision's real route steps above V7 with no approval on record
def r1():
    E.consensus_now = board9; gone9(); E.conf.setdefault('one', {}).update(mode='real', max_stake=1., cap_pts=3.)
    try:
        route9(); r0_ = post('/api/one', dict(mode='real')); age9(); up_ = tgt9(1); rn_ = dict(P9.st.get('route_now') or {}); dn_ = tgt9(-1)
        check('RISK-1a. the one decision in mode real with no approval on record (a body {mode: real}, its V0.06 clock passed) and the parts leaning up: the real core target is not raised above V7\'s 50% '
              '(V0.10: 62.5%: the stake floor that evidence cannot remove moved real money up with no approval)',
              r0_.get('ok') and up_ is None and rn_.get('raw_target') == .625 and rn_.get('down_only') is True, (r0_, up_, rn_))
        check('RISK-1b. (guard) ...a step below V7 still lowers it (37.5%): without an approval the route only reduces exposure', dn_ == .375, dn_)
        a1_ = post('/api/one', dict(approve=True)); a2_ = post('/api/one', dict(approve=True, _gov=True, confirm=False, approved=dict(t=1, how='gov', max_stake=1, cap_pts=20)))
        a3_ = post('/api/one', dict(mode='real', approved=dict(t=1, how='gov', max_stake=1, cap_pts=20), _gov=True)); age9(); u0_ = tgt9(1, fresh=True)
        check('RISK-1c. asking for steps above V7 without the click approval is refused (need_confirm); a body that names an approval or "_gov" writes nothing and nothing waits; the target stays at V7\'s '
              '(V0.10: /api/one has no approval at all)',
              a1_.get('ok') is False and a1_.get('need_confirm') and a2_.get('ok') is False and a3_.get('ok') and apv9() is None and not pend('one_real') and u0_ is None, (a1_, a2_, a3_, u0_))
        route9(max_stake=.4); n0_ = len(SENT); a4_ = post('/api/one', dict(approve=True, confirm=CLICK)); lg_ = E.CNSN.log_tail(5); u1_ = tgt9(1, fresh=True)
        check('RISK-1d. with the click approval: a request that takes effect after the governance delay (24 h, cancellable on the control page, one Telegram message); nothing changes now; '
              'the approval is in the consent log',
              a4_.get('pending') and pend('one_real') and apv9() is None and u1_ is None and any(x_.get('kind') == 'one_real' and x_.get('how') == 'click' for x_ in lg_)
              and sum('צעד מעל V7' in t_ for t_ in SENT[n0_:]) == 1 and (a4_.get('gov') or {}).get('pending'), (a4_, lg_[:2], SENT[n0_:]))
        due('one_real'); E.gov_tick(); ap_ = apv9(); u2_ = tgt9(1, fresh=True)
        check('RISK-1e. when it comes due it applies and is recorded (how: gov, when asked, the stake and limit it covers); a step above V7 now goes through, at most the approved stake (40%: 55%)',
              ap_ and ap_.get('how') == 'gov' and ap_.get('max_stake') == .4 and ap_.get('cap_pts') == 3. and ap_.get('asked') and last('one_real').get('result') == 'הופעל' and u2_ == .55, (ap_, last('one_real'), u2_))
        post('/api/one', dict(max_stake=1)); E.conf['one']['max_stake'] = 1.; u3_ = tgt9(1, fresh=True); rn3_ = dict(P9.st.get('route_now') or {})
        check('RISK-1f. a larger stake set after the approval (on the page, or in config.json) does not widen it: still 55% (V0.10 and the switch off: 62.5%)', u3_ == .55 and rn3_.get('approved_cap') is True, (u3_, rn3_))
        post('/api/one', dict(mode='paper')); g1_ = apv9(); post('/api/one', dict(mode='real')); age9(); u4_ = tgt9(1, fresh=True)
        post('/api/one', dict(approve=True, confirm=CLICK)); p5_ = pend('one_real'); r5_ = post('/api/one', dict(approve=False))
        check('RISK-1g. leaving real ends the approval at once (back in real the route only lowers again); approve: false cancels a waiting request at once (lowering risk applies at once)',
              g1_ is None and u4_ is None and p5_ and r5_.get('ok') and r5_.get('cancelled') is True and not pend('one_real') and last('one_real').get('result') == 'בוטל', (g1_, u4_, p5_, r5_))
        post('/api/one', dict(approve=True, confirm=CLICK)); p6_ = dict(E._gov_load()['pending']['one_real']); E.gov_cancel('one_real', 'בדיקה'); r6_ = E._gov_one_apply('one_real', p6_)
        post('/api/one', dict(approve=True, confirm=CLICK)); OA9 = E.one_apply
        def oa_nested(*a, **k): E.gov_cancel('one_real', 'בוטל בזמן ההפעלה'); return OA9(*a, **k)
        E.one_apply = oa_nested; due('one_real'); n1_ = len(SENT); E.gov_tick(); E.one_apply = OA9
        check('RISK-1h. a request cancelled before its minute applies nothing; one cancelled during its apply leaves no approval and no "applied" message (as the AI authority\'s, gov_ai_atomic)',
              r6_.get('code') == 'gone' and apv9() is None and last('one_real').get('result') == 'בוטל' and not any('נכנס לתוקף' in t_ for t_ in SENT[n1_:]), (r6_, apv9(), last('one_real'), SENT[n1_:]))
        sw('delay_h', 0, 'governance'); route9(); a8_ = post('/api/one', dict(approve=True, confirm=CLICK)); ap8_ = apv9(); a9_ = post('/api/one', dict(approve=True)); sw('delay_h', None, 'governance')
        check('RISK-1i. with the governance delay off (governance.delay_h 0) the click applies at once (how: click); without it still refused',
              a8_.get('ok') and ap8_ and ap8_.get('how') == 'click' and a9_.get('ok') is False, (a8_, ap8_, a9_))
        sw('one_down_only', False); route9(); up0_ = tgt9(1, fresh=True); a7_ = post('/api/one', dict(approve=True)); P9.st['route']['approved'] = dict(t=1, how='gov', max_stake=.4, cap_pts=3.); up1_ = tgt9(1, fresh=True)
        v0_ = E.one_view(); sw('one_down_only', None)
        check('RISK-1j. switch engine_safety.one_down_only off: V0.10 exactly (62.5% with no approval and with a smaller one; /api/one ignores approve and answers ok; the view as V0.10\'s)',
              up0_ == .625 and up1_ == .625 and a7_.get('ok') is True and not pend('one_real') and 'down_only' not in v0_ and 'gov' not in v0_, (up0_, up1_, a7_, sorted(v0_)))
        route9(); vw_ = E.one_view(); cv_ = (E.control_view().get('state') or {}).get('one_real') or {}
        lh_ = open(os.path.join(APP, 'learning.html'), encoding='utf-8').read(); ch_ = open(os.path.join(APP, 'control.html'), encoding='utf-8').read()
        cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}; K_ = E.CNSN.KINDS.get('one_real') or ()
        check('RISK-1k. the pages: the learning page says the route only lowers until you approve, with the approve and cancel buttons (the shared approval window); the control page has the approval '
              '(on, off, the 24 h question); the switch is on the safety page (ENGINE_V006), on in config.example.json and explained in _doc_V0.11 and in the "one" section; the approval is an ordinary click of the "real" group',
              vw_.get('down_only') is True and 'gov' in vw_ and "approve('one_real')" in lh_ and 'oneApprove(true)' in lh_ and 'oneApprove(false)' in lh_ and 'one_real:{on:' in ch_ and "k=='one_real'" in ch_
              and 'one_down_only' in E.ENGINE_V006 and cx_['engine_safety'].get('one_down_only') is True and 'engine_safety.one_down_only' in dv_ and 'one_down_only' in (cx_['one'].get('_doc') or '')
              and bool(K_) and K_[1] == 'real' and K_[2] is False and cv_.get('down_only') is True and 'on' in cv_, (sorted(vw_), K_, cv_))
    finally:
        E.consensus_now = CN9; E.ONEX.clear(); E.ONEX.update(OX9); gone9(); sw('one_down_only', None); sw('delay_h', None, 'governance')
        P9.st = json.loads(json.dumps(ST9)); P9._save()
        if ONE9 is KeyError: E.conf.pop('one', None)
        else: E.conf['one'] = ONE9
sect('RISK-1', r1)


# ---- B9 fix round / RISK-1: a 'leave real' undone by an approval asked before it (the minute's apply between the mode change and the cancel; a
# cancel that fails), an approval left on in memory by a save that fails, an approval asked while the route is not in real money, the stop and the
# emergency sale, and the de-risking paths each driven (approve: false on an approval on record, leaving real with a request waiting, a lower stake)
class Main9:
    """a main account as far as the route and the sale need it (a name, its halts, a sale that runs the engine's hook first); nothing is sent"""
    name = label = 'main'
    def __init__(self, halts=None): self.st = dict(mode='live', halts=list(halts or [])); self.sold = []
    def _hard(self): return [h_ for h_ in self.st['halts'] if not h_.get('entry_only')]
    def liquidate(self, confirm, before=None):
        if before: before()
        self.sold.append(confirm); return dict(ok=True)
def r1x():
    E.consensus_now = board9; gone9(); E.conf.setdefault('one', {}).update(mode='real', max_stake=1., cap_pts=3.); acc0_ = dict(E.ACCTS); mg0_ = dict(E.MARG)
    SV9 = P9._save; GS9 = E._gov_save
    def ask9(stake=.4):
        """the route in real money (its V0.06 clock passed), the stake given, the click approval asked: a request waits"""
        route9(max_stake=stake); return post('/api/one', dict(approve=True, confirm=CLICK))
    def fail_once(fn_, what_):
        n_ = [0]
        def f_(*a, **k):
            n_[0] += 1
            if n_[0] == 1: raise PermissionError('mock: ' + what_ + ' open in another program')
            return fn_(*a, **k)
        return f_
    def now9(lo=None):
        """with the delay off, the click approval applies at once: an approval on record at this stake"""
        sw('delay_h', 0, 'governance'); route9(max_stake=lo or .4); r_ = post('/api/one', dict(approve=True, confirm=CLICK)); sw('delay_h', None, 'governance'); return r_
    try:
        ask9(); due('one_real'); th_ = []; n0_ = len(SENT)
        def sv_race():          # the minute's tick starts while the route is being saved (another thread), and is given a second
            P9.__dict__.pop('_save', None); t_ = threading.Thread(target=E.gov_tick, daemon=True); th_.append(t_); t_.start(); t_.join(1.); return SV9()
        P9._save = sv_race
        try: a1_ = post('/api/one', dict(mode='paper'))
        finally: P9.__dict__.pop('_save', None)
        for t_ in th_: t_.join(10)
        rt1_ = dict(P9.st.get('route') or {}); u1_ = tgt9(1, fresh=True)
        check('RISK-1l. leaving real (mode paper) while the minute applies a due request: the change and the cancel are one step under the governance lock, so the apply finds '
              'nothing waiting: the route stays paper with no approval, the answer says cancelled, no "applied" message (B9: the apply ran between them, approve() turned the route '
              'back to real with the approval, target 62.5%, and the answer said not cancelled)',
              a1_.get('ok') and a1_.get('cancelled') is True and rt1_.get('mode') == 'paper' and apv9() is None and not pend('one_real') and u1_ is None
              and not any('נכנס לתוקף' in t_ for t_ in SENT[n0_:]), (a1_, rt1_.get('mode'), apv9(), u1_, SENT[n0_:]))
        ask9(); due('one_real'); OA9x = E.one_apply; ev_in_ = threading.Event(); ev_go_ = threading.Event(); r2x_ = {}
        def oa_pause(*a, **k):          # the minute's apply has checked the route and is about to write the approval
            ev_in_.set(); ev_go_.wait(5); return OA9x(*a, **k)
        E.one_apply = oa_pause; tt_ = threading.Thread(target=E.gov_tick, daemon=True); tt_.start(); ev_in_.wait(5)
        tu_ = threading.Thread(target=lambda: r2x_.update(post('/api/one', dict(mode='paper'))), daemon=True); tu_.start(); time.sleep(.5); ev_go_.set(); tt_.join(10); tu_.join(10)
        E.one_apply = OA9x; rt1b_ = dict(P9.st.get('route') or {})
        check('RISK-1l2. ...and leaving real while the apply is writing the approval: your change waits for it (the governance lock) and then ends it: paper, no approval left for a later '
              '"real" to bring back (B9: the route went back to real with the approval; without the lock: paper with the approval on record)',
              r2x_.get('ok') and rt1b_.get('mode') == 'paper' and apv9() is None and not pend('one_real'), (r2x_.get('ok'), r2x_.get('cancelled'), rt1b_.get('mode'), apv9()))
        ask9(); E._gov_save = fail_once(GS9, 'governance.json')
        try: b1_ = post('/api/one', dict(mode='paper'))
        finally: E._gov_save = GS9
        p1_ = pend('one_real'); due('one_real'); n0_ = len(SENT); E.gov_tick(); d1_ = last('one_real'); rt2_ = dict(P9.st.get('route') or {})
        check('RISK-1m. the cancel fails (governance.json cannot be written) as you leave real: the move to paper still goes through and says the request was not cancelled; '
              'the request that stays is not applied when it comes due (the route is not in real money): recorded as failed, "not applied", the route paper with no approval '
              '(B9: /api/one failed, and at due the approval turned the route back to real above V7)',
              b1_.get('ok') and b1_.get('cancelled') is False and bool(b1_.get('cancel_error')) and p1_ and rt2_.get('mode') == 'paper' and apv9() is None
              and d1_.get('result') == 'נכשל' and d1_.get('code') == 'not_real' and any('לא הופעל' in t_ for t_ in SENT[n0_:]), (b1_, p1_, rt2_.get('mode'), d1_))
        ask9(); E._gov_save = fail_once(GS9, 'governance.json')
        try: c1_ = post('/api/one', dict(approve=False))
        finally: E._gov_save = GS9
        p2_ = pend('one_real'); due('one_real'); E.gov_tick(); d2_ = last('one_real'); u2_ = tgt9(1, fresh=True)
        check('RISK-1n. approve: false while the cancel fails: the approval ends at once anyway, and the request that stays is not applied when it comes due (taken back after it '
              'was asked: code revoked); the route stays in real and only lowers (B9: /api/one failed before the approval was ended, and the request applied a day later)',
              c1_.get('ok') and c1_.get('cancelled') is False and p2_ and apv9() is None and d2_.get('code') == 'revoked' and u2_ is None, (c1_, p2_, d2_, u2_))
        ask9(); due('one_real'); P9._save = fail_once(SV9, 'one.json'); n0_ = len(SENT)
        try: E.gov_tick()
        finally: P9.__dict__.pop('_save', None)
        d3_ = last('one_real'); u3_ = tgt9(1, fresh=True)
        check('RISK-1o. the approval\'s own save fails when it comes due: no approval is left in memory (the route only lowers: the target stays at V7\'s), the request is recorded as failed '
              'with the error and Telegram says "not applied" (B9: approved in memory with the "not applied" message, target 62.5% until a restart)',
              apv9() is None and u3_ is None and d3_.get('result') == 'נכשל' and 'one.json' in str(d3_.get('error')) and any('לא הופעל' in t_ for t_ in SENT[n0_:])
              and not any('נכנס לתוקף' in t_ for t_ in SENT[n0_:]), (apv9(), u3_, d3_, SENT[n0_:]))
        ask9(); due('one_real'); E._gov_save = fail_once(GS9, 'governance.json'); n0_ = len(SENT)
        try: E.gov_tick()
        finally: E._gov_save = GS9
        d4_ = last('one_real'); u4_ = tgt9(1, fresh=True)
        check('RISK-1p. governance.json cannot be written once right after the approval: the approval is taken back (it is not recorded as applied), the request is recorded as failed, '
              '"not applied" (B9: the approval stayed on)', apv9() is None and u4_ is None and d4_.get('result') == 'נכשל' and not pend('one_real') and any('לא הופעל' in t_ for t_ in SENT[n0_:]),
              (apv9(), u4_, d4_))
        route9(mode='off'); f1_ = post('/api/one', dict(approve=True, confirm=CLICK)); route9(mode='paper'); f2_ = post('/api/one', dict(approve=True, confirm=CLICK)); fp_ = pend('one_real')
        check('RISK-1q. approve while the route is off or paper is refused (not_real: the approval covers steps above V7 only while the route is in real money; one click no longer '
              'also turns the real route on 24 hours later); nothing waits', f1_.get('ok') is False and f1_.get('code') == 'not_real' and f2_.get('code') == 'not_real' and not fp_, (f1_, f2_, fp_))
        route9(mode='off'); E.gov_request('one_real', 'ההחלטה האחת: צעד מעל V7 בכסף אמיתי', dict(max_stake=.4, cap_pts=3., t_f=time.time()), check=lambda: True); due('one_real'); E.gov_tick()
        rt5_ = dict(P9.st.get('route') or {}); d5_ = last('one_real')
        check('RISK-1r. a request that comes due while the route is off is not applied and does not turn the route on (B9: approve() set mode real: one click moved the route to '
              'real money above V7)', rt5_.get('mode') == 'off' and apv9() is None and d5_.get('code') == 'not_real' and not pend('one_real'), (rt5_, d5_))
        ask9(); E.ACCTS.clear(); E.MARG.clear()
        try: E.halt_all('בדיקה', wait_s=1.)
        finally: E.ACCTS.update(acc0_); E.MARG.update(mg0_)
        hp_ = pend('one_real'); hd_ = last('one_real'); fm_ = Main9(); E.ACCTS['main'] = fm_; ask9(); l1_ = post('/api/live/liquidate?acct=main', dict(acct='main', confirm='x'))
        lp_ = pend('one_real'); ld_ = last('one_real'); fm2_ = Main9([dict(kind='manual', reason='בדיקה')]); E.ACCTS['main'] = fm2_; ask9(); due('one_real'); E.gov_tick(); d6_ = last('one_real')
        E.ACCTS.clear(); E.ACCTS.update(acc0_)
        check('RISK-1s. "turn off all real money" and the emergency sale of the main account end a waiting request for steps above V7, and one that comes due while the main account\'s '
              'trading is stopped is not applied (engine_safety.gov_stop_ends, as a harvest request; B9: applied 24 hours later under the stop)',
              not hp_ and hd_.get('result') == 'בוטל' and fm_.sold and l1_.get('ok') and not lp_ and ld_.get('why') == 'מכירת חירום' and d6_.get('code') == 'halt' and apv9() is None,
              (hp_, hd_, l1_, lp_, ld_, d6_))
        sw('route_last_word', False)          # the later rule (S2C, "the owner's last word") ends the same request by itself: these two guards count alone with it off
        try:
            ask9(); w1_ = bool(pend('one_real')); E.ACCTS.clear(); E.MARG.clear()
            try: E.halt_all('בדיקה', wait_s=1.)
            finally: E.ACCTS.update(acc0_); E.MARG.update(mg0_)
            hp2_ = pend('one_real'); E.ACCTS['main'] = Main9(); ask9(); w2_ = bool(pend('one_real')); post('/api/live/liquidate?acct=main', dict(acct='main', confirm='x')); lp2_ = pend('one_real')
        finally: sw('route_last_word', None); E.ACCTS.clear(); E.ACCTS.update(acc0_)
        check('RISK-1s2. ...also with engine_safety.route_last_word off: the stop and the emergency sale each end the waiting request themselves', w1_ and w2_ and not hp2_ and not lp2_, (w1_, w2_, hp2_, lp2_))
        now9(); a7_ = apv9(); u7_ = tgt9(1, fresh=True); x7_ = post('/api/one', dict(approve=False)); u8_ = tgt9(1, fresh=True); a8_ = apv9()
        ask9(); m8_ = post('/api/one', dict(mode='off')); m8d_ = last('one_real')
        now9(); post('/api/one', dict(max_stake=.2)); u9_ = tgt9(1, fresh=True)
        check('RISK-1t. the de-risking paths, each at once: approve false with an approval on record ends it (55% back to V7\'s 50%); leaving real (off) with a request waiting cancels it; '
              'a lower stake set after the approval shrinks the step above V7 with it (20%: 52.5%, not the approved 40%: 55%)',
              a7_ and u7_ == .55 and x7_.get('ok') and x7_.get('revoked') is True and a8_ is None and u8_ is None and m8_.get('ok') and m8_.get('cancelled') is True
              and not pend('one_real') and m8d_.get('result') == 'בוטל' and u9_ == .525, (u7_, x7_.get('revoked'), u8_, m8_.get('ok'), m8_.get('cancelled'), m8d_.get('result'), u9_, a7_))
        sw('one_down_only', False); cv0_ = E.control_view(); sw('one_down_only', None); cv1_ = E.control_view(); route9(mode='paper'); cv2_ = (E.control_view().get('state') or {}).get('one_real') or {}
        check('RISK-1u. switch engine_safety.one_down_only off: the control page as V0.10 (no row for the approval, no such consent kind on it); on: the row, its consent kind, and '
              'whether the route is in real money (the page says to set real first)',
              'one_real' not in (cv0_.get('state') or {}) and 'one_real' not in ((cv0_.get('consent') or {}).get('kinds') or {}) and 'one_real' in (cv1_.get('state') or {})
              and 'one_real' in cv1_['consent']['kinds'] and cv2_.get('real') is False and 's.real===false' in open(os.path.join(APP, 'control.html'), encoding='utf-8').read(),
              (sorted((cv0_.get('state') or {}))[:5], cv2_))
    finally:
        P9.__dict__.pop('_save', None); E._gov_save = GS9; E.ACCTS.clear(); E.ACCTS.update(acc0_); E.MARG.clear(); E.MARG.update(mg0_)
        E.consensus_now = CN9; E.ONEX.clear(); E.ONEX.update(OX9); gone9(); sw('one_down_only', None); sw('delay_h', None, 'governance')
        P9.st = json.loads(json.dumps(ST9)); P9._save()
        if ONE9 is KeyError: E.conf.pop('one', None)
        else: E.conf['one'] = ONE9
sect('RISK-1 fix round', r1x)


# ---- B9 / RISK-2: the margin ladder moves a paper account to real money (and half size to full) by itself
MG9 = E.MGN; FZ9 = MG9.FROZEN_LIVE; CLK9 = [1_800_000_000.]
class Api9:
    def positions(self, pair=None): return []
def mb9(safety=None):
    """a margin account with every lock open (fake keys and API: nothing can be sent), a good paper record and the advance approval"""
    h_ = _tf9.mkdtemp(prefix='b9m_'); T9.append(h_); os.makedirs(h_ + '/state'); os.makedirs(h_ + '/secrets'); told_ = []
    m_ = MG9.MarginBot(h_, name='margin', cfg=dict(deposit_usd=100., safety=dict(safety or {})), notify=told_.append, log=lambda *a: None, clock=lambda: CLK9[0], api_factory=lambda k, s: Api9())
    m_.save_keys('k', 's'); m_.set_stage('paper'); m_.cfg['actions'] = dict(open='openPosition', close='closePosition', positions='getPositions'); m_.st['actions_verified'] = True
    m_.st['positions'] = dict(ok=True, detail='0'); m_.set_plan(dict(px=50000., window=False, lab_approved_short=True))
    m_.paper_record = lambda: dict(days=15., shorts=3, closed=3, pnl_pct=1.2, dd_pct=-.8, fees=.1, rollover=.1)
    m_.pre_approve(MG9.CONFIRM_MARGIN); return m_, told_
def r2():
    MG9.FROZEN_LIVE = False          # the user lifted freeze.margin_live: the freeze is no longer what stands in the way
    try:
        m1_, t1_ = mb9(); s1_ = m1_.auto_status(); a1_ = m1_.auto_live(); a1b_ = m1_.auto_live()
        check('RISK-2a. margin with the freeze lifted, every lock open, the advance approval given and a good paper record: the ladder (an automatic path) does not move it to real money; '
              'it says once that it is ready and that the move is your click (V0.10: live by itself, at half size)',
              s1_['ready'] and a1_.get('action') == 'ready' and a1b_.get('action') == 'ready' and m1_.st['stage'] == 'paper' and sum('לא עובר לבד' in t_ for t_ in t1_) == 1 and s1_.get('down_only') is True,
              (a1_, a1b_, m1_.st['stage'], t1_))
        r2n_ = m1_.set_stage('live', True); r2p_ = m1_.set_stage('live', 'tk_forged'); tk_ = E.CNSN.ticket('margin_live')['ticket']; time.sleep(2.1); r2y_ = m1_.set_stage('live', tk_)
        check('RISK-2b. the move is yours: confirm true or a forged ticket in the body is refused (real margin is a critical approval: a one-time ticket from the approval window); the ticket moves it '
              '(B9 fix round: with the ladder\'s advance approval on record, at the ladder\'s half size: RISK-2g)', r2n_.get('ok') is False and r2p_.get('ok') is False and r2y_.get('ok') and m1_.st['stage'] == 'live'
              and (m1_.st.get('auto') or {}).get('scale') == .5, (r2n_, r2p_, r2y_))
        m3_, t3_ = mb9(); m3_.st['stage'] = 'live'; m3_.st['auto'].update(scale=.5, since=CLK9[0] - 15 * 86400); m3_.live_equity = lambda px: 101.
        m3_.set_plan(dict(px=50000., window=True, core_target=0., lab_approved_short=True)); a3_ = m3_.auto_live(); a3b_ = m3_.auto_live(); w3_ = m3_.wanted()[0]
        check('RISK-2c. a short the V0.10 ladder opened at half size, 14 days in real money without a loss: the ladder does not raise it to full size by itself (it stays at 25% of the account) '
              'and says so once (V0.10: full size by itself)',
              a3_.get('action') == 'hold' and a3b_.get('action') == 'hold' and m3_.st['auto'].get('scale') == .5 and abs(w3_ - .25) < 1e-9 and sum('חצי הגודל נשאר' in t_ for t_ in t3_) == 1, (a3_, w3_, t3_))
        m4_, t4_ = mb9(safety=dict(auto_down_only=False)); a4_ = m4_.auto_live()
        m5_, t5_ = mb9(safety=dict(auto_down_only=False)); m5_.st['stage'] = 'live'; m5_.st['auto'].update(scale=.5, since=CLK9[0] - 15 * 86400); m5_.live_equity = lambda px: 101.; a5_ = m5_.auto_live()
        check('RISK-2d. switch margin_safety.auto_down_only off: V0.10 (live by itself at half size; full size after 14 days)', a4_ == dict(action='live', scale=.5) and m4_.st['stage'] == 'live' and a5_ == dict(action='full'), (a4_, a5_))
        MG9.FROZEN_LIVE = True; m6_, _ = mb9(safety=dict(auto_down_only=False)); a6_ = m6_.auto_live()
        cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}; lv_ = open(os.path.join(APP, 'live.html'), encoding='utf-8').read()
        check('RISK-2e. (guard) with the freeze in place nothing goes live either way; the switch is in margin.DEF and config.example.json (margin_safety, on), explained there and in _doc_V0.11; the margin page says the ladder does not move by itself',
              a6_.get('action') == 'failed' and m6_.st['stage'] == 'paper' and MG9.DEF['safety'].get('auto_down_only') is True and cx_['margin_safety'].get('auto_down_only') is True
              and 'margin_safety.auto_down_only' in dv_ and 'RISK-2' in (cx_['margin_safety'].get('_doc_auto_down_only') or '') and 'AU.down_only' in lv_, (a6_, m6_.st['stage']))
    finally:
        MG9.FROZEN_LIVE = FZ9
sect('RISK-2', r2)


# ---- B9 fix round / RISK-2: "says once" across restarts; the click the ladder asks for opens at the ladder's half size and full size is a click
# too (only when V0.10's ladder would have raised it); the margin page's V0.11 sentence follows the switch; pre_approve with a confirm that is not text
def r2x():
    MG9.FROZEN_LIVE = False
    try:
        m1_, t1_ = mb9(); m1_.auto_live(); a0_ = a1_ = None
        for i_ in range(3):          # three restarts: a new MarginBot on the same folder (state and keys from disk), no plan yet, then the plan
            mr_ = MG9.MarginBot(m1_.home, name='margin', cfg=dict(deposit_usd=100.), notify=t1_.append, log=lambda *a: None, clock=lambda: CLK9[0], api_factory=lambda k, s: Api9())
            mr_.cfg['actions'] = dict(open='openPosition', close='closePosition', positions='getPositions'); mr_.paper_record = m1_.paper_record
            a0_ = mr_.auto_live(); mr_.set_plan(dict(px=50000., window=False, lab_approved_short=True)); a1_ = mr_.auto_live()
        check('RISK-2f. the "ready" message is said once per step, also across restarts: after each restart the plan is not there yet (not ready), then it comes (ready): '
              'still one message (B9: one more after each restart, 1 -> 4)',
              a0_.get('action') == 'none' and a1_.get('action') == 'ready' and sum('לא עובר לבד' in t_ for t_ in t1_) == 1, (a0_, a1_, [t_[:60] for t_ in t1_]))
        TK = [E.CNSN.ticket('margin_live')['ticket'] for _ in range(6)]; time.sleep(2.1)
        PW = dict(px=50000., window=True, core_target=0., lab_approved_short=True)
        m2_, t2_ = mb9(); m2_.auto_live(); r2_ = m2_.set_stage('live', TK[0]); m2_.set_plan(PW); w2_ = m2_.wanted()[0]
        m3_, _ = mb9(); m3_.pre_approve(''); r3_ = m3_.set_stage('live', TK[1]); m3_.set_plan(PW); w3_ = m3_.wanted()[0]
        check('RISK-2g. the click the ladder asks for, with its advance approval on record, opens at half size as the ladder did (first_scale: 25% of the account, not 50%); '
              'without the advance approval the click is V0.10\'s own (full size) (B9: the click after "ready" opened at full size, twice what the ladder took)',
              r2_.get('ok') and r2_.get('scale') == .5 and m2_.st['auto'].get('scale') == .5 and abs(w2_ - .25) < 1e-9 and r3_.get('ok') and not m3_.st['auto'].get('scale')
              and abs(w3_ - .5) < 1e-9, (r2_, w2_, r3_, w3_))
        m2_.st['auto']['since'] = CLK9[0] - 10 * 86400; m2_.live_equity = lambda px: 101.; r4_ = m2_.set_stage('live', TK[2]); s4_ = m2_.st['auto'].get('scale')
        m2_.st['auto']['since'] = CLK9[0] - 15 * 86400; m2_.live_equity = lambda px: 99.; n2_ = len(t2_); a5_ = m2_.auto_live(); r5_ = m2_.set_stage('live', TK[3]); s5_ = m2_.st['auto'].get('scale'); t5_ = t2_[n2_:]
        m2_.live_equity = lambda px: 101.; n2_ = len(t2_); a6_ = m2_.auto_live(); a6b_ = m2_.auto_live(); t6_ = t2_[n2_:]; r6_ = m2_.set_stage('live', TK[4]); w6_ = m2_.wanted()[0]
        check('RISK-2h. full size is your click too, only when V0.10\'s ladder would have raised it: after 10 days at half size, or 15 days with the account under what was put in, the '
              'click keeps half size and nothing says full size is ready; after 15 days without a loss the ladder says once that full size is your click, and the click raises it '
              '(50% of the account) (B9: no way to full size: the click kept half size)',
              r4_.get('ok') and s4_ == .5 and a5_.get('action') == 'hold' and r5_.get('ok') and s5_ == .5 and not any('לגודל המלא' in t_ for t_ in t5_) and a6_.get('action') == 'hold'
              and a6b_.get('action') == 'hold' and sum('לגודל המלא' in t_ for t_ in t6_) == 1 and r6_.get('ok') and r6_.get('scale') == 1. and m2_.st['auto'].get('scale') == 1. and abs(w6_ - .5) < 1e-9,
              (r4_, s4_, a5_, s5_, t5_, a6_, t6_, r6_, w6_))
        m7_, _ = mb9(safety=dict(auto_down_only=False)); m7_.st['auto'].pop('scale', None); r7_ = m7_.set_stage('live', TK[5])
        lv_ = open(os.path.join(APP, 'live.html'), encoding='utf-8').read()
        check('RISK-2i. switch margin_safety.auto_down_only off: the click is V0.10\'s (no size of its own); the margin page shows the V0.11 sentence only while the switch is on '
              '(B9: it always said "on")', r7_.get('ok') and not m7_.st['auto'].get('scale') and 'id="mg_auto_v011" style="display:none"' in lv_
              and "$('mg_auto_v011').style.display=AU.down_only?'':'none'" in lv_ and '<span id="mg_auto_v011" style="display:none"> V0.11 (margin_safety.auto_down_only' in lv_, r7_)
        m8_, _ = mb9()
        try: p8_ = m8_.pre_approve(True); x8_ = None
        except Exception as e_: p8_ = {}; x8_ = type(e_).__name__
        p8b_ = m8_.pre_approve(1); ap8_ = (m8_.st.get('auto') or {}).get('approved'); m8_.cfg['safety']['confirm_text'] = False
        try: m8_.pre_approve(True); x9_ = None
        except Exception as e_: x9_ = type(e_).__name__
        cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
        check('RISK-2j. pre_approve with true or a number in confirm is refused with the consent\'s sentence and leaves the advance approval as it was; switch margin_safety.confirm_text off: '
              'V0.10 (AttributeError); the switch is in margin.DEF and config.example.json, explained there and in _doc_V0.11',
              x8_ is None and p8_.get('ok') is False and 'אישור' in str(p8_.get('error')) and p8b_.get('ok') is False and ap8_ and x9_ == 'AttributeError'
              and MG9.DEF['safety'].get('confirm_text') is True and cx_['margin_safety'].get('confirm_text') is True and 'margin_safety.confirm_text' in (cx_.get('_doc_V0.11') or {})
              and cx_['margin_safety'].get('_doc_confirm_text'), (p8_, x8_, p8b_, x9_))
    finally:
        MG9.FROZEN_LIVE = FZ9
sect('RISK-2 fix round', r2x)


# ---- B9 / RISK-3: every route and code path that can raise real-money exposure, and what each needs
# The POST routes of the engine and their actions, each classified: raise = what it needs (a consent kind; +gov: the 24-hour governance;
# phrase: a typed phrase); manual = the user's own setting or order on the page (no rule: recorded in its own journal); lower = it only
# lowers, stops or cancels; none = no effect on real money (paper, research, data, reading, reports, keys, the books). A new route fails here.
RT9 = {
    '/api/live/mode': 'raise:live_on', '/api/live/harvest': 'raise:harvest_real+gov:harvest_real', '/api/live/swing': 'raise:swing', '/api/live/risk': 'raise:lab_rule|manual',
    '/api/live/experiment': 'raise:experiment', '/api/live/core_mode': 'raise:experiment|lower', '/api/live/resume': 'raise:resume', '/api/one': 'raise:one_real+gov:one_real',
    '/api/aibrain/authority': 'raise:ai_authority+gov:ai_authority', '/api/loop/envelope': 'raise:envelope', '/api/loop/autonomy': 'raise:autonomy', '/api/loop/accept': 'raise:route_accept',
    '/api/loop/authority': 'raise:route_accept+gov:authority', '/api/margin/stage': 'raise:margin_live', '/api/margin/pre_approve': 'raise:margin_pre', '/api/margin/test_position': 'raise:margin_test',
    '/api/margin/config': 'raise:phrase', '/api/safety/risk_reset': 'raise:risk_reset', '/api/margin/discover': 'none:margin_discover',
    # B9 fix round: two deliberate real orders at the exchange minimum (a critical approval); a restore turns every account's real money off (before the
    # restart and in the restored files: tools.apply); the backup with the keys (in "in (...)" form, missed before) moves no money (its phrase)
    '/api/live/verify_execution': 'raise:verify_exec', '/api/tools/restore': 'lower', '/api/tools/backup': 'none:backup_keys',
    '/api/live/order': 'manual', '/api/live/override': 'manual', '/api/live/dismiss_warning': 'manual', '/api/live/halt_mode': 'manual', '/api/switch_set': 'manual', '/api/lessons/promote': 'manual',
    '/api/lessons/on': 'manual', '/api/lessons/mode': 'manual', '/api/lab/approve': 'manual', '/api/live/limit_only': 'manual', '/api/margin/resume': 'manual',
    '/api/live/halt': 'lower', '/api/live/halt_all': 'lower', '/api/live/liquidate': 'lower', '/api/live/harvest_sell_all': 'lower', '/api/live/experiment_stop': 'lower', '/api/live/cancel': 'lower',
    '/api/live/cancel_foreign': 'lower', '/api/governance/cancel': 'lower', '/api/loop/reject': 'lower', '/api/lessons/off': 'lower', '/api/aibrain/drop_rule': 'lower',
}
for k_ in ('/api/lineage/import', '/api/safety/risk_run', '/api/lessons/', '/api/lessons/seen', '/api/hist28/run', '/api/tools/shutdown', '/api/tools/backupfile', '/api/aisuper/',
           '/api/aisuper/ask', '/api/aisuper/review', '/api/aisuper/promote', '/api/aisuper/cfg', '/api/aisuper/prereg', '/api/consent/ticket', '/api/installs/quarantine', '/api/installs/stop',
           '/api/tools/continue', '/api/tools/move_back', '/api/tools/import_keys', '/api/tools/migrate', '/api/missed/run', '/api/report/', '/api/report/test', '/api/report/settings', '/api/verify',
           '/api/accounts/', '/api/accounts/add', '/api/accounts/remove', '/api/replay', 'action:open_vault', 'action:restart_arena', '/api/exec_auto', '/api/loop/run', '/api/events/', '/api/events/add',
           '/api/events/drop', '/api/audit/obmodel', '/api/engine9/train', '/api/aibrain/', '/api/aibrain/cfg', '/api/aibrain/tool', '/api/aibrain/decide', '/api/aibrain/relay', '/api/aibrain/note',
           '/api/aibrain/adopt', '/api/aibrain/rule', '/api/analyst/', '/api/analyst/key', '/api/analyst/cfg', '/api/analyst/ask', '/api/analyst/hypothesis', '/api/factory/', '/api/factory/idea',
           '/api/factory/test', '/api/margin/', '/api/margin/keys', '/api/margin/read', '/api/live/keys', '/api/live/test', '/api/live/test_margin', '/api/live/test_margin_api', '/api/live/test_order_types',
           '/api/live/perf_restart', '/api/live/rebase', '/api/live/add_flow', '/api/live/remove_flow', '/api/live/holds'):
    RT9.setdefault(k_, 'none')
# The code paths that call a setter able to raise real-money exposure, each with what stands in its way (file, function, setter).
CP9 = {
    ('authority.py', 'set', 'set_envelope'): 'the authority on/off (the user\'s click): the envelope at level 1 only lowers; level 2 only with authority.expand_auto (off: S0-21)',
    ('authority.py', 'set', 'set_autonomy'): 'level 2 only with authority.expand_auto (off by default, S0-21); off sets 0',
    ('authority.py', 'set', 'set_mode'): 'lessons mode a/c: a tightening lesson in force, an expanding one in shadow',
    ('authority.py', 'set', 'set_authority'): 'off only (the AI authority the authority itself turned on, when turned off)',
    ('authority.py', 'release', 'set_autonomy'): 'level 2 only with authority.expand_auto (S0-21)',
    ('authority.py', '_ladder_own', 'set_autonomy'): 'level 1 only (lower): the ladder at level 2 the authority itself set (S0-21, B6 fix round)',
    ('authority.py', 'daily', 'set_harvest'): 'pause and budget cut only (lower)',
    ('authority.py', 'daily', 'promote'): 'tightening lessons only; an expanding one is a proposal (engine_safety.authority_reduce_only, S0-21)',
    ('authority.py', 'daily', 'set_authority'): 'only with authority.expand_auto (off: a proposal, S0-21)',
    ('authority.py', 'apply', 'promote'): 'an approved proposal: route_accept click + governance authority:<kind> (S0-21)',
    ('engine.py', 'one_set', 'set_route'): 'mode/stake/limit: never above V7 without the approval (engine_safety.one_down_only, RISK-1)',
    ('engine.py', 'one_apply', 'approve'): 'one_real click + governance one_real (RISK-1)',
    ('engine.py', 'margin_auto', 'set_stage'): "'paper' only (engine_safety.margin_paper_auto)",
    ('engine.py', 'margin_prepare', 'set_stage'): "'paper' only",
    ('engine.py', '_gov_harvest_apply', 'set_harvest'): 'harvest_real click + governance harvest_real:<acct>',
    ('engine.py', '_gov_ai_apply', 'set_authority'): 'ai_authority click + governance ai_authority',
    ('engine.py', 'gov_tick', 'set_authority'): 'ai_authority click + governance (engine_safety.gov_ai_atomic off)',
    ('engine.py', 'exp_', 'set_experiment'): 'auth_routes, the authority\'s experiment route: only an approved proposal (S0-21)',
    ('engine.py', 'mode_', 'set_core_mode'): "auth_routes, the authority's core-mode route: 'conservative' lowers; 'experiment' needs an experiment on; a request that he ended meanwhile sets nothing (gov_still, S2E-E1)",
    ('engine.py', 'authority_approve', 'set_authority'): 'ai_authority click (governance off)',
    ('engine.py', 'do_POST', 'set_mode'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_stage'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'promote'): 'the HTTP routes (RT9)',
    ('engine.py', 'do_POST', 'approve'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_envelope'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_autonomy'): 'the HTTP routes (RT9)',
    ('engine.py', 'do_POST', 'accept'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_authority'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_core_mode'): 'the HTTP routes (RT9)',
    ('engine.py', 'do_POST', 'set_experiment'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_risk'): 'the HTTP routes (RT9)', ('engine.py', 'do_POST', 'set_swing'): 'the HTTP routes (RT9)',
    ('engine.py', 'do_POST', 'set_harvest'): 'the HTTP routes (RT9)',
    ('engine.py', 'do_POST', 'resume'): 'the HTTP routes (RT9): resume and twin are critical approvals (a ticket); the margin loss caps (manual)',
    ('engine.py', 'do_POST', 'test_position'): 'the HTTP routes (RT9): margin_test, a critical approval', ('engine.py', 'do_POST', 'set_actions'): 'the HTTP routes (RT9): 2x leverage needs its phrase',
    ('engine.py', 'do_POST', 'pre_approve'): 'the HTTP routes (RT9): margin_pre, a critical approval; with margin_safety.auto_down_only it moves nothing by itself (RISK-2)',
    ('factory.py', 'step', 'promote'): 'the factory\'s own pipeline (paper): no real money',
    ('livebot.py', '_hv_release', 'set_harvest'): 'release of the harvest\'s cash to the core (lower)',
    ('loop.py', '_raise', 'set_harvest'): 'level 2 only: the envelope (envelope click) + autonomy level 2 (autonomy click) + a harvest confirmed once (harvest_real click); a standing approval',
    ('loop.py', 'decide', 'set_harvest'): "pause (lower); 'real' only with research_safety.loop.promote_phrase off (on: a proposal accepted with route_accept)",
    ('loop.py', 'accept', 'set_harvest'): 'route_accept click',
    ('margin.py', 'auto_live', 'set_stage'): 'never with margin_safety.auto_down_only (RISK-2); V0.10: margin_pre ticket + every lock + FROZEN_LIVE',
}
# V0.11 stage 1, batch F4: the phone channel's setup (the owner's own channel in config.json; no money) and its test message; the account loss stop
# ('on' lowers risk and needs the loss_stop click; leaving 'on' gives the sleeves back, so it needs the click too) and its reset (the click when on and breached)
RT9.update({'/api/alerts/setup': 'manual', '/api/alerts/test': 'none', '/api/live/loss_stop': 'raise:loss_stop|lower', '/api/live/loss_stop_reset': 'raise:loss_stop'})
# V0.11 stage 1, batch MB1A (T4): the owner approves the running code and settings (the manifest; with enforce.manifest_guard 'on', a later batch,
# the approval ends the wait after an upgrade): its consent kind 'manifest'
RT9.update({'/api/trail/approve': 'raise:manifest'})
# V0.11 stage 1, batch P58: the rules page sets one rule, percentage or the tax profile: its click (rules_edit), and a change that makes trading more
# aggressive (a lower minimum move, a safety switch off, a limit raised, a sleeve on) waits the 24-hour governance rules:<acct>:<key>; a tighter one at once
RT9.update({'/api/rules/set': 'raise:rules_edit+gov:rules'})
# V0.11 stage 2, batch S2C (M9, T1, T5): a real-money route approved or renewed (its click; a new one waits the governance route:<route>:<acct>; ending one: at
# once), and /api/sleeve/<op>: stop a sleeve (lowers risk, its click), start a stopped one again (a ticket and the governance sleeve:<sleeve>:<acct>),
# answer a harm proposal (its click; accepting demotes)
RT9.update({'/api/envelope/route': 'raise:route_approve+gov:route', '/api/sleeve/': 'raise:sleeve_restart+gov:sleeve'})
# V0.11 stage 2, batch S2A's second fix round (M3): the owner releases the trading states' record (its click); a record only, no halt, block or order changes
RT9.update({'/api/live/states_ticket': 'none:states_ticket'})
# V0.11 stage 2, batch S2D: an answer to an alarm or "the data is right" may lift a hold (new buys, or requests that raise risk): it needs the click
# 'hold_release' whenever that hold is really on (test_v011_s2d I8). The security answers are the owner's own statements and the move of his own
# credentials to secrets/: records today (enforce.security_act has no 'on' yet; the batch that enforces it must ask its own approval)
RT9.update({'/api/slo/act': 'raise:hold_release', '/api/security/act': 'manual'})
CP9[('engine.py', 'rules_apply', 'set_risk')] = 'rules_edit click; a raise (a cap up, the dial up) waits the governance rules:<acct>:<key> (engine_safety.rules_gov); a tighter limit at once'
# V0.11 stage 2, batch S2E (the owner's request, task 60): /api/module/<op>: a module to shadow lowers risk (its click, at once); back to real money, and the harvest's money
# to the core, raise it (their click and the governance module:<module>:<acct>, harvest_real:<acct>, hv_release:<acct>); the answer to a proposal goes the same two ways
RT9.update({'/api/module/': 'raise:module_real+gov:module'})
# V0.11 stage 2, batch S2F: the monthly deposit plan of the glide dial (its click): a higher plan while the glide is on lets the exposure rise (never above the owner's own dial), so it
# waits the governance glide:plan; a lower one lowers the exposure at once. The glide itself is a rule of the rules page (/api/rules/set above; leaving 'on' always waits)
RT9.update({'/api/glide/plan': 'raise:rules_edit+gov:glide'})
CP9.update({
    ('engine.py', '_gov_harvest_apply', 'hv_owner_real'): 'harvest_real click + governance harvest_real:<acct>', ('engine.py', 'do_POST', 'hv_owner_real'): 'the HTTP routes (RT9): harvest_real',
    ('engine.py', 'module_set', 'hv_owner_real'): 'module_real click (governance off)', ('engine.py', 'module_set', 'module_real'): 'module_real click (governance off)',
    ('engine.py', 'module_set', 'hv_move_release'): 'hv_release click (governance off)',
    ('engine.py', '_gov_module_apply', 'module_real'): 'module_real click + governance module:<module>:<acct>', ('engine.py', '_gov_module_apply', 'hv_move_release'): 'hv_release click + governance hv_release:<acct>',
    ('engine.py', '_gov_module_apply', 'accept'): 'proposal_answer click + governance loop:<id>', ('engine.py', '_gov_module_apply', 'raise_answer'): 'proposal_answer click + governance raise:<acct>',
    ('engine.py', 'proposal_answer', 'raise_answer'): 'a refusal only (accept=False)',
    ('livebot.py', 'hv_owner_real', 'set_harvest'): 'its callers above: the owner\'s own approved request', ('livebot.py', 'raise_answer', 'set_harvest'): 'its caller above (engine._gov_module_apply)',
    ('loop.py', '_ladder', 'set_harvest'): "pause only (lower; its raises go through loop._raise)",
    ('livebot.py', 'raise_answer', 'hv_owner_real'): 'its caller above (engine._gov_module_apply)', ('livebot.py', 'auto_pause', 'set_harvest'): "'paused' only (lower)",
    ('livebot.py', 'auto_raise', 'set_harvest'): 'its caller loop._raise; with enforce.raise_by_owner on: a proposal instead',
    ('loop.py', '_raise', 'auto_raise'): 'level 2 only, or research_safety.loop.promote_phrase off: the standing approvals of loop._raise\'s line above; with enforce.raise_by_owner on: a proposal',
    ('loop.py', 'accept', 'hv_owner_real'): 'proposal_answer click + governance loop:<id>',
    # S2E fix round: the authority's own proposal to move a paused harvest's cash (enforce.raise_by_owner on)
    ('engine.py', 'release_', 'hv_move_release'): "auth_routes, the authority's release of a paused harvest's cash to the core: only an approved proposal (click + governance authority:release_cash:<acct>)"})
SET9 = ('hv_owner_real', 'module_real', 'hv_move_release', 'raise_answer', 'auto_raise',        # V0.11 stage 2 (S2E): the new setters able to raise
        'set_harvest', 'set_stage', 'set_authority', 'set_route', 'approve', 'set_mode', 'set_swing', 'set_experiment', 'set_core_mode', 'promote', 'set_envelope', 'set_autonomy', 'accept', 'set_risk',
        'resume', 'test_position', 'set_actions', 'pre_approve')        # B9 fix round: going on after a halt, the margin test position, its leverage, the ladder's advance approval
def routes9():
    s_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(); i_ = s_.index('    def do_POST(self):'); j_ = s_.index('\nKA=[None]', i_); out_ = []; cur_ = None
    for ln_ in s_[i_:j_].split('\n'):
        for m_ in _re9.finditer(r"self\.path(?:\.split\('\?'\)\[0\])?(?:\.startswith\(|==)'(/api/[^']*)'", ln_):
            out_.append(m_.group(1))
            if m_.group(1).endswith('/'): cur_ = m_.group(1)
        for m_ in _re9.finditer(r"self\.path(?:\.split\('\?'\)\[0\])?\s+in\s+\(([^)]*)\)", ln_): out_.extend(_re9.findall(r"'(/api/[^']*)'", m_.group(1)))      # B9 fix round
        m_ = _re9.search(r"split\('(/api/[a-z0-9_]+/)'\)", ln_)
        if m_: cur_ = m_.group(1)
        for m_ in _re9.finditer(r"\b(?:a|a_)==\s*'([a-z0-9_]+)'", ln_): out_.append((cur_ or '?') + m_.group(1))
        for m_ in _re9.finditer(r"b\.get\('action'\)==\s*'([a-z0-9_]+)'", ln_): out_.append('action:' + m_.group(1))
    return set(out_)
def paths9():
    out_ = set(); pat_ = _re9.compile(r"\.(" + '|'.join(SET9) + r")\(")
    for f_ in sorted(os.listdir(APP)):
        if not f_.endswith('.py'): continue
        fn_ = '<module>'
        for ln_ in open(os.path.join(APP, f_), encoding='utf-8').read().split('\n'):
            m_ = _re9.match(r"( {0,4})def (\w+)\(", ln_)
            if m_: fn_ = m_.group(2)
            for m_ in pat_.finditer(ln_): out_.add((f_, fn_, m_.group(1)))
    return out_
def r3():
    rs_ = routes9(); ps_ = paths9()
    check('RISK-3a. every POST route of the engine and each of its actions is classified (raise: the approval it needs; manual: the user\'s own setting or order; lower; none): none is missing, none is stale',
          rs_ == set(RT9), dict(new=sorted(rs_ - set(RT9)), stale=sorted(set(RT9) - rs_)))
    rk_ = {k_: v_ for k_, v_ in RT9.items() if v_.startswith('raise:')}; kinds_ = {v_.split(':', 1)[1].split('+')[0].split('|')[0] for v_ in rk_.values()} - {'phrase'}
    gov_ = {v_.split('+gov:')[1] for v_ in rk_.values() if '+gov:' in v_}
    check('RISK-3b. each route that can raise real money needs an approval kind of the consent registry (the margin 2x leverage: its typed phrase), and the 24-hour governance where it is configured '
          '(the harvest in real money, the AI\'s authority, the authority\'s proposals, the one decision above V7)',
          kinds_ <= set(E.CNSN.KINDS) and gov_ in ({'harvest_real', 'ai_authority', 'authority', 'one_real'}, {'harvest_real', 'ai_authority', 'authority', 'one_real', 'rules'}, {'harvest_real', 'ai_authority', 'authority', 'one_real', 'rules', 'route', 'sleeve'}, {'harvest_real', 'ai_authority', 'authority', 'one_real', 'rules', 'route', 'sleeve', 'module'}, {'harvest_real', 'ai_authority', 'authority', 'one_real', 'rules', 'route', 'sleeve', 'module', 'glide'}) and all(('gov_request(\'' + g_) in open(os.path.join(APP, 'engine.py'), encoding='utf-8').read() for g_ in gov_),
          dict(kinds=sorted(kinds_ - set(E.CNSN.KINDS)), gov=gov_))
    check('RISK-3c. every code path that calls a setter able to raise real-money exposure is listed with what stands in its way: none is missing, none is stale (the one route\'s set_route and approve, the margin ladder)',
          ps_ == set(CP9), dict(new=sorted(ps_ - set(CP9)), stale=sorted(set(CP9) - ps_)))
    # driven: no approval, or a forged body flag, changes nothing; the approval does (and waits the 24 hours where configured)
    FX = dict(_gov=True, force=True, by='authority', approved=True, skip_gov=True)
    acc0_ = dict(E.ACCTS); b_ = mk_bot('rk'); b_.st['harvest']['confirmed'] = False; E.ACCTS['main'] = b_; lp_ = E.x28_loop(); vs0_ = E.LOOP.st.get('verdicts'); au0_ = dict(E.AIB.st.get('authority') or {})
    env0_ = json.loads(json.dumps(E.LOOP.st.get('envelope'), default=str)); aut0_ = json.loads(json.dumps(E.LOOP.st.get('autonomy'), default=str))
    try:
        for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_ in ('harvest_real:rk', 'ai_authority', 'one_real') or k_.startswith('authority:')]: E.gov_cancel(k_, 'בדיקה')
        h1_ = post('/api/live/harvest?acct=rk', dict(acct='rk', mode='real', budget=20)); h2_ = post('/api/live/harvest?acct=rk', dict(acct='rk', mode='real', budget=20, **FX))
        hm_ = b_.st['harvest'].get('mode'); hp_ = pend('harvest_real:rk')
        h3_ = post('/api/live/harvest?acct=rk', dict(acct='rk', mode='real', budget=20, confirm=CLICK, **FX)); hm3_ = b_.st['harvest'].get('mode'); E.gov_cancel('harvest_real:rk', 'בדיקה')
        check('RISK-3d. the harvest in real money: no approval, or a body with "_gov", "force", "by", "approved", changes nothing and nothing waits; with the click it waits the 24 hours (the forged flags skip nothing)',
              h1_.get('ok') is False and h2_.get('ok') is False and hm_ != 'real' and not hp_ and h3_.get('pending') and hm3_ != 'real', (h1_, h2_, h3_))
        E.LOOP.st['verdicts'] = dict(vs0_ or {}, ai=dict(verdict='מועמד לקידום')); E.AIB.set_authority(False)
        i1_ = post('/api/aibrain/authority', dict(on=True, **FX)); ia_ = bool((E.AIB.st.get('authority') or {}).get('on')); i2_ = post('/api/aibrain/authority', dict(on=True, confirm=CLICK, **FX))
        ib_ = bool((E.AIB.st.get('authority') or {}).get('on')); ip_ = pend('ai_authority'); E.gov_cancel('ai_authority', 'בדיקה')
        check('RISK-3e. the AI\'s authority over the real core: no approval (forged flags too) is refused; with the click it waits the 24 hours, nothing on now',
              i1_.get('ok') is False and not ia_ and i2_.get('pending') and ip_ and not ib_, (i1_, i2_))
        s1_ = post('/api/live/swing?acct=rk', dict(acct='rk', on=True, **FX)); s2_ = post('/api/live/risk?acct=rk', dict(acct='rk', lab_rules=['mock_rule'], **FX))
        x1_ = post('/api/live/experiment?acct=rk', dict(acct='rk', id='mock_idea', budget_usd=20, loss_cap_pct=20, **FX)); c1_ = post('/api/live/core_mode?acct=rk', dict(acct='rk', mode='experiment', **FX))
        check('RISK-3f. the swing, a lab rule and an experiment with real money, and the core in experiment mode: no approval (forged flags too) is refused and nothing changes',
              s1_.get('ok') is False and s2_.get('ok') is False and x1_.get('ok') is False and c1_.get('ok') is False and not (b_.st.get('swing_ok') or {}).get('on') and 'mock_rule' not in (b_.cfg.get('lab_rules') or [])
              and not b_.st.get('experiment') and b_.st.get('core_mode', 'v7') != 'experiment', (s1_, s2_, x1_, c1_))
        E.LOOP.st['envelope'] = dict(env0_ or {}, on=False); l1_ = post('/api/loop/envelope', dict(on=True, total_usd=50, per_family_usd=50, max_day_loss_usd=5, max_dd_pct=20, allowed=['harvest'], **FX))
        le_ = bool((E.LOOP.st.get('envelope') or {}).get('on')); E.LOOP.st['envelope'] = dict(env0_ or {}, on=True); l2_ = post('/api/loop/autonomy', dict(level=2, **FX)); la_ = E.LOOP.level()
        l3_ = post('/api/loop/accept', dict(id='nope', **FX)); l4_ = post('/api/loop/authority', dict(action='approve', kind='ai', **FX))
        check('RISK-3g. the loop\'s envelope, autonomy level 2, a route\'s acceptance and the authority\'s proposals: no approval (forged flags too) changes nothing',
              l1_.get('ok') is False and not le_ and l2_.get('ok') is False and la_ < 2 and l3_.get('ok') is False and l4_.get('ok') is False and not pend('ai_authority'), (l1_, l2_, l3_, l4_))
        mh_ = _tf9.mkdtemp(prefix='b9m_'); T9.append(mh_); os.makedirs(mh_ + '/state'); os.makedirs(mh_ + '/secrets'); E.MARG['b9'] = mb_ = MG9.MarginBot(mh_, name='b9', cfg=dict(deposit_usd=100.), notify=lambda t: None, log=lambda *a: None, api_factory=lambda k, s: Api9())
        mb_.set_stage('paper'); m1_ = post('/api/margin/stage?acct=b9', dict(acct='b9', stage='live', confirm=True, **FX)); fz_ = MG9.FROZEN_LIVE; MG9.FROZEN_LIVE = False; sw('margin_live', False, 'freeze')
        m2_ = post('/api/margin/stage?acct=b9', dict(acct='b9', stage='live', confirm=True, **FX)); m3_ = post('/api/margin/pre_approve?acct=b9', dict(acct='b9', confirm=True, **FX))
        m4_ = post('/api/margin/config?acct=b9', dict(acct='b9', leverage=2, allow_2x=True, **FX)); m5_ = post('/api/margin/test_position?acct=b9', dict(acct='b9', confirm=True, **FX))
        sw('margin_live', None, 'freeze'); MG9.FROZEN_LIVE = fz_
        check('RISK-3h. margin with real money: frozen by default; with the freeze lifted, a body with confirm true (forged flags too) does not go live, pre-approve or open a test position '
              '(critical approvals: a one-time ticket), and 2x leverage needs its own phrase', m1_.get('ok') is False and m2_.get('ok') is False and m3_.get('ok') is False and m4_.get('ok') is False
              and m5_.get('ok') is False and mb_.st['stage'] == 'paper' and not (mb_.st.get('auto') or {}).get('approved') and int(mb_.cfg.get('leverage') or 1) == 1, (m1_, m2_, m3_, m4_, m5_))
        E.MARG.pop('b9', None)
        src_ = open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read(); sm_ = src_.split('    def set_mode(self, mode')[1].split('\n    def ')[0]
        check('RISK-3i. real money on (live_on) and going on after a stop (resume, twin) are critical approvals (a one-time ticket; confirm true is not one); set_mode asks before it changes the mode',
              E.CNSN.critical('live_on') and E.CNSN.critical('resume') and E.CNSN.critical('twin') and E.CNSN.ok('live_on', True) is False and E.CNSN.ok('resume', True) is False
              and "_consent('live_on', confirm)" in sm_ and sm_.index("_consent('live_on', confirm)") < sm_.index("self._cancel_all_bot("), sm_[:200])
        vx_ = post('/api/live/verify_execution?acct=rk', dict(acct='rk', **FX)); vy_ = post('/api/live/verify_execution?acct=rk', dict(acct='rk', confirm=True, **FX))
        check('RISK-3k. the execution check (two real orders at the exchange minimum): no approval, confirm true or forged flags are refused with the approval\'s own sentence (a critical '
              'approval: a one-time ticket), nothing is sent (B9 fix round: it was listed as "none")',
              vx_.get('ok') is False and vy_.get('ok') is False and vx_.get('error') == E.consent_err('verify_exec') and vy_.get('error') == E.consent_err('verify_exec') and E.CNSN.critical('verify_exec')
              and not (b_.st.get('exec_verify') or {}).get('t'), (vx_, vy_))
        # the automatic paths: none raises by itself
        lz_ = lp_.promote('L_none', by='authority') if not getattr(lp_, 'authority_on', False) else dict(ok=False, error='authority on in this run')
        lz2_ = lp_.promote('L_none', by=None)
        aa_ = E.AUTH.lim.get('expand_auto'); ar_ = bool(E.ES('authority_reduce_only', True)); lv2_ = E.LOOP.set_autonomy(2, confirm=None)
        check('RISK-3j. the automatic paths: a lesson is promoted only by your click (the authority without your authority on, or anyone else, is refused); the authority raises nothing by itself '
              '(authority_reduce_only on, expand_auto off: S0-21 drives it); the ladder\'s level 2 needs your autonomy approval; the one route and the margin ladder: RISK-1a, RISK-2a',
              lz_.get('ok') is False and lz2_.get('ok') is False and not aa_ and ar_ and lv2_.get('ok') is False and E.LOOP.cfg.get('promote_phrase', True) is not False, (lz_, lz2_, aa_, ar_, lv2_))
    finally:
        E.ACCTS.clear(); E.ACCTS.update(acc0_); E.LOOP.st['verdicts'] = vs0_; E.AIB.st['authority'] = au0_; E.AIB.save(); E.MARG.pop('b9', None)
        E.LOOP.st['envelope'] = env0_; E.LOOP.st['autonomy'] = aut0_
        for k_ in [k_ for k_ in (E._gov_load().get('pending') or {}) if k_ in ('harvest_real:rk', 'ai_authority', 'one_real') or k_.startswith('authority:')]: E.gov_cancel(k_, 'בדיקה')
sect('RISK-3', r3)
for h_ in T9: shutil.rmtree(h_, ignore_errors=True)

mks_.shutdown(); mks_.server_close()
for h_ in B1H: shutil.rmtree(h_, ignore_errors=True)

srv_.shutdown(); srv_.server_close()
done()
