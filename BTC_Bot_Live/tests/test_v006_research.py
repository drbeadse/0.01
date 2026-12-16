"""V0.06 packages 4 and 5 (honest research, data): the one register of trials with the uncounted vault openings, deflation, the forward
vault, the point-in-time record of the collector, the as-of record (venue metadata, the code and settings of each decision), the 24-hour
delay of a change that raises risk and the overrides journal, the board's weight 0 for a failed part, the deposits and cliff card, the
book aggregates and the venue health, and the calendar context source of the magnitude forecast."""
import os, sys, json, time, gzip
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done
import trials as TR, collector as COL, consensus as CNS, venueagg as VA, magnitude as MG

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: SENT.append(a[0] if a else ''); SENT = []

# ---- 1. the register of trials
T = E.TRL
check('1a. the engine writes the trials made before the register once: the old vault was opened four times (9.9.24, V0.03, V0.05, V0.06), all counted now',
      T.count('vault_2025', ('vault_open',)) == 4 and T.backfill() == 0, T.count('vault_2025', ('vault_open',)))
check('1b. every family of the loop is a trial in the register', all(any(r.get('key') == f'family|{f}' for r in T.rows()) for f in E.LP.FAM))
n0 = T.count(); T.add('proposal', 'aisuper:x', 'p', 'aisuper', status='proposed', key='aisuper|t1')
check('1c. a proposal that never ran does not count; once it runs it does', T.count() == n0 and (T.add('proposal', 'aisuper:x', 'p', 'aisuper', status='ran', key='aisuper|t2') and T.count() == n0 + 1))
h = TR.Trials.haircut(3., 30)
check('1d. Harvey-Liu: t=3 after 30 tries keeps t~1.75 (58% of its Sharpe)', abs(h['t_adj'] - 1.745) < .01 and abs(h['kept'] - .58) < .01, h)
check('1e. the deflated Sharpe falls as the number of tries grows', TR.Trials.dsr(.1, 365, 1) > TR.Trials.dsr(.1, 365, 30) > TR.Trials.dsr(.1, 365, 1000))
tv = E.trials_view()
check('1f. the page view adds what the other registers tried (the arena\'s accounts, the factory\'s ideas, the lessons)', 'other_registers' in tv and tv['n_all'] >= tv['n'], tv.get('other_registers'))

# ---- 2. the forward vault
V = T.vaults()['vaults']; fv = next(v for v in V if v['name'] == 'fwd_2026_12')
check('2a. the forward vault from 2026-12-13, its specification hashed when it was made', fv['start'] == '2026-12-13' and len(fv['sha']) == 64 and fv['every'] == 28)
r1 = T.can_open('fwd_2026_12', '2026-12-30', 'test', 'x')
check('2b. it cannot be opened before its first evaluation date', not r1['ok'], r1)
r2 = T.can_open('fwd_2026_12', '2027-01-10', 'test', 'first evaluation')
check('2c. on its evaluation date it opens, and the opening is recorded and counted', r2['ok'] and T.count('vault_fwd_2026_12', ('vault_open',)) == 1, r2)
n_old = T.count('vault_2025', ('vault_open',)); T.can_open('old_vault', '2026-12-12', 'test', 'again')
check('2d. opening the old vault again is allowed, and counted', T.count('vault_2025', ('vault_open',)) == n_old + 1)
rp = E.replay(); check('2e. the replay\'s own vault opening goes to the same register', getattr(rp, 'trials', None) is T)

# ---- 3. point in time
d = os.path.join(home, 'data', 'collect'); open(os.path.join(d, 'fear_greed.csv'), 'w').write('t,value,cls\n1,50,x\n2,60,y\n')
S1 = COL.seen_scan(d, now=1000.); open(os.path.join(d, 'fear_greed.csv'), 'w').write('t,value,cls\n1,50,x\n2,61,y\n3,70,z\n'); os.utime(os.path.join(d, 'fear_greed.csv'), (2000, 2000))
S2 = COL.seen_scan(d, now=2000.)
R = [json.loads(x) for x in open(os.path.join(d, '_seen', 'fear_greed.csv.jsonl'))]
check('3a. each row\'s first sight is kept with a hash; a new row at its own time', [(r['key'], r['t_seen']) for r in R if not r.get('revised')] == [('1', 1000), ('2', 1000), ('3', 2000)], R)
check('3b. a row that changed later is written again as revised, and counted', any(r.get('revised') and r['key'] == '2' for r in R) and S2['fear_greed.csv']['revised'] == 1, S2)
check('3c. series re-fetched for all days are marked non point-in-time', 'metrics_daily.csv' in COL.NON_PIT)

# ---- 4. as of
src = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('4a. each decision records the code version and a hash of the settings (keys, tokens and chat ids left out)', "rec['code']=PKG; rec['cfg']=CFG_SHA" in src and E.CFG_SHA and len(E.CFG_SHA) == 16)
E.conf['telegram_token'] = 'secret-token-1'; s1 = E._cfg_sha(); E.conf['telegram_token'] = 'secret-token-2'
check('4b. ...so a new token does not change it', s1 == E._cfg_sha())
check('4c. the exchange\'s pair limits, the stated fee and the order types are written once a day (state/venue_meta.jsonl)', 'def venue_meta_daily()' in src and 'venue_meta.jsonl' in src)

# ---- 5. governance
E.ES = lambda k, d=True: True if k == 'gov_delay' else E.cfgv('engine_safety', k, d)
r = E.gov_request('ai_authority', 'מוח AI מקבל סמכות', dict(on=True), check=lambda: True)
G = E.gov_view()
check('5a. a change that raises risk waits 24 hours, and says when it takes effect', r['ok'] and r['pending'] and G['pending'] and G['pending'][0]['kind'] == 'ai_authority' and abs(G['pending'][0]['at'] - time.time() - 86400) < 60, G)
check('5b. nothing is applied before its time', E.gov_tick() == [] and not (E.AIB.st.get('authority') or {}).get('on'))
c = E.gov_cancel('ai_authority', 'test')
check('5c. it can be cancelled before (lowering risk applies at once)', c['cancelled'] and not E.gov_view()['pending'])
E.gov_request('ai_authority', 'x', dict(on=True), check=lambda: True); G_ = E._gov_load(); G_['pending']['ai_authority']['at'] = time.time() - 1; E._gov_save(G_)
due = E.gov_tick()
check('5d. when its time comes it applies by itself, with a message', due == ['ai_authority'] and any('נכנס לתוקף' in str(s) or 'לא הופעל' in str(s) for s in SENT[-3:]), (due, SENT[-3:]))
check('5e. without an approval it is not even queued', not E.gov_request('ai_authority', 'x', {}, check=lambda: False, err='no')['ok'])
O = [json.loads(x) for x in open(f'{home}/state/overrides.jsonl', encoding='utf-8')]
check('5f. the overrides journal holds every request and cancel', {o['what'] for o in O} >= {'gov_request', 'gov_cancel'}, O)
# V0.10 (the user's report on V0.09: no confirmation to click, the buttons do not really work)
r0 = E.gov_request('ai_authority', 'x', {}, check=lambda: False, err='no')
check('5g. a missing approval says so (need_confirm), so the page offers its approval button', r0.get('need_confirm') is True and r0['error'] == 'no', r0)
r1 = E.gov_request('ai_authority', 'x', dict(on=True), check=lambda: True); G1 = E._gov_load()['pending']['ai_authority']
time.sleep(1.1); r2 = E.gov_request('ai_authority', 'x', dict(on=True), check=lambda: True); G2 = E._gov_load()['pending']['ai_authority']
check('5h. a second request of a waiting change keeps its clock (V0.09 started the 24 hours again on every click) and says so',
      r2['ok'] and r2['pending'] and r2.get('already') and r2['at'] == r1['at'] and G2['asked'] == G1['asked'] and G2['at'] == G1['at'] and r1['at'] in r2['note'], (r1, r2, G1, G2))
E.gov_cancel('ai_authority', 'test')
r3 = E.gov_request('ai_authority', 'x', dict(on=True), check=lambda: True, pre=lambda: 'אין חשבון בכסף אמיתי')
check('5i. a change that could not apply when it comes due is refused now, with the reason (V0.09 queued it and it failed a day later)',
      not r3['ok'] and 'אין חשבון בכסף אמיתי' in r3['error'] and 'ai_authority' not in E._gov_load()['pending'], r3)
gv = E.gov_of('harvest_real:main')
check('5j. the pages read one kind: waiting, and the last result with its reason', set(gv) >= {'on', 'delay_h', 'pending', 'last'} and gv['pending'] is None, gv)
ctl = E.control_view()['state']
check('5k. the control view carries the waiting time and the last result of the harvest and the AI authority, the halts and the risk groups',
      all(k in ctl['harvest_real'] for k in ('pending', 'last', 'delay_h')) and all(k in ctl['ai_authority'] for k in ('pending', 'last')) and 'halts' in ctl['live_on']
      and 'halts' in ctl['liquidate'] and 'groups' in ctl['risk_reset'], {k: ctl.get(k) for k in ('harvest_real', 'ai_authority', 'live_on', 'risk_reset')})
src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('5l. the harvest route checks the request against what set_harvest needs (hv_real_check) before it queues it, and says when a request is cancelled',
      "pre=lambda: bot.hv_real_check(budget=b.get('budget'))" in src_ and "r['note']='הבקשה הממתינה להעביר את הקציר לכסף אמיתי בוטלה" in src_ and "gov_harvest=gov_of('harvest_real:'+b_.name)" in src_)
# V0.10 (the verifier, round 2): the budget of a waiting harvest request is set aside in its account, on every request, cancel and minute
class _B:
    def __init__(s): s.calls = []
    def hv_set_reserve(s, on, budget=None): s.calls.append((on, budget))
fb_ = _B(); E.ACCTS['zz'] = fb_
E.gov_request('harvest_real:zz', 'x', dict(acct='zz', budget=25.), check=lambda: True); c1 = list(fb_.calls)
E.gov_tick(); c2 = list(fb_.calls); E.gov_cancel('harvest_real:zz', 'test'); c3 = list(fb_.calls); E.ACCTS.pop('zz', None)
check('5m. a waiting harvest request sets its budget aside in its account (request, every minute) and gives it back when cancelled',
      c1[-1:] == [(True, 25.)] and c2[-1:] == [(True, 25.)] and c3[-1:] == [(False, None)], (c1, c2, c3))
check('5n. the cancel route says on which page the request was cancelled, and answers with the request\'s state',
      "{'live':'בוטל בדף חשבון אמיתי'}.get(str(b.get('where') or ''),'בוטל בדף בקרה')" in src_ and "r_['gov']=gov_of(k_)" in src_)
# V0.10 (the verifier, round 3): the AI authority is checked when asked; the emergency sale and "turn off all real money" end a waiting harvest
# request; a harvest request is not applied while the account's trading is stopped
check('5o. the AI authority: what set_authority refuses when due (not a promotion candidate) is refused when asked, by the same check',
      E.AIB.authority_block(None) and '56' in E.AIB.authority_block('נשאר בצל') and E.AIB.authority_block('מועמד לקידום') is None
      and "pre=lambda: AIB.authority_block(((LOOP.st.get('verdicts') or {}).get('ai') or {}).get('verdict'))" in src_, E.AIB.authority_block(None))
class _H:
    def __init__(s, halts=()): s.calls = []; s.halts = list(halts); s.name = 'zz'
    def hv_set_reserve(s, on, budget=None): s.calls.append(('reserve', on))
    def halt(s, kind, why, **k): s.calls.append(('halt', kind)); s.halts.append(dict(kind=kind, reason=why))
    def flag_halt(s, kind, why): s.calls.append(('flag', kind))
    def _hard(s): return [h for h in s.halts if not h.get('entry_only')]
    def set_harvest(s, **k): s.calls.append(('set_harvest', k.get('mode'))); return dict(ok=True)
fh_ = _H(); E.ACCTS['zz'] = fh_; mg_ = dict(E.MARG); E.MARG.clear()
E.gov_request('harvest_real:zz', 'x', dict(acct='zz', budget=25.), check=lambda: True)
ha_ = E.halt_all('בדיקה', wait_s=5); d_ = (E._gov_load().get('done') or [])[-1]
check('5p. "turn off all real money" ends a waiting harvest request (V0.09 applied it 24 hours later under the halt)',
      ha_.get('zz') == 'עצר' and 'harvest_real:zz' not in E._gov_load()['pending'] and d_.get('kind') == 'harvest_real:zz' and d_.get('result') == 'בוטל' and d_.get('why') == 'בדיקה', (ha_, d_))
E.gov_request('harvest_real:zz', 'x', dict(acct='zz', budget=25.), check=lambda: True); G_ = E._gov_load(); G_['pending']['harvest_real:zz']['at'] = time.time() - 1; E._gov_save(G_)
E.gov_tick(); d_ = (E._gov_load().get('done') or [])[-1]
check('5q. a harvest request that comes due while the account\'s trading is stopped is not applied, and says why',
      d_.get('result') == 'נכשל' and 'עצור' in (d_.get('error') or '') and ('set_harvest', 'real') not in fh_.calls, (d_, fh_.calls))
fh_.halts = []; E.gov_request('harvest_real:zz', 'x', dict(acct='zz', budget=25.), check=lambda: True); G_ = E._gov_load(); G_['pending']['harvest_real:zz']['at'] = time.time() - 1; E._gov_save(G_)
E.gov_tick(); d_ = (E._gov_load().get('done') or [])[-1]
check('5r. ...and with no halt it is applied as before', d_.get('result') == 'הופעל' and ('set_harvest', 'real') in fh_.calls, (d_, fh_.calls))
E.ACCTS.pop('zz', None); E.MARG.update(mg_)
check('5s. the emergency sale ends a waiting harvest request inside the sale (before its halt), and an account that is off is refused before anything',
      "bot.liquidate(b.get('confirm'),before=lambda: cx_.update(gov_cancel('harvest_real:'+bot.name,'מכירת חירום')))" in src_
      and "if self.venue is None: return dict(ok=False, error=self.LIQ_OFF)" in open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read())

# V0.10 (the final verifier of the buttons fix): the request's body can never carry the governance bypass or the click approval. Until V0.09
# POST /api/live/harvest {mode:'real', _gov:true} skipped the 24 hours and passed the approval (confirm=CLICK), and /api/aibrain/authority
# {on:true, _gov:true} skipped the 24 hours. Driven through the real engine routes (the engine's HTTP server, with its token), on a real
# executor (livebot.LiveBot, no keys: nothing can be sent) that is live with 100$ free, so a bypass would really turn the harvest on.
import http.client, threading, re
CLICK = E.CNSN.CLICK
def mk_bot(name, usd=100., btc=0., budget=30.):          # a fresh executor (its own state folder emptied first: the engine's 'main' saved its halts there)
    import shutil; shutil.rmtree(f'{home}/state/live' if name == 'main' else f'{home}/state/live_{name}', ignore_errors=True)
    b_ = E.LV.LiveBot(home, name=name, notify=lambda m: None, log=lambda *a: None)
    b_.st['mode'] = 'live'; b_.last_quote = dict(mid=70000., bid=69990., ask=70010.); b_.last_bal = {'USD': dict(total=usd, hold=0.), 'BTC': dict(total=btc, hold=0.)}
    b_.set_harvest(budget=budget); return b_
srv_ = E.Srv(('127.0.0.1', 0), E.H); port_ = srv_.server_address[1]; E.S['port'] = port_; E.TOKEN = 'tok010' + 'y' * 26       # a free port the system picks
threading.Thread(target=srv_.serve_forever, daemon=True).start()
def post(path, obj):
    c = http.client.HTTPConnection('127.0.0.1', port_, timeout=30)
    c.request('POST', path, body=json.dumps(obj).encode(), headers={'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}); r = c.getresponse(); b_ = r.read(); c.close()
    return json.loads(b_) if r.status == 200 else dict(status=r.status)
gb = mk_bot('gv'); E.ACCTS['gv'] = gb; hvm = lambda: (gb.st.get('harvest') or {}).get('mode'); pend = lambda k: k in (E._gov_load().get('pending') or {})
r1 = post('/api/live/harvest?acct=gv', dict(acct='gv', mode='real', _gov=True))
check('5t. route: {mode:"real", _gov:true} with no approval is refused (asks for the approval); the harvest stays as it was, nothing waits (V0.09: real money at once, no approval, no 24 hours)',
      r1.get('ok') is False and r1.get('need_confirm') and hvm() != 'real' and not pend('harvest_real:gv'), (r1, hvm()))
r2 = post('/api/live/harvest?acct=gv', dict(acct='gv', mode='real', _gov=True, confirm=CLICK))
check('5u. route: {mode:"real", _gov:true} with the click approval waits its 24 hours like any request (the flag skips nothing)',
      r2.get('ok') and r2.get('pending') and hvm() != 'real' and pend('harvest_real:gv'), (r2, hvm()))
E.gov_cancel('harvest_real:gv', 'test')
es_ = E.ES; E.ES = lambda k, d=True: False if k == 'gov_delay' else E.cfgv('engine_safety', k, d)
r3 = post('/api/live/harvest?acct=gv', dict(acct='gv', mode='real', _gov=True))
check('5v. route, the 24-hour delay switched off: {mode:"real", _gov:true} with no approval is still refused (V0.09 passed it as a click)',
      r3.get('ok') is False and r3.get('need_confirm') and hvm() != 'real' and not (gb.st.get('harvest') or {}).get('confirmed'), (r3, hvm()))
E.ES = es_
vs_ = E.LOOP.st.get('verdicts'); E.LOOP.st['verdicts'] = dict(vs_ or {}, ai=dict(verdict='מועמד לקידום')); au_ = lambda: bool((E.AIB.st.get('authority') or {}).get('on'))
a1 = post('/api/aibrain/authority', dict(on=True, _gov=True))
a2 = post('/api/aibrain/authority', dict(on=True, _gov=True, confirm=CLICK)); a2p = pend('ai_authority')
check('5w. route: the AI authority with _gov:true is not applied: no approval -> refused; with the approval -> waits 24 hours (V0.09: on at once)',
      a1.get('ok') is False and a2.get('ok') and a2.get('pending') and a2p and not au_(), (a1, a2, au_()))
E.gov_cancel('ai_authority', 'test'); E.LOOP.st['verdicts'] = vs_
check('5x. no route of the engine reads a governance flag from the request\'s body', "b.get('_gov')" not in open(os.path.join(APP, 'engine.py'), encoding='utf-8').read())
E.ACCTS.pop('gv', None)

# V0.10 (the final verifier): a due harvest request was tried once. A core buy chase between two orders at that minute is counted at ask x 1.01
# (free_usd), while the dollars set aside have a 0.5% cushion, so set_harvest refused ("bigger than the free dollars") although the exchange
# showed the dollars free, and the user had to ask again and wait another 24 hours. Now (1) the chase does not count against the dollars set
# aside (live.safety.hv_reserve_chase), and (2) a due request that fails for a reason that can clear by itself (set_harvest's code) waits,
# with its dollars set aside, and is tried every minute for governance.retry_min minutes. The executor is real (livebot.LiveBot, no keys).
def chase_in(b_):      # the core's buy chase between two orders: sized at the mid on eq_used (the reserve left out), no order on the exchange
    q_ = (b_.eq_used(b_.last_quote)) / 70000.; b_.st['chases']['c1'] = dict(id='c1', sleeve='core', side='buy', qty=q_, filled=0., cid=None, start=time.time(), urgent=False, market=False); return q_
def settle(b_, q_):    # the chase filled: its dollars became BTC
    b_.st['chases'].pop('c1', None); u_ = b_.last_bal['USD']['total'] - q_ * 70000.; b_.last_bal = {'USD': dict(total=u_, hold=0.), 'BTC': dict(total=b_.last_bal['BTC']['total'] + q_, hold=0.)}; b_.st['core']['btc'] = float(b_.st['core'].get('btc') or 0.) + q_
def due(k_): G_ = E._gov_load(); G_['pending'][k_]['at'] = time.time() - 1; E._gov_save(G_)
def req(b_): return E.gov_request('harvest_real:main', 'קציר טווח בכסף אמיתי', dict(acct='main', mode='real', budget=30., confirm=True), check=lambda: True)
def last(k_='harvest_real:main'): return next((d_ for d_ in reversed(E._gov_load().get('done') or []) if d_.get('kind') == k_), {})
gv_ = E.conf.setdefault('governance', {}); rm0_ = gv_.get('retry_min'); main0_ = E.ACCTS.get('main')
# (a) the chase in place at the due minute, the new count off (V0.09's count): not failed, tried again, applied after the chase settles
rb = mk_bot('main'); E.ACCTS['main'] = rb; rb.cfg.setdefault('safety', {})['hv_reserve_chase'] = False
req(rb); q1 = chase_in(rb); due('harvest_real:main'); fx_ = rb.hv_real_why(30., wait=False); n0 = len(SENT); E.gov_tick(); P1 = (E._gov_load()['pending'] or {}).get('harvest_real:main') or {}
check('5y. the case (V0.09\'s count): a core chase between orders at the due minute makes set_harvest refuse with a code (no_room), not by its text',
      fx_ and fx_['code'] == 'no_room' and 'גדולה מהדולרים הפנויים' in fx_['error'], fx_)
check('5z. ...the due request is not failed: it still waits, its dollars stay set aside, and it says it is retrying and why (once in Telegram)',
      P1.get('tries') == 1 and P1.get('last_code') == 'no_room' and 'גדולה מהדולרים הפנויים' in (P1.get('last_error') or '') and P1.get('until_s') and rb.hv_reserve() > 30
      and (rb.st['harvest'] or {}).get('mode') != 'real' and not last().get('result') and sum('מנסה שוב כל דקה' in str(s_) for s_ in SENT[n0:]) == 1, (P1, rb.hv_reserve(), last(), SENT[n0:]))
gv1 = E.gov_of('harvest_real:main'); cv1 = (E.control_view()['state'] or {}).get('harvest_real') or {}
check('5aa. the pages read it: /live (gov_harvest.pending: tries, last_error, until_s) and /control (harvest_real.retry)',
      (gv1.get('pending') or {}).get('tries') == 1 and (cv1.get('retry') or {}).get('tries') == 1 and 'גדולה' in ((cv1.get('retry') or {}).get('error') or '') and (cv1.get('retry') or {}).get('until_s'), (gv1, cv1))
lv_ = open(os.path.join(APP, 'live.html'), encoding='utf-8').read(); ct_ = open(os.path.join(APP, 'control.html'), encoding='utf-8').read()
check('5ab. ...and show it: the /live harvest panel and the /control row and governance table say it is retrying, why, and until when',
      'P.tries?' in lv_ and 'P.last_error' in lv_ and 'P.until_s' in lv_ and 's.retry?' in ct_ and 's.retry.until_s' in ct_ and 'p.tries?' in ct_ and 'p.last_error' in ct_)
E.gov_tick(); P2 = (E._gov_load()['pending'] or {}).get('harvest_real:main') or {}; ra_ = req(rb)
check('5ac. the next minute it is tried again (2), the same window; a second click says it is retrying (not "takes effect at" a past time)',
      P2.get('tries') == 2 and P2.get('retry_until') == P1.get('retry_until') and rb.hv_reserve() > 30 and ra_.get('already') and 'מנסה להפעיל אותו כל דקה' in (ra_.get('note') or ''), (P2, ra_))
settle(rb, q1); E.gov_tick(); d1 = last(); h1 = rb.st['harvest']
check('5ad. once the chase settled it applies: the harvest is in real money with its budget, nothing waits, nothing is set aside twice',
      d1.get('result') == 'הופעל' and h1.get('mode') == 'real' and abs(float((h1.get('real') or {}).get('budget_in') or 0) - 30.) < 1e-6 and not E.gov_of('harvest_real:main')['pending'] and rb.hv_reserve() == 0., (d1, h1.get('mode'), rb.hv_reserve()))
# (b) the new count on (the default): the chase between orders does not take the dollars set aside: applied at the first attempt
rb = mk_bot('main'); E.ACCTS['main'] = rb; req(rb); q2 = chase_in(rb); due('harvest_real:main'); fh_ = rb.free_usd(exclude='harvest'); E.gov_tick(); d2 = last()
check('5ae. with live.safety.hv_reserve_chase on (default) the same chase leaves the dollars set aside free for the harvest, and the due request applies at once',
      fh_ >= 30. and d2.get('result') == 'הופעל' and not d2.get('tries') and rb.st['harvest'].get('mode') == 'real', (fh_, d2))
# (c) the window ends: failed, with the last reason and the number of tries; the dollars set aside go back
rb = mk_bot('main'); E.ACCTS['main'] = rb; rb.cfg.setdefault('safety', {})['hv_reserve_chase'] = False; req(rb); chase_in(rb); due('harvest_real:main'); E.gov_tick()
G_ = E._gov_load(); G_['pending']['harvest_real:main']['retry_since'] = time.time() - 31 * 60; E._gov_save(G_); n0 = len(SENT); E.gov_tick(); d3 = last()
check('5af. after governance.retry_min (30) minutes it fails with the last reason and the tries; the dollars set aside go back to the core',
      d3.get('result') == 'נכשל' and 'גדולה מהדולרים הפנויים' in (d3.get('error') or '') and re.search(r'נוסה שוב כל דקה במשך 3\d דקות, 2 ניסיונות', d3.get('error') or '') and d3.get('code') == 'no_room' and rb.hv_reserve() == 0.
      and not E.gov_of('harvest_real:main')['pending'] and any('לא הופעל' in str(s_) for s_ in SENT[n0:]), (d3, rb.hv_reserve()))
# (d) a hard halt is refused at once, as before (not tried again)
rb = mk_bot('main'); E.ACCTS['main'] = rb; rb.cfg.setdefault('safety', {})['hv_reserve_chase'] = False; req(rb); chase_in(rb); rb.st['halts'] = [dict(kind='manual', reason='בדיקה')]; due('harvest_real:main'); E.gov_tick(); d4 = last()
check('5ag. a due request while the account\'s trading is stopped is refused at once with its reason (code halt), not tried again',
      d4.get('result') == 'נכשל' and 'עצור' in (d4.get('error') or '') and d4.get('code') == 'halt' and not d4.get('tries') and not E.gov_of('harvest_real:main')['pending'], d4)
# (e) a cancel made while it is retrying, and one made during an attempt, stand
rb = mk_bot('main'); E.ACCTS['main'] = rb; rb.cfg.setdefault('safety', {})['hv_reserve_chase'] = False; req(rb); chase_in(rb); due('harvest_real:main'); E.gov_tick()
E.gov_cancel('harvest_real:main', 'test'); E.gov_tick(); d5 = last()
check('5ah. a request cancelled while it retries ends: nothing applies, the dollars set aside go back', d5.get('result') == 'בוטל' and rb.st['harvest'].get('mode') != 'real' and rb.hv_reserve() == 0., (d5, rb.hv_reserve()))
req(rb); due('harvest_real:main'); sh_ = rb.set_harvest
def sh_cancel(**k):
    E.gov_cancel('harvest_real:main', 'בוטל בזמן הניסיון'); return sh_(**k)
rb.set_harvest = sh_cancel; E.gov_tick(); rb.set_harvest = sh_; d6 = last()
check('5ai. a cancel made during the attempt stands (the minute\'s save does not bring the request back)',
      not E.gov_of('harvest_real:main')['pending'] and d6.get('result') == 'בוטל' and d6.get('why') == 'בוטל בזמן הניסיון', (E.gov_of('harvest_real:main'), d6))
# (f) governance.retry_min 0: one attempt, as V0.09
gv_['retry_min'] = 0
rb = mk_bot('main'); E.ACCTS['main'] = rb; rb.cfg.setdefault('safety', {})['hv_reserve_chase'] = False; req(rb); chase_in(rb); due('harvest_real:main'); E.gov_tick(); d7 = last()
check('5aj. governance.retry_min 0: one attempt, failed at once (V0.09)', d7.get('result') == 'נכשל' and 'גדולה מהדולרים הפנויים' in (d7.get('error') or '') and not d7.get('tries') and not E.gov_of('harvest_real:main')['pending'], d7)
if rm0_ is None: gv_.pop('retry_min', None)
else: gv_['retry_min'] = rm0_
E.ACCTS.pop('main', None); (E.ACCTS.__setitem__('main', main0_) if main0_ is not None else None); srv_.shutdown(); srv_.server_close()

# ---- 6. the board
rec = [dict(src='bad', n=100, right=30, wrong=70), dict(src='coin', n=100, right=50, wrong=50), dict(src='new', n=5, right=1, wrong=4)]
W = CNS.weights(rec)
check('6a. a part clearly worse than a coin (30 cases, more wrong than right by 2 standard errors) loses its floor weight: 0', W['bad'] == 0. and W['coin'] == CNS.ONE['floor'] and W['new'] == CNS.ONE['floor'], W)
CNS.FAILED_ZERO = False; W2 = CNS.weights(rec); CNS.FAILED_ZERO = True
check('6b. switch engine_safety.board_failed_zero off: the floor of V0.05', W2['bad'] == CNS.ONE['floor'])

# ---- 7. the deposits and cliff card
class B:
    name = 'main'; st = dict(flows=[dict(t=1, usd=20.)]); last_quote = dict(mid=70000.); last_bal = {'USD': dict(total=30.), 'BTC': dict(total=.0002)}
    def perf_ratio(self, eq): return 1.05
E.ACCTS['main'] = B(); E.conf['monthly_deposit'] = 10.
cv = E.capital_view()
check('7a. the value against the cliff (about $52) and the comfortable level ($130), months to it at monthly_deposit, the deposits, the time-weighted return',
      cv['ok'] and abs(cv['equity'] - 44.) < .01 and cv['months_to_good'] == 8.6 and cv['deposits'] == 20. and cv['twr_pct'] == 5. and 'הצוק' in cv['text'], cv)
E.ACCTS.pop('main', None)

# ---- 8. book aggregates and venue health
dr = os.path.join(home, 'data', 'record', 'cex'); os.makedirs(dr, exist_ok=True)
with gzip.open(os.path.join(dr, '2026-12-01_book10s.csv.gz'), 'wt') as f:
    f.write('t,bid,ask,spread_bp,bid_d10,ask_d10,bid_d50,ask_d50,bid_d100,ask_d100,imb50\n')
    t0 = int(pd.Timestamp('2026-12-01', tz='UTC').timestamp())
    for k in range(0, 3600, 15): f.write(f'{t0 + k},70000,70002,0.29,0.1,0.1,1.5,1.2,3,3,0.11\n')
a = VA.aggregate(home, today='2026-12-05')
rows = gzip.open(os.path.join(home, 'data', 'record_agg', 'cex', '2026-12.csv.gz'), 'rt').read().splitlines()
check('8a. a closed day of the book is kept as one row a minute (mid, spread, depth within 0.5%, imbalance, samples)', a == {'cex': 1} and len(rows) == 61 and rows[1].split(',')[1] == '70001.00' and rows[1].split(',')[-1] == '4', (a, rows[:2]))
check('8b. a second run adds nothing (each day once)', VA.aggregate(home, today='2026-12-05') == {})
hr = VA.health_row(home, {'cex': dict(bid=70000., ask=70002., t=time.time()), 'bitstamp': dict(bid=69990., ask=69992., t=time.time())}, dict(calls=5, fails=0, consecutive_fails=0))
check('8c. the venue health line: CEX.IO against Bitstamp in bp, the books\' ages, the executor\'s API record', abs(hr['cex_vs_bitstamp_bp'] - 1.43) < .01 and hr['api']['calls'] == 5, hr)
check('8d. the money path\'s data alerts: an unknown funding that alone closed the range buy\'s gate is told the next morning', "closed_only_unknown" in src and 'def venue_health_hourly()' in src)

# ---- 9. the calendar context source
idx = pd.date_range('2016-01-01', periods=1100, freq='D', tz='UTC'); rv = pd.Series(.02 * (1 - .3 * (idx.dayofweek >= 5)), index=idx) * np.exp(np.random.default_rng(3).normal(0, .2, 1100))
D = pd.DataFrame(dict(c=100., rv=rv.values), index=idx)
X = MG.features(D, cal=True)
check('9a. the calendar features: tomorrow a weekend day, tomorrow a Monday (known today)', X['wknd'][idx.dayofweek == 4].eq(1).all() and X['mon'][idx.dayofweek == 6].eq(1).all() and X['wknd'][idx.dayofweek == 0].eq(0).all())
check('9b. mag_1d_cal is a context source: outside the count that sets the bar (the vault verdict of mag_1d does not move), weight 0', 'mag_1d_cal' in MG.CTX_SOURCES and 'mag_1d_cal' not in MG.SPEC['sources'] and len(MG.SPEC['sources']) == 2)
done()
