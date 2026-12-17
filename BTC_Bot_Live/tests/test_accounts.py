"""7.8: several accounts, the risk dial and caps, the router options (post-only, exchange stop, macro guard, reprice, small leftovers),
the lab's trial sleeve, the cost report, and the margin account's three stages with every lock, against the paper venue and the mock exchange."""
import os, sys, json, tempfile, shutil, time, io, zipfile
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9161/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9161/api/spot/rest'
os.environ['BOT_CEX_MARGIN'] = 'http://127.0.0.1:9161/api/margin/rest'
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app')); sys.path.insert(0, here)
import mock_cex as MK; MK.serve(9161)
import livebot as LB, accounts as AC, margin as MG, tools as TL
import pandas as pd
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
home = tempfile.mkdtemp(prefix='acc_'); os.makedirs(f'{home}/state'); os.makedirs(f'{home}/data/collect')
# ---------------- registry
A = AC.Accounts(home)
check('main exists by default', [a['name'] for a in A.list()] == ['main'])
check('names checked', not A.add('A B')['ok'] and not A.add('x')['ok'] and not A.add('ok_name', kind='futures')['ok'])
check('add a spot and a margin account', A.add('spot2', 'שני')['ok'] and A.add('mg1', 'מרג׳ין', 'margin')['ok'] and not A.add('spot2')['ok'], [a['name'] for a in A.list()])
check('main cannot be removed', not A.remove('main')['ok'])
A.save_settings('spot2', dict(risk_dial=.5, max_order_usd=20, junk=1)); check('settings kept per account, unknown keys dropped', A.settings('spot2') == dict(risk_dial=.5, max_order_usd=20), A.settings('spot2'))
check('registry reloads', AC.Accounts(home).settings('spot2')['risk_dial'] == .5)
# ---------------- named accounts keep their own folders and keys
T = [1_800_000_000.]; P = [70000.]; LOW = [None]; HIGH = [None]
def clock(): return T[0]
def quote():
    p = P[0]; q = dict(bid=p - 5, ask=p + 5, last=p, t=T[0])
    if LOW[0] is not None: q['low'] = LOW[0]
    if HIGH[0] is not None: q['high'] = HIGH[0]
    LOW[0] = HIGH[0] = None; return q
iso = lambda t: pd.Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')
def mk(name='main', **cfg):
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1), **cfg), notify=lambda m: None, clock=clock, sim_quote=quote, log=lambda *a: None, name=name); return b
main = mk(); b2 = mk('spot2', risk_dial=.5)
check('main keeps the paths of earlier versions', main.dir.endswith('/state/live') and main.keys_file.endswith('/secrets/cex_keys.json'))
check('another account has its own folder and keys file', b2.dir.endswith('/state/live_spot2') and b2.keys_file.endswith('/secrets/cex_keys_spot2.json'))
b2.save_keys('k2key123456', 's2secret12345', 'sub2'); main.save_keys('k1key123456', 's1secret12345', 'sub1')
check('keys stay apart', b2.keys()['key'] == 'k2key123456' and main.keys()['key'] == 'k1key123456' and b2.account() == 'sub2')
def plan(target, day='2027-01-15', **x):
    p_ = dict(t=iso(T[0]), px=P[0], twin=dict(value=100., capital=100., core_target=target, decision_day=day, bid=dict(state=0)), swing=dict(p=.5, at=iso(T[0]), theta=.65), short=dict(window=False)); p_.update(x); return p_
def run(bot, pl, sec=10, n=1):
    for _ in range(n):
        T[0] += sec; pl['px'] = P[0]; bot.set_plan(pl); bot.step()
def share(bot): return bot.st['core']['btc'] * P[0] / bot.equity(bot.last_quote, bot.venue.balances())
# ---------------- risk dial and caps
b2.set_mode('shadow', usd=100.); pl = plan(1.); run(b2, pl); LOW[0] = P[0] - 30; run(b2, pl, n=2)
check('risk dial 0.5: core target 100% -> about 50% of the account', abs(share(b2) - .5) < .02, share(b2))
b3 = mk('spot3', max_equity_usd=40.); b3.set_mode('shadow', usd=100.); pl3 = plan(1.); run(b3, pl3); LOW[0] = P[0] - 30; run(b3, pl3, n=2)
check('capital cap 40$: core target 100% -> about 40$ in bitcoin', abs(b3.st['core']['btc'] * P[0] - 40 / 1.0025) < 1.5, b3.st['core']['btc'] * P[0])
b4 = mk('spot4', max_order_usd=30.); b4.set_mode('shadow', usd=100.); pl4 = plan(1.); run(b4, pl4)
o = b4.st['orders'][b4._chase_of('core')['cid']]
check('order cap 30$: each order at most 30$, the chase sends the rest', o['qty'] * o['price'] <= 30.01, o['qty'] * o['price'])
for _ in range(6): LOW[0] = P[0] - 30; run(b4, pl4, n=2)
check('order cap: three orders of 30$, then the rest (under the 10$ minimum) stays as cash and is recorded as a leftover', len([r for r in b4.st['orders'].values() if r['sleeve'] == 'core']) == 3 and b4.venue.balances()['USD']['total'] < 10 and b4.st['leftover'].get('core_buy', 0) > 0,
      (share(b4), b4.venue.balances()['USD'], b4.st['leftover']))
# guard lines scale with the dial
b2.st['started_at'] = T[0] - 200 * 86400; b2.st['start_equity'] = 100.; b2._guards(b2.last_quote)
g2 = b2.st.get('guard'); main.set_mode('shadow', usd=100.); main.st['started_at'] = T[0] - 200 * 86400; main.st['start_equity'] = 100.; run(main, plan(0.)); main._guards(main.last_quote); g1 = main.st.get('guard')
check('guard lines move up in proportion to the dial (0.5: half the distance below the start)', g1 and g2 and abs((1 - g2['halt_floor']) - (1 - g1['halt_floor']) * .5) < 1e-4, (g1 and g1['halt_floor'], g2 and g2['halt_floor']))
r = b2.set_risk(risk_dial=.25, max_order_usd=50, event_guard=dict(on=True, before_min=10)); check('risk settings from the page, bounded', r['ok'] and b2.dial() == .25 and b2.cfg['max_order_usd'] == 50 and b2.cfg['event_guard']['before_min'] == 10.)
check('a dial above 1 is not possible on spot', b2.set_risk(risk_dial=3)['ok'] and b2.dial() == 1.)
# ---------------- post-only
b5 = mk('spot5'); b5.set_mode('shadow', usd=100.); b5.st['order_types'] = dict(post_only='accepted_unproven', stop_limit=True); pl5 = plan(.5); run(b5, pl5)
o = b5.st['orders'][b5._chase_of('core')['cid']]
check('post-only flag on resting chase orders once the exchange accepted it', o.get('post_only') and b5.st['post_only']['sent'] == 1, o)
LOW[0] = P[0] - 30; run(b5, pl5, n=2)
check('post-only fills counted as maker', b5.st['post_only'].get('maker', 0) >= 1 and b5.cost_report()['maker_pct'] == 100., (b5.st['post_only'], b5.cost_report()))
b6 = mk('spot6'); b6.set_mode('shadow', usd=100.); pl6 = plan(.5); run(b6, pl6); o = b6.st['orders'][b6._chase_of('core')['cid']]
check('no post-only flag when not verified', not o.get('post_only'))
# a post-only order that would cross is refused by the venue; not counted toward the 3-refusal stop
b7 = mk('spot7'); b7.set_mode('shadow', usd=100.); b7.st['order_types'] = dict(post_only='accepted_unproven')
real_place = b7.venue.place
def crossing(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None): return real_place(cid, side, otype, qty, (P[0] + 50) if side == 'buy' else price, tif, expire_ms, extra=extra)
b7.venue.place = crossing; pl7 = plan(.5); run(b7, pl7, n=5)
check('post-only refusals do not stop the chase (3-refusal rule is for real refusals)', b7._chase_of('core') is not None and b7.st['post_only']['rejected'] >= 3, (b7.st['post_only'], b7._chase_of('core')))
# ---------------- macro guard
ev_t = pd.Timestamp(T[0] + 600, unit='s', tz='UTC').tz_convert('America/New_York')
json.dump({'CPI': [ev_t.strftime('%Y-%m-%d')]}, open(f'{home}/data/collect/macro_extra.json', 'w'))
import macro as MC; near = MC.near(pd.Timestamp(T[0], unit='s', tz='UTC'), home, before_h=24, after_h=24)
b8 = mk('spot8', event_guard=dict(on=True, before_min=24 * 60, after_min=24 * 60)); b8.set_mode('shadow', usd=100.); pl8 = plan(.5); run(b8, pl8, n=2)
ch = b8._chase_of('core'); evs = [e['text'] for e in b8.st['events'] if e['kind'] == 'skip']
check('macro guard: a buy waits around a release (a CPI date within the window)', near is not None and ch is not None and ch.get('cid') is None and any('ממתינה' in e for e in evs), (near, ch, evs[-1:]))
b8.set_risk(event_guard=dict(on=False)); run(b8, pl8)
check('guard off: the buy is placed', b8._chase_of('core').get('cid') is not None)
# ---------------- reprice interval
b9 = mk('spot9', reprice_minutes=3); b9.set_mode('shadow', usd=100.); pl9 = plan(.5); run(b9, pl9); c0 = b9._chase_of('core')['cid']; P[0] += 40; run(b9, pl9, sec=200); run(b9, pl9, sec=10)
check('reprice every 3 minutes (instead of 15)', b9._chase_of('core')['cid'] != c0, (c0, b9._chase_of('core')))
# ---------------- small leftovers move to the core
b10 = mk('spot10'); b10.set_mode('shadow', usd=100.); run(b10, plan(0.)); b10.st['bid'].update(state='exiting', lot=.00005); b10.st['core']['btc'] = 0.
b10.venue.bal['BTC'] = .00005; run(b10, plan(0.))
check('a range-buy leftover under the minimum moves to the core', b10.st['bid']['lot'] == 0 and abs(b10.st['core']['btc'] - .00005) < 1e-12 and b10.st['leftover'].get('merged_btc') == .00005, (b10.st['bid'], b10.st['core']))
# ---------------- exchange stop for the short swing
b11 = mk('spot11', safety=dict(swing_max_share=0)); b11.set_mode('shadow', usd=100.); b11.set_swing(True, LB.SWING_CONFIRM); b11.st['order_types'] = dict(stop_limit=True); pl11 = plan(0.); pl11['swing'] = dict(p=.7, at=iso(T[0]), theta=.65); run(b11, pl11)
LOW[0] = P[0] * .985; run(b11, pl11); run(b11, pl11, sec=31)
s = b11.st['swing']; check('swing holding with its target order', s['state'] == 'holding' and s.get('tp_cid'), s)
P[0] = s['sl'] * 1.01; run(b11, pl11); run(b11, pl11)
s = b11.st['swing']; slo = b11.st['orders'].get(s.get('sl_cid') or '')
check('near the stop: target order taken back, Stop Limit placed on the exchange at the stop', slo is not None and slo['type'] == 'Stop Limit' and abs(slo.get('stop', 0) - s['sl']) < 1e-6 and b11.st['orders'][s['tp_cid']]['final'], slo)
P[0] = s['sl'] * 1.04; run(b11, pl11); run(b11, pl11); run(b11, pl11)
check('price moves away: the stop is taken back and the target order placed again', b11.st['orders'][s['sl_cid']]['final'] and not b11.st['orders'][b11.st['swing']['tp_cid']]['final'], (b11.st['swing'],))
P[0] = s['sl'] * 1.01; run(b11, pl11); run(b11, pl11); slo = b11.st['orders'][b11.st['swing']['sl_cid']]
LOW[0] = s['sl'] * .995; P[0] = s['sl'] * .995; run(b11, pl11); run(b11, pl11, sec=31); run(b11, pl11)
check('the exchange stop fills and the swing is closed', b11.st['swing']['state'] == 'idle' and b11.st['swing'].get('lot', 0) < 1e-8 and b11.st['orders'][slo['cid']]['status'] == 'filled', (b11.st['swing'], b11.st['orders'][slo['cid']]['status']))
check('books still match the paper exchange', b11.st['reconcile']['ok'], b11.st['reconcile'])
# ---------------- the lab's trial sleeve
b12 = mk('spot12', lab_rules=['r1', 'r2'], lab_trial_share=.1); b12.set_mode('shadow', usd=300.); pl12 = plan(0.)
pl12['lab'] = [dict(id='r1', name='כלל 1', target=1.), dict(id='r2', name='כלל 2', target=0.), dict(id='r3', name='לא מסומן', target=1.)]
run(b12, pl12); LOW[0] = P[0] - 30; run(b12, pl12, n=2)
lab_usd = b12.st['lab']['lot'] * P[0]; eq = b12.equity(b12.last_quote, b12.venue.balances())
check('trial sleeve: only rules enabled for this account, 10% each -> about 10% of the account', abs(lab_usd / eq - .10) < .01, (lab_usd, eq))
check('trial sleeve counted in the books (reconcile)', b12.st['reconcile']['ok'], b12.st['reconcile'])
pl12['lab'][0]['target'] = 0.; run(b12, pl12); HIGH[0] = P[0] + 30; run(b12, pl12, n=2)
check('rule out -> trial sleeve sold', b12.st['lab']['lot'] * P[0] < 1., b12.st['lab'])
b13 = mk('spot13', lab_rules=['r1'], lab_trial_share=.1); b13.set_mode('shadow', usd=100.); pl13 = plan(0.); pl13['lab'] = [dict(id='r1', name='כלל 1', target=1.)]; run(b13, pl13)
check('trial sleeve on a 100$ account: 10$ is not above the exchange minimum, so nothing is sent', b13._chase_of('lab') is None and b13.st['lab'].get('lot', 0) == 0)
# ---------------- cost report
c = b5.cost_report(); check('cost report: slippage against the mid when sent, fee, maker share, against the twin assumption', c['fills'] >= 1 and c['mode'] == 'shadow' and c['model_bp'] == 30. and c['fee_bp'] == 25., c)
st_ = b5.status; check('status carries account, risk, router, lab and costs', st_['account']['name'] == 'spot5' and 'risk' in st_ and st_['router']['post_only']['on'] and 'costs' in st_ and 'lab' in st_, list(st_.keys())[-8:])
# ---------------- margin account
mg = MG.MarginBot(home, 'mg1', cfg={}, notify=lambda m: None, log=lambda *a: None, clock=clock)
mg.read(); check('margin read without a key: says so', mg.st['positions']['ok'] is False and 'מפתח' in mg.st['positions']['detail'])
mg.save_keys(MK.KEY, MK.SECRET); MK.ST['positions'] = []; mg.read(); check('margin read: getPositions with the margin key', mg.st['positions']['ok'] and mg.st['positions']['n'] == 0, mg.st['positions'])
r = mg.set_stage('live', MG.CONFIRM_MARGIN); check('real margin refused while locks are closed (names the locks)', not r['ok'] and 'נעול' in r['error'] and 'פעולות' in r['error'], r)
r = mg.set_stage('paper'); check('paper stage', r['ok'] and mg.st['paper']['usd'] == 100.)
mg.set_plan(dict(px=70000., window=True, core_target=.25)); mg.step(); P_ = mg.st['paper']
check('paper: V7 short window -> half the account short at the taker fee', abs(P_['short_btc'] * 70000 - 50.) < .5 and abs(P_['fees'] - P_['short_btc'] * 70000 * .0025) < 1e-9, P_)
T[0] += 86400; mg.set_plan(dict(px=63000., window=True, core_target=.25)); mg.step(); P_ = mg.st['paper']
check('paper: next day the rollover is charged and the short gains on a 10% fall', P_['rollover'] > 0 and P_['now']['pnl_pct'] > 3, P_['now'])
mg.set_plan(dict(px=63000., window=False, core_target=.5)); mg.step(); check('paper: window closed -> covered', mg.st['paper']['short_btc'] == 0 and len(mg.st['paper']['trades']) == 2, mg.st['paper']['trades'])
r = mg.test_position('wrong'); check('test position needs the margin confirmation', not r['ok'])
r = mg.test_position(MG.CONFIRM_MARGIN); check('test position needs the action names', not r['ok'] and 'פעולות' in r['error'])
mg.set_actions('testOpenPosition', 'testClosePosition', dict(open=dict(pair='{pair}', side='{side}', amount='{amount}', leverage='{leverage}'), close=dict(pair='{pair}')), deposit_usd=100)
r = mg.test_position(MG.CONFIRM_MARGIN, px=70000.)
check('test position opened and closed through the configured actions, nothing left open', r['ok'] and mg.st['actions_verified'] and MK.ST['positions'] == [] and MK.ST['margin_calls'][0][1]['side'] == 'sell', r)
check('2x leverage refused without its confirmation', not mg.set_actions(leverage=2)['ok'] and mg.cfg['leverage'] == 1)
mg.set_plan(dict(px=70000., window=True, core_target=.2, lab=[], lab_approved_short=False)); mg.read()
r = mg.set_stage('live', MG.CONFIRM_MARGIN); check('still locked without an approved short rule from the lab', not r['ok'] and 'מעבדה' in r['error'], r)
mg.set_plan(dict(px=70000., window=True, core_target=.2, lab=[dict(id='s1', name='שורט', target=-.5, short=True)], lab_approved_short=True))
check('all locks open', all(c['ok'] for c in mg.checks()), [c for c in mg.checks() if not c['ok']])
check('real margin needs its own confirmation', not mg.set_stage('live', 'אני מאשר מסחר בכסף אמיתי')['ok'])
r = mg.set_stage('live', MG.CONFIRM_MARGIN); check('real margin opened when every lock is open', r['ok'] and mg.st['stage'] == 'live', r)
mg.step(); pos = mg.st['live']['pos']
check('real: a short of half the deposit at 1x through the open action', pos and abs(pos['btc'] * 70000 - 50) < .5 and len(MK.ST['positions']) == 1 and MK.ST['positions'][0]['leverage'] == '1', (pos, MK.ST['positions']))
mg.set_plan(dict(mg.plan, px=77000.)); mg.step()
check('daily loss cap (3%): a 10% rise on a half short = -5% -> everything closed, halted, back to paper', mg.st['live']['halted'] and mg.st['live']['pos'] is None and MK.ST['positions'] == [] and mg.st['stage'] == 'paper', (mg.st['live'], mg.st['stage']))
check('halted -> locked again until reset', not mg.set_stage('live', MG.CONFIRM_MARGIN)['ok'] and mg.resume()['ok'])
check('every real action sent a message (events)', sum(1 for e in mg.st['events'] if e['kind'] in ('live', 'halt', 'test', 'stage')) >= 5)
# ---------------- backup and restore with several accounts
json.dump(dict(margin_key='mkey1234567', margin_secret='msec1234567'), open(f'{home}/secrets/cex_keys_mg1.json', 'w'))
b2.set_mode('off'); os.makedirs(f'{home}/state/live_spot2', exist_ok=True); s2 = json.load(open(f'{home}/state/live_spot2/state.json')); s2['mode'] = 'live'; json.dump(s2, open(f'{home}/state/live_spot2/state.json', 'w'))
ms = json.load(open(f'{home}/state/margin_mg1/state.json')); ms['stage'] = 'live'; json.dump(ms, open(f'{home}/state/margin_mg1/state.json', 'w'))
bk, man = TL.make_backup(home, '7.8', include_keys=True); names = zipfile.ZipFile(io.BytesIO(bk)).namelist()
check('backup with keys carries every account\'s keys file', all(f'secrets/{f}' in names for f in ('cex_keys.json', 'cex_keys_spot2.json', 'cex_keys_mg1.json')), [n for n in names if 'secrets' in n])
bk0, _ = TL.make_backup(home, '7.8', include_keys=False); check('backup without keys has no keys file', not any('secrets' in n for n in zipfile.ZipFile(io.BytesIO(bk0)).namelist()))
h2 = tempfile.mkdtemp(prefix='acc2_'); os.makedirs(f'{h2}/state'); TL.stage_restore(h2, bk); TL.apply_pending_restore(h2, '7.8', log=lambda *a: None)
check('restore: every spot account off and every margin account back to reading', json.load(open(f'{h2}/state/live_spot2/state.json'))['mode'] == 'off' and json.load(open(f'{h2}/state/margin_mg1/state.json'))['stage'] == 'read'
      and os.path.exists(f'{h2}/secrets/cex_keys_mg1.json'))
for d in (home, h2): shutil.rmtree(d, ignore_errors=True)
print('\nFAILED:' if fails else '\nALL PASSED', fails or ''); sys.exit(1 if fails else 0)
