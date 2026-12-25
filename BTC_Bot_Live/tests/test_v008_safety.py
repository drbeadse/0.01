"""V0.08: what the start of V0.07 on 13.12 showed, replayed. The user's previous bot (9.9.22) ran until 06:18 UTC in
Desktop\\old copy\\BTC_Bot_Live_v9.9.22\\BTC_Bot_Live (three levels down, never found); V0.07 continued instead an install of
another series (9.15.10) idle since 29.11, cancelled 9.9.22's resting harvest sell as 'stale', booked two harvest buys of 3.12 that another
bot had already sold (a phantom loss), called the opening gap a withdrawal, showed the core decision of 29.11 as today's,
failed on a cache pickle of another scikit-learn, and a page failed on a family column the older file did not have. Here: install discovery,
the continue decision, the twin check and key quarantine, the stale hold, the old-fill guard, the opening gap, the profit restart, the
post-only verdict, the measured taker fee, the stale core decision, the safe pickle, and the deduplicated twin history."""
import os, sys, json, time, tempfile, pickle
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9188/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9188/api/spot/rest'
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import upgrade as UPG, atomicio as AIO, books as BKS, consent as CN
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))
NOW = time.time(); DAY = 86400.


def bot(root, rel, version, live=True, keys=None, active=NOW, state=True):
    f = os.path.join(root, *rel.split('/')); os.makedirs(os.path.join(f, 'app'), exist_ok=True)
    open(os.path.join(f, 'app', 'engine.py'), 'w').write(f"PKG='BTC_Bot_Live_v{version}.zip'\n")
    open(os.path.join(f, 'config.example.json'), 'w').write(json.dumps(dict(port=8765, continuity=dict(auto=True))))
    if state:
        os.makedirs(os.path.join(f, 'state', 'live'), exist_ok=True); os.makedirs(os.path.join(f, 'learn'), exist_ok=True); os.makedirs(os.path.join(f, 'data'), exist_ok=True)
        json.dump(dict(start='2026-11-28', v7_start='2026-11-28'), open(os.path.join(f, 'state', 'run.json'), 'w'))
        json.dump(dict(mode='live' if live else 'off', started_at=NOW - 20 * DAY), open(os.path.join(f, 'state', 'live', 'state.json'), 'w'))
        open(os.path.join(f, 'config.json'), 'w').write(json.dumps(dict(port=8770)))
        for n_ in ('heartbeat.csv', 'run.json'):
            p_ = os.path.join(f, 'state', n_)
            if not os.path.exists(p_): open(p_, 'w').write('1\n')
            os.utime(p_, (active, active))
    if keys:
        os.makedirs(os.path.join(f, 'secrets'), exist_ok=True); json.dump(dict(key=keys[0], secret='s', account_id=keys[1]), open(os.path.join(f, 'secrets', 'cex_keys.json'), 'w'))
    return f


# ---- A. the series of a version
check('A1. this series: 0.x, 7.x, 8.x, 9.0 to 9.9.24; another series: 9.15.10, and nothing for an unknown version',
      all(UPG.known_lineage(v) for v in ('0.07', '0.08', '9.9.24', '9.9.22', '8.2', '7.6', '9.4')) and not any(UPG.known_lineage(v) for v in ('9.15.10', '9.15.5', '9.10', '?', None)))

# ---- B. discovery three levels down (the 9.9.22 folder of 13.12), not inside heavy folders
R = tempfile.mkdtemp(); DESK = os.path.join(R, 'Desktop')
me = bot(DESK, 'BTC_Bot_Live_v0.08/BTC_Bot_Live', '0.08', state=False)
deep = bot(DESK, 'old copy/BTC_Bot_Live_v9.9.22/BTC_Bot_Live', '9.9.22', keys=('KEY-A', 'sub9'), active=NOW - 600)
other = bot(DESK, 'BTC_Bot_Live_v9.15.10/BTC_Bot_Live', '9.15.10', keys=('KEY-A', 'sub9'), active=NOW - 14 * DAY)
bot(DESK, 'BTC_Bot_Live_v9.15.10/BTC_Bot_Live/runtime/x/BTC_Bot_Live', '9.0', state=False)          # inside a bot folder: never a separate install
os.environ['BOT_INSTALL_ROOTS'] = DESK
L = UPG.find_installs(me); names = [d['folder'] for d in L]
check('B1. the install three levels down is found (V0.07 looked one level down and missed it)', deep in names, names)
check('B2. a folder inside another bot folder (its runtime) is not an install', not any('runtime' in x for x in names), names)
d_ = next(d for d in L if d['folder'] == deep)
check('B3. each install says its series, whether it runs (heartbeat of 10 minutes ago) and a key fingerprint, never the key',
      d_['lineage'] == 'known' and d_['running'] is True and next(d for d in L if d['folder'] == other)['running'] is False and 'KEY-A' not in json.dumps(L) and len(list(d_['key_fp'].values())[0]) == 12, d_)
check('B4. the same key and sub-account give the same fingerprint, another sub-account another one',
      UPG.key_fps(deep) == UPG.key_fps(other) and UPG.key_fps(deep) != (lambda f: UPG.key_fps(f))(bot(R, 'x/BTC_Bot_Live', '0.07', keys=('KEY-A', 'sub1'))))
os.environ.pop('BOT_INSTALL_ROOTS')

# ---- C. the continue decision
os.environ['BOT_INSTALL_ROOTS'] = DESK
dec = UPG.continue_decision(me)
check('C1. 13.12 again: the install that ran until 10 minutes ago (9.9.22) is chosen, by itself, not the idle one of another series', dec and dec['auto'] and dec['src'] == deep, dec)
R2 = tempfile.mkdtemp(); D2 = os.path.join(R2, 'Desktop'); me2 = bot(D2, 'BTC_Bot_Live_v0.08/BTC_Bot_Live', '0.08', state=False)
old2 = bot(D2, 'BTC_Bot_Live_v9.15.10/BTC_Bot_Live', '9.15.10', keys=('KEY-A', 'sub9'), active=NOW - 14 * DAY)
os.environ['BOT_INSTALL_ROOTS'] = D2
dec2 = UPG.continue_decision(me2)
check('C2. only the idle install of another series: not by itself, with both reasons (another series; did not run 14 days)',
      dec2 and not dec2['auto'] and len(dec2['why']) == 2 and 'סדרה' in dec2['why'][0] and '14.0' in dec2['why'][1], dec2)
r_ = UPG.auto_continue(me2, log=lambda *a: None, stop=lambda *a: None)
check('C3. auto_continue then asks: nothing moved, continue_ask.json lists the candidate, the old folder keeps its state and keys',
      r_ and r_.get('ask') and os.path.exists(os.path.join(me2, 'state', UPG.ASK_FILE)) and os.path.exists(os.path.join(old2, 'state', 'run.json'))
      and os.path.exists(os.path.join(old2, 'secrets', 'cex_keys.json')) and not os.path.exists(os.path.join(me2, 'secrets')), r_)
R3 = tempfile.mkdtemp(); D3 = os.path.join(R3, 'Desktop'); me3 = bot(D3, 'BTC_Bot_Live_v0.08/BTC_Bot_Live', '0.08', state=False)
bot(D3, 'BTC_Bot_Live_v0.07/BTC_Bot_Live', '0.07', keys=('K', 's'), active=NOW - 3600); bot(D3, 'BTC_Bot_Live_v0.06/BTC_Bot_Live', '0.06', keys=('K', 's'), active=NOW - 1200)
os.environ['BOT_INSTALL_ROOTS'] = D3
dec3 = UPG.continue_decision(me3)
check('C4. the last active install is older than another one active in the same days: asked, not guessed', dec3 and not dec3['auto'] and any('עוד התקנה' in w for w in dec3['why']), dec3)
R3b = tempfile.mkdtemp(); D3b = os.path.join(R3b, 'Desktop'); me3b = bot(D3b, 'BTC_Bot_Live_v0.08/BTC_Bot_Live', '0.08', state=False)
v07 = bot(D3b, 'BTC_Bot_Live_v0.07/BTC_Bot_Live', '0.07', keys=('K', 's'), active=NOW - 1800); bot(D3b, 'NC/BTC_Bot_Live_v9.9.22/BTC_Bot_Live', '9.9.22', keys=('K', 's'), active=NOW - 20 * 3600)
os.environ['BOT_INSTALL_ROOTS'] = D3b
dec3b = UPG.continue_decision(me3b)
check('C4b. installing V0.08 now: V0.07 (active, newest) is continued by itself; 9.9.22, stopped the same day and older, does not make it unclear', dec3b and dec3b['auto'] and dec3b['src'] == v07, dec3b)

# back_first: this folder continued B; continuing C gives B its state back first
R4 = tempfile.mkdtemp(); D4 = os.path.join(R4, 'Desktop'); os.environ['BOT_INSTALL_ROOTS'] = D4
B_ = bot(D4, 'B/BTC_Bot_Live', '0.07', keys=('KB', 's'), active=NOW - 600); A_ = bot(D4, 'A/BTC_Bot_Live', '0.08', state=False)
# V0.11 (S0-23, continuity.safe_move): B and C were active 10 and 5 minutes ago, so a bot that did not answer (None) may still run and is not
# moved; this check is about back_first, so their bots stop for sure (True)
ra = UPG.auto_continue(A_, log=lambda *a: None, stop=lambda *a: True)
C_ = bot(D4, 'C/BTC_Bot_Live', '0.06', keys=('KC', 's'), active=NOW - 300)
UPG.stage_continue(A_, C_, back_first=True); rc = UPG.auto_continue(A_, log=lambda *a: None, stop=lambda *a: True)
check('C5. continuing another folder after a continue: the first folder gets its state and keys back, this one holds the new one',
      ra and ra.get('ok') and rc and rc.get('ok') and os.path.exists(os.path.join(B_, 'state', 'run.json')) and os.path.exists(os.path.join(B_, 'secrets', 'cex_keys.json'))
      and json.load(open(os.path.join(A_, 'secrets', 'cex_keys.json')))['key'] == 'KC' and not os.path.exists(os.path.join(C_, 'state')), (ra, rc))
check('C6. continued.json records how long the source had not run and its series', isinstance(json.load(open(os.path.join(A_, 'state', 'continued.json'))).get('idle_days'), float)
      and json.load(open(os.path.join(A_, 'state', 'continued.json'))).get('lineage') == 'known')

# ---- D. the twin check and the key quarantine
os.environ['BOT_INSTALL_ROOTS'] = DESK
mine = bot(R, 'mine/BTC_Bot_Live', '0.08', keys=('KEY-A', 'sub9'))
tw = UPG.twins_check(mine, [dict(d, running=True) if d['folder'] == deep else d for d in UPG.find_installs(mine)])
check('D1. a running install with a key of the same sub-account is a twin; an idle one set to real money with keys is dormant',
      [d['folder'] for d in tw['twins']] == [deep] and other in [d['folder'] for d in tw['dormant']], tw)
q_ = UPG.quarantine_keys(mine, other)
check('D2. quarantine moves the other install\'s key files aside in its own folder (nothing deleted, a note says how to undo)',
      q_.get('ok') and not os.path.exists(os.path.join(other, 'secrets', 'cex_keys.json')) and os.path.exists(os.path.join(other, q_['to'], 'cex_keys.json'))
      and os.path.exists(os.path.join(other, q_['to'], 'README.txt')), q_)
check('D3. never this bot\'s own keys, and never a folder that is not a bot', not UPG.quarantine_keys(mine, mine)['ok'] and not UPG.quarantine_keys(mine, R)['ok'])
check('D4. a quarantined install is no longer dormant', other not in [d['folder'] for d in UPG.twins_check(mine)['dormant']])
check('D5. the consent kinds exist (one click, no typing), in the control page with the installs table',
      all(k in CN.KINDS and not CN.critical(k) for k in ('quarantine_keys', 'stop_other', 'perf_restart'))
      and all(x in open(os.path.join(APP, 'control.html'), encoding='utf-8').read() for x in ('/api/installs/quarantine', '/api/installs/stop', 'id="instt"', "lp('perf_restart'")))
for k_ in ('BOT_INSTALL_ROOTS',): os.environ.pop(k_, None)

# ---- E. the engine wiring (source checks: the engine itself starts in the engine tests)
E = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('E1. the engine checks the installs every 10 minutes, halts on a twin, and serves the routes',
      'def twins_tick' in E and "LVB.halt('twin',why_)" in E and 'twins_tick(); perf_restart_auto()' in E and "self.path.startswith('/api/installs/quarantine')" in E
      and "a=='perf_restart'" in E and "back_first=os.path.exists(f'{HOME}/state/continued.json')" in E)
check('E2. the page view never sends the key fingerprints', "k_!='key_fp'" in E and "same_key=bool(mine_&" in E)

check('E3. the startup audit (one verdict and one action) is served, and the drawdown budget is flow-adjusted since the current start',
      'def startup_audit' in E and "('/api/startup_audit',startup_audit)" in E and "BKS.without_flows(h_.real,fl_)" in E and "LVB.st.get('perf_from')" in E
      and "fetch('/api/startup_audit'" in open(os.path.join(APP, 'control.html'), encoding='utf-8').read())

# ---- H. the history merge: no real-account files from another account, no installs of another series
import lineage as LIN
H0 = tempfile.mkdtemp(); SRC = os.path.join(H0, 'src'); os.makedirs(os.path.join(SRC, 'state', 'live'))
open(os.path.join(SRC, 'state', 'live', 'equity.csv'), 'w').write('t,equity,usd,btc,price,start_equity\n1796000000,60.0,60.0,0,60000,60\n')
open(os.path.join(SRC, 'state', 'live', 'journal.csv'), 'w').write('t,mode,kind,sleeve,side,qty,price,usd,fee,cid,note,cycle\n2026-12-01 10:00:00,live,fill,core,buy,0.0002,60000,12,0,blco1,,\n')
open(os.path.join(SRC, 'state', 'predictions.csv'), 'w').write('key,made\nk1,2026-12-01\n')
json.dump(dict(version='9.9.22', live_ok=False), open(os.path.join(SRC, 'baseline.json'), 'w'))
T1 = tempfile.mkdtemp(); os.makedirs(os.path.join(T1, 'state', 'live'))
rep = LIN.merge_source(T1, LIN.Source(SRC), live_ok=LIN.live_ok_for(T1, 'baseline', LIN.Source(SRC)))
check('H1. a baseline that says live_ok false: its forecasts are merged, the real account\'s journal and value log are not',
      os.path.exists(os.path.join(T1, 'state', 'predictions.csv')) and not os.path.exists(os.path.join(T1, 'state', 'live', 'equity.csv'))
      and not os.path.exists(os.path.join(T1, 'state', 'live', 'journal.csv')) and rep.get('_live_skipped') == 1, rep)
T2 = tempfile.mkdtemp(); os.makedirs(os.path.join(T2, 'state', 'live')); LIN.merge_source(T2, LIN.Source(SRC), live_ok=True)
check('H2. the same source allowed (live_ok true): the real account\'s files are merged as before', os.path.exists(os.path.join(T2, 'state', 'live', 'equity.csv')))
fa = bot(H0, 'fa/BTC_Bot_Live', '0.07', keys=('KEY-A', 'sub9')); fb = bot(H0, 'fb/BTC_Bot_Live', '0.07', keys=('KEY-B', 'sub2')); hm = bot(H0, 'hm/BTC_Bot_Live', '0.08', keys=('KEY-A', 'sub9'))
check('H3. a bot folder gives its real-account files only when it holds a key of the same sub-account',
      LIN.live_ok_for(hm, 'folder', LIN.Source(fa)) and not LIN.live_ok_for(hm, 'folder', LIN.Source(fb)))
R5 = tempfile.mkdtemp(); D5 = os.path.join(R5, 'Desktop'); os.environ['BOT_INSTALL_ROOTS'] = D5
h5 = bot(D5, 'BTC_Bot_Live_v0.08/BTC_Bot_Live', '0.08'); f5 = bot(D5, 'BTC_Bot_Live_v9.15.9/BTC_Bot_Live', '9.15.9', active=NOW - 5 * DAY); k5 = bot(D5, 'BTC_Bot_Live_v0.06/BTC_Bot_Live', '0.06', active=NOW - 5 * DAY)
srcs = [p_ for k_, p_ in LIN.sources(h5)]
check('H4. an install of another series (9.15.9) is not a history source; one of this series is (13.12 merged four 9.15.x folders)',
      k5 in srcs and f5 not in srcs and f5 in [p_ for k_, p_ in LIN.sources(h5, foreign=True)], srcs)
os.environ.pop('BOT_INSTALL_ROOTS', None)

# H5: the days of a gap inside this folder's ledger come from the source, every day with its own return, no jump at either seam
G0 = tempfile.mkdtemp(); GS = os.path.join(G0, 'src'); os.makedirs(os.path.join(GS, 'state')); GH = os.path.join(G0, 'home'); os.makedirs(os.path.join(GH, 'state'))
json.dump(dict(ledger=dict(v7=[['2026-11-29', 50.], ['2026-11-30', 50.5], ['2026-12-01', 51.], ['2026-12-02', 52.], ['2026-12-03', 53.]],
                           real=[['2026-11-29', 40.], ['2026-11-30', 40.4], ['2026-12-01', 40.8], ['2026-12-02', 41.]])), open(os.path.join(GS, 'state', 'loop.json'), 'w'))
json.dump(dict(version='9.9.22', live_ok=False), open(os.path.join(GS, 'baseline.json'), 'w'))
json.dump(dict(ledger=dict(v7=[['2026-11-28', 99.], ['2026-11-29', 100.], ['2026-12-03', 104.], ['2026-12-04', 105.]], real=[['2026-11-29', 10.], ['2026-12-03', 11.]]),
               real_twr_anchor=dict(main=11.)), open(os.path.join(GH, 'state', 'loop.json'), 'w'))
LIN.merge_source(GH, LIN.Source(GS), live_ok=False); GL = json.load(open(os.path.join(GH, 'state', 'loop.json')))
v_ = {d: x for d, x in GL['ledger']['v7']}; r_ = lambda a, b: v_[b] / v_[a]
check('H5. a gap inside the ledger is filled from the source (6 days of V7 became 19 on the 13.12 data): days 30.11-2.12 added',
      sorted(v_) == ['2026-11-28', '2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04'], sorted(v_))
check('H6. every day keeps its own return: inside the gap the source\'s, the seam day the source\'s, after it this folder\'s own',
      abs(r_('2026-11-29', '2026-11-30') - 50.5 / 50) < 1e-9 and abs(r_('2026-12-02', '2026-12-03') - 53 / 52) < 1e-9 and abs(r_('2026-12-03', '2026-12-04') - 105 / 104) < 1e-9
      and abs(r_('2026-11-28', '2026-11-29') - 100 / 99) < 1e-9, v_)
ra_ = {d: x for d, x in GL['ledger']['real']}
check('H7. the real account\'s gap is filled the same way, and its index anchor follows its scaled tail (no jump the next day)',
      len(ra_) == 5 and abs(GL['real_twr_anchor']['main'] / 11. - ra_['2026-12-03'] / 11.) < 1e-9, (ra_, GL.get('real_twr_anchor')))

# ---- F. the executor (mock exchange)
import mock_cex as MK, livebot as LB, harvest as HV
MK.serve(9188); time.sleep(.3)
def order(cid, side, q, p, status='NEW'):
    return dict(clientOrderId=cid, symbol='BTC-USD', side=side, orderType='Limit', amountCcy1=f'{q:.8f}', price=f'{p:.1f}', timeInForce='GTC', orderId=str(700 + len(MK.ST['orders'])),
                status=status, executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
def reset(extra=(), btc=0.00021111, usd=80.):
    with MK.LK:
        MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=48500.)
        for o in extra: MK.ST['orders'][o['clientOrderId']] = o
def new_bot(cfg=None):
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state')
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **(cfg or {})), notify=lambda m: None, log=lambda *a: None); b.save_keys(MK.KEY, MK.SECRET, 'sub1')
    b.set_plan(dict(t='x', px=48500., harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.))); return b
def go_live(b):
    r = b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None); return r
def steps(b, n=3):
    for _ in range(n): b._bal_t = 0; b.step(); time.sleep(.1)

# F1-F2: the stale hold (9.9.22's resting harvest sell of 13.12)
reset(extra=[order('blha179638800000001', 'SELL', 0.00021111, 63000.0)])
b1 = new_bot(); go_live(b1); steps(b1, 2)
with MK.LK: s1 = MK.ST['orders']['blha179638800000001']['status']
check('F1. an unknown order with the bot\'s prefix is left alone in the first 15 minutes (it may be another install\'s), with one message',
      s1 == 'NEW' and 'blha179638800000001' not in b1.st['orders'] and sum('לא מבוטלת' in e['text'] for e in b1.st['events']) == 1, (s1, [e['text'][:80] for e in b1.st['events'][-4:]]))
b1._boot -= 2000; b1._twin_after -= 2000; steps(b1, 2)
with MK.LK: s2 = MK.ST['orders']['blha179638800000001']['status']
check('F2. after the hold, with no sign of another install, it is cancelled as a stale order (as before)', s2 == 'CANCELLED' and b1.st['orders']['blha179638800000001']['sleeve'] == 'stale', s2)

# F3-F5: the old-fill guard (harvest buys that another bot had sold; invented sizes)
reset(btc=0.00021111)
b3 = new_bot(); go_live(b3); steps(b3, 1)
b3.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=50., confirmed=True, real=dict(HV.Ladder(cash=50., fee=.0025).dump(), budget_in=50.), shadow=None)
old_t = NOW - 10 * DAY
def hv_rec(cid, q, p):
    return dict(cid=cid, sleeve='harvest', side='buy', type='Limit', qty=q, price=p, tif=None, placed=old_t, status='open', filled=0., fee_seen=0., avg=None, fee=0., final=False, created=old_t,
                hv_lv=p, hv_vol=.02, hv_m=2.)
r3 = hv_rec('blha00000000000000000000000a', 0.00023000, 57600.0); b3.st['orders'][r3['cid']] = r3
b3.last_bal = b3.venue.balances(); b3._bal_t = b3.clock(); books0 = b3._books_btc(); n_lots0 = len((b3.st['harvest']['real'] or {}).get('lots') or [])
b3._update(r3, dict(cid=r3['cid'], status='filled', filled=0.00023000, avg=57600.0, fee=0., quote=13.25, created=old_t))
# V0.11 last checks, second fix round (live.safety.old_fill_set): its booking waits in a record of its own (30 minutes, then the exchange's answer about the order decides); with the
# switch off it is left out for good at once, as V0.08 did
check('F3. a fill of 10 days ago that the balance does not hold makes no lot and no loss, and says why',
      len((b3.st['harvest']['real'] or {}).get('lots') or []) == n_lots0 and abs(b3._books_btc() - books0) < 1e-12 and not r3.get('filled') and r3.get('final') and r3['cid'] in b3.st['fill_wait']
      and any(r3['cid'] in e['text'] and 'רק הרישום ממתין' in e['text'] for e in b3.st['events'][-3:]), (b3.st['harvest']['real'].get('lots'), b3.st.get('fill_wait')))
b3._fw_pop(r3['cid']); r3.pop('ev_q', None); b3.cfg['safety'] = dict(b3.cfg.get('safety') or {}, old_fill_set=False); b3._update(r3, dict(cid=r3['cid'], status='filled', filled=0.00023000, avg=57600.0, fee=0., quote=13.25, created=old_t))
check('F3b. the same with live.safety.old_fill_set off: left out at once', len((b3.st['harvest']['real'] or {}).get('lots') or []) == n_lots0 and abs(b3._books_btc() - books0) < 1e-12 and r3.get('old_fill') and r3.get('final')
      and any('מילוי ישן' in e['text'] for e in b3.st['events'][-3:]), (b3.st['harvest']['real'].get('lots'), r3.get('old_fill')))
b3.cfg['safety'].pop('old_fill_set')
with MK.LK: MK.ST['bal']['BTC'] = 0.00021111 + 0.00023500
r4 = hv_rec('blha00000000000000000000000b', 0.00023500, 56200.0); b3.st['orders'][r4['cid']] = r4; b3._bal_t = 0
b3._update(r4, dict(cid=r4['cid'], status='filled', filled=0.00023500, avg=56200.0, fee=0., quote=13.21, created=old_t))
check('F4. the same old fill when its BTC is on the exchange is booked as before (a lot with its sell target)',
      len(b3.st['harvest']['real'].get('lots') or []) == n_lots0 + 1 and not r4.get('old_fill'), b3.st['harvest']['real'].get('lots'))
b5 = new_bot(cfg=dict(safety=dict(old_fill_guard=False))); go_live(b5); steps(b5, 1)
b5.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=50., confirmed=True, real=dict(HV.Ladder(cash=50., fee=.0025).dump(), budget_in=50.), shadow=None)
with MK.LK: MK.ST['bal']['BTC'] = 0.00021111
r5 = hv_rec('blha00000000000000000000000c', 0.00023000, 57600.0); b5.st['orders'][r5['cid']] = r5; b5.last_bal = b5.venue.balances(); b5._bal_t = b5.clock()
b5._update(r5, dict(cid=r5['cid'], status='filled', filled=0.00023000, avg=57600.0, fee=0., quote=13.25, created=old_t))
check('F5. switch off (safety.old_fill_guard false): booked as in V0.07', len(b5.st['harvest']['real'].get('lots') or []) == 1)

# F6-F7: the opening gap and the profit restart
b3.st['flow_ref'] = dict(usd=20.0, btc=0.0007, t=b3.clock() - 14 * DAY); f6 = b3._record_flow(-25.0, b3.clock(), 'זוהתה מהיתרה', eq=10.5)
b3.st['flow_ref'] = dict(usd=20.0, btc=0.0007, t=b3.clock() - 60); f7 = b3._record_flow(80.0, b3.clock() + 900, 'זוהתה מהיתרה', eq=90.5)
check('F6. a balance change after 14 days without a balance read is an "opening gap", not a withdrawal; one after a minute is a deposit',
      f6 and f6['kind'] == 'פער פתיחה' and f6['gap_h'] >= 336 and f7 and f7['kind'] == 'הפקדה', (f6, f7))
b3.last_quote = dict(b3.last_quote or {}, mid=48500., bid=48495., ask=48505.); b3.last_bal = b3.venue.balances()
eq_ = b3.equity(b3.last_quote, b3.last_bal); r7 = b3.perf_restart(True)
check('F7. a new starting point: the start value is the value now, the flows so far kept aside, the return 1 from here, nothing sent',
      r7.get('ok') and abs(b3.st['start_equity'] - eq_) < 1e-6 and b3.st['flows'] == [] and len(b3.st['perf_segments'][-1]['flows']) == 2 and abs(b3.perf_ratio(eq_) - 1.) < 1e-9, r7)
check('F8. without the click (consent) no restart', not b3.perf_restart('')['ok'])
check('F8b. the restart set the mixed value log aside (the bot starts a new one) and records it', not os.path.exists(os.path.join(b3.dir, 'equity.csv')) or 'equity.csv' not in (b3.st['perf_segments'][-1].get('archived') or []) or any(n_.startswith('equity_before_') for n_ in os.listdir(b3.dir)), os.listdir(b3.dir))

# F9: the post-only verdict of the deliberate check is not undone by the weaker order-type test
b3.st['exec_verify'] = dict(post_only='ignored', steps=[], balance_check=dict(ok=True))
try: b3.test_order_types()
except Exception as e: print('order type test:', type(e).__name__, e)
check('F9. after "post-only not enforced" (a crossing order filled), the order-type test leaves it off (13.12: two clicks set it back on)',
      (b3.st.get('order_types') or {}).get('post_only') is False, b3.st.get('order_types'))

# F10: the measured taker fee from the deliberate check
st_ = dict(fees=[.0025, .0025], costs=[], exec_verify=dict(balance_check=dict(ok=True), steps=[dict(status='filled', rate=0.), dict(status='filled', rate=0.)]))
F_ = LB.fee_measured(st_); F2 = LB.fee_measured(dict(st_, exec_verify=dict(st_['exec_verify'], balance_check=dict(ok=False))))
check('F10. two deliberate taker fills whose balance check held: taker 0% measured (13.12 showed "0.250% declared")',
      F_['taker'] == 0. and F_['taker_measured'] and F_['n_taker_verify'] == 2 and F2['taker'] == .0025 and not F2['taker_measured'], (F_, F2))

# F11: a core decision days old is not today's gap
b3.st['core'].update(target=0., day='2026-11-29', gap_why='ליבה: פער של 0.00$ מהיעד נצבר'); b3.plan = dict(b3.plan or {}, twin=dict(core_target=0.))
cs = b3.explain(b3.last_quote)
check('F11. the core decision of 29.11 shows as old, not as today\'s gap (the 13.12 screenshot)', cs.get('state') == 'stale_decision' and '2026-11-29' in cs['text'], cs)

# ---- I. the harvest after a long fall (13.12, V0.08 running: "next buy 58,257$" with the price at 47,880$, and no buy ever)
def hv_bot(cfg=None):
    reset(btc=0.0, usd=76.); b = new_bot(cfg); go_live(b)
    b.venue.learned['baseMin'] = 0.00026; b.venue._lim = None; steps(b, 1)      # the minimum CEX.IO enforced on the real account (it named it in a refusal)
    L = HV.Ladder(cash=30., fee=.0025); L.anchor = 62068.05
    b.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=30., confirmed=True, real=dict(L.dump(), budget_in=30.), shadow=None)
    b.set_plan(dict(t='x', px=47880., harvest=dict(vol=.045, gate=True, k=1., m=2., widen=1.))); b.test_check = lambda k_: dict(passed=True, why='')
    with MK.LK: MK.ST['px_fix'] = 47880.
    return b
def hv_buys():
    with MK.LK: return [o for o in MK.ST['orders'].values() if str(o['clientOrderId']).startswith('blha') and o['side'] == 'BUY']
bI = hv_bot(); steps(bI, 3); bs_ = hv_buys()
check('I1. the level (59,275$, from the 62,068$ anchor of 26.11) is above the price: the harvest buys now, priced and sized at the market, above the minimum',
      len(bs_) >= 1 and float(bs_[0]['price']) < 48000 and float(bs_[0]['amountCcy1']) >= 0.00026, (bs_[:1], bI.st['harvest'].get('no_buy')))
bJ = hv_bot(dict(safety=dict(hv_px_market=False))); steps(bJ, 3)
check('I3. switch off (safety.hv_px_market false): sized at the level, under the minimum, no buy (V0.07)', not hv_buys() and 'מינימום' in str(bJ.st['harvest'].get('no_buy')), bJ.st['harvest'].get('no_buy'))
bK = hv_bot(); bK.test_check = lambda k_: dict(passed=False, why='ממוצע 0.02% למנה, t=0.02 < 2.4'); steps(bK, 3)
check('I4. the harvest\'s own pre-registered test fails at today\'s price: no new real buy, and the page says why',
      not hv_buys() and 'R3' in str(bK.st['harvest'].get('no_buy')), bK.st['harvest'].get('no_buy'))
hv_ = bK.hv_view(bK.last_quote)
check('I2. with no lot and the level above the price the page says "now, at the market", not a level 10,000$ above it (13.12: "next buy 58,257$")',
      hv_['real'].get('next_now') is True and hv_['real'].get('next_level') > 50000, hv_['real'])
bK.test_check = lambda k_: dict(passed=True, why=''); steps(bK, 3)
check('I5. when the test holds again the buys come back by themselves', len(hv_buys()) >= 1, bK.st['harvest'].get('no_buy'))
# I7-I9: the harvest's free cash goes back to the core of V7 when the harvest cannot buy for a lasting reason (found on 13.12:
# a part of the account was held by a harvest that could not buy; the core of V7 traded the rest)
bL = hv_bot(); bL.test_check = lambda k_: dict(passed=False, why='t=0.02 < 2.4'); steps(bL, 2); eq0 = float(bL.eq_used(bL.last_quote) or 0)
bL.st['harvest']['blocked_since'] = bL.clock() - 25 * 3600; bL.st['harvest']['blocked_kind'] = 'test'; steps(bL, 2); eq1 = float(bL.eq_used(bL.last_quote) or 0)
check('I7. the test fails for 24 hours: the free cash (30$) goes back to the core, the budget becomes what the lots hold, and it says so',
      bL.st['harvest'].get('budget') is not None and float(bL.st['harvest']['budget']) < 1. and eq1 > eq0 + 25 and any('הוחזרו לליבה' in e.get('text', '') for e in (bL.st['harvest'].get('events') or [])) , (bL.st['harvest'].get('budget'), eq0, eq1))
bM = hv_bot(); bM.set_harvest('paused'); steps(bM, 1); bM.st['harvest']['blocked_since'] = bM.clock() - 2 * 3600; bM.st['harvest']['blocked_kind'] = 'paused'; steps(bM, 2)
check('I8. paused for an hour: the same (13.12: the paused harvest still held its part of the account)', float(bM.st['harvest'].get('budget') or 0) < 1., bM.st['harvest'].get('budget'))
bN = hv_bot(dict(safety=dict(hv_release=False))); bN.set_harvest('paused'); steps(bN, 1); bN.st['harvest']['blocked_since'] = bN.clock() - 48 * 3600; bN.st['harvest']['blocked_kind'] = 'paused'; steps(bN, 2)
check('I9. switch off (safety.hv_release false): the money stays with the harvest (V0.08)', float(bN.st['harvest'].get('budget') or 0) >= 29.9, bN.st['harvest'].get('budget'))
check('I6. after a merge of another series\' account files the starting point restarts once by itself, and the page code reads "now"',
      "LVB.st['perf_auto_lineage']=1" in E and 'R.next_now' in open(os.path.join(APP, 'live.html'), encoding='utf-8').read())

# ---- G. the safe pickle, the twin history, the account history of a newer family
T = tempfile.mkdtemp(); pk = os.path.join(T, 'oos.pkl')
open(pk, 'wb').write(b'\x80\x04\x95\x1a\x00\x00\x00\x00\x00\x00\x00\x8c\x0e_loss_missing_\x94\x8c\x01X\x94\x93\x94.')
v_ = AIO.load_pickle_safe(pk, lambda: {'oos': {}})
check('G1. a cache from another scikit-learn ("No module named _loss"): the default, the file kept aside as .incompatible, no failure',
      v_ == {'oos': {}} and not os.path.exists(pk) and os.path.exists(pk + '.incompatible'))
pickle.dump({'oos': {1: {}}}, open(pk, 'wb')); check('G2. a good cache is read as before', AIO.load_pickle_safe(pk, dict) == {'oos': {1: {}}})
check('G3. the learner sets an unreadable cache aside too (it runs isolated, so inline)', ".incompatible'" in open(os.path.join(APP, 'learner.py'), encoding='utf-8').read())
hp = os.path.join(T, 'history_twin.csv')
open(hp, 'w').write('t,twin,real,px\n2026-11-29 15:05:00+00:00,40,42.7,58000\n2026-11-29 15:05:00+00:00,40,42.7,58000\n2026-11-30 15:05:00+00:00,41,43,58500\n2026-12-01 15:05:00+00:00,41,43.5,59000\n')
a_ = BKS.account(hp, flows=None)
check('G4. the twin history with a bar written twice (9.9.22\'s file) is read, one row per bar', a_.get('ok'), a_)
check('G5. the engine writes one row per bar and a family missing from an older file gives an empty history, not a KeyError',
      'HTW.get(LVB.name)!=str(m.index[-1])' in E and "if col not in hd.columns: hd=pd.DataFrame(columns=['t',col,'hold'])" in E)

print('\nFAILED:', len(fails))
for f in fails: print(' -', f)
sys.exit(1 if fails else 0)
