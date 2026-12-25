"""V0.11 stage 1, batch F4 fix round: the verifier's findings on FB-15..FB-20, each reproduced on the F4 code and fixed.
FB-15: in warn mode (the owner's) an automatic halt is a warning, so the integrity and real-money-loss alarms never reached the outbox (now they do,
in every halt mode, once); the guardian read the switch from config.json only; the page read the guardian's file with the switch off; the setup
and test buttons sent the whole outbox in one burst; a queue slower than QUEUED_S sent an event twice; two readers of the guardian's file kept
each line twice. FB-16: leaving 'on' and a reset while it enforces go through the governance wait (enforce.switch_gov) with a reason; the stop's
limits cannot be loosened around it; 'on' and breached stops every buy of its sleeves (resting ones cancelled) and caps a core experiment; the
block ledger: loss_stop_would is a shadow record (kind 'would'), the breach and dollars with no owner are notes (not priced). FB-20: the engine
tells each account whether a harvest request waits; a buy sent after the balance read is not counted twice; the page shows the ledger.
FB-17: failures in a row (not ever), back-off, free space, big files copied first, old .part removed. FB-18: --with-state never leaves real money
on (staged first, off first), an upgrade cut by a kill can be rolled back, ROLLBACK.cmd is not replaced while it runs and checks the program,
a warning when real money is on, the history says rollback. FB-19: the caption and a division by zero.
Each check fails on the F4 code and passes now; throwaway folders, mock amounts, a local Telegram mock: no internet, no keys, no real orders."""
import os, sys, json, time, threading, http.client, traceback, tempfile, subprocess, zipfile, shutil, re
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, tools as TL, upgrade as UPG, consent as CNSN, gapaudit as GA, outbox as OBX


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1200:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


class Crit:
    """a notify with .critical, as the engine gives the executors (notify_for)"""
    def __init__(self): self.plain = []; self.crit = []
    def __call__(self, t): self.plain.append(t)
    def critical(self, k, t): self.crit.append((k, t))


# ================================================================ FB-15: warn mode's alarms are critical too
def fx15_warn():
    res = {}
    for hm in ('warn', 'entry', 'stop'):
        E = Env(usd=300., px=70000., core_target=.5); b = E.bot; b.st['halt_mode'] = hm; N = Crit(); b.notify = N
        E.step(3)
        b.venue.bal['BTC'] += 0.01                           # BTC on the exchange the books do not know: the balance alarm after 3 reads
        for _ in range(8): E.step(1)                         # (balance_confirm: the buy that was replaced a moment ago is waited for, param.gate.settle_s after its end, before the alarm)
        bal_ = [k for k, t in N.crit if 'לא תואם' in t]
        b.halt('expect', 'השווי מתחת לרצפת הציפייה (בדיקה)', cancel=False); exp_ = [k for k, t in N.crit if 'רצפת הציפייה' in t]
        b.halt('unknown', 'נמצאו 1 פקודות פתוחות שהבוט לא שלח (בדיקה)'); unk_ = [k for k, t in N.crit if 'שהבוט לא שלח' in t]
        res[hm] = (bal_, exp_, unk_)
    w = res['warn']
    check('FX-15a. reproduced: in warn mode (the owner\'s) the balance mismatch, the value under the expectation floor and an order the bot did not send were '
          'plain pushes (lost without Telegram); now each is a critical event (integrity, loss, integrity) in warn mode, once each, and still once in entry and stop mode',
          w[0] == ['integrity'] and w[1] == ['loss'] and w[2] == ['integrity'] and all(len(res[m][0]) == 1 and len(res[m][1]) == 1 for m in ('entry', 'stop')), res)
    # the warning line (a real-money loss, never a halt): the guard curves set so the value is under the warning line only
    E = Env(usd=300., px=70000., core_target=.9); b = E.bot; b.st['halt_mode'] = 'warn'; N = Crit(); b.notify = N
    for _ in range(6): E.step(2, dt=900)
    b.curves = dict(halt=dict(curve=[[0, .5], [1000, .5]]), warn=dict(curve=[[0, .995], [1000, .995]]))
    for p in (69000, 68000, 67000): E.P[0] = p; E.step(2, dt=900)
    wl_ = [k for k, t in N.crit if 'קו האזהרה' in t]
    check('FX-15b. the value under the warning line is a critical event (loss), in warn mode too', wl_ == ['loss'] and not any('קו האזהרה' in t for t in N.plain), (N.crit, [t for t in N.plain if 'קו האזהרה' in t]))
    # off-equivalence: without the engine's critical channel every message is the same plain push as before
    E0 = Env(usd=300., px=70000., core_target=.5); b0 = E0.bot; b0.st['halt_mode'] = 'warn'; E0.step(3); b0.venue.bal['BTC'] += 0.01
    for _ in range(8): E0.step(1)
    check('FX-15c. without notify.critical (the switch off in the engine) the warn-mode alarm is the stage-0 push, word for word', any('כסף אמיתי: אזהרה (המסחר ממשיך)' in t and 'לא תואם' in t for t in E0.msgs), E0.msgs[-3:])


def fx15_guardian():
    import guardian as GD
    h = tempfile.mkdtemp(prefix='f4x_'); EG.HOMES.append(h); os.makedirs(f'{h}/state'); json.dump({'port': 1}, open(f'{h}/config.json', 'w'))
    json.dump({'alert_outbox': {'v': False, 'was': True, 'reason': 'test', 't': 'x'}}, open(f'{h}/state/engine_safety_set.json', 'w'))
    GD.Guardian(h)._tg('השומר: בדיקה (המתג כבוי בדף)')
    h2 = tempfile.mkdtemp(prefix='f4x_'); EG.HOMES.append(h2); os.makedirs(f'{h2}/state'); json.dump({'port': 1, 'engine_safety': {'alert_outbox': False}}, open(f'{h2}/config.json', 'w'))
    json.dump({'alert_outbox': {'v': True, 'was': False, 'reason': 'test', 't': 'x'}}, open(f'{h2}/state/engine_safety_set.json', 'w'))
    GD.Guardian(h2)._tg('השומר: בדיקה (המתג דלוק בדף)')
    check('FX-15d. the guardian reads engine_safety.alert_outbox as the engine does: the safety page\'s value over config.json (off on the page: nothing kept; on: kept)',
          not os.path.exists(f'{h}/state/outbox_in.jsonl') and os.path.exists(f'{h2}/state/outbox_in.jsonl'))


def fx15_module():
    d = tempfile.mkdtemp(prefix='f4x_'); EG.HOMES.append(d); T = [1000.]; sent = []; sl = []
    O = OBX.Outbox(os.path.join(d, 'o.json'), send=lambda t: (sent.append(t) or True, None), configured=lambda: True, clock=lambda: T[0])
    for i in range(30): O.put('halt', f'עצירה {i}')
    n1 = O.pump(force=True, limit=OBX.FORCE_MAX); due1 = O.due_count()
    n2 = O.pump(limit=OBX.PUMP_MAX, gap=OBX.GAP_S, sleep=sl.append)
    check('FX-15e. the setup and test buttons send at most FORCE_MAX (10) waiting events in their request, the rest due at once for the loop; the loop sends at '
          'most PUMP_MAX (20) a round, GAP_S (1 s) apart (Telegram takes about one a second); stage 0 of F4 sent all 30 at once',
          n1 == 10 and due1 == 20 and n2 == 20 and sl == [1.] * 19 and not O.st['unsent'] and len(sent) == 30, (n1, due1, n2, len(sl)))
    # the queue slower than QUEUED_S: the outbox sends it itself; the queue's copy is then skipped (sent_itself by the event's id)
    e = O.put('halt', 'עצירה: התור איטי', queued=True); T[0] += OBX.QUEUED_S + 1; O.pump()
    check('FX-15f. an event the outbox sent itself (the Telegram queue was slower than QUEUED_S) is known by its id, so the queue does not send it again',
          O.sent_itself(e['id']) and not O.sent_itself(e['id'] + 999))
    # an event the queue delivered while a pump was sending the one before it: not sent again by the pump
    S2 = []
    O4 = OBX.Outbox(os.path.join(d, 'o4.json'), send=None, configured=lambda: True, clock=lambda: T[0])
    def snd(t):
        S2.append(t)
        if t.startswith('עצירה A'): O4.delivered('עצירה B')
        return True, None
    O4.send = snd; O4.put('halt', 'עצירה A'); O4.put('halt', 'עצירה B'); O4.pump()
    check('FX-15f2. an event the Telegram queue delivered while the pump was busy with the one before it is not sent again by the pump (it is checked again before each send)',
          S2 == ['עצירה A'] and not O4.st['unsent'], S2)
    # two readers of the guardian's file at the same time (the page's view and the loop): each line kept once
    p = os.path.join(d, 'in.jsonl')
    with open(p, 'w', encoding='utf-8') as f:
        for i in range(6): f.write(json.dumps(dict(kind='engine', text=f'שומר {i}'), ensure_ascii=False) + '\n')
    O2 = OBX.Outbox(os.path.join(d, 'o2.json'), send=None, configured=lambda: False, clock=lambda: T[0]); s0 = O2._save
    def slow():
        time.sleep(.03); s0()
    O2._save = slow; bar = threading.Barrier(2); R = []
    def rd():
        bar.wait(); R.append(O2.ingest(p))
    th = [threading.Thread(target=rd) for _ in range(2)]
    for t_ in th: t_.start()
    for t_ in th: t_.join(30)
    check('FX-15g. two readers of the guardian\'s file at once (the page and the loop) keep each line once (F4: both read from the same place, each line ×2)',
          sorted(R) == [0, 6] and len(O2.st['unsent']) == 6 and all(int(x.get('n') or 1) == 1 for x in O2.st['unsent']), (R, [x.get('n') for x in O2.st['unsent']]))


sect('FB-15 warn mode', fx15_warn)
sect('FB-15 guardian', fx15_guardian)
sect('FB-15 outbox', fx15_module)


# ================================================================ FB-16: the loss stop
def ls_env(mode, set_on=False, pct=1., cfg_safety=None, path=None, swing_rest=False):
    sf = dict(loss_stop_pct=pct, **(cfg_safety or {}))
    if mode is not None and not set_on: sf['loss_stop'] = mode
    E = Env(usd=300., px=70000., safety=sf); b = E.bot; b.venue.fm = 0.; b.venue.ft = 0.
    if set_on: r = b.set_loss_stop('on', confirm=CNSN.CLICK); assert r.get('ok'), r
    E.harvest_on(100.); sw = None
    E.step(2)
    if swing_rest:          # a swing entry resting far below (as _swing's GTD entry), sent before the breach
        sw = b._place('swing', 'buy', .0003, 50000.)
        b.st['swing'].update(state='entry', cid=sw['cid'])
    for p in path or [70000, 69000, 68000, 67000, 66000, 65000, 64000, 63000, 62000]:
        E.P[0] = p; E.LOW[0] = p - 300; E.step(3)
    return E, sw


def ords(E): return [(o['side'], round(o['qty'], 8), round(o['price'], 2), o['status']) for o in E.bot.venue.ords.values()]


def fx16_on():
    nk_ = dict(kill_switch=False)          # (the kill switch cancels every buy on this busy path: off here, so only the loss stop acts)
    Eo, so = ls_env(None, set_on=True, swing_rest=True, cfg_safety=nk_); b = Eo.bot; L = b.st.get('loss_stop') or {}
    Es, ss = ls_env(None, swing_rest=True, cfg_safety=nk_); Ef, sf_ = ls_env('off', swing_rest=True, cfg_safety=nk_)
    lab_ = b._place('lab', 'buy', .0003, 60000.); sw2_ = b._place('swing', 'buy', .0003, 60000.)
    check('FX-16a. "on" and breached: the swing entry that rested from before the breach is cancelled and no buy of the stop\'s sleeves goes out at all (a lab buy, '
          'a swing buy: F4 only denied new entries, so a resting entry or a chase could still add risk); the harvest\'s lots keep their sells',
          L.get('breached') and Eo.bot.venue.ords[so['cid']]['status'] == 'cancelled' and lab_ is None and sw2_ is None
          and any(o['side'] == 'sell' and o['status'] == 'open' for o in b.venue.ords.values()),
          (L.get('breached'), Eo.bot.venue.ords[so['cid']]['status'], lab_, sw2_))
    check('FX-16b. shadow changes nothing: with the stop in shadow (breached) the resting swing entry stays and the orders equal those with it off',
          (Es.bot.st.get('loss_stop') or {}).get('breached') and Es.bot.venue.ords[ss['cid']]['status'] == 'open' and ords(Es) == ords(Ef), (len(ords(Es)), len(ords(Ef))))
    bl = blocks(Es.bot); br = [x for x in bl if x.get('code') == 'loss_stop_breach']
    check('FX-16c. the breach is a note in the block ledger (loss_stop_breach: no side, no dollars, the drop in its own fields), not a blocked buy of the drop\'s dollars; '
          'the would-deny lines of the sleeves stay loss_stop_would', len(br) == 1 and br[0]['side'] == '*' and br[0].get('want_usd') is None and br[0].get('dd') and br[0].get('ls_mode') == 'shadow'
          and any(x.get('code') == 'loss_stop_would' and x.get('sleeve') == 'harvest' for x in bl) and not any(x.get('code') == 'loss_stop_would' and x.get('sleeve') == '*' for x in bl), br[:1])
    # limits: a hand-edited 0 % and 0 $ made the limit 0: never breached while 'on' still showed
    Ez, _ = ls_env(None, pct=0., cfg_safety=dict(loss_stop_min_usd=0.))
    check('FX-16d. the stop\'s limits are used within their range (a file with 0 % and 0 $ gives 0.1 %, not a limit of 0 that never breaches)',
          (Ez.bot.st.get('loss_stop') or {}).get('breached') and (Ez.bot.st['loss_stop'].get('limit') or 0) > 0, Ez.bot.st.get('loss_stop', {}).get('limit'))


def fx16_setters():
    E = Env(usd=300., px=70000.); b = E.bot
    b.cfg['enforce'] = dict(registry='off')
    r1 = b.set_safety('loss_stop_pct', 1000., 'out of range, with a reason'); r2 = b.set_safety('loss_stop_pct', 50.); r3 = b.set_safety('loss_stop_pct', 50., 'a wider limit, test')
    b.set_loss_stop('on', confirm=CNSN.CLICK)
    r4 = b.set_safety('loss_stop_pct', 60., 'wider while on, test'); r5 = b.set_safety('loss_stop_min_usd', 100., 'wider while on, test'); r6 = b.set_safety('loss_stop_pct', 10., 'tighter')
    r7 = b.set_safety('loss_stop', 'shadow', 'leave on from the generic switch'); r8 = b.set_loss_stop('shadow', confirm=CNSN.CLICK)
    r9 = b.set_loss_stop('shadow', confirm=CNSN.CLICK, reason='back to shadow, test')
    check('FX-16e. the stop\'s limits are checked whatever enforce.registry says: out of range refused, loosening needs a reason, and none is loosened while it enforces '
          '(tightening is); leaving "on" is refused from the generic safety switch, and from its own button needs a written reason too (section 0.2)',
          r1.get('ok') is False and r2.get('ok') is False and r3.get('ok') is True and r4.get('ok') is False and r5.get('ok') is False and r6.get('ok') is True
          and r7.get('ok') is False and r8.get('ok') is False and r9.get('ok') is True and b._ls_mode() == 'shadow', (r1, r2, r3, r4, r5, r6, r7, r8, r9))


def exp_run(mode, path):
    E = Env(usd=300., px=70000., core_target=.4, safety=dict(loss_stop=mode, loss_stop_pct=.5)); b = E.bot; b.venue.fm = 0.; b.venue.ft = 0.
    E.plan['twin']['v7_target'] = .4; E.plan['experiment'] = dict(id='X1', target=.8, day='2027-01-01')
    b.st['experiment'] = dict(id='X1', budget_usd=300., loss_cap_pct=95., state='on', start_value=None, start_equity=None, lost_usd=0.); b.st['core_mode'] = 'experiment'; b.st['core']['pending'] = True
    for _ in range(6): E.LOW[0] = E.P[0] - 200; E.HIGH[0] = E.P[0] + 200; E.step(2, dt=900)
    for p in path: E.P[0] = p; E.LOW[0] = p - 200; E.HIGH[0] = p + 200; E.step(2, dt=900)
    for _ in range(8): E.LOW[0] = E.P[0] - 200; E.HIGH[0] = E.P[0] + 200; E.step(2, dt=900)
    q = b.venue.quote(); return E, b.st['core']['btc'] * q['mid'] / b.equity(q)


def fx16_exp():
    down = [69000, 68000, 67000, 66000, 65000]
    Es, xs = exp_run('shadow', down); Eo, xo = exp_run('on', down)
    check('FX-16f. a core experiment (80 % against V7ns 40 %) is a real-money deviation: it is measured (shadow: breached, the core stays at 80 %) and "on" brings it '
          f'down to V7ns, never up (shadow {xs:.3f}, on {xo:.3f}); F4 measured 0 for it', (Es.bot.st.get('loss_stop') or {}).get('breached') and xs > .7 and abs(xo - .4) < .05, (xs, xo, Es.bot.st.get('loss_stop', {}).get('dd')))


sect('FB-16 on', fx16_on)
sect('FB-16 setters', fx16_setters)
sect('FB-16 experiment', fx16_exp)


# ================================================================ FB-16/FB-20: the gap ledger's kinds
def fx_gap():
    t0 = 1_800_000_000
    opps = [dict(t0=t0 // 60, t1=t0 // 60 + 120, a=70000., b=71000., up=True, pct=1.4, net_pct=.9, cls='net', minutes=120)]
    bw = [dict(t=t0 + 30., acct='main', code='loss_stop_would', sleeve='harvest', side='buy')]
    bh = [dict(t=t0 + 30., acct='main', code='hv_test_fail', sleeve='harvest', side='buy')]
    a1 = GA.attribute(opps, bw, []); a2 = GA.attribute(opps, bh, [])
    L = GA.ledger([dict(t=t0, acct='main', code='loss_stop_breach', sleeve='*', side='*'), dict(t=t0, acct='main', code='usd_no_owner', sleeve='*', side='*', want_usd=12.5),
                   dict(t=t0, acct='main', code='hv_test_fail', sleeve='harvest', side='buy', want_usd=20.)], None, None)
    R = {r['code']: r for r in L['rows']}
    check('FX-20a. the gap ledger: a shadow record (loss_stop_would, kind would) does not make a rise "signal_blocked" (a gate that did block does); the breach and '
          'the dollars with no owner are notes, not priced as blocked buys; the kinds are registered', a1['rows'][0]['stage'] == 'no_signal' and a2['rows'][0]['stage'] == 'signal_blocked'
          and R['loss_stop_breach']['blocks'] == 0 and R['usd_no_owner']['blocks'] == 0 and R['hv_test_fail']['blocks'] == 1 and GA.GATES['loss_stop_would']['kind'] == 'would'
          and GA.GATES['usd_no_owner']['kind'] == 'note' and GA.GATES['loss_stop_breach']['kind'] == 'note', (a1['rows'][0]['stage'], {k: v['blocks'] for k, v in R.items()}))


sect('FB-16/20 gap ledger', fx_gap)


# ================================================================ FB-20: the dollar owners
def env_hv():
    E = Env(usd=300., px=70000.); b = E.bot; b.venue.fm = 0.; b.venue.ft = 0.; E.harvest_on(100.); return E


def fx20():
    E = Env(usd=300., px=70000.); b = E.bot; E.step(3); b.hv_set_reserve(True, 40.)
    b.gov_hint = (b.clock(), {}); O1 = b._usd_owner_check(b.last_bal)
    b.gov_hint = (b.clock(), {'harvest_real': True}); O2 = b._usd_owner_check(b.last_bal)
    b.gov_hint = (b.clock() - 3600, {}); O3 = b._usd_owner_check(b.last_bal)
    check('FX-20b. the executor reads the engine\'s word on waiting requests (gov_hint, set each minute by the reserve sync): a reserve no request asks for has no '
          'owner; with a request it is the request\'s; a word older than 5 minutes is not used (F4: no caller passed it, so this case never happened)',
          any(r['owner'] == 'none' and r['kind'] == 'bot' for r in O1['rows']) and any(r['owner'] == 'request' for r in O2['rows']) and any(r['owner'] == 'request' for r in O3['rows']),
          (O1['rows'], O2['rows']))
    # a buy sent after the balance read: its hold is not in that read, and it is the bot's 'sent' claim: counted once
    E = env_hv(); b = E.bot; E.step(3); E.step(2, dt=130)
    rec = next(r for r in b.st['orders'].values() if r.get('sleeve') == 'harvest' and r.get('side') == 'buy' and not r.get('final'))
    rec['bal_n'] = b._bal_key(); u = (float(rec['qty']) - float(rec.get('filled') or 0.)) * float(rec['price'])
    bal_ = json.loads(json.dumps(b.last_bal)); bal_['USD']['hold'] = max(float(bal_['USD']['hold']) - u, 0.)
    O = b.usd_owners(bal_); S = sum(r['usd'] for r in O['rows'])
    check(f'FX-20c. a harvest buy sent after the balance read ({u:.2f}$) is counted once (the bot\'s "sent" claim), not also as an exchange hold: the owners add up to the '
          f'total ({S:.2f} of {O["total"]:.2f}); F4 counted it twice', abs(S - O['total']) < .05 and any(r['owner'] == 'sent' for r in O['rows'])
          and not any(r['kind'] == 'exchange' and r.get('sleeve') == 'harvest' for r in O['rows']), O['rows'])
    lv = src('live.html')
    check('FX-20d. the live page shows the dollar ledger (owner, where, amount, what; no owner in red) from the status, and the cost table\'s caption follows the measurement',
          'id="usd_owners"' in lv and 's.usd_owners' in lv and "rows('usd_owners'" in lv and 'id="costs_cap"' in lv and 'CC&&C.v2' in lv)


def fx19():
    E = Env(usd=300., px=70000.); b = E.bot; t = E.T[0]
    b.st['costs'] = [dict(t=t, sleeve='core', side='buy', qty=0., px=70000., mid=70000., fee=0., fee_rate=0., maker=None, mode='live', cid='z', rest=False, arr=70000., chase=True, limit=70000., mid_age=0., mid_src=None, mid_fill=70000.)]
    r = b.cost_report()
    check('FX-19a. a cost table whose only rows have no value (qty 0) gives no division by zero (F4 raised ZeroDivisionError): cost and shortfall None, the model the taker fee + 5 bp',
          r.get('v2') is True and r.get('cost_bp') is None and r.get('total_shortfall_bp') is None and r.get('model_bp') is not None, r)


sect('FB-20 owners', fx20)
sect('FB-19 measure', fx19)


# ================================================================ FB-17: the backups
def fake_home():
    h = tempfile.mkdtemp(prefix='f4x_'); EG.HOMES.append(h)
    for d in ('state/live', 'learn', 'data/collect', 'secrets', 'data/historical'): os.makedirs(f'{h}/{d}', exist_ok=True)
    json.dump({'mode': 'live'}, open(f'{h}/state/live/state.json', 'w')); json.dump({'port': 1, 'telegram_token': 'T', 'telegram_chat_id': 'C'}, open(f'{h}/config.json', 'w'))
    open(f'{h}/secrets/cex_keys.json', 'w').write('{"key":"K","secret":"S"}'); open(f'{h}/data/collect/x.csv', 'w').write('a,b\n1,2\n')
    return h


def fx17():
    h = fake_home(); m0 = TL.make_backup; T = [1_900_000_000.]
    def boom(*a, **k): raise MemoryError()
    def run(fail):
        if fail: TL.make_backup = boom
        try: return TL.auto_backup_v2(h, '0.11', log=lambda *a: None, now=T[0], force=True)
        finally: TL.make_backup = m0
    run(True); run(True); run(False); r4 = run(True); st = TL.backup_status(h)
    check('FX-17a. "fails" counts failures in a row: two old failures, a good backup, then one failure is 1 (F4: 3, and every third failure ever alerted); the next try backs '
          'off (retry_min, then x2: 20, 40 minutes)', st.get('fails') == 1 and st.get('fails_total') == 3 and st.get('retry_s') == 1200. and TL.retry_s(2) == 2400. and TL.retry_s(9) == 9600., st)
    h2 = fake_home(); du0 = TL.shutil.disk_usage
    TL.shutil.disk_usage = lambda p: type('U', (), dict(total=1e9, used=1e9 - 50e6, free=50e6))()
    try: r = TL.auto_backup_v2(h2, '0.11', log=lambda *a: None)
    finally: TL.shutil.disk_usage = du0
    check('FX-17b. a disk with less free than the backup and min_free_mb (200 MB) is not written to at all: the try fails as "no disk space" (F4 wrote until ENOSPC)',
          r.get('ok') is False and r.get('error') == 'אין מקום בדיסק' and not os.listdir(f'{h2}/backups'), (r, os.listdir(f'{h2}/backups')))
    h3 = fake_home(); big = os.path.join(h3, 'data', 'collect', 'big.bin'); open(big, 'wb').write(os.urandom(int(TL.STREAM_MB * 1e6) + 100_000))
    old = os.path.join(h3, 'backups'); os.makedirs(old); stale = os.path.join(old, 'auto_2020-01-01.zip.part'); open(stale, 'wb').write(b'x' * 10); os.utime(stale, (1e9, 1e9))
    fresh = os.path.join(old, 'auto_2099-01-01.zip.part'); open(fresh, 'wb').write(b'x')
    W = []; w0 = zipfile.ZipFile.write
    def wr(self, filename, arcname=None, *a, **k):
        W.append((str(filename), arcname)); return w0(self, filename, arcname, *a, **k)
    zipfile.ZipFile.write = wr
    try: r3 = TL.auto_backup_v2(h3, '0.11', log=lambda *a: None)
    finally: zipfile.ZipFile.write = w0
    with zipfile.ZipFile(os.path.join(h3, r3['path'])) as z: ok_big = z.read('data/collect/big.bin') == open(big, 'rb').read()
    check('FX-17c. a file over 8 MB is copied first and the copy compressed (the original is open only while it is copied; on Windows the engine\'s os.replace onto a file '
          'open elsewhere waits), the copy is removed, the backup holds the same bytes; a .part an earlier try left more than an hour ago is removed (a fresh one is not)',
          r3.get('ok') and ok_big and any(a == 'data/collect/big.bin' and f.endswith('.copy') for f, a in W) and not any(f == big for f, a in W)
          and not [f for f in os.listdir(old) if f.endswith('.copy')] and not os.path.exists(stale) and os.path.exists(fresh), (r3, W[:3], os.listdir(old)))


sect('FB-17 backups', fx17)


# ================================================================ FB-18: the rollback (fake installs)
def fake_install(root, name, v, new_key=None):
    d = os.path.join(root, name, 'BTC_Bot_Live')
    for x in ('app', 'frozen', 'tests', 'secrets', 'state/live', 'learn'): os.makedirs(os.path.join(d, x), exist_ok=True)
    open(f'{d}/app/engine.py', 'w').write(f"PKG='BTC_Bot_Live_v{v}.zip'\n"); open(f'{d}/app/only_{v}.py', 'w').write('x'); open(f'{d}/frozen/f.py', 'w').write(v)
    open(f'{d}/secrets/cex_keys.json', 'w').write('{"key":"K1","secret":"S1"}'); open(f'{d}/learn/w.json', 'w').write('{}')
    json.dump({'mode': 'live', 'started_at': 1, 'n': 1}, open(f'{d}/state/live/state.json', 'w')); json.dump({'port': 8765, 'telegram_token': ''}, open(f'{d}/config.json', 'w'))
    for i in range(4): json.dump({'i': i}, open(f'{d}/state/z{i}.json', 'w'))
    ex = {'port': 8765}; ex.update({new_key: True} if new_key else {}); json.dump(ex, open(f'{d}/config.example.json', 'w'))
    open(f'{d}/README.txt', 'w').write(v); open(f'{d}/ROLLBACK.cmd', 'w').write('rem ' + v)
    return d


def st_of(d): return json.load(open(f'{d}/state/live/state.json'))


def fx18():
    root = tempfile.mkdtemp(prefix='f4x_'); EG.HOMES.append(root); new = fake_install(root, 'new', '0.11', 'new_key')
    # (a) the state's extraction fails (a full disk) after its first file: nothing changes, no traceback, real money as it was
    o1 = fake_install(root, 'o1', '0.09'); UPG.upgrade_in_place(new, o1, yes=True, out=lambda *a: None)
    json.dump({'mode': 'live', 'started_at': 1, 'n': 3}, open(f'{o1}/state/live/state.json', 'w'))
    ex0 = zipfile.ZipFile.extract; cnt = [0]
    def ext(self, m, path=None, pwd=None):
        cnt[0] += 1
        if cnt[0] > 1: raise OSError(28, 'No space left on device')
        return ex0(self, m, path, pwd)
    zipfile.ZipFile.extract = ext
    try:
        try: rc1 = UPG.rollback(o1, yes=True, with_state=True, out=lambda *a: None, stop=lambda *a: None)
        except Exception as e: rc1 = f'raised {type(e).__name__}'
    finally: zipfile.ZipFile.extract = ex0
    check('FX-18a. --with-state whose state extraction fails half way (no disk space): nothing changes (the program 0.11, the current state with its books, the record '
          '"done"), no traceback, nothing half-extracted left (F4: the current state set aside and the old books extracted into state/ with real money on)',
          rc1 == 5 and UPG.version_of(o1) == '0.11' and st_of(o1) == {'mode': 'live', 'started_at': 1, 'n': 3} and UPG._up_rec(o1).get('status') == 'done'
          and not any(n.startswith(('state_restore_', 'state_after_')) for n in os.listdir(o1)), (rc1, st_of(o1), sorted(os.listdir(o1))))
    # (b) a kill in the middle of the extraction (the window closed): F4 left the old books with real money on
    o2 = fake_install(root, 'o2', '0.09'); UPG.upgrade_in_place(new, o2, yes=True, out=lambda *a: None)
    json.dump({'mode': 'live', 'started_at': 1, 'n': 3}, open(f'{o2}/state/live/state.json', 'w')); cnt[0] = 0
    def ext_kill(self, m, path=None, pwd=None):
        cnt[0] += 1
        if cnt[0] > 1: raise KeyboardInterrupt()
        return ex0(self, m, path, pwd)
    zipfile.ZipFile.extract = ext_kill
    try:
        try: UPG.rollback(o2, yes=True, with_state=True, out=lambda *a: None, stop=lambda *a: None)
        except KeyboardInterrupt: pass
    finally: zipfile.ZipFile.extract = ex0
    s2 = st_of(o2) if os.path.exists(f'{o2}/state/live/state.json') else None
    check('FX-18b. a kill during the extraction leaves the folder\'s state as it was (F4: the old books, n=1, with real money on, on the next start)',
          s2 is not None and s2.get('n') == 3 and not (s2.get('n') == 1 and s2.get('mode') == 'live'), s2)
    # (c) a kill between the program's swap and the state's swap: real money is already off in the state that runs
    o3 = fake_install(root, 'o3', '0.09'); UPG.upgrade_in_place(new, o3, yes=True, out=lambda *a: None)
    json.dump({'mode': 'live', 'started_at': 1, 'n': 3}, open(f'{o3}/state/live/state.json', 'w')); rp0 = UPG.os.replace
    def rp(a, b_):
        if os.path.basename(str(b_)) == 'state' or os.path.basename(str(b_)).startswith('state_after_'): raise KeyboardInterrupt()
        return rp0(a, b_)
    UPG.os.replace = rp
    try:
        try: UPG.rollback(o3, yes=True, with_state=True, out=lambda *a: None, stop=lambda *a: None)
        except KeyboardInterrupt: pass
    finally: UPG.os.replace = rp0
    check('FX-18c. --with-state turns real money off before anything moves: a kill after the program went back and before the state was swapped leaves real money off',
          UPG.version_of(o3) == '0.09' and st_of(o3).get('mode') == 'off' and st_of(o3).get('resume_live') is True, (UPG.version_of(o3), st_of(o3)))
    # (d) an upgrade cut by a kill in the middle of its swap ('moving') is rolled back whole
    o4 = fake_install(root, 'o4', '0.09'); ct0 = shutil.copytree
    def ct_kill(a, b_, *x, **k):
        if os.path.basename(a) == 'frozen': raise KeyboardInterrupt()
        return ct0(a, b_, *x, **k)
    UPG.shutil.copytree = ct_kill
    try:
        try: UPG.upgrade_in_place(new, o4, yes=True, out=lambda *a: None)
        except KeyboardInterrupt: pass
    finally: UPG.shutil.copytree = ct0
    st4 = (UPG._up_rec(o4) or {}).get('status'); us4 = UPG.upgrade_status(o4)
    rc4 = UPG.rollback(o4, yes=True, out=lambda *a: None, stop=lambda *a: None)
    check('FX-18d. an upgrade cut by a kill in the middle of its swap stays "moving"; ROLLBACK.cmd puts the old program back whole (F4: "nothing to roll back", half of each '
          'version stayed); the control card says so', st4 == 'moving' and us4.get('can_rollback') and 'נקטע' in (us4.get('warn') or '') and rc4 == 0 and UPG.version_of(o4) == '0.09'
          and os.path.isfile(f'{o4}/app/only_0.09.py') and not os.path.exists(f'{o4}/app/only_0.11.py') and open(f'{o4}/frozen/f.py').read() == '0.09', (st4, rc4, sorted(os.listdir(o4))))
    # (e) the running ROLLBACK.cmd is not replaced; the warning for real money; the history says rollback
    o5 = fake_install(root, 'o5', '0.09'); UPG.upgrade_in_place(new, o5, yes=True, out=lambda *a: None)
    us5 = UPG.upgrade_status(o5); msgs = []; rc5 = UPG.rollback(o5, yes=True, out=msgs.append, stop=lambda *a: None)
    hist = json.load(open(f'{o5}/state/install.json'))['history'][-1]
    check('FX-18e. ROLLBACK.cmd (the file running the rollback) is left as it is (F4 copied the old one over it mid-run); with real money on, the control card and the '
          'rollback warn that the older version lacks the money-path fixes; the history records a rollback (rolled_back_from), not an upgrade',
          rc5 == 0 and open(f'{o5}/ROLLBACK.cmd').read() == 'rem 0.11' and us5.get('live_on') == 1 and us5.get('warn') and any('נתיב הכסף' in m for m in msgs)
          and hist.get('rolled_back_from') == '0.11' and not hist.get('upgraded_from') and hist.get('version') == '0.09', (open(f'{o5}/ROLLBACK.cmd').read(), us5.get('warn'), hist))
    # (g) the upgrade holds the folder's lock while it swaps: a ROLLBACK.cmd started in the middle (its record says 'moving') is refused
    o6 = fake_install(root, 'o6', '0.09'); RB = []; ct1 = shutil.copytree
    def ct_mid(a, b_, *x, **k):
        if os.path.basename(a) == 'frozen' and not RB: RB.append(UPG.rollback(o6, yes=True, out=lambda *a_: None, stop=lambda *a_: None))
        return ct1(a, b_, *x, **k)
    UPG.shutil.copytree = ct_mid
    try: rc6 = UPG.upgrade_in_place(new, o6, yes=True, out=lambda *a: None)
    finally: UPG.shutil.copytree = ct1
    check('FX-18g. UPGRADE.cmd holds the folder\'s engine.lock while it swaps the program: a ROLLBACK.cmd run in the middle (record "moving") is refused and the upgrade ends whole',
          RB == [3] and rc6 == 0 and UPG.version_of(o6) == '0.11' and (UPG._up_rec(o6) or {}).get('status') == 'done', (RB, rc6))
    rb = open(os.path.join(APP, '..', 'ROLLBACK.cmd'), encoding='utf-8').read()
    check('FX-18f. ROLLBACK.cmd asks the program in place for --rollback first (after a rollback to a version without it, it says so instead of failing)',
          'findstr /c:"--rollback" "%HERE%app\\upgrade.py"' in rb and rb.index('findstr') < rb.index('--rollback %*'))


sect('FB-18 rollback', fx18)


# ================================================================ the engine: FB-15 page and queue, FB-16 governance, FB-20 the hint
home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = EG.import_engine(home)
ES_CFG = E.conf.setdefault('engine_safety', {})


class TGMock:
    def __init__(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        M = self; self.sent = []
        class Hd(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get('Content-Length') or 0)); M.sent.append(json.loads(body or b'{}'))
                b = json.dumps(dict(ok=True)).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Hd); threading.Thread(target=self.srv.serve_forever, daemon=True).start(); self.url = f'http://127.0.0.1:{self.srv.server_address[1]}'


TGM = TGMock(); E.TGB = TGM.url
srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port; E.TOKEN = 'tokF4x' + 'x' * 26
threading.Thread(target=srv.serve_forever, daemon=True).start()


def req(method, path, body=None):
    h = {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN} if method == 'POST' else {}
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=60); k.request(method, path, body=None if body is None else json.dumps(body), headers=h); r = k.getresponse(); b = r.read(); k.close()
    return r.status, (json.loads(b) if b[:1] in (b'{', b'[') else b)


def fx15_engine():
    p_ = os.path.join(home, 'state', 'outbox_in.jsonl')
    with open(p_, 'a', encoding='utf-8') as f: f.write(json.dumps(dict(kind='engine', text='שומר: בדיקה כשהמתג כבוי'), ensure_ascii=False) + '\n')
    ES_CFG['alert_outbox'] = False; u0 = len(E.OB.st['unsent']); _, al = req('GET', '/api/outbox'); u1 = len(E.OB.st['unsent']); ES_CFG.pop('alert_outbox')
    check('FX-15h. with engine_safety.alert_outbox off the control page\'s view does not read the guardian\'s file (stage 0: no outbox at all)', u1 == u0, (u0, u1))
    # the test button with many waiting events: FORCE_MAX in the request, the rest left for the loop
    E.conf['telegram_token'] = '123456789:' + 'A' * 35; E.conf['telegram_chat_id'] = '424242'
    E.OB.st['unsent'] = []
    for i in range(25): E.OB.put('halt', f'בדיקה: עצירה {i}')
    n0 = len(TGM.sent); st_, rt = req('POST', '/api/alerts/test', {})
    check('FX-15i. the test button with 25 waiting events sends the test and at most FORCE_MAX (10) of them in its request, the rest left (due) for the loop, which paces them '
          '(F4: all 25 at once, holding the request)', rt.get('ok') is True and rt.get('delivered') == OBX.FORCE_MAX and rt.get('left') == 15 and len(TGM.sent) - n0 == 11
          and E.OB.due_count() == 15, (rt, len(TGM.sent) - n0))
    E.OB.st['unsent'] = []


def fx16_engine():
    b = E.LVB; b.st['mode'] = 'live'
    r_on = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='on', confirm=CNSN.CLICK))[1]
    b.st['loss_stop'] = dict(cum=-5., peak=0., fills=[], since=time.time(), breached=dict(t=time.time(), ts='x', dd=5., limit=1., cum=-5., mode='on'))
    E.conf.setdefault('enforce', {})['switch_gov'] = 'on'; E.conf.setdefault('governance', {})['delay_h'] = 24
    r1 = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='shadow', confirm=CNSN.CLICK))[1]
    r2 = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='shadow', confirm=CNSN.CLICK, reason='back to shadow, test'))[1]; m2 = b._ls_mode()
    r3 = req('POST', '/api/live/loss_stop_reset?acct=main', dict(acct='main', confirm=CNSN.CLICK))[1]; br3 = bool((b.st.get('loss_stop') or {}).get('breached'))
    r4 = E.safety_switch_set(dict(scope='live', acct='main', key='loss_stop', value='shadow', reason='the generic switch, test'))
    G = E._gov_load()['pending']; K = ['loss_stop:main:mode', 'loss_stop:main:reset']
    check('FX-16g. with enforce.switch_gov on, leaving "on" needs the click and a reason and waits governance.delay_h (24 h, cancellable) instead of applying at once; a reset '
          'while it enforces and is breached waits too (each its own request); the generic safety switch cannot leave "on"',
          r_on.get('ok') and r1.get('ok') is False and r2.get('pending') is True and m2 == 'on' and all(k in G for k in K) and r3.get('pending') is True and br3 and r4.get('ok') is False,
          (r_on, r1, r2, m2, list(G), r3, r4))
    with E.GOV_LK:                     # the requests come due: applied by the setters
        G_ = E._gov_load()
        for k in K: G_['pending'][k]['at'] = time.time() - 1
        E._gov_save(G_)
    E.gov_tick(); G2 = E._gov_load()['pending']
    check('FX-16g2. when they come due the governance tick applies them (the stop back to shadow, the measure reset)', b._ls_mode() == 'shadow' and not (b.st.get('loss_stop') or {}).get('breached')
          and not any(k in G2 for k in K), (b._ls_mode(), b.st.get('loss_stop'), list(G2)))
    b.set_loss_stop('on', confirm=CNSN.CLICK); E.conf['enforce']['switch_gov'] = 'shadow'
    import auditlog as AL
    r5 = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='shadow', confirm=CNSN.CLICK, reason='back to shadow, test'))[1]
    ww = [x for x in AL.entries(home) if x['kind'] == 'would_wait' and (x['data'] or {}).get('what') == 'loss_stop']
    c_ = src('control.html')
    check('FX-16h. switch_gov in shadow (the default): leaving "on" applies at once, as in F4, and the request it would have made is journaled (would_wait); the control '
          'page asks the reason before it sends', r5.get('ok') is True and b._ls_mode() == 'shadow' and ww and "window.reasonBox('loss_stop')" in c_ and "lp('loss_stop',{mode:'shadow',confirm:c,reason:why})" in c_, (r5, len(ww)))
    E.conf['enforce'].pop('switch_gov', None); b.st.pop('loss_stop', None)


def fx20_engine():
    b = E.LVB; b.gov_hint = None; E._hv_reserve_sync()
    check('FX-20e. the engine\'s minute sync of the harvest reserve tells each account whether a request waits (gov_hint), so the dollar ledger can name a reserve with no request',
          isinstance(getattr(b, 'gov_hint', None), tuple) and b.gov_hint[1] == {}, getattr(b, 'gov_hint', None))


def fx15_queue():
    # the stage-0 queue skips an event the outbox already sent itself (last: tg_loop keeps running in its thread)
    S = []; s0 = E.tg_send; E.tg_send = lambda t: S.append(str(t)); E.OB.st['unsent'] = []; E.tgq.queue.clear(); E.TGD['dropped'] = 0
    e1 = E.OB.put('halt', 'בדיקה: התור איטי', queued=True); E.OB.st['unsent'][-1]['next'] = 0.; E.OB.pump()
    E.alert('halt', 'בדיקה: תיוג'); q_ = E.tgq.queue.pop(); u_ = E.OB.st['unsent'][-1]
    check('FX-15k. alert() hands the stage-0 queue the same text, tagged with its outbox event (so the queue can skip it once the outbox sent it)',
          str(q_) == 'בדיקה: תיוג' and getattr(q_, 'ob_id', None) == u_['id'], (str(q_), getattr(q_, 'ob_id', None), u_.get('id')))
    m1 = E.TGMsg('בדיקה: התור איטי'); m1.ob_id = e1['id']; E.tg(m1); E.tg('בדיקה: הודעה רגילה')
    threading.Thread(target=E.tg_loop, daemon=True).start()
    t0 = time.time()
    while E.tgq.qsize() and time.time() - t0 < 20: time.sleep(.05)
    time.sleep(.3); E.tg_send = s0
    check('FX-15j. an event the outbox sent itself (its queue copy late) is not sent again by the stage-0 queue; an ordinary message still is (F4: both sent)',
          S == ['בדיקה: הודעה רגילה'], S)


sect('FB-15 engine', fx15_engine)
sect('FB-16 engine', fx16_engine)
sect('FB-20 engine', fx20_engine)
sect('FB-15 queue', fx15_queue)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
